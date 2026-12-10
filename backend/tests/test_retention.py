"""오래된 원본 영상 정리 (90일): 원본 영상만 지우고 장면 사진·지표·피드백은 남겨요."""
from datetime import timedelta

import pytest
from sqlmodel import Session

from app import retention, worker
from app.config import VIDEO_DIR
from app.db import engine
from app.demo_motion import make_sequence
from app.models import Analysis, now_utc
from helpers import make_video, new_client, signup, upload


@pytest.fixture(autouse=True)
def fake_pose(monkeypatch):
    monkeypatch.setattr(worker.pose_module, "extract_pose",
                        lambda path, on_progress=None: make_sequence("R"))


@pytest.fixture()
def video(tmp_path):
    path = tmp_path / "pitch.mp4"
    make_video(path)
    return path


def _age(aid: int, days: int) -> str:
    """기록을 days 일 전에 올린 것처럼 바꾸고, 원본 영상 파일 이름을 돌려줘요."""
    with Session(engine) as db:
        a = db.get(Analysis, aid)
        a.created_at = now_utc() - timedelta(days=days)
        db.add(a)
        db.commit()
        return a.video_file


def test_old_videos_are_removed_but_results_stay(video):
    c = new_client()
    signup(c)
    old = upload(c, video).json()["id"]
    new = upload(c, video).json()["id"]
    old_file, new_file = _age(old, 91), _age(new, 89)
    assert (VIDEO_DIR / old_file).exists()

    with Session(engine) as db:
        assert retention.purge_old_videos(db) == 1
        assert retention.purge_old_videos(db) == 0                 # 두 번 해도 괜찮아요
    assert not (VIDEO_DIR / old_file).exists() and (VIDEO_DIR / new_file).exists()

    body = c.get(f"/api/analyses/{old}").json()
    assert body["video_url"] is None and body["video_deleted_at"]
    assert body["metrics"] and body["feedback"]                    # 결과는 그대로
    assert any(m["image_url"] for m in body["moments"].values())   # 장면 사진도 그대로
    assert body["files_missing"] is False                          # '파일이 사라졌어요' 경고는 안 떠요
    # 영상 주소로 직접 들어와도 없어요
    assert c.get(f"/media/videos/{old_file}").status_code == 404
    # 정리된 기록끼리도 비교는 돼요
    assert c.get("/api/compare", params={"before": old, "after": new}).status_code == 200


def test_zero_days_means_keep_forever(video):
    c = new_client()
    signup(c)
    aid = upload(c, video).json()["id"]
    _age(aid, 400)
    with Session(engine) as db:
        assert retention.purge_old_videos(db, days=0) == 0
    assert c.get(f"/api/analyses/{aid}").json()["video_url"]
