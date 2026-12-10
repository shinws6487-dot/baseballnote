"""누적 투구 수 테스트: 직접 적은 기록 > 영상의 '몇 번째 공' > 모름, 요약 숫자, 권한."""
from datetime import timedelta

import pytest

from app import worker
from app.demo_motion import make_sequence
from app.routers.workload import WINDOW, today_kst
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


def _day(n: int) -> str:
    """n 일 전 한국 날짜"""
    return (today_kst() - timedelta(days=n)).isoformat()


def _put(c, n, pitches, note=""):
    return c.put(f"/api/workload/{_day(n)}", json={"pitches": pitches, "note": note})


def _days(body):
    return {d["date"]: d for d in body["days"]}


def test_empty_workload_is_unknown_not_zero():
    c = new_client()
    signup(c)
    body = c.get("/api/workload").json()
    assert len(body["days"]) == WINDOW and body["days"][-1]["date"] == body["today"]
    assert all(d["pitches"] is None for d in body["days"])          # 안 적은 날은 '모름'
    assert body["sum7"] == 0 and body["known_days7"] == 0 and body["last_throw"] is None
    assert body["prev3_week_avg"] is None


def test_video_counts_then_log_wins_then_summary(video):
    c = new_client()
    signup(c)
    upload(c, video, pitch_count="20")
    upload(c, video, pitch_count="65")
    upload(c, video)                                                # 투구 수를 안 적은 영상
    upload(c, video, kind="bat")                                   # 타격은 세지 않아요
    today = _days(c.get("/api/workload").json())[_day(0)]
    assert today == {"date": _day(0), "pitches": 65, "source": "video", "note": "", "video_count": 3}

    assert _put(c, 0, 80, "연습 경기").status_code == 200          # 직접 적으면 그 값이 이겨요
    assert _put(c, 1, 0).status_code == 200                         # 0 = 쉰 날
    _put(c, 2, 30)
    _put(c, 3, 30)
    _put(c, 10, 51)
    body = c.get("/api/workload").json()
    d = _days(body)
    assert d[_day(0)]["pitches"] == 80 and d[_day(0)]["source"] == "log" and d[_day(0)]["video_count"] == 3
    assert body["sum7"] == 140 and body["throw_days7"] == 3 and body["known_days7"] == 4
    assert body["prev3_week_avg"] == 17                             # 51 ÷ 3주
    assert body["sum28"] == 191
    assert body["last_throw"] == _day(0) and body["days_since_last"] == 0
    assert body["streak"] == 1                                      # 어제 쉬어서 연속은 1일

    _put(c, 0, 70)                                                  # 같은 날을 다시 적으면 고쳐요
    assert _days(c.get("/api/workload").json())[_day(0)]["pitches"] == 70
    assert c.delete(f"/api/workload/{_day(0)}").status_code == 204  # 지우면 다시 영상으로 짐작
    assert _days(c.get("/api/workload").json())[_day(0)]["pitches"] == 65


def test_validation():
    c = new_client()
    signup(c)
    assert _put(c, -1, 10).status_code == 400                       # 내일
    assert _put(c, 400, 10).status_code == 400                      # 1년보다 전
    assert _put(c, 0, 501).status_code == 400
    assert _put(c, 0, -1).status_code == 400
    assert _put(c, 0, 10, "가" * 101).status_code == 400
    assert c.put("/api/workload/어제", json={"pitches": 1}).status_code == 422


def test_only_my_workload():
    me, other = new_client(), new_client()
    signup(me)
    signup(other)
    _put(me, 0, 90)
    assert _days(other.get("/api/workload").json())[_day(0)]["pitches"] is None
    other.delete(f"/api/workload/{_day(0)}")                         # 남의 기록은 못 지워요 (내 기록만 찾아요)
    assert _days(me.get("/api/workload").json())[_day(0)]["pitches"] == 90
    assert new_client().get("/api/workload").status_code == 401
    assert new_client().put(f"/api/workload/{_day(0)}", json={"pitches": 1}).status_code == 401
