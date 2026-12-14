"""DB 테이블 정의.

- User / AuthSession : 회원과 로그인 상태
- Analysis           : 분석 1건 = 영상 1개 (주인: user_id)
- Group / Membership : 커뮤니티 팀(아카데미·동호회)과 팀원
- Post / Comment / PostLike : 팀 안의 게시글, 댓글, 좋아요
- Assignment         : 코치가 팀원에게 내준 과제 (팀원 한 명당 한 줄)
- Report / Block     : 글·댓글 신고(팀장이 처리), 사람 차단(나에게만 안 보이게)
- PitchDay           : 하루에 던진 공 수 (직접 적은 기록)

계산 결과(지표, 핵심 순간, 피드백)는 JSON 문자열로 저장해요.

DB 규칙 (수업 05강 '제약조건' — 표 입구의 경비원)
- PRIMARY KEY / UNIQUE / FOREIGN KEY: 고유번호, 중복 금지, 다른 표에 실제로 있는 값만
  (참조키 검사는 app/db.py 에서 켜요)
- CHECK: 정해진 값만 들어가게 (예: kind 는 pitch·bat 둘 중 하나)
  · CHECK 는 표를 '처음 만들 때'만 붙어요. 이미 있는 DB 에는 자동으로 안 붙으니,
    API 의 입력 검사가 1차 경비원이고 CHECK 는 새 DB 의 2차 경비원이에요.
"""
import json
from datetime import date, datetime, timezone
from typing import Optional

from sqlalchemy import CheckConstraint
from sqlmodel import Field, SQLModel, UniqueConstraint


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# 회원
# ---------------------------------------------------------------------------
class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)   # 로그인 아이디
    nickname: str                                    # 커뮤니티에 보이는 이름
    password_hash: str
    created_at: datetime = Field(default_factory=now_utc)
    # 새 댓글 알림을 마지막으로 확인한 시각 (이보다 늦게 달린 댓글이 '새 댓글'이에요)
    notifications_seen_at: Optional[datetime] = None
    # 가입할 때 개인정보 처리방침에 동의한 시각 (이 칸이 생기기 전에 가입한 사람은 비어 있어요)
    privacy_agreed_at: Optional[datetime] = None


class AuthSession(SQLModel, table=True):
    """로그인하면 생기는 세션. token 은 브라우저 쿠키에 저장돼요."""
    token: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    created_at: datetime = Field(default_factory=now_utc)
    expires_at: datetime


