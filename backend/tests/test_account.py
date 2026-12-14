"""내 계정 테스트: 가입 동의, 닉네임·비밀번호 바꾸기, 팀장 넘기기, 회원 탈퇴 (권한 포함)."""
import pytest
from sqlmodel import Session, select

from app import worker
from app.config import FRAME_DIR, VIDEO_DIR
from app.db import engine
from app.demo_motion import make_sequence
from app.models import Analysis, Assignment, AuthSession, Comment, Membership, PitchDay, PostLike, User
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


def _login(username, password="password123"):
    c = new_client()
    r = c.post("/api/auth/login", json={"username": username, "password": password})
    return c, r


# ---------------------------------------------------------------------------
# 가입 동의
# ---------------------------------------------------------------------------
def test_signup_needs_privacy_agreement():
    c = new_client()
    body = {"username": "noagree01", "nickname": "동의안함", "password": "password123"}
    r = c.post("/api/auth/signup", json=body)
    assert r.status_code == 400 and "개인정보" in r.json()["detail"]
    assert c.post("/api/auth/signup", json={**body, "agree_privacy": True, "over_14": True}).status_code == 201
    assert c.get("/api/account").json()["privacy_agreed_at"]          # 동의한 시각을 적어 둬요


def test_signup_needs_over_14():
    c = new_client()
    body = {"username": "young0001", "nickname": "어린이", "password": "password123", "agree_privacy": True}
    r = c.post("/api/auth/signup", json=body)
    assert r.status_code == 400 and "14세" in r.json()["detail"]
    assert c.post("/api/auth/signup", json={**body, "over_14": False}).status_code == 400


# ---------------------------------------------------------------------------
# 정보 보기 · 닉네임 · 비밀번호
# ---------------------------------------------------------------------------
def test_account_needs_login():
    c = new_client()
    assert c.get("/api/account").status_code == 401
    assert c.patch("/api/account/nickname", json={"nickname": "바꿈"}).status_code == 401
    assert c.post("/api/account/password", json={"current_password": "x", "new_password": "y"}).status_code == 401
    assert c.post("/api/account/delete", json={"password": "x"}).status_code == 401


def test_change_nickname():
    c = new_client()
    signup(c, "처음이름")
    assert c.patch("/api/account/nickname", json={"nickname": "가"}).status_code == 400
    r = c.patch("/api/account/nickname", json={"nickname": " 새이름 "})
    assert r.status_code == 200 and r.json()["nickname"] == "새이름"
    assert c.get("/api/auth/me").json()["nickname"] == "새이름"


def test_change_password_logs_out_other_devices():
    phone = new_client()
    u = signup(phone)
    tablet, _ = _login(u["username"])
    assert tablet.get("/api/auth/me").status_code == 200

    bad = phone.post("/api/account/password", json={"current_password": "wrong-pass", "new_password": "newpass123"})
    assert bad.status_code == 400
    short = phone.post("/api/account/password", json={"current_password": "password123", "new_password": "short"})
    assert short.status_code == 400
    same = phone.post("/api/account/password", json={"current_password": "password123", "new_password": "password123"})
    assert same.status_code == 400

    ok = phone.post("/api/account/password", json={"current_password": "password123", "new_password": "newpass123"})
    assert ok.status_code == 204
    assert phone.get("/api/auth/me").status_code == 200              # 바꾼 기기는 그대로
    assert tablet.get("/api/auth/me").status_code == 401             # 다른 기기는 로그아웃
    assert _login(u["username"])[1].status_code == 401               # 예전 비밀번호는 안 돼요
    assert _login(u["username"], "newpass123")[1].status_code == 200


def test_password_guessing_is_limited():
    c = new_client()
    signup(c)
    for _ in range(10):
        assert c.post("/api/account/delete", json={"password": "wrong-pass"}).status_code == 400
    assert c.post("/api/account/delete", json={"password": "password123"}).status_code == 429
    assert c.get("/api/auth/me").status_code == 200                  # 막혔으니 탈퇴도 안 됐어요


# ---------------------------------------------------------------------------
# 팀장 넘기기
# ---------------------------------------------------------------------------
def test_transfer_owner():
    owner, member, outsider = new_client(), new_client(), new_client()
    signup(owner, "팀장")
    um = signup(member, "팀원")
    uo = signup(outsider, "바깥")
    g = owner.post("/api/groups", json={"name": "넘기기팀", "kind": "club"}).json()
    member.post("/api/groups/join", json={"invite_code": g["invite_code"]})

    assert member.post(f"/api/groups/{g['id']}/owner", json={"user_id": um["id"]}).status_code == 403
    assert outsider.post(f"/api/groups/{g['id']}/owner", json={"user_id": uo["id"]}).status_code == 404
    assert owner.post(f"/api/groups/{g['id']}/owner", json={"user_id": uo["id"]}).status_code == 404   # 팀원이 아니면 안 돼요

    r = owner.post(f"/api/groups/{g['id']}/owner", json={"user_id": um["id"]})
    assert r.status_code == 200, r.text
    assert member.get(f"/api/groups/{g['id']}").json()["my_role"] == "owner"
    assert owner.get(f"/api/groups/{g['id']}").json()["my_role"] == "coach"
    # 이제 예전 팀장은 팀을 나갈 수 있어요
    me = owner.get("/api/auth/me").json()
    assert owner.delete(f"/api/groups/{g['id']}/members/{me['id']}").status_code == 204


