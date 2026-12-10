"""과제를 영상으로 제출하기: 내 기록을 골라 제출하면 팀에 글로 공유되고 '했어요'가 돼요."""
from datetime import date, timedelta

import pytest

from app import worker
from app.demo_motion import make_sequence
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


@pytest.fixture()
def team():
    coach, player, other = new_client(), new_client(), new_client()
    signup(coach, "김코치")
    signup(player, "에이스")
    signup(other, "막내")
    g = coach.post("/api/groups", json={"name": "제출팀", "kind": "academy"}).json()
    for c in (player, other):
        c.post("/api/groups/join", json={"invite_code": g["invite_code"]})
    coach.post(f"/api/groups/{g['id']}/assignments",
               json={"title": "앞발 착지 영상", "due_date": (date.today() + timedelta(days=3)).isoformat()})
    task = player.get("/api/assignments/mine").json()[0]
    return {"coach": coach, "player": player, "other": other, "gid": g["id"], "task": task}


def test_submit_shares_video_and_marks_done(team, video):
    player, coach = team["player"], team["coach"]
    aid = upload(player, video, pain="1").json()["id"]
    r = player.post(f"/api/assignments/{team['task']['id']}/submit", json={"analysis_id": aid, "note": "3번째 영상"})
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["done_at"] and body["post_id"]

    # 코치는 팀 글로 영상을 보고, 과제 현황에서 제출한 글로 갈 수 있어요
    post = coach.get(f"/api/posts/{body['post_id']}").json()
    assert post["analysis"]["id"] == aid and post["body"].startswith("[과제] 앞발 착지 영상")
    assert post["analysis"]["condition"] is None                    # 컨디션은 고르지 않았으니 숨겨요
    batch = coach.get(f"/api/groups/{team['gid']}/assignments").json()["batches"][0]
    mine = next(x for x in batch["assignees"] if x["user"]["nickname"] == "에이스")
    assert mine["post_id"] == body["post_id"] and mine["done_note"] == "3번째 영상"
    assert player.get("/api/assignments/mine").json()[0]["post_id"] == body["post_id"]

    # 되돌리면 과제 연결만 풀리고, 팀에 올린 글은 남아요
    player.post(f"/api/assignments/{team['task']['id']}/undo")
    assert player.get("/api/assignments/mine").json()[0]["post_id"] is None
    assert coach.get(f"/api/posts/{body['post_id']}").status_code == 200


def test_deleting_the_post_keeps_the_task_done(team, video):
    player = team["player"]
    aid = upload(player, video).json()["id"]
    pid = player.post(f"/api/assignments/{team['task']['id']}/submit", json={"analysis_id": aid}).json()["post_id"]
    assert player.delete(f"/api/posts/{pid}").status_code == 204
    task = player.get("/api/assignments/mine").json()[0]
    assert task["post_id"] is None and task["done_at"]


def test_only_my_task_and_my_record(team, video):
    player, other = team["player"], team["other"]
    their_record = upload(other, video).json()["id"]
    mine = upload(player, video).json()["id"]
    tid = team["task"]["id"]
    # 남의 기록은 제출할 수 없어요
    assert player.post(f"/api/assignments/{tid}/submit", json={"analysis_id": their_record}).status_code == 404
    # 남의 과제에 제출할 수 없어요
    assert other.post(f"/api/assignments/{tid}/submit", json={"analysis_id": their_record}).status_code == 404
    assert new_client().post(f"/api/assignments/{tid}/submit", json={"analysis_id": mine}).status_code == 401
    assert player.post(f"/api/assignments/{tid}/submit",
                       json={"analysis_id": mine, "note": "가" * 201}).status_code == 400


def test_account_delete_after_submitting(team, video):
    """제출한 과제가 있어도 탈퇴가 참조키 오류 없이 돼요."""
    player = team["player"]
    aid = upload(player, video).json()["id"]
    player.post(f"/api/assignments/{team['task']['id']}/submit", json={"analysis_id": aid})
    assert player.post("/api/account/delete", json={"password": "password123"}).status_code == 204
