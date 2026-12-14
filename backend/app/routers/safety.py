"""신고 · 차단 — 비공개 팀 안에서 불편한 글·사람을 다루는 기능.

신고
- 팀원은 팀의 글·댓글을 신고할 수 있어요 (내 글은 안 돼요, 같은 것을 두 번 신고할 수 없어요).
- 신고는 그 팀의 팀장에게만 보여요. 신고한 사람이 누구인지는 팀장에게도 안 보여요
  (작은 팀에서는 이름이 보이면 신고하기 어려워서요).
- 팀장은 '문제없음'(dismiss) 또는 '내용 삭제'(remove)로 처리해요. 같은 글·댓글에 대한 신고는 한 번에 같이 처리돼요.
- 팀장이 쓴 글·댓글의 신고는 팀장 대신 운영자(.env 의 PITCH_NOTE_ADMINS)에게 가요 (access.report_to_operator).
  자기 글의 신고를 자기가 처리하면 안 되니까요. 한 번 운영자에게 간 신고는 팀장을 넘겨도 계속 운영자에게,
  신고 뒤에 글쓴이가 팀장이 되어도 운영자에게 가요.
  운영자도 신고한 사람 이름은 못 봐요.

차단
- 같은 팀에 있는 사람만 차단할 수 있어요 (모르는 사람 번호를 넣어 보는 걸 막으려고요).
- 차단하면 '나에게만' 그 사람의 글·댓글·알림이 안 보여요. 상대는 차단된 걸 몰라요.
- 팀·과제·역할은 그대로예요 (코치를 차단해도 과제는 와요). 정말 불편하면 팀장에게 신고해 주세요.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from ..access import is_operator_report, membership, report_to_operator, require_admin, require_owner, shares_group
from ..db import get_session
from ..models import Block, Comment, Group, Post, Report, User, now_utc
from ..security import current_user
from ..serializers import iso
from .community import _delete_comment, _delete_post

router = APIRouter(prefix="/api", tags=["safety"])

REASONS = {"spam": "도배·광고", "abuse": "욕설·괴롭힘", "privacy": "개인정보 노출", "other": "기타"}


class ReportIn(BaseModel):
    reason: str
    detail: str = ""


class ResolveIn(BaseModel):
    action: str          # dismiss 문제없음 / remove 내용 삭제


class BlockIn(BaseModel):
    user_id: int


def _excerpt(text: str) -> str:
    text = " ".join((text or "").split())
    return text if len(text) <= 120 else text[:120] + "…"


def _new_report(db: Session, user: User, body: ReportIn, *, group_id: int, kind: str,
                post_id: int, comment_id: Optional[int], author_id: int, text: str) -> dict:
    if body.reason not in REASONS:
        raise HTTPException(400, f"신고 이유는 {', '.join(REASONS.values())} 중 하나예요.")
    detail = body.detail.strip()
    if len(detail) > 200:
        raise HTTPException(400, "덧붙이는 말은 200자 이내로 써 주세요.")
    if author_id == user.id:
        raise HTTPException(400, "내가 쓴 글은 신고할 수 없어요. 지우기를 써 주세요.")
    same = select(Report).where(Report.reporter_id == user.id, Report.status == "open")
    same = same.where(Report.comment_id == comment_id) if comment_id else same.where(
        Report.post_id == post_id, Report.target_kind == "post")
    if db.exec(same).first():
        raise HTTPException(409, "이미 신고했어요. 확인할 거예요.")
    r = Report(group_id=group_id, target_kind=kind, post_id=post_id, comment_id=comment_id,
               target_user_id=author_id, reporter_id=user.id, reason=body.reason, detail=detail,
               excerpt=_excerpt(text) or "(영상만 있는 글)",
               to_operator=author_id == db.get(Group, group_id).owner_id)
    db.add(r)
    db.commit()
    return {"id": r.id, "status": r.status, "to_operator": r.to_operator}


# ---------------------------------------------------------------------------
# 신고하기 (팀원)
# ---------------------------------------------------------------------------
@router.post("/posts/{post_id}/report", status_code=201)
def report_post(post_id: int, body: ReportIn, user: User = Depends(current_user),
                db: Session = Depends(get_session)):
    post = db.get(Post, post_id)
    if post is None or membership(db, post.group_id, user.id) is None:
        raise HTTPException(404, "게시글을 찾을 수 없어요.")
    return _new_report(db, user, body, group_id=post.group_id, kind="post", post_id=post.id,
                       comment_id=None, author_id=post.author_id, text=post.body)


@router.post("/comments/{comment_id}/report", status_code=201)
def report_comment(comment_id: int, body: ReportIn, user: User = Depends(current_user),
                   db: Session = Depends(get_session)):
    c = db.get(Comment, comment_id)
    post = db.get(Post, c.post_id) if c else None
    if post is None or membership(db, post.group_id, user.id) is None:
        raise HTTPException(404, "댓글을 찾을 수 없어요.")
    return _new_report(db, user, body, group_id=post.group_id, kind="comment", post_id=post.id,
                       comment_id=c.id, author_id=c.author_id, text=c.body)


# ---------------------------------------------------------------------------
# 신고 처리 (팀장)
# ---------------------------------------------------------------------------
def _report_out(db: Session, r: Report) -> dict:
    author = db.get(User, r.target_user_id) if r.target_user_id else None
    gone = r.comment_id is None if r.target_kind == "comment" else r.post_id is None
    return {
        "id": r.id,
        "target_kind": r.target_kind,
        "post_id": r.post_id,                 # 글로 가는 링크 (댓글 신고도 그 댓글이 달린 글)
        "comment_id": r.comment_id,
        "author": author.nickname if author else "탈퇴한 사람",
        "reason": r.reason,
        "reason_label": REASONS.get(r.reason, r.reason),
        "detail": r.detail,
        "excerpt": r.excerpt,
        "content_gone": gone,                 # 이미 지워진 글·댓글
        "status": r.status,
        "created_at": iso(r.created_at),
        "resolved_at": iso(r.resolved_at) if r.resolved_at else None,
        # 신고한 사람은 알려 주지 않아요
    }


def _status_filter(q, status: str):
    if status == "open":
        return q.where(Report.status == "open")
    if status == "done":
        return q.where(Report.status != "open")
    raise HTTPException(400, "status 는 open(처리 전) 또는 done(처리함)이에요.")


@router.get("/groups/{group_id}/reports")
def list_reports(group_id: int, status: str = "open", user: User = Depends(current_user),
                 db: Session = Depends(get_session)):
    require_owner(db, group_id, user)
    q = select(Report).where(Report.group_id == group_id, ~report_to_operator())
    q = _status_filter(q, status).order_by(Report.id.desc()).limit(100)
    return [_report_out(db, r) for r in db.exec(q).all()]


@router.get("/admin/reports")
def list_operator_reports(status: str = "open", user: User = Depends(current_user),
                          db: Session = Depends(get_session)):
    """운영자 전용: 팀장이 쓴 글·댓글의 신고 (모든 팀). 운영자는 팀원이 아니라서 신고할 때의 내용 앞부분만 봐요."""
    require_admin(user)
    q = _status_filter(select(Report).where(report_to_operator()), status)
    rows = db.exec(q.order_by(Report.id.desc()).limit(100)).all()
    return [{**_report_out(db, r), "group_name": (g.name if (g := db.get(Group, r.group_id)) else "")}
            for r in rows]


@router.post("/reports/{report_id}/resolve")
def resolve_report(report_id: int, body: ResolveIn, user: User = Depends(current_user),
                   db: Session = Depends(get_session)):
    r = db.get(Report, report_id)
    if r is None:
        raise HTTPException(404, "신고를 찾을 수 없어요.")
    operator = is_operator_report(db, r)
    if operator:
        require_admin(user)                      # 팀장 글의 신고는 운영자만
    else:
        require_owner(db, r.group_id, user)      # 팀원이 아니면 404, 팀장이 아니면 403
    if body.action not in ("dismiss", "remove"):
        raise HTTPException(400, "처리 방법은 dismiss(문제없음) 또는 remove(내용 삭제)예요.")

    # 같은 글·댓글에 대한 처리 전 신고를 한 번에 처리해요
    # 단, 운영자 신고와 팀장 신고는 섞지 않아요 (팀장이 처리하면서 운영자 신고까지 닫지 못하게)
    same = select(Report).where(Report.group_id == r.group_id, Report.status == "open",
                                Report.target_kind == r.target_kind,
                                report_to_operator() if operator else ~report_to_operator())
    if r.target_kind == "comment":
        same = same.where(Report.comment_id == r.comment_id) if r.comment_id else same.where(Report.id == r.id)
    else:
        same = same.where(Report.post_id == r.post_id) if r.post_id else same.where(Report.id == r.id)
    targets = db.exec(same).all() or [r]

    if body.action == "remove":
        if r.target_kind == "comment" and r.comment_id:
            c = db.get(Comment, r.comment_id)
            if c:
                _delete_comment(db, c)
        elif r.target_kind == "post" and r.post_id:
            p = db.get(Post, r.post_id)
            if p:
                _delete_post(db, p)
        db.flush()
    for t in targets:
        db.refresh(t)                            # 내용을 지우며 바뀐 post_id·comment_id 를 다시 읽어요
        t.status = "removed" if body.action == "remove" else "dismissed"
        t.resolved_at = now_utc()
        db.add(t)
    db.commit()
    return {"resolved": len(targets), "status": targets[0].status}


# ---------------------------------------------------------------------------
# 차단
# ---------------------------------------------------------------------------
@router.get("/blocks")
def my_blocks(user: User = Depends(current_user), db: Session = Depends(get_session)):
    rows = db.exec(select(Block, User).join(User, User.id == Block.blocked_id)
                   .where(Block.blocker_id == user.id).order_by(Block.id.desc())).all()
    return [{"user_id": u.id, "nickname": u.nickname, "created_at": iso(b.created_at)} for b, u in rows]


@router.post("/blocks", status_code=201)
def block_user(body: BlockIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    if body.user_id == user.id:
        raise HTTPException(400, "나를 차단할 수는 없어요.")
    if db.get(User, body.user_id) is None or not shares_group(db, user.id, body.user_id):
        raise HTTPException(404, "같은 팀에 있는 사람만 차단할 수 있어요.")
    exists = db.exec(select(Block).where(Block.blocker_id == user.id, Block.blocked_id == body.user_id)).first()
    if not exists:
        db.add(Block(blocker_id=user.id, blocked_id=body.user_id))
        db.commit()
    return {"user_id": body.user_id, "blocked": True}


@router.delete("/blocks/{user_id}", status_code=204)
def unblock_user(user_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    b = db.exec(select(Block).where(Block.blocker_id == user.id, Block.blocked_id == user_id)).first()
    if b:
        db.delete(b)
        db.commit()