# ---------------------------------------------------------------------------
# 회원 탈퇴
# ---------------------------------------------------------------------------
def test_delete_account_removes_everything_of_mine_only(video):
    me, coach = new_client(), new_client()
    u = signup(me, "탈퇴할사람")
    uc = signup(coach, "남는코치")

    # 내 기록 2개 (하나는 팀에 공유)
    first = upload(me, video).json()["id"]
    second = upload(me, video, memo="공유할 기록").json()["id"]
    with Session(engine) as db:
        files = []
        for aid in (first, second):
            a = db.get(Analysis, aid)
            files.append(VIDEO_DIR / a.video_file)
            files += [FRAME_DIR / m["image"] for m in a.get("moments").values() if m.get("image")]
    assert files and all(f.exists() for f in files)

    # 코치 팀에 들어가서 글·댓글·좋아요, 코치가 낸 과제 받기
    g = coach.post("/api/groups", json={"name": "남는팀", "kind": "academy"}).json()
    me.post("/api/groups/join", json={"invite_code": g["invite_code"]})
    my_post = me.post(f"/api/groups/{g['id']}/posts", json={"body": "봐 주세요", "analysis_id": second}).json()
    coach_post = coach.post(f"/api/groups/{g['id']}/posts", json={"body": "공지"}).json()
    me.post(f"/api/posts/{coach_post['id']}/comments", json={"body": "확인했어요"})
    me.post(f"/api/posts/{coach_post['id']}/like")
    coach.post(f"/api/groups/{g['id']}/assignments", json={"title": "영상 올리기"})
    # 나 혼자 있는 팀도 하나
    solo = me.post("/api/groups", json={"name": "나혼자팀", "kind": "club"}).json()

    # 코치의 기록은 남아야 해요
    coach_analysis = upload(coach, video).json()["id"]
    # 직접 적은 투구 수, 차단도 같이 지워져요
    from app.routers.workload import today_kst
    assert me.put(f"/api/workload/{today_kst().isoformat()}", json={"pitches": 40}).status_code == 200
    assert me.post("/api/blocks", json={"user_id": uc["id"]}).status_code == 201

    assert me.post("/api/account/delete", json={"password": "wrong-pass"}).status_code == 400
    r = me.post("/api/account/delete", json={"password": "password123"})
    assert r.status_code == 204, r.text

    assert me.get("/api/auth/me").status_code == 401                  # 로그아웃됐어요
    assert _login(u["username"])[1].status_code == 401                # 다시 로그인할 수 없어요
    assert not any(f.exists() for f in files)                         # 영상·장면 이미지 파일도 지워졌어요
    with Session(engine) as db:
        assert db.get(User, u["id"]) is None
        assert db.exec(select(Analysis).where(Analysis.user_id == u["id"])).all() == []
        assert db.exec(select(AuthSession).where(AuthSession.user_id == u["id"])).all() == []
        assert db.exec(select(Membership).where(Membership.user_id == u["id"])).all() == []
        assert db.exec(select(Comment).where(Comment.author_id == u["id"])).all() == []
        assert db.exec(select(PostLike).where(PostLike.user_id == u["id"])).all() == []
        assert db.exec(select(Assignment).where(Assignment.assignee_id == u["id"])).all() == []
        assert db.exec(select(PitchDay).where(PitchDay.user_id == u["id"])).all() == []
        assert db.get(Analysis, coach_analysis) is not None           # 다른 사람 기록은 그대로

    # 코치 쪽: 팀·공지 글은 남고, 내 글은 사라졌어요
    assert coach.get(f"/api/groups/{g['id']}").json()["member_count"] == 1
    assert coach.get(f"/api/posts/{coach_post['id']}").status_code == 200
    assert coach.get(f"/api/posts/{my_post['id']}").status_code == 404
    assert coach.get(f"/api/groups/{solo['id']}").status_code == 404   # 나 혼자 있던 팀은 없어졌어요
    assert coach.get("/api/auth/me").json()["id"] == uc["id"]


