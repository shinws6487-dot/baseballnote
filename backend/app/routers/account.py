"""내 계정: 정보 보기 · 닉네임 바꾸기 · 비밀번호 바꾸기 · 회원 탈퇴.

투구 영상은 몸의 움직임이 담긴 신체 정보예요. 그래서 '내 정보를 모두 지울 권리'(회원 탈퇴)를
앱 안에서 바로 쓸 수 있게 했어요. 탈퇴하면 되돌릴 수 없어요.

탈퇴할 때 지우는 것
- 내 분석 기록 + 서버에 있는 원본 영상·장면 이미지 파일
- 내가 쓴 글·댓글·좋아요, 내가 낸 과제·받은 과제, 팀원 자격, 로그인 세션, 차단 기록, 직접 적은 투구 수
- 신고 기록은 팀장의 처리 내역이라 남기고, 나와의 연결(신고한 사람·신고된 사람)만 끊어요.
  신고할 때 복사해 둔 내 글 앞부분(excerpt)과 내가 덧붙인 말(detail)은 지워요.
- 나 혼자 있는 팀은 팀째로 지워요.
  다른 팀원이 있는 팀의 팀장이면 탈퇴를 막아요 → 먼저 '팀장 넘기기'(community.py)를 해 달라고 알려요.
  (팀장이 사라지면 남은 팀원이 팀을 관리할 수 없어서예요)

비밀번호가 필요한 일(비밀번호 바꾸기·탈퇴)은 지금 비밀번호를 한 번 더 확인해요.
로그인된 휴대폰을 남이 잠깐 집어도 계정을 마음대로 지우지 못하게요.
틀린 횟수도 세요 (같은 계정 15분에 10번).
"""
from __future__ import annotations

import math

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from sqlmodel import Session, func, or_, select

from ..access import is_admin
from ..config import SESSION_COOKIE
from ..names import has_invisible
from ..db import get_session
from ..models import (Analysis, Assignment, AuthSession, Block, Comment, Group, Membership, Post, PostLike,
                      PitchDay, PushSubscription, Report, User)
from ..ratelimit import FailureLimiter
from ..security import current_user, hash_password, verify_password
from ..serializers import iso
from .analyses import delete_files, remove_analysis
from .community import _delete_comment, _delete_post, leave_group, nickname_taken, remove_group

router = APIRouter(prefix="/api/account", tags=["account"])

PASSWORD_CHECK_LIMIT = FailureLimiter(max_failures=10, window_seconds=15 * 60)   # 계정마다
REMOVED_EXCERPT = "(탈퇴한 사람의 글이라 내용을 지웠어요)"


class NicknameIn(BaseModel):
    nickname: str


class PasswordIn(BaseModel):
    current_password: str
    new_password: str


class DeleteIn(BaseModel):
    password: str


def _check_password(user: User, password: str) -> None:
    """지금 비밀번호가 맞는지 확인해요. 틀리면 400, 너무 많이 틀리면 429."""
    key = f"user:{user.id}"
    wait = PASSWORD_CHECK_LIMIT.try_attempt(key)
    if wait:
        raise HTTPException(429, f"비밀번호를 너무 여러 번 틀렸어요. {math.ceil(wait / 60)}분 뒤에 다시 시도해 주세요.",
                            headers={"Retry-After": str(wait)})
    if not verify_password(password, user.password_hash):
        raise HTTPException(400, "지금 비밀번호가 맞지 않아요.")   # 틀린 건 그대로 세요
    PASSWORD_CHECK_LIMIT.forgive(key)


def _owned_groups(db: Session, user: User) -> list[tuple[Group, int]]:
    """내가 팀장인 팀과 그 팀의 인원 수."""
    rows = db.exec(select(Membership).where(Membership.user_id == user.id, Membership.role == "owner")).all()
    out = []
    for m in rows:
        g = db.get(Group, m.group_id)
        count = db.exec(select(func.count()).select_from(Membership)
                        .where(Membership.group_id == m.group_id)).one()
        out.append((g, count))
    return out


@router.get("")
def my_account(user: User = Depends(current_user), db: Session = Depends(get_session)):
    """내 계정 화면에 보여 줄 정보. 탈퇴하면 무엇이 지워지는지 미리 알려 주려고 개수도 같이 줘요."""
    analyses = db.exec(select(func.count()).select_from(Analysis).where(Analysis.user_id == user.id)).one()
    teams = db.exec(select(func.count()).select_from(Membership).where(Membership.user_id == user.id)).one()
    owned = _owned_groups(db, user)
    return {
        "username": user.username,
        "user_id": user.id,                        # 운영자 지정(.env PITCH_NOTE_ADMINS)에 쓰는 회원 번호
        "nickname": user.nickname,
        "created_at": iso(user.created_at),
        "privacy_agreed_at": iso(user.privacy_agreed_at) if user.privacy_agreed_at else None,
        "is_admin": is_admin(user),               # 운영자면 '운영자 신고 처리' 화면으로 가는 길을 보여 줘요
        "analysis_count": analyses,
        "team_count": teams,
        # 다른 팀원이 있는 팀의 팀장이면 탈퇴 전에 팀장을 넘겨야 해요
        "blocking_teams": [{"id": g.id, "name": g.name, "member_count": n} for g, n in owned if n > 1],
    }


