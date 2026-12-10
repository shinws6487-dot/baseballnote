"""공유할 때 컨디션(투구 수·피로·통증)·메모를 보여 줄지 직접 골라요. 기본은 '안 보여 줌'.
통증은 건강 정보라서, 고르지 않았으면 팀원에게 데이터로도(API 응답) 보내지 않아요."""
import pytest

from app import worker
from app.ai import coach
from app.db import engine
from app.demo_motion import make_sequence
from app.models import Analysis
from helpers import make_video, new_client, signup, upload
from sqlmodel import Session


@pytest.fixture(autouse=True)
def fake_pose(monkeypatch):
    monkeypatch.setattr(worker.pose_module, "extract_pose",
                        lambda path, on_progress=None: make_sequence("R"))


@pytest.fixture()
def video(tmp_path):
    path = tmp_path / "pitch.mp4"
    make_video(path)
    return path


@pytest.fixture()
def team():
    player, mate = new_client(), new_client()
    signup(player, "선수")
    signup(mate, "동료")
    g = player.post("/api/groups", json={"name": "컨디션팀", "kind": "club"}).json()
    mate.post("/api/groups/join", json={"invite_code": g["invite_code"]})
    return player, mate, g["id"]


def _share(player, gid, aid, share):
    return player.post(f"/api/groups/{gid}/posts",
                       json={"body": "봐 주세요", "analysis_id": aid, "share_condition": share}).json()


def test_condition_hidden_by_default(team, video):
    player, mate, gid = team
    aid = upload(player, video, pitch_count="70", fatigue="tired", pain="1", memo="어깨가 뻐근함").json()["id"]
    post = _share(player, gid, aid, share=False)
    assert post["share_condition"] is False

    seen = mate.get(f"/api/posts/{post['id']}").json()["analysis"]
    assert seen["condition"] is None                               # 데이터로도 안 보내요
    assert seen["memo"] == ""                                      # 메모도 건강 이야기가 많아서 같이 숨겨요
    assert all(c["title"] != "통증이 있다고 기록했어요" for c in seen["feedback"])
    # 글쓴이 자신은 자기 기록이니 그대로 봐요
    mine = player.get(f"/api/posts/{post['id']}").json()["analysis"]
    assert mine["condition"]["pain"] is True and mine["memo"] == "어깨가 뻐근함"
    assert any(c["title"] == "통증이 있다고 기록했어요" for c in mine["feedback"])


def test_condition_shown_when_chosen(team, video):
    player, mate, gid = team
    aid = upload(player, video, pitch_count="70", pain="1", memo="어깨가 뻐근함").json()["id"]
    post = _share(player, gid, aid, share=True)
    seen = mate.get(f"/api/posts/{post['id']}").json()["analysis"]
    assert seen["condition"] == {"pitch_count": 70, "fatigue": None, "pain": True}
    assert seen["memo"] == "어깨가 뻐근함"
    assert any(c["title"] == "통증이 있다고 기록했어요" for c in seen["feedback"])


def test_text_only_post_cannot_share_condition(team):
    player, _, gid = team
    post = player.post(f"/api/groups/{gid}/posts", json={"body": "글만", "share_condition": True}).json()
    assert post["share_condition"] is False


def test_ai_context_respects_choice(team, video):
    """팀원이 AI 에게 물어볼 때도, 컨디션을 공유하지 않았으면 AI 에게 넘기지 않아요."""
    player, mate, gid = team
    aid = upload(player, video, pitch_count="70", pain="1").json()["id"]
    _share(player, gid, aid, share=False)
    with Session(engine) as db:
        a = db.get(Analysis, aid)
        hidden = coach.record_context(db, a, include_previous=False, include_condition=False)
        shown = coach.record_context(db, a, include_previous=False, include_condition=True)
    assert "통증" not in hidden and "70구째" not in hidden
    assert "통증 있음" in shown and "70구째" in shown
