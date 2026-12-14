"""새 댓글·새 과제·새 신고 알림.

알려 주는 신고: 내가 팀장인 팀에 들어온, 아직 처리 안 한 신고 (신고한 사람은 안 알려 줘요)
내가 차단한 사람의 댓글은 알리지 않아요.

알려 주는 과제: 내가 팀원으로 있는 팀에서 코치가 나에게 낸 과제
알려 주는 댓글: 내가 팀원으로 있는 팀에서
- 내가 쓴 게시글에 다른 사람이 단 댓글
- 내가 댓글을 단 게시글에 다른 사람이 단 댓글 (대화가 이어질 때)
내 댓글은 알리지 않아요. 팀에서 나가면 그 팀의 알림도 사라져요 (access.my_group_ids).

'읽음' 표시는 사람마다 '마지막으로 알림을 확인한 시각' 하나로 해요.
그보다 늦게 달린 댓글이 '새 댓글'이에요.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select

from .. import push
from ..access import blocked_ids, my_group_ids, report_to_operator
from ..db import get_session
from ..models import Assignment, Comment, Group, Membership, Post, PushSubscription, Report, User, now_utc
from ..security import current_user
from ..serializers import iso

router = APIRouter(prefix="/api/notifications", tags=["notifications"])

MAX_ITEMS = 30


def _aware(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)   # SQLite 는 시간대를 안 저장해요


def _related_comments(db: Session, user: User) -> list[tuple[Comment, Post, str]]:
    groups = my_group_ids(db, user)
    if not groups:
        return []
    my_posts = set(db.exec(select(Post.id).where(Post.author_id == user.id,
                                                 Post.group_id.in_(groups))).all())
    talked_in = set(db.exec(select(Comment.post_id).where(Comment.author_id == user.id)).all())
    post_ids = my_posts | talked_in
    if not post_ids:
        return []
    q = (select(Comment, Post)
         .join(Post, Comment.post_id == Post.id)
         .where(Comment.post_id.in_(post_ids), Comment.author_id != user.id,
                Post.group_id.in_(groups))          # 내가 지금 팀원인 팀의 글만
         .order_by(Comment.created_at.desc(), Comment.id.desc())
         .limit(MAX_ITEMS))
    hidden = blocked_ids(db, user)
    if hidden:
        q = q.where(Comment.author_id.not_in(hidden))   # 내가 차단한 사람 댓글은 알리지 않아요
    rows = db.exec(q).all()
    return [(c, p, "my_post" if p.id in my_posts else "commented") for c, p in rows]


@router.get("")
def list_notifications(user: User = Depends(current_user), db: Session = Depends(get_session)):
    seen = _aware(user.notifications_seen_at)
    items = []
    unread = 0
    for c, p, why in _related_comments(db, user):
        is_new = seen is None or _aware(c.created_at) > seen
        unread += is_new
        author = db.get(User, c.author_id)
        group = db.get(Group, p.group_id)
        items.append({
            "type": "comment",
            "id": c.id,
            "post_id": p.id,
            "group_name": group.name if group else "",
            "author": author.nickname if author else "알 수 없음",
            "body": c.body if len(c.body) <= 80 else c.body[:80] + "…",
            "moment": c.moment,
            "created_at": iso(c.created_at),
            "why": why,             # my_post 내 글에 달림 / commented 내가 댓글 단 글에 달림
            "unread": is_new,
        })

    # 나에게 온 과제 (지금 팀원인 팀만)
    groups = my_group_ids(db, user)
    if groups:
        tasks = db.exec(select(Assignment).where(Assignment.assignee_id == user.id,
                                                 Assignment.group_id.in_(groups))
                        .order_by(Assignment.created_at.desc()).limit(MAX_ITEMS)).all()
        for a in tasks:
            is_new = seen is None or _aware(a.created_at) > seen
            unread += is_new
            author = db.get(User, a.author_id)
            group = db.get(Group, a.group_id)
            items.append({
                "type": "assignment",
                "id": a.id,
                "group_id": a.group_id,
                "group_name": group.name if group else "",
                "author": author.nickname if author else "알 수 없음",
                "body": a.title,
                "due_date": a.due_date.isoformat() if a.due_date else None,
                "done": a.done_at is not None,
                "created_at": iso(a.created_at),
                "unread": is_new,
            })

    # 내가 팀장인 팀의 처리 전 신고
    owned = db.exec(select(Membership.group_id).where(Membership.user_id == user.id,
                                                      Membership.role == "owner")).all()
    if owned:
        reports = db.exec(select(Report).where(Report.group_id.in_(owned), Report.status == "open",
                                               ~report_to_operator())        # 운영자에게 간 신고는 빼요
                          .order_by(Report.created_at.desc()).limit(MAX_ITEMS)).all()
        for r in reports:
            is_new = seen is None or _aware(r.created_at) > seen
            unread += is_new
            group = db.get(Group, r.group_id)
            items.append({
                "type": "report",
                "id": r.id,
                "group_id": r.group_id,
                "group_name": group.name if group else "",
                "body": r.excerpt,
                "target_kind": r.target_kind,
                "created_at": iso(r.created_at),
                "unread": is_new,
            })

    items.sort(key=lambda x: x["created_at"], reverse=True)
    return {"unread": unread, "items": items[:MAX_ITEMS]}


@router.post("/read", status_code=204)
def mark_read(user: User = Depends(current_user), db: Session = Depends(get_session)):
    user.notifications_seen_at = now_utc()
    db.add(user)
    db.commit()


# ---------------------------------------------------------------------------
# 웹 푸시 (앱을 닫아 둬도 휴대폰에 알림) — 보내는 일은 app/push.py
# ---------------------------------------------------------------------------
class PushKeys(BaseModel):
    p256dh: str
    auth: str


class PushIn(BaseModel):
    endpoint: str
    keys: PushKeys | None = None      # 끌 때는 endpoint 만 보내요


@router.get("/push")
def push_info(user: User = Depends(current_user)):
    """화면이 알림 켜기 버튼을 보여 줄지 정해요 (열쇠가 없으면 서버가 푸시를 못 보내요)."""
    return {"enabled": push.enabled(), "public_key": push.config.VAPID_PUBLIC_KEY or None}


@router.post("/push", status_code=201)
def push_subscribe(body: PushIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    if not push.enabled():
        raise HTTPException(503, "이 서버는 아직 휴대폰 알림을 보낼 수 없어요.")
    if body.keys is None or not push.allowed_endpoint(body.endpoint) or len(body.endpoint) > 1000 \
            or not (0 < len(body.keys.p256dh) <= 200 and 0 < len(body.keys.auth) <= 100):
        raise HTTPException(400, "알림 구독 정보가 올바르지 않아요.")
    row = db.exec(select(PushSubscription).where(PushSubscription.endpoint == body.endpoint)).first()
    if row and row.user_id != user.id and (row.p256dh, row.auth) != (body.keys.p256dh, body.keys.auth):
        # 주소만 알아낸 남이 내 구독을 자기 것으로 바꾸지 못하게: 같은 기기(열쇠까지 같음)일 때만 넘겨요
        raise HTTPException(409, "이미 다른 계정이 쓰는 알림 구독이에요.")
    row = row or PushSubscription(endpoint=body.endpoint, user_id=user.id, p256dh="", auth="")
    # 같은 기기에서 다른 아이디로 로그인했으면 이제 그 사람 알림만 가요
    row.user_id, row.p256dh, row.auth = user.id, body.keys.p256dh, body.keys.auth
    db.add(row)
    db.commit()
    return {"subscribed": True}


@router.post("/push/remove", status_code=204)
def push_unsubscribe(body: PushIn, user: User = Depends(current_user), db: Session = Depends(get_session)):
    row = db.exec(select(PushSubscription).where(PushSubscription.endpoint == body.endpoint,
                                                 PushSubscription.user_id == user.id)).first()
    if row:
        db.delete(row)
        db.commit()
