"""코치용 '팀 한눈에 보기' 테스트: 팀장·코치만, 이 팀에 공유한 기록만 보여요."""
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
    owner, coach, player, outsider = new_client(), new_client(), new_client(), new_client()
    signup(owner, "팀장")
    uc = signup(coach, "코치님")
    up = signup(player, "선수")
    signup(outsider, "바깥")
    g = owner.post("/api/groups", json={"name": "한눈팀", "kind": "academy"}).json()
    for c in (coach, player):
        c.post("/api/groups/join", json={"invite_code": g["invite_code"]})
    owner.patch(f"/api/groups/{g['id']}/members/{uc['id']}", json={"role": "coach"})
    return {"owner": owner, "coach": coach, "player": player, "outsider": outsider, "g": g, "player_id": up["id"]}


def _row(body, user_id):
    return next(m for m in body["members"] if m["id"] == user_id)


def test_only_staff_can_see(team):
    gid = team["g"]["id"]
    assert team["owner"].get(f"/api/groups/{gid}/overview").status_code == 200
    assert team["coach"].get(f"/api/groups/{gid}/overview").status_code == 200
    assert team["player"].get(f"/api/groups/{gid}/overview").status_code == 403
    assert team["outsider"].get(f"/api/groups/{gid}/overview").status_code == 404
    assert new_client().get(f"/api/groups/{gid}/overview").status_code == 401


def test_shows_only_records_shared_in_this_team(team, video):
    gid, player = team["g"]["id"], team["player"]
    upload(player, video, pain="1", memo="공유 안 한 비밀 기록")          # 공유 안 함
    player.put(f"/api/workload/{date.today().isoformat()}", json={"pitches": 99})

    row = _row(team["coach"].get(f"/api/groups/{gid}/overview").json(), team["player_id"])
    assert row["latest_shared"] is None and row["shared_recent"] == 0   # 공유 안 한 건 안 보여요
    assert "99" not in str(row) and "비밀" not in str(row)

    # 다른 팀에 공유한 것도 이 팀에서는 안 보여요
    other = player.post("/api/groups", json={"name": "다른팀", "kind": "club"}).json()
    aid = upload(player, video).json()["id"]
    player.post(f"/api/groups/{other['id']}/posts", json={"body": "다른 팀에만", "analysis_id": aid})
    assert _row(team["coach"].get(f"/api/groups/{gid}/overview").json(), team["player_id"])["latest_shared"] is None

    # 이 팀에 공유하면 보여요
    shared = upload(player, video, pain="1").json()["id"]
    post = player.post(f"/api/groups/{gid}/posts", json={"body": "봐 주세요", "analysis_id": shared}).json()
    row = _row(team["coach"].get(f"/api/groups/{gid}/overview").json(), team["player_id"])
    latest = row["latest_shared"]
    assert latest["analysis_id"] == shared and latest["post_id"] == post["id"]
    assert latest["pain"] is None and row["shared_recent"] == 1        # 컨디션을 공유하지 않았어요
    assert "통증이 있다고 기록했어요" not in latest["check_titles"]
    assert row["last_activity"] is not None

    # '컨디션도 같이 보여 주기'를 고르고 공유하면 통증 여부가 보여요
    again = upload(player, video, pain="1").json()["id"]
    player.post(f"/api/groups/{gid}/posts", json={"body": "통증도 봐 주세요", "analysis_id": again,
                                                  "share_condition": True})
    latest = _row(team["coach"].get(f"/api/groups/{gid}/overview").json(), team["player_id"])["latest_shared"]
    assert latest["analysis_id"] == again and latest["pain"] is True