# ---------------------------------------------------------------------------
# 분석
# ---------------------------------------------------------------------------
class Analysis(SQLModel, table=True):
    __table_args__ = (
        CheckConstraint("kind IN ('pitch', 'bat')", name="ck_analysis_kind"),
        CheckConstraint("hand IN ('R', 'L')", name="ck_analysis_hand"),
        CheckConstraint("status IN ('queued', 'processing', 'done', 'failed')", name="ck_analysis_status"),
        CheckConstraint("progress BETWEEN 0 AND 100", name="ck_analysis_progress"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    created_at: datetime = Field(default_factory=now_utc, index=True)

    # 업로드할 때 사용자가 입력한 정보
    video_file: Optional[str] = None      # data/videos 안의 파일 이름 (오래돼서 정리하면 비워요)
    # 원본 영상을 정리(삭제)한 시각. 장면 사진·지표·피드백은 남아요 (app/retention.py, 90일)
    video_deleted_at: Optional[datetime] = None
    # 촬영한 날 (한국 날짜). 어제 찍은 영상을 오늘 올리면 어제로 세요 (누적 투구 수). 비어 있으면 올린 날.
    recorded_on: Optional[date] = None
    # 분석할 구간 (초). 영상 파일은 그대로 두고 이 사이만 관절을 인식해요. 비어 있으면 처음·끝까지
    trim_start: Optional[float] = None
    trim_end: Optional[float] = None
    kind: str = "pitch"                   # "pitch" 투구, "bat" 타격
    hand: str = "R"                       # 투구: "R" 우투, "L" 좌투 / 타격: "R" 우타, "L" 좌타
    pitch_type: str = "직구"              # 투구만 (타격은 빈 칸)
    # 업로드할 때 고른 투구폼: auto 자동 판별, over 오버핸드, three_quarter 쓰리쿼터,
    # side 사이드암, under 언더핸드. (분석 결과의 투구폼은 quality_json 의 arm_style)
    chosen_arm_style: str = "auto"
    # 컨디션 (업로드할 때 선택). 지표가 달라진 게 폼 때문인지 피로 때문인지 같이 보려고 적어요.
    pitch_count: Optional[int] = None     # 이 영상이 오늘 몇 번째 공인지
    fatigue: Optional[str] = None         # good 좋음 / normal 보통 / tired 피곤
    pain: bool = False                    # 통증이 있었는지
    memo: str = ""

    # 진행 상태
    status: str = "queued"                # queued → processing → done / failed
    step: int = 0                         # 0 영상 확인, 1 관절 인식, 2 핵심 순간, 3 지표·피드백
    progress: int = 0                     # 0~100
    error: Optional[str] = None

    # 결과 (JSON 문자열)
    metrics_json: Optional[str] = None
    moments_json: Optional[str] = None
    quality_json: Optional[str] = None
    feedback_json: Optional[str] = None
    previous_id: Optional[int] = None     # 비교 기준이 된 이전 분석

    def get(self, name: str):
        raw = getattr(self, f"{name}_json")
        return json.loads(raw) if raw else None

    def put(self, name: str, value) -> None:
        setattr(self, f"{name}_json", json.dumps(value, ensure_ascii=False))


# ---------------------------------------------------------------------------
# 커뮤니티
# ---------------------------------------------------------------------------
class Group(SQLModel, table=True):
    __table_args__ = (CheckConstraint("kind IN ('academy', 'club')", name="ck_group_kind"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    kind: str = "club"                    # "academy" 아카데미, "club" 동호회
    description: str = ""
    invite_code: str = Field(index=True, unique=True)
    owner_id: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=now_utc)


class Membership(SQLModel, table=True):
    __table_args__ = (
        UniqueConstraint("group_id", "user_id"),   # 한 팀에 같은 사람은 한 번만
        CheckConstraint("role IN ('owner', 'coach', 'member')", name="ck_membership_role"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="group.id", index=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    role: str = "member"                  # owner 팀장, coach 코치, member 팀원
    # 이 팀의 팀장·코치에게 내 투구 수 요약을 보여 줄지 (선수가 직접 켜요, 기본 꺼짐)
    share_workload: bool = False
    joined_at: datetime = Field(default_factory=now_utc)


class Post(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="group.id", index=True)
    author_id: int = Field(foreign_key="user.id")
    analysis_id: Optional[int] = Field(default=None, foreign_key="analysis.id")
    body: str = ""
    # 영상의 컨디션(투구 수·피로·통증)과 메모도 팀원에게 보여 줄지. 건강 정보라 기본은 '안 보여 줌'.
    share_condition: bool = False
    created_at: datetime = Field(default_factory=now_utc, index=True)


class Comment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    post_id: int = Field(foreign_key="post.id", index=True)
    author_id: int = Field(foreign_key="user.id")
    body: str
    moment: Optional[str] = None          # 특정 장면에 단 댓글이면 leg_lift / foot_plant / max_er / release
    created_at: datetime = Field(default_factory=now_utc)


class PostLike(SQLModel, table=True):
    __table_args__ = (UniqueConstraint("post_id", "user_id"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    post_id: int = Field(foreign_key="post.id", index=True)
    user_id: int = Field(foreign_key="user.id")


class Assignment(SQLModel, table=True):
    """코치(팀장·코치)가 팀원에게 내준 과제. 여러 명에게 한 번에 내면 batch 가 같은 줄이 여러 개 생겨요.
    무엇을 연습할지는 코치가 정해요 (앱은 '정답 폼'을 추천하지 않아요)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="group.id", index=True)
    batch: str = Field(index=True)                  # 한 번에 낸 과제끼리 묶는 이름
    author_id: int = Field(foreign_key="user.id")   # 과제를 낸 사람
    assignee_id: int = Field(foreign_key="user.id", index=True)   # 과제를 받은 사람
    title: str
    body: str = ""
    due_date: Optional[date] = None                 # 마감일 (없어도 돼요)
    created_at: datetime = Field(default_factory=now_utc)
    done_at: Optional[datetime] = None              # 선수가 '했어요'를 누른 시각
    done_note: str = ""                             # 선수가 남긴 한마디
    # 영상으로 제출했으면 그 게시글 (과제 화면에서 바로 찍어 올리면 팀에 공유된 글이 생겨요)
    post_id: Optional[int] = Field(default=None, foreign_key="post.id")


# ---------------------------------------------------------------------------
# 신고 · 차단
# ---------------------------------------------------------------------------
class Report(SQLModel, table=True):
    """팀 안의 글·댓글 신고. 팀장에게만 보여요 (신고한 사람 이름은 팀장에게도 안 보여요).

    신고된 글·댓글이 지워져도 신고 기록은 남아요 (처리 내역). 그래서
    - post_id / comment_id 는 내용이 지워지면 비워요(NULL).
    - excerpt 에 신고할 때의 내용 앞부분을 적어 둬요.
    - 사람이 탈퇴하면 reporter_id / target_user_id 도 비워요."""
    __table_args__ = (
        CheckConstraint("target_kind IN ('post', 'comment')", name="ck_report_target_kind"),
        CheckConstraint("reason IN ('spam', 'abuse', 'privacy', 'other')", name="ck_report_reason"),
        CheckConstraint("status IN ('open', 'dismissed', 'removed')", name="ck_report_status"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    group_id: int = Field(foreign_key="group.id", index=True)
    target_kind: str                                   # post 글 / comment 댓글
    post_id: Optional[int] = Field(default=None, foreign_key="post.id", index=True)
    comment_id: Optional[int] = Field(default=None, foreign_key="comment.id", index=True)
    target_user_id: Optional[int] = Field(default=None, foreign_key="user.id")   # 글·댓글을 쓴 사람
    reporter_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    reason: str                                        # spam 도배·광고 / abuse 욕설·괴롭힘 / privacy 개인정보 노출 / other 기타
    detail: str = ""                                   # 신고한 사람이 덧붙인 말 (200자까지)
    excerpt: str = ""                                  # 신고할 때의 내용 앞부분 (지워져도 무엇이었는지 알 수 있게)
    status: str = "open"                               # open 처리 전 / dismissed 문제없음 / removed 내용 삭제
    # 신고할 때 글쓴이가 팀장이었으면 True — 팀장을 넘겨도 계속 운영자가 처리해요 (access.report_to_operator)
    to_operator: bool = False
    created_at: datetime = Field(default_factory=now_utc)
    resolved_at: Optional[datetime] = None


class Block(SQLModel, table=True):
    """차단: blocker 에게만 blocked 의 글·댓글·알림이 안 보여요 (상대는 차단된 걸 몰라요)."""
    __table_args__ = (UniqueConstraint("blocker_id", "blocked_id"),)
    id: Optional[int] = Field(default=None, primary_key=True)
    blocker_id: int = Field(foreign_key="user.id", index=True)
    blocked_id: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=now_utc)


# ---------------------------------------------------------------------------
# 투구 수 기록
# ---------------------------------------------------------------------------
class PitchDay(SQLModel, table=True):
    """하루에 던진 공 수를 직접 적은 기록 (영상을 안 찍은 날도 적을 수 있게).
    pitches 가 0 이면 '쉰 날'이라고 적은 거예요. 날짜는 한국 날짜예요.
    이 기록이 없는 날은 그날 영상의 '몇 번째 공' 중 가장 큰 값으로 짐작해요 (routers/workload.py)."""
    __table_args__ = (
        UniqueConstraint("user_id", "day"),                       # 한 사람이 같은 날을 두 번 적지 않게
        CheckConstraint("pitches BETWEEN 0 AND 500", name="ck_pitchday_pitches"),
    )
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    day: date
    pitches: int
    note: str = ""
    updated_at: datetime = Field(default_factory=now_utc)


class PushSubscription(SQLModel, table=True):
    """웹 푸시 알림을 받을 휴대폰 브라우저 (routers/notifications.py, app/push.py).
    endpoint 는 구글·애플 같은 푸시 서비스가 정해 준 주소라 기기마다 하나예요."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    endpoint: str = Field(unique=True)
    p256dh: str                                # 알림 내용을 암호화하는 열쇠 (브라우저가 줘요)
    auth: str
    created_at: datetime = Field(default_factory=now_utc)