def test_owner_with_members_must_transfer_first():
    owner, member = new_client(), new_client()
    signup(owner, "팀장")
    um = signup(member, "팀원")
    g = owner.post("/api/groups", json={"name": "막힌팀", "kind": "club"}).json()
    member.post("/api/groups/join", json={"invite_code": g["invite_code"]})

    info = owner.get("/api/account").json()
    assert [t["name"] for t in info["blocking_teams"]] == ["막힌팀"]
    r = owner.post("/api/account/delete", json={"password": "password123"})
    assert r.status_code == 409 and "막힌팀" in r.json()["detail"]
    assert owner.get("/api/auth/me").status_code == 200               # 아무것도 안 지워졌어요

    owner.post(f"/api/groups/{g['id']}/owner", json={"user_id": um["id"]})
    assert owner.get("/api/account").json()["blocking_teams"] == []
    assert owner.post("/api/account/delete", json={"password": "password123"}).status_code == 204
    assert member.get(f"/api/groups/{g['id']}").json()["member_count"] == 1


def test_cannot_delete_while_analysis_is_running(video):
    c = new_client()
    u = signup(c)
    aid = upload(c, video).json()["id"]
    with Session(engine) as db:                                        # 분석 중인 상태로 만들어요
        a = db.get(Analysis, aid)
        a.status = "processing"
        db.add(a)
        db.commit()
    r = c.post("/api/account/delete", json={"password": "password123"})
    assert r.status_code == 409
    with Session(engine) as db:
        assert db.get(User, u["id"]) is not None


def test_nickname_must_be_unique_within_a_team():
    """같은 팀에 같은 닉네임이 있으면 들어오거나 바꿀 수 없어요 (코치 이름 흉내 막기)."""
    coach, player, copycat = new_client(), new_client(), new_client()
    signup(coach, "김코치")
    signup(player, "선수")
    signup(copycat, "김코치")
    g = coach.post("/api/groups", json={"name": "이름팀", "kind": "club"}).json()
    assert player.post("/api/groups/join", json={"invite_code": g["invite_code"]}).status_code == 200
    r = copycat.post("/api/groups/join", json={"invite_code": g["invite_code"]})
    assert r.status_code == 409 and "닉네임" in r.json()["detail"]
    # 대소문자·앞뒤 빈칸만 다른 것도 같은 이름으로 봐요
    assert player.patch("/api/account/nickname", json={"nickname": " 김코치 "}).status_code == 400
    # 다른 팀에서는 같은 닉네임이어도 괜찮아요
    assert copycat.patch("/api/account/nickname", json={"nickname": "김코치"}).status_code == 200


def test_delete_account_removes_my_words_from_report_history():
    """탈퇴하면 신고 기록에 복사해 둔 내 글 앞부분과, 내가 신고하며 쓴 말도 지워요."""
    owner, writer, reporter = new_client(), new_client(), new_client()
    signup(owner, "팀장")
    signup(writer, "글쓴이")
    signup(reporter, "신고자")
    g = owner.post("/api/groups", json={"name": "신고기록팀", "kind": "club"}).json()
    for c in (writer, reporter):
        c.post("/api/groups/join", json={"invite_code": g["invite_code"]})
    post = writer.post(f"/api/groups/{g['id']}/posts", json={"body": "지워져야 할 내 글"}).json()
    reporter.post(f"/api/posts/{post['id']}/report", json={"reason": "spam", "detail": "신고자의 설명"})

    assert writer.post("/api/account/delete", json={"password": "password123"}).status_code == 204
    report = owner.get(f"/api/groups/{g['id']}/reports").json()[0]
    assert "지워져야 할" not in report["excerpt"] and report["author"] == "탈퇴한 사람"
    assert report["detail"] == "신고자의 설명"                       # 신고한 사람 글은 아직 남아요

    assert reporter.post("/api/account/delete", json={"password": "password123"}).status_code == 204
    assert owner.get(f"/api/groups/{g['id']}/reports").json()[0]["detail"] == ""


def test_lookalike_nicknames_are_the_same_name():
    """보이지 않는 글자·전각 글자로 같은 팀 사람 이름을 흉내 낼 수 없어요 (app/names.py)."""
    import unicodedata

    from app.names import canonical_nickname
    assert canonical_nickname("Ｋim 코치") == canonical_nickname("kim코치")           # 전각 → 반각, 빈칸·대소문자
    assert canonical_nickname(unicodedata.normalize("NFD", "김코치")) == canonical_nickname("김코치")   # 자모로 나뉜 한글도 같게
    coach, player = new_client(), new_client()
    signup(coach, "Kim코치")
    signup(player, "선수")
    g = coach.post("/api/groups", json={"name": "흉내팀", "kind": "club"}).json()
    player.post("/api/groups/join", json={"invite_code": g["invite_code"]})
    assert player.patch("/api/account/nickname", json={"nickname": "Ｋｉｍ코치"}).status_code == 400
    # 폭 없는 공백(U+200B) 같은 보이지 않는 글자는 닉네임에 아예 못 써요
    assert player.patch("/api/account/nickname", json={"nickname": "Kim​코치"}).status_code == 400
    r = new_client().post("/api/auth/signup", json={"username": "invis01", "nickname": "김‍코치",
                                                    "password": "password123", "agree_privacy": True, "over_14": True})
    assert r.status_code == 400
