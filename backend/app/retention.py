"""오래된 원본 영상 정리 (보관 기간: config.VIDEO_RETENTION_DAYS, 기본 90일).

올린 지 90일이 지난 기록은 '원본 영상 파일'만 지워요.
- 남는 것: 장면 사진 4장, 지표, 피드백, 컨디션·메모 → 지표 흐름·비교·팀 공유는 그대로 돼요.
- 사라지는 것: 영상 재생, 다시 분석하기(scripts/reanalyze.py).
투구 영상은 몸의 움직임이 담긴 신체 정보라서, 필요한 동안만 들고 있으려는 거예요 (개인정보 처리방침 4번).

언제 돌아가나요? 서버가 켜질 때 한 번, 그다음 6시간마다 (main.py 의 lifespan).
분석 중(queued·processing)인 기록은 건드리지 않아요.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta

from sqlmodel import Session, select

from .config import VIDEO_DIR, VIDEO_RETENTION_DAYS
from .db import engine
from .models import Analysis, now_utc

log = logging.getLogger(__name__)

CHECK_EVERY_HOURS = 6


def purge_old_videos(db: Session, now: datetime | None = None, days: int = VIDEO_RETENTION_DAYS) -> int:
    """보관 기간이 지난 원본 영상을 지우고, 지운 개수를 돌려줘요.
    DB 에 '정리했어요'를 먼저 저장(commit)한 다음 파일을 지워요 (저장이 실패하면 파일도 그대로 남게)."""
    if days <= 0:
        return 0
    now = now or now_utc()
    cutoff = now - timedelta(days=days)
    rows = db.exec(select(Analysis).where(Analysis.video_file.is_not(None),
                                          Analysis.status.in_(("done", "failed")),
                                          Analysis.created_at < cutoff)).all()
    files = []
    for a in rows:
        files.append(VIDEO_DIR / a.video_file)
        a.video_file = None
        a.video_deleted_at = now
        db.add(a)
    db.commit()
    for path in files:
        path.unlink(missing_ok=True)
    if files:
        log.info("보관 기간(%d일)이 지난 원본 영상 %d개를 정리했어요.", days, len(files))
    return len(files)


def purge_now() -> int:
    """서버가 주기적으로 부르는 입구 (자기 DB 세션을 따로 열어요)."""
    with Session(engine) as db:
        return purge_old_videos(db)
