"""다음 단계 아이디어 테스트: 운영자 신고 창구, 코치에게 투구 수 보여 주기(허락한 경우만), 분석 구간, 웹 푸시."""
import pytest

from app import config, push, worker
from app.demo_motion import make_sequence
from helpers import make_video, new_client, signup, upload


@pytest.fixture()
def team():
    owner, coach, player, admin = new_client(), new_client(), new_client(), new_client()
    uo, uc, up = signup(owner, "팀장"), signup(coach, "코치"), signup(player, "선수")
    ua = signup(admin, "운영자")
    g = owner.post("/api/groups", json={"name": "아이디어팀", "kind": "club"}).json()
    for c in (coach, player):
        c.post("/api/groups/join", json={"invite_code": g["invite_code"]})
    assert owner.patch(f"/api/groups/{g['id']}/members/{uc['id']}", json={"role": "coach"}).status_code == 200
    return {"owner": owner, "coach": coach, "player": player, "admin": admin, "g": g,
            "owner_id": uo["id"], "coach_id": uc["id"], "player_id": up["id"], "admin_id": ua["id"], "admin_name": ua["username"]}


def test_site_info_is_public(monkeypatch):
    monkeypatch.setattr(config, "OPERATOR_NAME", "")
    assert new_client().get("/api/site").json() == {"operator_name": None, "operator_contact": None}
    monkeypatch.setattr(config, "OPERATOR_NAME", "홍길동")
    assert new_client().get("/api/site").json()["operator_name"] == "홍길동"


# ---------------------------------------------------------------------------
# 운영자 신고 창구: 팀장이 쓴 글의 신고는 팀장이 아니라 운영자에게
# ---------------------------------------------------------------------------
def test_report_on_owner_post_goes_to_operator(team, monkeypatch):
    monkeypatch.setattr(config, "ADMIN_IDS", {team["admin_id"]})
    gid = team["g"]["id"]
    post = team["owner"].post(f"/api/groups/{gid}/posts", json={"body": "팀장 글"}).json()
    r = team["player"].post(f"/api/posts/{post['id']}/report", json={"reason": "abuse"})
    assert r.status_code == 201 and r.json()["to_operator"] is True

    # 팀장 목록·배지에는 안 나와요
    assert team["owner"].get(f"/api/groups/{gid}/reports").json() == []
    assert team["owner"].get(f"/api/groups/{gid}").json()["open_reports"] == 0
    # 운영자만 봐요 (신고한 사람 이름은 운영자에게도 없어요)
    assert team["owner"].get("/api/admin/reports").status_code == 403
    assert team["admin"].get("/api/account").json()["is_admin"] is True
    rows = team["admin"].get("/api/admin/reports").json()
    assert len(rows) == 1 and rows[0]["group_name"] == "아이디어팀" and "reporter" not in str(rows[0])
    # 팀장은 자기 글 신고를 처리할 수 없어요
    rid = rows[0]["id"]
    assert team["owner"].post(f"/api/reports/{rid}/resolve", json={"action": "dismiss"}).status_code == 403
    assert team["admin"].post(f"/api/reports/{rid}/resolve", json={"action": "remove"}).json()["status"] == "removed"
    assert team["player"].get(f"/api/posts/{post['id']}").status_code == 404


def test_admin_is_by_user_id_not_username(team, monkeypatch):
    # 아이디로 정하면 남이 그 아이디로 먼저 가입해 운영자가 될 수 있어서, 회원 번호로 정해요
    monkeypatch.setattr(config, "ADMIN_IDS", {team["admin_id"]})
    assert team["admin"].get("/api/account").json()["user_id"] == team["admin_id"]
    assert team["owner"].get("/api/account").json()["is_admin"] is False


def test_operator_routing_follows_current_owner(team, monkeypatch):
    # 신고할 때가 아니라 '지금' 팀장 기준: 코치 글 신고 뒤 코치가 팀장이 되면 운영자에게 가요
    monkeypatch.setattr(config, "ADMIN_IDS", {team["admin_id"]})
    gid = team["g"]["id"]
    post = team["coach"].post(f"/api/groups/{gid}/posts", json={"body": "코치 글"}).json()
    team["player"].post(f"/api/posts/{post['id']}/report", json={"reason": "spam"})
    rid = team["owner"].get(f"/api/groups/{gid}/reports").json()[0]["id"]
    assert team["owner"].post(f"/api/groups/{gid}/owner", json={"user_id": team["coach_id"]}).status_code == 200
    # 새 팀장(코치)은 자기 글의 신고를 보지도 처리하지도 못해요
    assert team["coach"].get(f"/api/groups/{gid}/reports").json() == []
    assert team["coach"].post(f"/api/reports/{rid}/resolve", json={"action": "dismiss"}).status_code == 403
    assert rid in [r["id"] for r in team["admin"].get("/api/admin/reports").json()]


