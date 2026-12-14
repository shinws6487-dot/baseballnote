# 야구 노트 DB 설계 (ERD)

수업 06강 'DB 설계(모델링)'의 물리 ERD 를 이 앱의 실제 표로 그린 그림이에요.
표 정의는 `backend/app/models.py`, DB 규칙(제약조건)은 같은 파일과 `backend/app/db.py` 에 있어요.

> GitHub 에서 이 파일을 열면 아래 그림이 자동으로 그려져요 (Mermaid).
> 선 끝 기호(까마귀 발 표기법): `||` 하나, `o{` 0개 이상 여러 개, `o|` 0개 또는 하나.

```mermaid
erDiagram
    USER ||--o{ AUTHSESSION : "로그인 상태"
    USER ||--o{ ANALYSIS : "내 분석 기록"
    ANALYSIS |o--o{ ANALYSIS : "비교 기준(previous_id)"
    USER ||--o{ MEMBERSHIP : "가입"
    GROUP ||--o{ MEMBERSHIP : "팀원"
    USER ||--o{ GROUP : "팀장(owner_id)"
    GROUP ||--o{ POST : "팀 게시글"
    USER ||--o{ POST : "작성"
    ANALYSIS |o--o{ POST : "공유한 영상"
    POST ||--o{ COMMENT : "댓글"
    USER ||--o{ COMMENT : "작성"
    POST ||--o{ POSTLIKE : "좋아요"
    USER ||--o{ POSTLIKE : "누름"
    GROUP ||--o{ ASSIGNMENT : "팀 과제"
    USER ||--o{ ASSIGNMENT : "낸 사람(author_id)·받은 사람(assignee_id)"
    POST |o--o{ ASSIGNMENT : "영상으로 제출한 글 (지워지면 NULL)"
    GROUP ||--o{ REPORT : "팀에 들어온 신고"
    POST |o--o{ REPORT : "신고된 글 (지워지면 NULL)"
    COMMENT |o--o{ REPORT : "신고된 댓글 (지워지면 NULL)"
    USER |o--o{ REPORT : "신고한 사람·신고된 사람 (탈퇴하면 NULL)"
    USER ||--o{ BLOCK : "차단한 사람(blocker)·차단된 사람(blocked)"
    USER ||--o{ PITCHDAY : "하루 투구 수"
    USER ||--o{ PUSHSUBSCRIPTION : "휴대폰 알림 받는 기기"

    USER {
        int id PK
        string username UK "로그인 아이디"
        string nickname
        string password_hash "scrypt 해시 (비밀번호 원문은 저장 안 함)"
        datetime notifications_seen_at
        datetime privacy_agreed_at "개인정보 처리방침 동의 시각"
    }
    AUTHSESSION {
        string token PK "HttpOnly 쿠키 값"
        int user_id FK
        datetime expires_at
    }
    ANALYSIS {
        int id PK
        int user_id FK
        string kind "CHECK pitch·bat"
        string hand "CHECK R·L"
        string pitch_type
        string chosen_arm_style
        int pitch_count
        string fatigue
        bool pain
        date recorded_on "촬영한 날 (누적 투구 수, 비면 올린 날)"
        datetime video_deleted_at "90일 지나 원본 영상을 정리한 시각"
        float trim_start "분석할 구간 시작(초, 없으면 처음)"
        float trim_end "분석할 구간 끝(초, 없으면 끝)"
        string status "CHECK queued·processing·done·failed"
        int progress "CHECK 0~100"
        string metrics_json "지표 4개"
        string moments_json "핵심 순간 4개"
        string quality_json "투구폼·신뢰도"
        string feedback_json
        int previous_id "비교 기준 기록"
    }
    GROUP {
        int id PK
        string name
        string kind "CHECK academy·club"
        string invite_code UK
        int owner_id FK
    }
    MEMBERSHIP {
        int id PK
        int group_id FK "UNIQUE(group_id, user_id)"
        int user_id FK
        string role "CHECK owner·coach·member"
        bool share_workload "이 팀 코치에게 투구 수 요약 보여 주기 (기본 0)"
    }
    POST {
        int id PK
        int group_id FK
        int author_id FK
        int analysis_id FK "공유한 영상 (없을 수 있음)"
        string body
        bool share_condition "컨디션도 팀원에게 보여 줄지 (기본 0)"
    }
    COMMENT {
        int id PK
        int post_id FK
        int author_id FK
        string moment "장면 댓글이면 장면 이름"
        string body
    }
    POSTLIKE {
        int id PK
        int post_id FK "UNIQUE(post_id, user_id)"
        int user_id FK
    }
    ASSIGNMENT {
        int id PK
        int group_id FK
        string batch "한 번에 낸 과제 묶음"
        int author_id FK
        int assignee_id FK
        string title
        date due_date
        datetime done_at
        int post_id FK "영상으로 제출한 글"
    }
    REPORT {
        int id PK
        int group_id FK
        string target_kind "CHECK post·comment"
        int post_id FK "지워지면 NULL"
        int comment_id FK "지워지면 NULL"
        int target_user_id FK "글쓴이 (탈퇴하면 NULL)"
        int reporter_id FK "신고한 사람 (팀장에게도 안 보여요)"
        string reason "CHECK spam·abuse·privacy·other"
        string excerpt "신고할 때의 내용 앞부분"
        string status "CHECK open·dismissed·removed"
        bool to_operator "신고할 때 글쓴이가 팀장이었는지 (운영자가 처리, 기본 0)"
    }
    BLOCK {
        int id PK
        int blocker_id FK "UNIQUE(blocker_id, blocked_id)"
        int blocked_id FK
    }
    PITCHDAY {
        int id PK
        int user_id FK "UNIQUE(user_id, day)"
        date day "한국 날짜"
        int pitches "CHECK 0~500 (0 = 쉰 날)"
        string note
    }
    PUSHSUBSCRIPTION {
        int id PK
        int user_id FK
        string endpoint UK "알림 서비스(구글·애플·모질라)가 정한 기기 주소"
        string p256dh "알림 암호화 열쇠"
        string auth
    }
```

