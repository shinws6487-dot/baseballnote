"""웹 푸시 알림 — 앱을 닫아 둬도 휴대폰에 '새 댓글·새 과제'를 알려 줘요.

- https 로 연 브라우저·홈 화면 앱(PWA)에서만 돼요. 휴대폰 앱(Capacitor) 안에서는 안 돼요.
- .env 에 VAPID 열쇠가 없으면 아무것도 보내지 않아요 (scripts/make_vapid_keys.py 로 만들어요).
- 알림 글에는 댓글 내용을 넣지 않아요. 잠금 화면에 보여도 괜찮게 "새 댓글이 있어요"만 보내요.
- 푸시 서비스가 '없는 기기'(404·410)라고 하면 그 구독을 지워요.
"""
from __future__ import annotations

import json
import logging
from urllib.parse import urlparse

from sqlmodel import Session, select

from . import config
from .db import engine
from .models import Block, PushSubscription

log = logging.getLogger(__name__)

# 서버가 이 주소로 요청을 보내니까, 알려진 푸시 서비스 주소만 받아요 (내부망 주소를 넣는 공격 막기)
PUSH_HOSTS = ("fcm.googleapis.com", "push.services.mozilla.com", "push.apple.com", "notify.windows.com")


def allowed_endpoint(url: str) -> bool:
    u = urlparse(url)
    host = (u.hostname or "").lower()
    return u.scheme == "https" and any(host == h or host.endswith("." + h) for h in PUSH_HOSTS)


def enabled() -> bool:
    return bool(config.VAPID_PUBLIC_KEY and config.VAPID_PRIVATE_KEY)


def webpush(**kwargs):            # 테스트에서 바꿔 끼우려고 함수로 감쌌어요
    from pywebpush import webpush as _webpush   # 실제로 보낼 때만 불러와요
    return _webpush(**kwargs)


def notify(user_ids: set[int], body: str, url: str, from_user: int | None = None) -> None:
    """user_ids 의 모든 기기로 알림을 보내요. from_user 를 차단한 사람에게는 안 보내요. (백그라운드에서 불러요)"""
    if not enabled() or not user_ids:
        return
    with Session(engine) as db:
        if from_user is not None:
            user_ids = user_ids - set(db.exec(select(Block.blocker_id).where(Block.blocked_id == from_user)).all())
        subs = db.exec(select(PushSubscription).where(PushSubscription.user_id.in_(user_ids))).all()
        data = json.dumps({"title": "야구 노트", "body": body, "url": url}, ensure_ascii=False)
        for s in subs:
            try:
                webpush(subscription_info={"endpoint": s.endpoint, "keys": {"p256dh": s.p256dh, "auth": s.auth}},
                        data=data, vapid_private_key=config.VAPID_PRIVATE_KEY,
                        vapid_claims={"sub": config.VAPID_SUBJECT}, timeout=10)
            except Exception as e:   # 한 기기가 실패해도 다른 기기에는 보내요
                status = getattr(getattr(e, "response", None), "status_code", None)
                if status in (404, 410):
                    db.delete(s)       # 사용자가 알림을 끄거나 브라우저를 지운 기기
                else:
                    log.warning("push failed: %s", status or type(e).__name__)
        db.commit()
