"""올린 기록의 메모·컨디션 고치기 테스트 (권한 포함)."""
import pytest

from app import worker
from app.demo_motion import make_sequence
from helpers import make_video, new_client, signup, upload

PAIN_CARD = "통증이 있다고 기록했어요"


@pytest.fixture(autouse=True)
def fake_pose(monkeypatch):
    monkeypatch.setattr(worker.pose_module, "extract_pose",
                        lambda path, on_progress=None: make_sequence("R"))


@pytest.fixture()
def video(tmp_path):
    path = tmp_path / "pitch.mp4"
    make_video(path)
    return path


def _titles(detail):
    return [c["title"] for c in detail["feedback"]]


def test_edit_memo_and_condition_rebuilds_feedback(video):
    c = new_client()
    signup(c)
    aid = upload(c, video, memo="처음 메모", pitch_count="20").json()["id"]
    assert PAIN_CARD not in _titles(c.get(f"/api/analyses/{aid}").json())

    r = c.patch(f"/api/analyses/{aid}", json={"memo": " 고친 메모 ", "pain": True, "fatigue": "tired"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["memo"] == "고친 메모"
    assert d["condition"] == {"pitch_count": 20, "fatigue": "tired", "pain": True}   # 안 보낸 투구 수는 그대로
    assert PAIN_CARD in _titles(d)                                                   # 피드백도 다시 만들었어요

    # null 을 보내면 '입력 안 함'으로 지워요
    d = c.patch(f"/api/analyses/{aid}", json={"pitch_count": None, "pain": False}).json()
    assert d["condition"]["pitch_count"] is None and PAIN_CARD not in _titles(d)


def test_next_record_feedback_follows_previous_condition(video):
    """다음 기록의 피드백은 '지난번 컨디션'과 비교해서 만들어져요. 지난번을 고치면 다음 것도 다시 만들어요."""
    c = new_client()
    signup(c)
    first = upload(c, video, pitch_count="10").json()["id"]
    second = upload(c, video, pitch_count="80").json()["id"]
    before = c.get(f"/api/analyses/{second}").json()
    assert before["previous"]["id"] == first
    c.patch(f"/api/analyses/{first}", json={"pitch_count": 75})
    after = c.get(f"/api/analyses/{second}").json()
    assert before["feedback"] != after["feedback"]                    # 투구 수 차이 카드가 바뀌었어요


def test_edit_validation_and_permission(video):
    owner, other = new_client(), new_client()
    signup(owner)
    signup(other)
    aid = upload(owner, video).json()["id"]
    assert owner.patch(f"/api/analyses/{aid}", json={"pitch_count": 0}).status_code == 400
    assert owner.patch(f"/api/analyses/{aid}", json={"fatigue": "sleepy"}).status_code == 400
    assert owner.patch(f"/api/analyses/{aid}", json={"memo": "가" * 201}).status_code == 400
    assert other.patch(f"/api/analyses/{aid}", json={"memo": "남의 기록"}).status_code == 404
    assert new_client().patch(f"/api/analyses/{aid}", json={"memo": "x"}).status_code == 401
    assert owner.get(f"/api/analyses/{aid}").json()["memo"] == ""


def test_batting_record_has_no_pitch_count(video):
    c = new_client()
    signup(c)
    aid = upload(c, video, kind="bat").json()["id"]
    d = c.patch(f"/api/analyses/{aid}", json={"pitch_count": 50, "memo": "타격"}).json()
    assert d["condition"]["pitch_count"] is None and d["memo"] == "타격"