## 관계를 말로 풀면

| 관계 | 종류 | 설명 |
| --- | --- | --- |
| 회원 → 분석 기록 | 1:N | 한 사람이 영상을 여러 개 올려요 |
| 회원 ↔ 팀 | N:N | 한 사람이 여러 팀에, 한 팀에 여러 사람이. 가운데 `Membership` 표로 이어요 (수업의 '수강신청 표'와 같은 역할) |
| 팀 → 게시글 → 댓글 | 1:N, 1:N | 게시글을 지우면 댓글·좋아요도 같이 지워요 |
| 분석 기록 → 게시글 | 1:N (선택) | 같은 영상을 여러 팀에 공유할 수 있어요. 영상을 지우면 게시글은 남고 연결만 끊겨요 |
| 팀 → 과제 | 1:N | 팀원 한 명당 한 줄. 한 번에 낸 과제는 `batch` 가 같아요 |
| 글·댓글 → 신고 | 1:N (선택) | 내용이 지워져도 신고 기록(처리 내역)은 남고 연결만 NULL 이 돼요. 팀을 지우면 신고도 지워요 |
| 회원 ↔ 회원 (차단) | N:N | 가운데 `Block` 표. 한쪽 방향이에요 (내가 차단해도 상대 화면은 그대로) |
| 회원 → 하루 투구 수 | 1:N | 하루에 한 줄 (`UNIQUE(user_id, day)`). 없는 날은 영상의 '몇 번째 공'으로 짐작 |

## 왜 이렇게 나눴나요 (한 표에 다 넣지 않은 이유)

- **분석 결과는 JSON 칸에**: 지표·핵심 순간은 투구·타격마다 이름이 달라서, 칸을 하나씩 만들면 빈칸(NULL)이 많아져요.
  대신 '한 기록에 한 덩어리'로 저장하고, 검색에 쓰는 값(종류·구종·메모·상태)만 따로 칸으로 뺐어요.
- **팀원은 따로 표로**: 팀 표에 '팀원1, 팀원2…' 칸을 만들면 몇 명까지 받을지 정해야 하고 빈칸이 생겨요 (수업 06강 '고객 표 + 차 표').

## DB 규칙 (수업 05강 '제약조건')

| 규칙 | 어디에 | 막는 것 |
| --- | --- | --- |
| PRIMARY KEY | 모든 표의 `id` (`AuthSession` 은 `token`) | 같은 번호 두 번 |
| UNIQUE | `User.username`, `Group.invite_code`, `Membership(group_id, user_id)`, `PostLike(post_id, user_id)`, `Block(blocker_id, blocked_id)`, `PitchDay(user_id, day)`, `PushSubscription.endpoint` | 같은 아이디, 같은 팀에 두 번 가입, 좋아요 두 번, 같은 날 투구 수 두 줄 |
| FOREIGN KEY | `*_id` 칸들 | 없는 팀에 글쓰기, 지운 글에 댓글 남기기. SQLite 는 `PRAGMA foreign_keys=ON` 을 켜야 검사해요 (`db.py`) |
| CHECK | `Analysis.kind·hand·status·progress`, `Group.kind`, `Membership.role`, `Report.target_kind·reason·status`, `PitchDay.pitches` | 정해진 값이 아닌 것. 새 표는 마이그레이션이 붙여 줘요. 이미 있는 표에 새로 붙이려면 마이그레이션 파일에 직접 써야 해요 (`backend/migrations/README.md`) |
