"""누가 무엇을 볼 수 있는지 정하는 규칙.

- 내 분석 기록은 나만 봐요.
- 팀 게시글에 공유한 기록은 그 팀원도 볼 수 있어요 (영상·장면 이미지 포함).
"""
from __future__ import annotations

from fastapi import HTTPException
from sqlmodel import Session, func, or_, select

from . import config
from .models import Analysis, Block, Group, Membership, Post, Report, User


def membership(db: Session, group_id: int, user_id: int) -> Membership | None:
    return db.exec(
        select(Membership).where(Membership.group_id == group_id, Membership.user_id == user_id)
    ).first()


def require_member(db: Session, group_id: int, user: User) -> tuple[Group, Membership]:
    group = db.get(Group, group_id)
    m = membership(db, group_id, user.id) if group else None
    if group is None or m is None:
        # 팀이 없거나 팀원이 아니면 똑같이 '찾을 수 없음' (팀이 있는지조차 알려 주지 않아요)
        raise HTTPException(404, "팀을 찾을 수 없어요.")
    return group, m


def require_staff(db: Session, group_id: int, user: User) -> tuple[Group, Membership]:
    """팀장 또는 코치만 (과제 내기·과제 현황 보기)."""
    group, m = require_member(db, group_id, user)
    if m.role not in ("owner", "coach"):
        raise HTTPException(403, "팀장이나 코치만 할 수 있어요.")
    return group, m


def is_staff(m: Membership | None) -> bool:
    return m is not None and m.role in ("owner", "coach")


def require_owner(db: Session, group_id: int, user: User) -> tuple[Group, Membership]:
    group, m = require_member(db, group_id, user)
    if m.role != "owner":
        raise HTTPException(403, "팀장만 할 수 있어요.")
    return group, m


def is_admin(user: User) -> bool:
    """운영자인지 (.env 의 PITCH_NOTE_ADMINS). 팀장 글·댓글의 신고를 처리해요."""
    return user.id in config.ADMIN_IDS


def report_to_operator():
    """SQL 조건: 운영자가 처리할 신고 = 신고할 때 글쓴이가 팀장이었거나(고정) '지금' 팀장인 신고.
    - 고정: 팀장이 자리를 친한 팀원에게 넘겨 자기 글 신고를 덮지 못하게
    - 지금: 신고 뒤에 글쓴이가 팀장이 되어 자기 글 신고를 처리하지 못하게"""
    owner = select(Group.owner_id).where(Group.id == Report.group_id).scalar_subquery()
    return or_(Report.to_operator, func.coalesce(Report.target_user_id == owner, False))  # 탈퇴해서 NULL 이면 '지금'은 아님


def is_operator_report(db: Session, r: Report) -> bool:
    """report_to_operator 와 같은 규칙 (신고 하나)."""
    group = db.get(Group, r.group_id)
    return r.to_operator or (r.target_user_id is not None and group is not None and r.target_user_id == group.owner_id)


def require_admin(user: User) -> None:
    if not is_admin(user):
        raise HTTPException(403, "운영자만 볼 수 있어요.")


def my_group_ids(db: Session, user: User) -> set[int]:
    """지금 내가 팀원으로 있는 팀들. 알림 등 '여러 팀을 한 번에 보는' 기능은 이 범위 안만 보여 줘요.
    (팀에서 나가면 그 팀의 글·댓글은 더 이상 안 보여요)"""
    return set(db.exec(select(Membership.group_id).where(Membership.user_id == user.id)).all())


def can_view_analysis(db: Session, a: Analysis, user: User) -> bool:
    if a.user_id == user.id:
        return True
    shared_in = db.exec(
        select(Post.group_id).where(Post.analysis_id == a.id)
    ).all()
    for group_id in set(shared_in):
        if membership(db, group_id, user.id):
            return True
    return False


def can_see_condition(db: Session, a: Analysis, user: User) -> bool:
    """이 기록의 컨디션(투구 수·피로·통증)·메모를 볼 수 있는지.
    내 기록이면 늘, 남의 기록이면 '컨디션·메모도 같이 보여 주기'를 골라 내가 있는 팀에 공유한 경우만."""
    if a.user_id == user.id:
        return True
    shared_in = db.exec(select(Post.group_id).where(Post.analysis_id == a.id, Post.share_condition)).all()
    return any(membership(db, gid, user.id) for gid in set(shared_in))


def require_own_analysis(db: Session, analysis_id: int, user: User) -> Analysis:
    a = db.get(Analysis, analysis_id)
    if a is None or a.user_id != user.id:
        raise HTTPException(404, "분석 기록을 찾을 수 없어요.")
    return a


def blocked_ids(db: Session, user: User) -> set[int]:
    """내가 차단한 사람들. 팀 피드·댓글·알림에서 이 사람들의 글을 빼고 보여 줘요."""
    return set(db.exec(select(Block.blocked_id).where(Block.blocker_id == user.id)).all())


def shares_group(db: Session, a_id: int, b_id: int) -> bool:
    """두 사람이 지금 같은 팀에 있는지 (차단은 같은 팀 사람만 할 수 있어요)."""
    mine = select(Membership.group_id).where(Membership.user_id == a_id)
    return db.exec(select(Membership).where(Membership.user_id == b_id,
                                            Membership.group_id.in_(mine))).first() is not None
