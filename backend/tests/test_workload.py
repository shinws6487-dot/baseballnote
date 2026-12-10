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
    assert body["prev_week_avg"] is None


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
    # 그 전 기간 기록이 10일 전(4일 치)뿐이면 1주가 안 돼서 평균을 안 보여 줘요 (3주로 나누면 너무 작아져요)
    assert body["prev_week_avg"] is None and body["prev_span_days"] == 4
    _put(c, 20, 41)
    body = c.get("/api/workload").json()
    d = _days(body)
    assert d[_day(0)]["pitches"] == 80 and d[_day(0)]["source"] == "log" and d[_day(0)]["video_count"] == 3
    assert body["sum7"] == 140 and body["throw_days7"] == 3 and body["known_days7"] == 4
    assert body["prev_span_days"] == 14                             # 20일 전 ~ 8일 전 = 2주
    assert body["prev_week_avg"] == 46                              # (51 + 41) ÷ 2주
    assert body["sum28"] == 232
    assert body["last_throw"] == _day(0) and body["days_since_last"] == 0
    assert body["streak"] == 1                                      # 어제 쉬어서 연속은 1일

    _put(c, 0, 70)                                                  # 같은 날을 다시 적으면 고쳐요
    assert _days(c.get("/api/workload").json())[_day(0)]["pitches"] == 70
    assert c.delete(f"/api/workload/{_day(0)}").status_code == 204  # 지우면 다시 영상으로 짐작
    assert _days(c.get("/api/workload").json())[_day(0)]["pitches"] == 65


def test_recorded_on_counts_the_day_it_was_filmed(video):
    """어제 찍은 영상을 오늘 올리면 어제 던진 공으로 세요."""
    c = new_client()
    signup(c)
    aid = upload(c, video, pitch_count="40", recorded_on=_day(1)).json()["id"]
    d = _days(c.get("/api/workload").json())
    assert d[_day(1)]["pitches"] == 40 and d[_day(0)]["pitches"] is None
    assert c.get(f"/api/analyses/{aid}").json()["recorded_on"] == _day(1)
    # 나중에 촬영일을 고칠 수도 있어요
    assert c.patch(f"/api/analyses/{aid}", json={"recorded_on": _day(2)}).status_code == 200
    assert _days(c.get("/api/workload").json())[_day(2)]["pitches"] == 40
    # 앞으로의 날짜·너무 오래된 날짜는 안 돼요
    assert upload(c, video, recorded_on=_day(-1)).status_code == 400
    assert c.patch(f"/api/analyses/{aid}", json={"recorded_on": _day(400)}).status_code == 400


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