def test_operator_report_stays_with_operator_after_transfer(team, monkeypatch):
    # 팀장이 자기 글이 신고된 뒤 팀장을 넘겨도, 새 팀장이 그 신고를 덮을 수 없어요
    monkeypatch.setattr(config, "ADMIN_IDS", {team["admin_id"]})
    gid = team["g"]["id"]
    post = team["owner"].post(f"/api/groups/{gid}/posts", json={"body": "팀장 글"}).json()
    team["player"].post(f"/api/posts/{post['id']}/report", json={"reason": "abuse"})
    rid = team["admin"].get("/api/admin/reports").json()[0]["id"]  # 가장 최근 신고
    assert team["owner"].post(f"/api/groups/{gid}/owner", json={"user_id": team["coach_id"]}).status_code == 200
    assert team["coach"].get(f"/api/groups/{gid}/reports").json() == []
    assert team["coach"].post(f"/api/reports/{rid}/resolve", json={"action": "dismiss"}).status_code == 403
    assert rid in [r["id"] for r in team["admin"].get("/api/admin/reports").json()]


def test_owner_cannot_close_operator_report_on_same_post(team, monkeypatch):
    # 같은 글에 운영자 신고(팀장이던 때)와 팀장 신고(넘긴 뒤)가 있으면, 팀장 처리는 자기 쪽만 닫아요
    monkeypatch.setattr(config, "ADMIN_IDS", {team["admin_id"]})
    gid = team["g"]["id"]
    post = team["owner"].post(f"/api/groups/{gid}/posts", json={"body": "팀장 글"}).json()
    team["player"].post(f"/api/posts/{post['id']}/report", json={"reason": "abuse"})
    op_rid = team["admin"].get("/api/admin/reports").json()[0]["id"]
    team["owner"].post(f"/api/groups/{gid}/owner", json={"user_id": team["coach_id"]})
    team["coach"].post(f"/api/posts/{post['id']}/report", json={"reason": "spam"})
    own = team["coach"].get(f"/api/groups/{gid}/reports").json()
    assert len(own) == 1 and own[0]["id"] != op_rid
    assert team["coach"].post(f"/api/reports/{own[0]['id']}/resolve", json={"action": "dismiss"}).json()["resolved"] == 1
    assert op_rid in [r["id"] for r in team["admin"].get("/api/admin/reports").json()]   # 아직 열려 있어요


def test_report_on_member_post_still_goes_to_owner(team):
    gid = team["g"]["id"]
    post = team["coach"].post(f"/api/groups/{gid}/posts", json={"body": "코치 글"}).json()
    r = team["player"].post(f"/api/posts/{post['id']}/report", json={"reason": "spam"})
    assert r.json()["to_operator"] is False
    assert len(team["owner"].get(f"/api/groups/{gid}/reports").json()) == 1


# ---------------------------------------------------------------------------
# 코치에게 투구 수 보여 주기 (선수가 켠 팀만)
# ---------------------------------------------------------------------------
def _player_row(client, gid, pid):
    return next(m for m in client.get(f"/api/groups/{gid}/overview").json()["members"] if m["id"] == pid)


def test_workload_hidden_until_player_shares(team):
    gid, pid = team["g"]["id"], team["player_id"]
    from app.routers.workload import today_kst
    team["player"].put(f"/api/workload/{today_kst().isoformat()}", json={"pitches": 40, "note": "비밀 메모"})
    assert _player_row(team["coach"], gid, pid)["workload"] is None          # 기본은 안 보여요

    shares = team["player"].get("/api/workload").json()["shares"]
    assert shares == [{"group_id": gid, "name": "아이디어팀", "share": False}]
    assert team["player"].put(f"/api/workload/share/{gid}", json={"share": True}).json()["share"] is True
    w = _player_row(team["coach"], gid, pid)["workload"]
    assert w["sum7"] == 40 and "비밀 메모" not in str(w) and "days" not in w   # 요약 숫자만

    outsider = new_client()
    signup(outsider, "남남")
    assert outsider.put(f"/api/workload/share/{gid}", json={"share": True}).status_code == 404
    team["player"].put(f"/api/workload/share/{gid}", json={"share": False})
    assert _player_row(team["coach"], gid, pid)["workload"] is None


