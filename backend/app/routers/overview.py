"""코치용 '팀 한눈에 보기' — 팀장·코치만.

개인정보 규칙을 그대로 지켜요: '내 기록은 나만, 팀에 공유한 기록은 그 팀원만'.
그래서 이 화면은 코치가 이미 볼 수 있는 것만 모아 보여 줘요.
- 이 팀에 '공유한' 기록 (공유하지 않은 기록·투구 수 기록은 절대 안 나와요)
- 이 팀의 과제 현황
- 이 팀에서 마지막으로 글·댓글을 쓴 때
점수·순위는 매기지 않아요. 누가 무엇을 살펴보면 좋을지 '사실'만 늘어놓아요.
"""
from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends
from sqlmodel import Session, func, select

from ..access import require_staff
from ..db import get_session
from ..feedback import reliability_of
from ..models import Analysis, Assignment, Comment, Membership, Post, User, now_utc
from ..security import current_user
from ..serializers import iso, user_out
from .community import ROLE_ORDER
from .workload import today_kst

router = APIRouter(prefix="/api", tags=["overview"])

RECENT_DAYS = 30


def _latest_shared(db: Session, group_id: int, user_id: int) -> dict | None:
    """이 팀에 공유한 가장 최근 기록 (분석이 끝난 것만)."""
    row = db.exec(
        select(Post, Analysis).join(Analysis, Analysis.id == Post.analysis_id)
        .where(Post.group_id == group_id, Post.author_id == user_id, Analysis.status == "done")
        .order_by(Post.id.desc())
    ).first()
    if row is None:
        return None
    post, a = row
    feedback = a.get("feedback") or []
    return {
        "post_id": post.id,
        "analysis_id": a.id,
        "kind": a.kind,
        "created_at": iso(a.created_at),
        "shared_at": iso(post.created_at),
        "reliability": reliability_of(a.get("quality")),
        # '살펴볼 점'(check) 카드 제목들 — 공유한 글에서 팀원도 이미 볼 수 있는 내용이에요
        "check_titles": [c["title"] for c in feedback if c.get("tag") == "check"][:3],
        "pain": bool(a.pain),
    }


def _last_activity(db: Session, group_id: int, user_id: int):
    last_post = db.exec(select(func.max(Post.created_at)).where(Post.group_id == group_id,
                                                                Post.author_id == user_id)).one()
    last_comment = db.exec(
        select(func.max(Comment.created_at)).join(Post, Post.id == Comment.post_id)
        .where(Post.group_id == group_id, Comment.author_id == user_id)
    ).one()
    times = [t for t in (last_post, last_comment) if t is not None]
    return max(times) if times else None


@router.get("/groups/{group_id}/overview")
def team_overview(group_id: int, user: User = Depends(current_user), db: Session = Depends(get_session)):
    g, _ = require_staff(db, group_id, user)        # 팀원이 아니면 404, 팀장·코치가 아니면 403
    today = today_kst()
    since = now_utc() - timedelta(days=RECENT_DAYS)
    rows = db.exec(select(Membership, User).join(User, User.id == Membership.user_id)
                   .where(Membership.group_id == group_id)).all()
    members = []
    for m, u in sorted(rows, key=lambda r: (ROLE_ORDER.get(r[0].role, 9), r[1].nickname)):
        shared_recent = db.exec(
            select(func.count()).select_from(Post)
            .where(Post.group_id == group_id, Post.author_id == u.id, Post.analysis_id.is_not(None),
                   Post.created_at >= since)
        ).one()
        tasks = db.exec(select(Assignment).where(Assignment.group_id == group_id,
                                                 Assignment.assignee_id == u.id)).all()
        open_tasks = [t for t in tasks if t.done_at is None]
        last = _last_activity(db, group_id, u.id)
        members.append({
            **user_out(u),
            "role": m.role,
            "joined_at": iso(m.joined_at),
            "latest_shared": _latest_shared(db, group_id, u.id),
            "shared_recent": shared_recent,                   # 최근 30일에 공유한 영상 수
            "last_activity": iso(last) if last else None,
            "tasks_open": len(open_tasks),
            "tasks_done": len(tasks) - len(open_tasks),
            "tasks_overdue": sum(1 for t in open_tasks if t.due_date and t.due_date < today),
        })
    return {"group": {"id": g.id, "name": g.name}, "recent_days": RECENT_DAYS, "members": members}
