"""신고·차단 테스트 (권한 포함)."""
import pytest

from helpers import new_client, signup


@pytest.fixture()
def team():
    """팀장, 팀원 둘(a, b), 다른 팀 사람."""
    owner, a, b, outsider = new_client(), new_client(), new_client(), new_client()
    uo = signup(owner, "팀장")
    ua, ub = signup(a, "에이"), signup(b, "비비")
    ux = signup(outsider, "바깥")
    g = owner.post("/api/groups", json={"name": "신고팀", "kind": "club"}).json()
    for c in (a, b):
        c.post("/api/groups/join", json={"invite_code": g["invite_code"]})
    post = b.post(f"/api/groups/{g['id']}/posts", json={"body": "광고입니다 광고"}).json()
    comment = b.post(f"/api/posts/{post['id']}/comments", json={"body": "기분 나쁜 댓글"}).json()
    return {"owner": owner, "a": a, "b": b, "outsider": outsider, "g": g, "post": post, "comment": comment,
            "owner_id": uo["id"], "a_id": ua["id"], "b_id": ub["id"], "out_id": ux["id"]}


def _report_post(client, post_id, reason="spam", detail=""):
    return client.post(f"/api/posts/{post_id}/report", json={"reason": reason, "detail": detail})


# ---------------------------------------------------------------------------
# 신고
# ---------------------------------------------------------------------------
def test_member_reports_and_only_owner_sees_it_without_reporter_name(team):
    gid, pid = team["g"]["id"], team["post"]["id"]
    assert _report_post(team["a"], pid, detail="계속 올려요").status_code == 201
    assert _report_post(team["a"], pid).status_code == 409                       # 같은 글 두 번은 안 돼요
    assert _report_post(team["b"], pid).status_code == 400                       # 내 글은 신고 못 해요
    assert _report_post(team["outsider"], pid).status_code == 404                # 팀 밖 사람은 글이 안 보여요
    assert _report_post(team["a"], pid, reason="angry").status_code == 400

    reports = team["owner"].get(f"/api/groups/{gid}/reports").json()
    assert len(reports) == 1
    r = reports[0]
    assert r["author"] == "비비" and r["excerpt"] == "광고입니다 광고" and r["reason_label"] == "도배·광고"
    assert "에이" not in str(r)                                                   # 신고한 사람은 안 보여요
    assert team["owner"].get(f"/api/groups/{gid}").json()["open_reports"] == 1
    assert team["a"].get(f"/api/groups/{gid}").json()["open_reports"] is None    # 팀장만 개수를 봐요
    assert team["a"].get(f"/api/groups/{gid}/reports").status_code == 403
    assert team["outsider"].get(f"/api/groups/{gid}/reports").status_code == 404
    # 팀장 알림에도 나와요
    notes = team["owner"].get("/api/notifications").json()["items"]
    assert any(n["type"] == "report" and n["group_id"] == gid for n in notes)


def test_owner_removes_reported_comment(team):
    gid, cid = team["g"]["id"], team["comment"]["id"]
    assert team["a"].post(f"/api/comments/{cid}/report", json={"reason": "abuse"}).status_code == 201
    assert team["owner"].post(f"/api/comments/{cid}/report", json={"reason": "abuse"}).status_code == 201
    rid = team["owner"].get(f"/api/groups/{gid}/reports").json()[0]["id"]

    assert team["a"].post(f"/api/reports/{rid}/resolve", json={"action": "remove"}).status_code == 403
    r = team["owner"].post(f"/api/reports/{rid}/resolve", json={"action": "remove"})
    assert r.status_code == 200 and r.json()["resolved"] == 2                    # 같은 댓글 신고 둘을 한 번에
    detail = team["a"].get(f"/api/posts/{team['post']['id']}").json()
    assert detail["comments"] == []                                              # 댓글이 지워졌어요
    assert team["owner"].get(f"/api/groups/{gid}/reports").json() == []
    done = team["owner"].get(f"/api/groups/{gid}/reports?status=done").json()
    assert {d["status"] for d in done} == {"removed"} and all(d["content_gone"] for d in done)
    assert done[0]["excerpt"] == "기분 나쁜 댓글"                                 # 무엇이었는지는 남아요