# ---------------------------------------------------------------------------
# 분석 구간: 고른 구간만 분석하고, 장면 위치는 원본 영상 기준으로
# ---------------------------------------------------------------------------
def test_trim_range(tmp_path, monkeypatch):
    calls = []

    def fake(path, on_progress=None, **kw):
        calls.append(kw)
        return make_sequence("R")
    monkeypatch.setattr(worker.pose_module, "extract_pose", fake)
    video = tmp_path / "p.mp4"
    make_video(video)                                  # 60fps, 1.5초
    c = new_client()
    signup(c)
    whole = upload(c, video).json()
    part = upload(c, video, trim_start="0.5", trim_end="1.4").json()
    assert calls == [{}, {"start_frame": 30, "end_frame": 84}]
    m0 = c.get(f"/api/analyses/{whole['id']}").json()["moments"]
    m1 = c.get(f"/api/analyses/{part['id']}").json()
    assert m1["trim"] == [0.5, 1.4]
    for k, v in m1["moments"].items():
        assert v["frame"] == m0[k]["frame"] + 30
    assert upload(c, video, trim_start="2", trim_end="1").status_code == 400
    assert upload(c, video, trim_start="abc").status_code == 400
    bad = upload(c, video, trim_start="5").json()     # 영상(1.5초)보다 뒤 → 분석 실패로 알려요
    assert c.get(f"/api/analyses/{bad['id']}").json()["status"] == "failed"


# ---------------------------------------------------------------------------
# 웹 푸시
# ---------------------------------------------------------------------------
SUB = {"endpoint": "https://fcm.googleapis.com/fcm/send/abc", "keys": {"p256dh": "k" * 80, "auth": "a" * 20}}


def test_push_off_without_keys(monkeypatch):
    monkeypatch.setattr(config, "VAPID_PRIVATE_KEY", "")
    c = new_client()
    signup(c)
    assert c.get("/api/notifications/push").json()["enabled"] is False
    assert c.post("/api/notifications/push", json=SUB).status_code == 503


def test_push_sends_on_comment_and_assignment(team, monkeypatch):
    monkeypatch.setattr(config, "VAPID_PUBLIC_KEY", "pub")
    monkeypatch.setattr(config, "VAPID_PRIVATE_KEY", "priv")
    sent = []

    class Gone(Exception):
        response = type("R", (), {"status_code": 410})()

    def fake_webpush(**kw):
        sent.append(kw["subscription_info"]["endpoint"])
        if "gone" in kw["subscription_info"]["endpoint"]:
            raise Gone()
    monkeypatch.setattr(push, "webpush", fake_webpush)

    p = team["player"]
    # 알려진 푸시 서비스 주소만 받아요 (서버가 그 주소로 요청을 보내니까)
    assert p.post("/api/notifications/push", json={**SUB, "endpoint": "http://127.0.0.1/x"}).status_code == 400
    assert p.post("/api/notifications/push", json=SUB).status_code == 201
    assert p.post("/api/notifications/push", json={**SUB, "endpoint": SUB["endpoint"] + "gone"}).status_code == 201

    gid = team["g"]["id"]
    post = p.post(f"/api/groups/{gid}/posts", json={"body": "봐 주세요"}).json()
    team["coach"].post(f"/api/posts/{post['id']}/comments", json={"body": "좋아요"})
    assert sorted(sent) == [SUB["endpoint"], SUB["endpoint"] + "gone"]
    # 410(없는 기기)은 지워져서 다음에는 안 보내요
    sent.clear()
    team["coach"].post(f"/api/groups/{gid}/assignments", json={"title": "섀도 피칭", "assignee_ids": [team["player_id"]]})
    assert sent == [SUB["endpoint"]]

    # 차단한 사람의 댓글은 알리지 않아요
    sent.clear()
    p.post("/api/blocks", json={"user_id": team["coach_id"]})
    team["coach"].post(f"/api/posts/{post['id']}/comments", json={"body": "또 댓글"})
    assert sent == []
    # 주소만 알아낸 남은 내 구독을 가져갈 수 없어요 (열쇠가 다르면 409)
    other = {**SUB, "keys": {"p256dh": "x" * 80, "auth": "y" * 20}}
    assert team["coach"].post("/api/notifications/push", json=other).status_code == 409
    # 같은 기기(열쇠도 같음)에서 다른 아이디로 로그인하면 넘어가요
    assert team["owner"].post("/api/notifications/push", json=SUB).status_code == 201
    assert p.post("/api/notifications/push", json=SUB).status_code == 201
    # 끄기
    assert p.post("/api/notifications/push/remove", json={"endpoint": SUB["endpoint"]}).status_code == 204