def test_assignment_counts(team):
    gid = team["g"]["id"]
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    team["owner"].post(f"/api/groups/{gid}/assignments", json={"title": "영상 올리기"})
    # 마감이 지난 과제는 API 로 만들 수 없어서, 만든 뒤 DB 에서 마감일을 어제로 바꿔요
    from sqlmodel import Session, select

    from app.db import engine
    from app.models import Assignment
    team["owner"].post(f"/api/groups/{gid}/assignments", json={"title": "밸런스 연습"})
    with Session(engine) as db:
        t = db.exec(select(Assignment).where(Assignment.title == "밸런스 연습",
                                             Assignment.assignee_id == team["player_id"])).first()
        t.due_date = date.fromisoformat(yesterday)
        db.add(t)
        db.commit()
    mine = team["player"].get("/api/assignments/mine").json()
    first = next(x for x in mine if x["title"] == "영상 올리기")
    team["player"].post(f"/api/assignments/{first['id']}/done", json={})
    row = _row(team["coach"].get(f"/api/groups/{gid}/overview").json(), team["player_id"])
    assert (row["tasks_open"], row["tasks_done"], row["tasks_overdue"]) == (1, 1, 1)


def test_coach_compares_two_shared_videos(team, video):
    """코치는 한 선수가 이 팀에 공유한 영상 두 개를 나란히 비교할 수 있어요."""
    gid, player, coach = team["g"]["id"], team["player"], team["coach"]
    posts = []
    for pain in ("0", "1"):
        aid = upload(player, video, pain=pain).json()["id"]
        posts.append(player.post(f"/api/groups/{gid}/posts", json={"body": "비교", "analysis_id": aid}).json()["id"])
    upload(player, video)                                              # 공유 안 한 기록은 목록에 없어요
    listing = coach.get(f"/api/groups/{gid}/members/{team['player_id']}/shared").json()
    assert [x["post_id"] for x in listing["items"]] == posts[::-1]

    r = coach.get(f"/api/groups/{gid}/compare", params={"before": posts[0], "after": posts[1]})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["player"]["nickname"] == "선수"
    assert body["after"]["condition"] is None                           # 컨디션은 공유하지 않았어요
    assert all(c["title"] != "통증이 있다고 기록했어요" for c in body["comparison"]["summary"])
    assert set(body["comparison"]["deltas"]) and body["before"]["previous"] is None

    # 선수 본인은 자기 것을 비교할 수 있지만, 일반 팀원은 남의 영상을 비교할 수 없어요
    assert player.get(f"/api/groups/{gid}/compare", params={"before": posts[0], "after": posts[1]}).status_code == 200
    other = new_client()
    signup(other, "옆사람")
    other.post("/api/groups/join", json={"invite_code": team["g"]["invite_code"]})
    assert other.get(f"/api/groups/{gid}/compare", params={"before": posts[0], "after": posts[1]}).status_code == 403
    assert other.get(f"/api/groups/{gid}/members/{team['player_id']}/shared").status_code == 403
    assert team["outsider"].get(f"/api/groups/{gid}/compare",
                                params={"before": posts[0], "after": posts[1]}).status_code == 404


def test_compare_needs_same_player_and_team(team, video):
    gid, player, coach = team["g"]["id"], team["player"], team["coach"]
    a1 = upload(player, video).json()["id"]
    p1 = player.post(f"/api/groups/{gid}/posts", json={"body": "1", "analysis_id": a1}).json()["id"]
    a2 = upload(coach, video).json()["id"]
    p2 = coach.post(f"/api/groups/{gid}/posts", json={"body": "2", "analysis_id": a2}).json()["id"]
    assert coach.get(f"/api/groups/{gid}/compare", params={"before": p1, "after": p2}).status_code == 400
    other = player.post("/api/groups", json={"name": "딴팀", "kind": "club"}).json()
    p3 = player.post(f"/api/groups/{other['id']}/posts", json={"body": "3", "analysis_id": a1}).json()["id"]
    assert coach.get(f"/api/groups/{gid}/compare", params={"before": p1, "after": p3}).status_code == 404


def test_same_video_shared_twice_is_listed_once(team, video):
    gid, player, coach = team["g"]["id"], team["player"], team["coach"]
    aid = upload(player, video).json()["id"]
    for body in ("처음", "다시"):
        player.post(f"/api/groups/{gid}/posts", json={"body": body, "analysis_id": aid})
    items = coach.get(f"/api/groups/{gid}/members/{team['player_id']}/shared").json()["items"]
    assert [x["analysis_id"] for x in items] == [aid]