def test_dismiss_keeps_content_and_reports_survive_author_deleting(team):
    gid, pid = team["g"]["id"], team["post"]["id"]
    _report_post(team["a"], pid)
    rid = team["owner"].get(f"/api/groups/{gid}/reports").json()[0]["id"]
    assert team["owner"].post(f"/api/reports/{rid}/resolve", json={"action": "dismiss"}).json()["status"] == "dismissed"
    assert team["a"].get(f"/api/posts/{pid}").status_code == 200

    # 글쓴이가 글을 지워도 (신고가 가리키고 있어도) 지워지고, 신고 기록은 남아요
    assert team["b"].delete(f"/api/posts/{pid}").status_code == 204
    done = team["owner"].get(f"/api/groups/{gid}/reports?status=done").json()
    assert done[0]["content_gone"] is True and done[0]["post_id"] is None


def test_deleting_team_or_account_with_reports_works(team):
    gid, pid = team["g"]["id"], team["post"]["id"]
    _report_post(team["a"], pid)
    team["a"].post(f"/api/comments/{team['comment']['id']}/report", json={"reason": "abuse"})
    # 신고된 사람(b)이 탈퇴해도, 신고한 사람(a)이 탈퇴해도 문제없어요
    assert team["b"].post("/api/account/delete", json={"password": "password123"}).status_code == 204
    reports = team["owner"].get(f"/api/groups/{gid}/reports").json()
    assert reports and all(r["author"] == "탈퇴한 사람" for r in reports)
    assert team["a"].post("/api/account/delete", json={"password": "password123"}).status_code == 204
    # 팀을 지우면 신고 기록도 같이 지워져요
    assert team["owner"].delete(f"/api/groups/{gid}").status_code == 204


# ---------------------------------------------------------------------------
# 차단
# ---------------------------------------------------------------------------
def test_block_hides_posts_comments_and_notifications_only_for_me(team):
    gid, pid = team["g"]["id"], team["post"]["id"]
    a, b = team["a"], team["b"]
    my_post = a.post(f"/api/groups/{gid}/posts", json={"body": "제 글"}).json()
    b.post(f"/api/posts/{my_post['id']}/comments", json={"body": "b 의 댓글"})
    team["owner"].post(f"/api/posts/{my_post['id']}/comments", json={"body": "팀장 댓글"})
    assert any(n.get("author") == "비비" for n in a.get("/api/notifications").json()["items"])

    assert a.post("/api/blocks", json={"user_id": team["b_id"]}).status_code == 201
    assert a.post("/api/blocks", json={"user_id": team["b_id"]}).status_code == 201   # 두 번 눌러도 괜찮아요

    feed = a.get(f"/api/groups/{gid}/posts").json()
    assert pid not in [p["id"] for p in feed]                                    # b 의 글이 안 보여요
    mine = a.get(f"/api/posts/{my_post['id']}").json()
    assert [c["body"] for c in mine["comments"]] == ["팀장 댓글"] and mine["comment_count"] == 1
    assert not any(n.get("author") == "비비" for n in a.get("/api/notifications").json()["items"])
    assert a.get(f"/api/posts/{pid}").json()["author_blocked"] is True           # 링크로 들어오면 알려 줘요
    members = a.get(f"/api/groups/{gid}").json()["members"]
    assert [m["blocked_by_me"] for m in members if m["id"] == team["b_id"]] == [True]
    assert a.get("/api/blocks").json()[0]["nickname"] == "비비"

    # 다른 사람(팀장)에게는 그대로 보여요
    assert pid in [p["id"] for p in team["owner"].get(f"/api/groups/{gid}/posts").json()]

    # 차단 해제
    assert a.delete(f"/api/blocks/{team['b_id']}").status_code == 204
    assert pid in [p["id"] for p in a.get(f"/api/groups/{gid}/posts").json()]


def test_block_only_people_in_my_teams(team):
    a = team["a"]
    assert a.post("/api/blocks", json={"user_id": team["out_id"]}).status_code == 404
    assert a.post("/api/blocks", json={"user_id": 999999}).status_code == 404
    assert a.post("/api/blocks", json={"user_id": team["a_id"]}).status_code == 400
    assert new_client().post("/api/blocks", json={"user_id": team["b_id"]}).status_code == 401
    assert new_client().get("/api/blocks").status_code == 401
