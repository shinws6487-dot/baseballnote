"""코치용 '팀 한눈에 보기' — 팀장·코치만.

개인정보 규칙을 그대로 지켜요: '내 기록은 나만, 팀에 공유한 기록은 그 팀원만'.
그래서 이 화면은 코치가 이미 볼 수 있는 것만 모아 보여 줘요.
- 이 팀에 '공유한' 기록 (공유하지 않은 기록은 절대 안 나와요)
- 투구 수는 선수가 이 팀에 '코치에게 보여 주기'를 켠 경우만 요약 숫자로 (routers/workload.py)
  통증 여부는 선수가 공유할 때 '컨디션·메모도 같이 보여 주기'를 고른 경우만 보여요.
- 이 팀의 과제 현황
- 이 팀에서 마지막으로 글·댓글을 쓴 때
점수·순위는 매기지 않아요. 누가 무엇을 살펴보면 좋을지 '사실'만 늘어놓아요.
"""
from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, func, select

from ..access import is_staff, require_member, require_staff
from ..db import get_session
from ..feedback import CONDITION_CARD_TITLES, build_comparison, condition_of, reliability_of
from ..models import Analysis, Assignment, Comment, Membership, Post, User, now_utc
from ..security import current_user
from ..serializers import analysis_detail, files_missing, iso, user_out
from .community import ROLE_ORDER
from .workload import today_kst, workload_of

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
    shown = post.share_condition                  # 컨디션을 같이 공유했는지
    return {
        "post_id": post.id,
        "analysis_id": a.id,
        "kind": a.kind,
        "created_at": iso(a.created_at),
        "shared_at": iso(post.created_at),
        "reliability": reliability_of(a.get("quality")),
        # '살펴볼 점'(check) 카드 제목들 — 공유한 글에서 팀원도 이미 볼 수 있는 내용이에요
        "check_titles": [c["title"] for c in feedback if c.get("tag") == "check"
                         and (shown or c["title"] not in CONDITION_CARD_TITLES)][:3],
        "pain": bool(a.pain) if shown else None,       # None = 선수가 컨디션을 공유하지 않음
    }


def _workload_summary(db: Session, u: User) -> dict:
    """선수가 허락한 경우만: 투구 수 요약 숫자 (날짜별 메모는 빼요)."""
    w = workload_of(db, u)
    return {k: w[k] for k in ("sum7", "known_days7", "last_throw", "days_since_last", "streak")}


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
            "workload": _workload_summary(db, u) if m.share_workload else None,   # None = 보여 주기 꺼짐
        })
    return {"group": {"id": g.id, "name": g.name}, "recent_days": RECENT_DAYS, "members": members}


# ---------------------------------------------------------------------------
# 코치용: 한 선수가 이 팀에 공유한 영상 두 개를 나란히 비교
# ---------------------------------------------------------------------------
def _require_coach_or_self(db: Session, group_id: int, player_id: int, user: User):
    """팀장·코치, 또는 그 선수 자신만. (팀원이 아니면 404)"""
    _, m = require_member(db, group_id, user)
    if not (is_staff(m) or user.id == player_id):
        raise HTTPException(403, "팀장·코치만 다른 선수의 영상을 비교할 수 있어요.")


def _shared_posts(db: Session, group_id: int, player_id: int) -> list[tuple[Post, Analysis]]:
    return db.exec(
        select(Post, Analysis).join(Analysis, Analysis.id == Post.analysis_id)
        .where(Post.group_id == group_id, Post.author_id == player_id, Analysis.status == "done")
        # 공유한 순서가 아니라 '영상 순서'(최근 영상 먼저)로. 옛날 영상을 나중에 공유해도 이전·이후가 안 뒤바뀌게
        .order_by(Analysis.created_at.desc(), Analysis.id.desc())
    ).all()


@router.get("/groups/{group_id}/members/{player_id}/shared")
def player_shared(group_id: int, player_id: int, user: User = Depends(current_user),
                  db: Session = Depends(get_session)):
    """이 선수가 '이 팀에' 공유한 영상 목록 (비교할 두 개를 고르는 상자용)."""
    _require_coach_or_self(db, group_id, player_id, user)
    player = db.get(User, player_id)
    if player is None:
        raise HTTPException(404, "선수를 찾을 수 없어요.")
    items, seen = [], set()
    for post, a in _shared_posts(db, group_id, player_id):
        if a.id in seen:                      # 같은 영상을 여러 번 공유했으면 가장 최근 글 하나만
            continue
        seen.add(a.id)
        items.append({
            "post_id": post.id,
            "analysis_id": a.id,
            "kind": a.kind,
            "hand": a.hand,
            "pitch_type": a.pitch_type,
            "arm_style": (a.get("quality") or {}).get("arm_style"),
            "created_at": iso(a.created_at),
            "reliability": reliability_of(a.get("quality")),
            "files_missing": files_missing(a),
        })
    return {"player": user_out(player), "items": items}


@router.get("/groups/{group_id}/compare")
def compare_shared(group_id: int, before: int, after: int, user: User = Depends(current_user),
                   db: Session = Depends(get_session)):
    """공유 글 두 개(before·after = 게시글 번호)의 영상을 비교해요. 같은 선수·같은 종류만.
    컨디션 비교는 두 글 모두 '컨디션·메모도 같이 보여 주기'를 골랐을 때만 넣어요."""
    pairs = {}
    for which, post_id in (("before", before), ("after", after)):
        post = db.get(Post, post_id)
        a = db.get(Analysis, post.analysis_id) if post and post.analysis_id else None
        if post is None or post.group_id != group_id or a is None or a.status != "done":
            raise HTTPException(404, "이 팀에 공유된 영상을 찾을 수 없어요.")
        pairs[which] = (post, a)
    (p1, a1), (p2, a2) = pairs["before"], pairs["after"]
    if p1.author_id != p2.author_id:
        raise HTTPException(400, "같은 선수의 영상끼리만 비교할 수 있어요.")
    if a1.kind != a2.kind:
        raise HTTPException(400, "투구 영상과 타격 영상은 서로 비교할 수 없어요.")
    _require_coach_or_self(db, group_id, p1.author_id, user)

    mine = p1.author_id == user.id
    show1, show2 = mine or p1.share_condition, mine or p2.share_condition
    both = show1 and show2
    comparison = build_comparison(
        a1.get("metrics"), a2.get("metrics"), a1.get("quality"), a2.get("quality"),
        same_hand=a1.hand == a2.hand,
        before_condition=condition_of(a1) if both else None,
        after_condition=condition_of(a2) if both else None,
        kind=a2.kind,
    )
    return {
        "player": user_out(db.get(User, p1.author_id)),
        "before": {**analysis_detail(a1, db, include_previous=False, show_condition=show1), "post_id": p1.id},
        "after": {**analysis_detail(a2, db, include_previous=False, show_condition=show2), "post_id": p2.id},
        "comparison": comparison,
    }