@router.patch("/nickname")
def change_nickname(body: NicknameIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    nickname = body.nickname.strip()
    if not 2 <= len(nickname) <= 12:
        raise HTTPException(400, "닉네임은 2~12자로 정해 주세요.")
    if has_invisible(nickname):
        raise HTTPException(400, "닉네임에 보이지 않는 글자는 쓸 수 없어요.")
    # 같은 팀에 같은 닉네임이 있으면 막아요 (코치 이름을 흉내 내지 못하게)
    for m in db.exec(select(Membership).where(Membership.user_id == user.id)).all():
        if nickname_taken(db, m.group_id, nickname, except_user_id=user.id):
            g = db.get(Group, m.group_id)
            raise HTTPException(400, f"'{g.name}' 팀에 같은 닉네임이 있어요. 다른 닉네임으로 정해 주세요.")
    user.nickname = nickname
    db.add(user)
    db.commit()
    return {"id": user.id, "nickname": user.nickname}


@router.post("/password", status_code=204)
def change_password(body: PasswordIn, request: Request, user: User = Depends(current_user),
                    db: Session = Depends(get_session)):
    """비밀번호를 바꾸면 '지금 이 기기'만 로그인을 유지하고, 다른 기기의 로그인은 모두 풀어요.
    (비밀번호가 새어서 바꾸는 경우, 남이 로그인해 둔 기기도 쫓아내야 하니까요)"""
    _check_password(user, body.current_password)
    if len(body.new_password) < 8:
        raise HTTPException(400, "새 비밀번호는 8자 이상이에요.")
    if body.new_password == body.current_password:
        raise HTTPException(400, "지금 비밀번호와 다른 비밀번호로 정해 주세요.")
    user.password_hash = hash_password(body.new_password)
    db.add(user)
    this_token = request.cookies.get(SESSION_COOKIE)
    for s in db.exec(select(AuthSession).where(AuthSession.user_id == user.id)).all():
        if s.token != this_token:
            db.delete(s)
    db.commit()


@router.post("/delete", status_code=204)
def delete_account(body: DeleteIn, response: Response, user: User = Depends(current_user),
                   db: Session = Depends(get_session)):
    """회원 탈퇴. 되돌릴 수 없어요. (DELETE 대신 POST 를 쓴 건, 비밀번호를 본문에 담아 보내려고요)"""
    _check_password(user, body.password)

    # 1) 막아야 하는 경우를 먼저 확인해요 (아무것도 지우기 전에)
    busy = db.exec(select(Analysis).where(Analysis.user_id == user.id,
                                          Analysis.status.in_(("queued", "processing")))).first()
    if busy:
        raise HTTPException(409, "아직 분석 중인 영상이 있어요. 분석이 끝난 다음에 다시 시도해 주세요.")
    owned = _owned_groups(db, user)
    blocking = [g.name for g, n in owned if n > 1]
    if blocking:
        names = ", ".join(f"'{n}'" for n in blocking)
        raise HTTPException(409, f"{names} 팀에 다른 팀원이 있어요. 팀원 관리에서 팀장을 넘긴 다음 탈퇴해 주세요.")

    # 2) 팀: 나 혼자 있는 팀은 팀째로, 나머지 팀은 '나가기'와 똑같이
    for g, _ in owned:
        remove_group(db, g)
    db.flush()
    for m in db.exec(select(Membership).where(Membership.user_id == user.id)).all():
        leave_group(db, m)
    db.flush()

    # 3) 남은 흔적: 다른 사람 글에 단 댓글·좋아요, 내가 낸 과제, 혹시 남은 내 글
    for c in db.exec(select(Comment).where(Comment.author_id == user.id)).all():
        _delete_comment(db, c)            # 이 댓글을 가리키는 신고의 연결도 끊어요
    for like in db.exec(select(PostLike).where(PostLike.user_id == user.id)).all():
        db.delete(like)
    for a in db.exec(select(Assignment).where(or_(Assignment.author_id == user.id,
                                                  Assignment.assignee_id == user.id))).all():
        db.delete(a)
    for post in db.exec(select(Post).where(Post.author_id == user.id)).all():
        _delete_post(db, post)
    # 신고·차단: 차단 기록은 지우고, 신고 기록은 남기되 나와의 연결만 끊어요 (팀장의 처리 내역)
    for b in db.exec(select(Block).where(or_(Block.blocker_id == user.id, Block.blocked_id == user.id))).all():
        db.delete(b)
    for r in db.exec(select(Report).where(or_(Report.reporter_id == user.id,
                                              Report.target_user_id == user.id))).all():
        if r.reporter_id == user.id:
            r.reporter_id = None
            r.detail = ""                      # 신고하며 덧붙인 말도 내가 쓴 글이라 지워요
        if r.target_user_id == user.id:
            r.target_user_id = None
            # 신고할 때 복사해 둔 '내 글 앞부분'도 지워요 (처리방침: 탈퇴하면 글이 바로 지워져요)
            r.excerpt = REMOVED_EXCERPT
        db.add(r)
    db.flush()

    # 4) 내 분석 기록 (파일은 마지막에 지워요)
    files = []
    for a in db.exec(select(Analysis).where(Analysis.user_id == user.id)).all():
        files += remove_analysis(db, a)
    db.flush()

    # 5) 직접 적은 투구 수, 휴대폰 알림 구독, 로그인 세션 → 마지막으로 나
    for d in db.exec(select(PitchDay).where(PitchDay.user_id == user.id)).all():
        db.delete(d)
    for p in db.exec(select(PushSubscription).where(PushSubscription.user_id == user.id)).all():
        db.delete(p)
    for s in db.exec(select(AuthSession).where(AuthSession.user_id == user.id)).all():
        db.delete(s)
    db.flush()
    db.delete(user)
    db.commit()

    delete_files(files)                                   # DB 저장이 끝난 다음에 파일 삭제
    response.delete_cookie(SESSION_COOKIE, path="/")
