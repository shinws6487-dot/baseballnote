# 야구 노트 (Pitch Note)

아마추어·사회인 야구인을 위한 **휴대폰·태블릿 전용** 웹앱이에요. (저장소·폴더 이름은 예전 이름 pitch-note 그대로예요)

1. **투구·타격 분석**: 투구 영상(투수 옆에서) 또는 타격 영상(타자의 배가 보이는 쪽에서)을 올리면 관절을 인식해서
   핵심 순간 4개와 지표 4개를 계산하고, **지난 기록과 비교한 변화(비포·애프터)** 를 알려 줘요.
   투구는 투구끼리, 타격은 타격끼리 비교해요.
2. **팀 커뮤니티**: 야구 아카데미나 사회인 야구 동호회가 **비공개 팀**을 만들어 투구 영상을 공유하고,
   코치와 팀원이 **장면별로 댓글**을 달며 의견을 나눠요.

> "정답 폼"을 추천하지 않아요. 무엇이 **달라졌는지**만 보여 주고, 판단은 선수와 코치가 해요.

---

## 1. 주요 기능

| 영역 | 기능 |
|---|---|
| 계정 | 회원가입(개인정보 처리방침 동의, 만 14세 이상만)·로그인, 로그인 상태는 HttpOnly 쿠키로 유지. '내 계정'에서 닉네임·비밀번호 바꾸기, 기록 내려받기, 회원 탈퇴(영상까지 모두 삭제) |
| 분석 | 바로 촬영 / 앨범에서 선택 → (분석할 구간 고르기) → 분석 진행률 → 결과(장면·지표·피드백) → 비포·애프터 비교. 원본 영상은 한 프레임씩 넘겨 보기 |
| 내 기록 | 메모·구종으로 검색, 투구·타격으로 걸러 보기, 지표 흐름 그래프(같은 날 여러 번 찍으면 흔들림 범위), CSV(엑셀) 내려받기, 올린 뒤 메모·컨디션·촬영한 날 고치기 |
| 처음 시작 | 기록이 2개가 될 때까지 홈에 '이렇게 시작해요' 단계 안내 |
| 약한 인터넷 | 올리다 연결이 끊기면 영상을 휴대폰(IndexedDB)에 보관 → 연결되면 홈에서 자동으로 다시 올리기 |
| 영상 보관 | 원본 영상은 90일 뒤 자동 정리 (장면 사진·지표·피드백은 남아요, `PITCH_NOTE_VIDEO_RETENTION_DAYS`) |
| 투구 수 | 최근 4주 하루 투구 수 막대 그래프(촬영한 날 기준), 최근 7일·그 전 주당 평균·마지막 투구일. 영상 없는 날도 직접 적기 (정답 숫자는 말하지 않아요). AI 도우미도 참고해요. 팀마다 '코치에게 보여 주기'를 켜면 그 팀 코치가 요약 숫자를 봐요 |
| AI 코치 도우미 | 내 PC 의 Ollama 로 돌아가는 RAG 챗봇. 정답 대신 살펴볼 방향, 같은 패턴이 반복되면 부담이 갈 수 있는 부위를 알려 줘요 |
| 개인 정보 | 내 기록은 나만 봐요. 영상·장면 이미지도 권한을 확인한 뒤에만 보내요 |
| 팀 | 팀 만들기(아카데미/동호회), 6자리 초대 코드로 참여, 초대 코드 공유·복사·새로 바꾸기 |
| 역할 | 팀장(관리), 코치(댓글·글에 '코치' 표시), 팀원 |
| 게시글 | 내 분석 기록을 골라 공유하거나 글만 쓰기, 좋아요, 댓글. 컨디션(통증 등)·메모는 '같이 보여 주기'를 골랐을 때만 팀원에게 보여요 |
| 코치 과제 | 팀장·코치가 과제를 내고, 선수는 '했어요' 또는 '영상으로 제출'(팀에 글로 공유) |
| 장면 댓글 | 댓글에 "발 착지", "릴리스" 같은 장면을 붙이면, 누르는 순간 그 장면으로 이동 |
| 관리 | 팀장: 코치 지정, 팀장 넘기기, 내보내기, 글·댓글 삭제, 팀 삭제 / 팀원: 팀 나가기 |
| 신고·차단 | 글·댓글 신고 → 팀장이 처리, 팀장이 쓴 글·댓글이면 운영자가 처리 (신고한 사람은 익명). 차단하면 그 사람의 글·댓글·알림이 나에게만 안 보여요 |
| 팀 한눈에 보기 | 팀장·코치용: 팀원별 최근 공유 영상·살펴볼 점·통증 기록(공유한 경우만)·과제 현황 (팀에 공유한 것만). 한 선수의 공유 영상 두 개 나란히 비교 |
| 기기 | 휴대폰·태블릿에서만 열려요. PC로 열면 QR 코드 안내 화면이 나와요 |
| 앱 설치 | 홈 화면에 추가하면 앱처럼 열려요 (PWA, https 배포 필요) |
| 휴대폰 알림 | 알림 화면에서 켜면 앱을 닫아도 새 댓글·새 과제를 알려 줘요 (웹 푸시, https 브라우저·홈 화면 앱만, 내용 없이 "새 댓글이 있어요"만) |
| 태블릿 | 화면이 넓으면 2열 목록, 가로 모드에서는 영상 왼쪽·지표 오른쪽 |

## 2. 폴더 구조

```
pitch-note/
├── backend/                 FastAPI 서버 + 영상 분석
│   ├── app/
│   │   ├── main.py          서버 시작점 (라우터 연결)
│   │   ├── routers/
│   │   │   ├── auth.py      회원가입 · 로그인
│   │   │   ├── account.py   내 계정 (닉네임·비밀번호 바꾸기, 탈퇴)
│   │   │   ├── analyses.py  내 투구 분석 (업로드 · 결과 · 비교 · 삭제)
│   │   │   ├── community.py 팀 · 게시글 · 댓글 · 좋아요
│   │   │   └── media.py     영상 · 장면 이미지 (권한 확인 후 전달)
│   │   ├── security.py      비밀번호 해시, 로그인 세션
│   │   ├── access.py        누가 무엇을 볼 수 있는지 규칙
│   │   ├── models.py        DB 테이블
│   │   ├── serializers.py   DB → 응답 모양
│   │   ├── worker.py        업로드 후 백그라운드 분석 순서
│   │   ├── pose.py          영상 → 관절 좌표 (MediaPipe)
│   │   ├── analysis.py      관절 좌표 → 핵심 순간 + 지표
│   │   ├── feedback.py      지표 변화 → 피드백 문장
│   │   ├── render.py        장면 이미지에 뼈대 그리기
│   │   └── demo_motion.py   데모·테스트용 가짜 투구 동작
│   ├── scripts/
│   │   ├── download_model.py   포즈 모델 내려받기 (처음 한 번)
│   │   └── seed_demo.py        데모 계정·기록·팀 만들기
│   └── tests/               자동 테스트 (pytest)
└── frontend/                React 화면 (Vite)
    ├── public/              PWA 파일 (manifest, 서비스 워커, 아이콘), offline.html(앱이 서버에 못 붙을 때)
    ├── capacitor.config.js  휴대폰 앱 설정 (5-1절)
    ├── android/ ios/        휴대폰 앱 프로젝트 (Capacitor 가 만든 것)
    └── src/
        ├── pages/           홈, 업로드, 분석 중, 결과, 비교, 로그인, 팀, 피드, 글쓰기, 게시글, 팀원
        ├── components/      DeviceGate(기기 확인), AnalysisViewer, PostCard, 공통 부품
        ├── auth.jsx         로그인 상태 관리
        ├── api.js           서버 통신 함수
        └── format.js        이름표, 숫자·날짜 형식
```

## 3. 준비물

- **Python 3.11 ~ 3.13**
- **Node.js 20.19 이상** (`node -v` 로 확인)
- 테스트할 **휴대폰이나 태블릿** (PC와 같은 와이파이)

## 4. 실행하기

### 명령 한 줄로 켜기 (추천)

VS Code 터미널(맨 위 폴더 `C:\SWS\pitch-note`)에서:

```powershell
npm run dev:api
```

- 백엔드(8000)와 화면(5173)이 같이 켜지고, 한 터미널에 `[api]`·`[web]` 이름표를 붙여 보여 줘요.
- **`Ctrl+C` 한 번**이면 둘 다 꺼져요. 한쪽이 오류로 꺼지면 다른 쪽도 같이 꺼요.
- 이미 다른 터미널에서 켜 둔 서버가 있으면 "포트가 이미 쓰이고 있어요" 라고 알려 주고 멈춰요.
- 파이썬은 프로젝트 옆 가상환경 `C:\SWS\penv` 를 자동으로 써요 (다른 곳이면 환경 변수 `PITCH_NOTE_PYTHON` 에 경로를 넣어요).
- 실행 도우미는 `tools/dev.mjs` (새 패키지 없이 Node 기본 기능만 써요). `npm run dev` 도 같은 일을 해요.

### VS Code 에서 한 번에 켜기 (단축키)

`C:\SWS\pitch-note` 폴더를 VS Code 로 열고 **`Ctrl+Shift+B`** 를 누르면 서버(8000)와 화면(5173)이 같이 켜져요.
터미널 패널에 두 창이 나란히 떠요. 끌 때는 터미널 오른쪽 위 휴지통 아이콘(또는 각 창에서 `Ctrl+C`).

| 하고 싶은 것 | 방법 | 설정 파일 |
|---|---|---|
| 서버 + 화면 한 번에 켜기 | `Ctrl+Shift+B` (또는 `Ctrl+Shift+P` → "Tasks: Run Build Task") | `.vscode/tasks.json` |
| 서버를 중단점 걸고 디버그 + 화면 | 왼쪽 '실행 및 디버그' → **야구 노트: 디버그로 전부 켜기** → `F5` | `.vscode/launch.json` |
| 백엔드 테스트 | `Ctrl+Shift+P` → "Tasks: Run Test Task" → 백엔드 테스트 (pytest) | `.vscode/tasks.json` |
| 화면 검사·빌드 | `Ctrl+Shift+P` → "Tasks: Run Task" → 화면 검사·빌드 (lint + build) | `.vscode/tasks.json` |

- 가상환경은 프로젝트 옆의 `C:\SWS\penv` 를 써요 (`.vscode/settings.json`). 다른 곳에 만들었다면 그 파일의 경로를 고쳐요.
- 이미 터미널에서 직접 켜 둔 서버가 있으면 먼저 꺼 주세요. 안 그러면 "Found another Vite dev process" 나 포트 사용 중 오류가 나요.
- 디버그 모드는 코드를 고쳐도 자동으로 다시 켜지지 않아요 (중단점을 위해 `--reload` 를 빼서). 평소엔 `Ctrl+Shift+B` 를 쓰세요.
- AI 코치 도우미를 쓰려면 Ollama 는 따로 켜 두세요 (윈도우 트레이의 Ollama 앱).

### 터미널 2개로 직접 켜기

터미널을 2개 열어서 하나는 서버, 하나는 화면을 띄워요.

### ① 서버 (backend)

```bash
cd backend

# 가상환경 만들기 (처음 한 번)
python -m penv .penv
# Windows
.penv\Scripts\activate
# Mac / Linux
source .penv/bin/activate

pip install -r requirements.txt
python scripts/download_model.py      # 포즈 모델(약 9MB) 내려받기, 처음 한 번
python scripts/seed_demo.py           # (선택) 데모 데이터 만들기

uvicorn app.main:app --reload
```

API 문서(직접 눌러 보며 테스트 가능): http://localhost:8000/docs

### ② 화면 (frontend)

```bash
cd frontend
npm install        # 처음 한 번
npm run dev
```

실행하면 이런 주소가 나와요.

```
  ➜  Local:   http://localhost:5173/
  ➜  Network: http://192.168.0.5:5173/     ← 휴대폰·태블릿에서 이 주소로 열기
```

- **휴대폰·태블릿**: 같은 와이파이에 연결하고 `Network` 주소를 열면 돼요.
- **PC 브라우저**: "휴대폰·태블릿 전용" 안내와 QR 코드가 나와요.
  - 개발 중에는 안내 화면 아래 **"개발용: 이 PC에서 계속 보기"** 를 누르면 PC에서도 볼 수 있어요.
  - 또는 크롬 개발자 도구(F12) → 기기 모드(Ctrl+Shift+M)에서 iPhone·iPad 를 고르면 그대로 열려요.
  - 빌드한 앱(`npm run build`)에는 이 개발용 버튼이 없어요.
- Windows 에서 휴대폰 접속이 안 되면, 방화벽이 5173 포트를 막고 있는지 확인해 주세요.
- 코드 검사: `npm run lint` (ESLint — 안 쓰는 변수, Hook 규칙 등을 찾아 줘요. 설정은 `frontend/eslint.config.js`)

### 데모 계정 (seed_demo.py 를 실행했다면)

| 계정 | 비밀번호 | 역할 |
|---|---|---|
| `ace01` (에이스) | `pitch1234` | 선수: 분석 기록 2개, 팀에 영상 공유 |
| `coach01` (김코치) | `pitch1234` | 데모 팀 팀장, 장면 댓글 작성 |

데모 팀 초대 코드: **`DEMO24`** — 새 계정을 만들어 이 코드로 참여해 볼 수도 있어요.

### DB 표 모양이 바뀌었다면 (models.py 변경 → Alembic 마이그레이션)

서버가 켜질 때 `backend/migrations/versions/` 의 마이그레이션을 **자동으로 적용**해요 (`app/db.py` 의 `init_db`).
기존 기록은 그대로 남아요. `backend/data` 를 지우지 않아도 돼요.
- Alembic 을 들이기 전에 만든 DB 는 처음 켤 때 빠진 표·칸을 채우고 "최신"으로 표시해요.
- models.py 를 바꿀 때는 마이그레이션 파일도 같이 만들어요: backend 폴더에서 `alembic revision --autogenerate -m "add something"`
  → 자세한 방법과 주의점은 [`backend/migrations/README.md`](backend/migrations/README.md).
- Alembic 은 새 패키지예요. 처음 한 번 `pip install -r requirements.txt` 를 다시 해 주세요.

**데이터 점검·백업**: `python scripts/check_data.py` 로 파일이 없어진 기록·주인 없는 파일을 찾아요.
`--backup` 을 붙이면 `backend/backups/날짜_시각/` 에 DB·영상·사진을 복사해요 (서버가 켜져 있어도 돼요).
분석 방식이 바뀐 뒤 예전 기록을 새 기준으로 보려면 `python scripts/reanalyze.py 기록번호` (또는 `--all`).

`backend/data` 를 지울 때는 **꼭 서버(uvicorn)를 먼저 끄세요.** Windows 는 쓰는 중인 DB 파일을 못 지워서,
켠 채로 지우면 DB(기록)는 남고 영상·장면 사진만 지워져요. 그러면 결과·비교 화면에 사진이 안 나와요
(화면에는 "사진 파일이 지워졌어요" 라고 안내해요).

### 설정 파일 (.env) 과 배포 스위치

서버 설정은 `backend/.env` 에 적어요. 예시 파일을 복사해서 쓰면 돼요.

```powershell
cd backend
Copy-Item .env.example .env      # 그다음 .env 를 열어 값을 고쳐요
```

| 이름 | 뜻 |
|---|---|
| `PITCH_NOTE_DEPLOY` | `1` 이면 배포 모드: API 설명서(`/docs`) 숨기기 + 로그인 쿠키는 https 에서만 |
| `PITCH_NOTE_SECURE_COOKIE` | `1` 이면 로그인 쿠키를 https 에서만 보내요 (배포 모드면 자동) |
| `PITCH_NOTE_FRONTEND_ORIGINS` | 화면을 다른 주소에서 열 때 허용할 주소 (쉼표로 여러 개) |
| `PITCH_NOTE_DATA_DIR` | 영상·DB 저장 폴더 (비우면 `backend/data`) |
| `PITCH_NOTE_OPERATOR_NAME` · `_CONTACT` | 운영자(개인정보 보호책임자) 이름·연락처. 개인정보 처리방침 화면에 나와요 (비우면 '준비 중') |
| `PITCH_NOTE_ADMINS` | 운영자 회원 번호 (쉼표로 여러 개, '내 계정' 화면 위에 나와요. 아이디는 남이 먼저 가입할 수 있어서 번호로 정해요). 팀장이 쓴 글·댓글의 신고를 '내 계정 → 운영자' 화면에서 처리해요 |
| `PITCH_NOTE_VAPID_PUBLIC_KEY` · `_PRIVATE_KEY` | 휴대폰 알림(웹 푸시) 열쇠. `python scripts/make_vapid_keys.py` 가 만들어 줘요 (비우면 알림 꺼짐) |
| `PITCH_NOTE_VAPID_SUBJECT` | 알림 서비스가 연락할 주소 (예: `mailto:me@example.com`) |

- `.env` 는 `.gitignore` 에 들어 있어 GitHub 에 올라가지 않아요. 비밀값은 `.env.example` 이 아니라 `.env` 에만 적어요.
- 서버 회사 설정 화면에서 넣은 환경 변수가 `.env` 보다 먼저 적용돼요.
- 지금 설정은 `http://localhost:8000/api/health` 에서 `deploy` 값으로 확인할 수 있어요.

### AI 코치 도우미 (Ollama)

수업 13~16강의 RAG 챗봇을 앱에 맞춘 기능이에요. 결과 화면·팀 게시글 아래 "AI 코치 도우미에게 물어보기", 홈의 "AI 코치 도우미".

```powershell
# 처음 한 번: Ollama 설치(https://ollama.com) 후 모델 두 개 내려받기
ollama pull exaone3.5:7.8b     # 답을 쓰는 모델 (한국어)
ollama pull bge-m3             # 문장을 숫자로 바꾸는 모델 (임베딩)
```

- Ollama 가 켜져 있으면 서버가 알아서 써요 (`http://localhost:11434`). 모델은 `.env` 의 `PITCH_NOTE_OLLAMA_*` 로 바꿔요.
- 흐름: 질문 → `backend/knowledge/*.md` 에서 비슷한 조각 3개 찾기(임베딩·코사인 유사도) → 기록 요약과 함께 AI 에게 → 답
- 처음 질문은 문서 임베딩(약 30초)과 모델 불러오기 때문에 1분쯤 걸려요. 그다음은 10~20초.
  임베딩은 `backend/data/ai/` 에 캐시해서, 문서를 고치면 바뀐 조각만 다시 해요.
- 약속: 정답 폼·운동 처방·진단·평가 말은 하지 않아요. 통증 이야기가 나오면 코드가 안전 안내를 꼭 붙여요.
- 대화는 저장하지 않아요. 팀원이 공유된 기록을 물을 때는 그 선수의 다른 기록 정보를 AI 에게 넘기지 않아요.
- 작은 모델(7~8B)이라 가끔 문서와 다르게 말할 수 있어요. 그래서 '근거로 쓴 앱 자료'를 답 아래에 같이 보여 줘요.
- `exaone3.5` 는 비상업 연구용 라이선스예요. 유료 서비스로 열 때는 `qwen2.5:7b-instruct-q4_K_M` 등으로 바꾸거나 라이선스를 확인하세요.

### 서버 하나로 실행하고 싶다면

```bash
cd frontend && npm run build      # frontend/dist 폴더가 생겨요
cd ../backend && uvicorn app.main:app --host 0.0.0.0
```

이제 `http://PC주소:8000` 하나로 화면과 API를 같이 써요.

## 5. 홈 화면에 앱으로 설치하기 (PWA)

홈 화면 설치와 오프라인 화면 저장(서비스 워커)은 브라우저 보안 규칙상 **https 주소**에서만 켜져요.
같은 와이파이의 `http://192.168...` 주소에서는 앱은 잘 동작하지만 "홈 화면에 추가"가 앱처럼 열리지는 않아요.

- 실제 배포: https 를 지원하는 곳(예: Render, Fly.io, 직접 서버 + Let's Encrypt)에 올리고,
  `.env` 에 `PITCH_NOTE_DEPLOY=1` 을 켜 주세요 (API 설명서 숨기기 + 로그인 쿠키는 https 에서만).
- 잠깐 테스트: 아래 "밖에서(5G·LTE) 휴대폰으로 보기"처럼 터널로 https 주소를 받아 볼 수 있어요.

### 밖에서(5G·LTE) 휴대폰으로 보기 — cloudflared 임시 터널

같은 와이파이가 아니어도, 내 PC 서버를 `https://○○.trycloudflare.com` 주소로 잠시 열어 휴대폰 크롬에서 볼 수 있어요.
가입·설정 없이 되는 '임시 터널'이라 **켤 때마다 주소가 바뀌어요.**

```powershell
# 처음 한 번: 설치 (Cloudflare 공식 배포)
winget install --id Cloudflare.cloudflared

# ① 화면 만들기 (frontend 를 고쳤을 때마다)
cd C:\SWS\pitch-note\frontend
npm run build

# ② 서버 켜기 (backend 폴더에서, 8000번) — frontend/dist 화면도 같이 보내 줘요
cd C:\SWS\pitch-note\backend
uvicorn app.main:app --reload

# ③ 새 터미널에서 터널 켜기 → 출력에 나오는 https://....trycloudflare.com 주소를 휴대폰에서 열기
cloudflared tunnel --no-autoupdate --url http://127.0.0.1:8000
```

- PC 브라우저로 그 주소를 열면 QR 코드 화면이 나와요. 휴대폰 카메라로 찍으면 바로 열려요.
- `npm run dev`(5173번)가 아니라 **8000번**에 연결해요. 그래서 화면을 고쳤으면 ①을 다시 해야 휴대폰에 반영돼요.
- 터널을 켜 둔 동안은 주소를 아는 사람 누구나 로그인 화면까지 들어올 수 있어요. 확인이 끝나면 ③ 터미널에서 `Ctrl+C` 로 꺼 주세요.
  데모 계정(`pitch1234`)과 다른 비밀번호를 내 계정에 쓰세요.
- https 라서 "앱 설치"(PWA)도 시험해 볼 수 있어요. 주소가 바뀌면 설치한 앱도 다시 설치해야 해요.
- **진짜 사용자 IP 받기**: 초대 코드를 너무 여러 번 틀리면 그 IP 를 잠시 막는데, 앞단 프록시(터널·Render 등)가
  있으면 서버에는 프록시 주소만 보여요. 프록시가 알려 주는 진짜 IP(`X-Forwarded-For`)를 믿게 해 주세요.
  - cloudflared 처럼 **같은 PC**에서 돌리는 프록시: 따로 할 일 없어요 (uvicorn 이 127.0.0.1 은 기본으로 믿어요).
  - Render·Fly.io 처럼 **다른 곳**의 프록시: `uvicorn app.main:app --host 0.0.0.0 --forwarded-allow-ips="*"`
    (밖에서 서버에 바로 접속할 수 없고 프록시를 거쳐야만 들어오는 곳에서만 `*` 를 쓰세요.)
  - 설정을 안 해도 위험하진 않아요. 프록시 주소(내부 주소)는 IP 제한에서 빼고, 사람별 제한만 걸어요.
- 설치 방법: 아이폰은 Safari 공유 버튼 → "홈 화면에 추가", 안드로이드는 크롬 메뉴 → "앱 설치".

## 5-1. 휴대폰 앱으로 만들기 (안드로이드·iOS, Capacitor)

`frontend/android`, `frontend/ios` 는 [Capacitor](https://capacitorjs.com) 로 만든 앱 프로젝트예요.
앱은 **서버 주소를 여는 껍데기**예요. 켜면 `PITCH_NOTE_APP_URL` 의 웹앱을 그대로 열어요 (`frontend/capacitor.config.js`).

- 화면과 서버가 같은 주소라서 로그인 쿠키가 그대로 동작해요. 화면을 고치면 서버만 새로 올리면 돼요 (앱 업데이트 필요 없음).
- 그래서 **먼저 https 서버가 있어야 해요** (5절). cloudflared 임시 터널은 켤 때마다 주소가 바뀌어서 앱용으로는 안 맞아요.
- 서버에 연결하지 못하면 앱 안의 안내 화면(`public/offline.html`)이 나와요.
- 앱 안에서는 CSV 내려받기 대신 "휴대폰 브라우저에서 받아 주세요" 안내가 나와요 (앱 화면은 파일 내려받기를 못 해요).
- 아이콘·시작 화면은 `backend` 폴더에서 `python scripts/make_icons.py` 로 다시 만들어요 (웹 아이콘과 같은 야구공).

### 안드로이드

[Android Studio](https://developer.android.com/studio) 설치 (자바도 같이 깔려요) 후

```powershell
cd C:\SWS\pitch-note\frontend
$env:PITCH_NOTE_APP_URL = "https://내-서버-주소"
npm run app:sync       # 화면 빌드 + 앱 프로젝트에 넣기
npm run app:android    # Android Studio 가 열려요 → ▶ Run (휴대폰을 USB 로 연결)
```

- 스토어용: Android Studio 메뉴 **Build → Generate Signed App Bundle** → `.aab` 를 [Play Console](https://play.google.com/console) 에 올려요.
  이때 만드는 **서명 키(.jks)와 비밀번호는 잃어버리면 앱을 다시는 업데이트할 수 없어요.** git 에 올리지 말고 따로 보관하세요.
- 버전 올리기: `android/app/build.gradle` 의 `versionCode`(숫자, 올릴 때마다 +1)·`versionName`.

### iOS (아이폰·아이패드)

iOS 앱은 **Mac + Xcode** 에서만 만들 수 있어요 (Apple 규칙). 스토어에 올리려면 Apple Developer 가입(연 99달러)이 필요해요.

```bash
# Mac 터미널에서
cd pitch-note/frontend
npm ci
export PITCH_NOTE_APP_URL="https://내-서버-주소"
npm run app:sync       # Windows 에서 나던 symlink 오류는 Mac 에서는 안 나요
npm run app:ios        # Xcode 가 열려요 → Signing & Capabilities 에서 Team 고르기 → ▶ Run
```

- 스토어용: Xcode **Product → Archive** → Distribute App → App Store Connect.
- 카메라·마이크·사진 보관함 허락을 받을 때 보이는 문장은 `ios/App/App/Info.plist` 에 있어요.

### 스토어에 올리기 전에 알아 둘 점
- 개인정보 처리방침(`/privacy`)에 **운영자 연락처**를 채워야 해요. 두 스토어 모두 처리방침 주소를 요구해요.
- 만 14세 미만 회원 처리(가입 제한 또는 보호자 동의)를 먼저 정해야 해요.
- 애플은 '웹사이트를 그대로 감싼 앱'을 거절할 수 있어요 (App Store 심사 지침 4.2). 거절되면 PWA(5절)로 써도 기능은 같아요.
- 앱 고유 이름 `com.baseballnote.app`(`capacitor.config.js` 의 `appId`)은 스토어에 한 번 올리면 못 바꿔요.

## 6. 테스트

```bash
cd backend
pytest
```

실제 영상과 모델 없이도 돌아가요 (가짜 투구 동작 사용). 확인하는 것:

- 분석: 핵심 순간 찾기, 지표 계산, 피드백 문장
- 계정: 회원가입(동의 필수)·로그인·로그아웃, 입력 검사, 닉네임·비밀번호 바꾸기(다른 기기 로그아웃), 탈퇴 시 내 것만 모두 지우기 (`test_account.py`)
- 개인 정보: 다른 사람의 기록·영상·장면 이미지에 접근 못 함
- 커뮤니티: 팀 만들기·초대 코드 참여, 영상 공유, 장면 댓글, 좋아요, 팀 밖 사람 차단,
  역할 지정, 팀장 삭제 권한, 초대 코드 바꾸기, 팀 나가기, 팀 삭제
- DB 규칙: 없는 팀에 글쓰기·정해지지 않은 값 막기 (`test_db_rules.py`), 설정 파일 읽기 (`test_config.py`)
- 마이그레이션: 마이그레이션을 다 적용한 모양 = models.py 모양, 예전 DB 자동 맞추기 (`test_migrations.py`)
- 신고·차단: 팀장만 신고를 보고 처리, 신고한 사람 익명, 차단은 나에게만 숨기기 (`test_safety.py`)
- 투구 수: 직접 적은 수 > 영상 > 모름, 요약 숫자, 내 것만 (`test_workload.py`)
- 팀 한눈에 보기: 팀장·코치만, 이 팀에 공유한 기록만 (`test_overview.py`), 메모·컨디션 고치기 (`test_edit_analysis.py`)
- 내 기록 검색·CSV 내려받기, 남의 기록은 안 나오는지 (`test_search_export.py`)

화면 코드는 `cd frontend` → `npm run lint` (ESLint) 와 `npm run build` 로 확인해요.

### 자동 검사 (GitHub Actions)

PR 을 열거나 `main` 에 합칠 때마다 GitHub 서버가 위 확인을 대신 돌려요 (`.github/workflows/ci.yml`).

| 검사 이름 | 하는 일 |
|---|---|
| 백엔드 테스트 (pytest) | 리눅스 + 파이썬 3.14 에서 `pip install -r requirements.txt` → `pytest` |
| 화면 검사·빌드 (lint + build) | Node 24 에서 `npm ci` → `npm run lint` → `npm run build` |

- 결과는 PR 화면 아래(초록 체크 / 빨간 X)와 저장소의 **Actions** 탭에서 봐요. 실패하면 그 줄을 눌러 어느 단계에서 왜 실패했는지 볼 수 있어요.
- 브랜치 보호(Settings → Branches)에서 **Require status checks to pass** 를 켜고 위 두 검사 이름을 고르면, 검사에 실패한 PR 은 합칠 수 없어요.
- 모델 파일·Ollama·실제 영상 없이 돌아가요. 새 패키지를 추가하면 `requirements.txt`·`package-lock.json` 에 꼭 들어가 있어야 CI 도 설치할 수 있어요.

DB 표가 어떻게 이어져 있는지는 [docs/ERD.md](docs/ERD.md) 그림을 보세요.

## 7. 분석 원리

1. **관절 인식**: MediaPipe Pose Landmarker 가 프레임마다 몸의 33개 지점을 찾아요.
2. **다듬기**: 못 찾은 프레임은 앞뒤 값으로 채우고, 이동 평균으로 떨림을 줄여요.
3. **핵심 순간 찾기**

| 순간 | 찾는 방법 |
|---|---|
| 다리 들기 | 릴리스 전, 앞다리 무릎이 가장 높은 프레임 |
| 발 착지 | 다리 들기 이후 앞발목이 바닥 높이로 내려와 거의 멈춘 첫 프레임 |
| 팔 최대 젖힘 | 발 착지~릴리스 사이, 손목이 팔꿈치보다 가장 뒤에 있는 프레임 (측면 영상 근사) |
| 릴리스 | 손목 속도가 가장 빠른 순간 직후, 손목이 어깨보다 앞으로 나온 첫 프레임 |

4. **지표 계산**

| 지표 | 기준 순간 | 계산 |
|---|---|---|
| 보폭 (키 대비 %) | 발 착지 | 두 발목 사이 가로 거리 ÷ 키(준비 자세에서 추정) |
| 상·하체 분리 각도 (°) | 발 착지 | 위에서 봤을 때 골반 선과 어깨 선 사이 각도 (MediaPipe 3D 추정치) |
| 몸통 앞 기울기 (°) | 릴리스 | 골반 중심→어깨 중심 선이 수직에서 앞으로 기운 각도 |
| 팔 각도 (지면 기준, °) | 릴리스 | 포수 쪽에서 본 어깨→공 선과 지면의 각도 (MLB Statcast arm angle 과 같은 정의). 옆 영상에서 잰 팔 높이를 3D 마네킹 환산표로 바꾼 **추정치** |

4-1. **투구폼**: 지면 기준 팔 각도로 나눠요 — 45° 이상 오버핸드, 20~45° 쓰리쿼터, 0~20° 사이드암, 0° 미만 언더핸드.
   업로드할 때 직접 고를 수도 있어요 (그러면 고른 값을 쓰고, 자동 판별은 참고로 보여 줘요).

5. **피드백**: 같은 사람이 같은 손으로 던진 가장 최근 기록(같은 투구폼 → 같은 구종 우선)과 비교해요.
   기준값(보폭 3%, 분리 5°, 기울기 4°, 팔 각도 5°) 이상 차이 나면 알려 줘요. '추정' 지표(상·하체 분리, 팔 각도)는
   오차가 커서 "달라졌어요" 대신 "살펴볼 점"으로 알려요. 컨디션(투구 수·피로·통증)이 다르면 그것도 함께 알려요.

### 타격 분석 (`app/batting.py`)

타자 앞쪽 측면(타자의 배가 보이는 쪽, 홈플레이트 너머)에서 찍은 영상을 기준으로 해요.
MediaPipe 는 **배트와 공을 찾지 못해서**, 컨택은 '두 손이 가장 빠른 순간'으로 추정해요.

| 순간 | 찾는 방법 |
|---|---|
| 로드 | 앞발 착지 전, 두 손이 가장 뒤(포수 쪽)로 간 프레임 |
| 앞발 착지 | 앞발을 내디딘 뒤 땅 높이에서 거의 멈춘 첫 프레임 |
| 컨택 (추정) | 앞발 착지 뒤 0.4초 안에서 두 손이 가장 빠른 프레임 |
| 팔로스루 | 컨택 뒤 손이 앞어깨보다 높이 올라간 첫 프레임 |

| 지표 | 기준 순간 | 계산 |
|---|---|---|
| 보폭 (키 대비 %) | 앞발 착지 | 두 발목 사이 거리 ÷ 키 |
| 머리 이동 (키 대비 %) | 컨택 | 준비 자세 → 컨택 동안 코가 투수 쪽으로 나간 거리 ÷ 키 (뒤로 가면 음수) |
| 손 속도 (키/초) | 컨택 | 두 손의 빠르기. 1.0 = 1초에 내 키만큼. **배트 속도가 아니에요** |
| 상·하체 분리 (°) | 앞발 착지 | 골반 선과 어깨 선 사이 각도 (3D 추정치) |

정확도는 3D 마네킹 스윙(`app/swing_mannequin.py`, `tests/test_batting.py`)으로 확인해요.

### 분석 신뢰도 (`app/reliability.py`)

투구·타격 모두, 결과 맨 위에 **분석 신뢰도(높음·보통·낮음)** 와 그 이유를 보여 줘요. 100점에서 시작해
사람을 못 찾은 프레임, 잘 안 보이는 관절, 30fps, 너무 작게 찍힘, 화면 밖으로 나감, 또렷하지 않은 순간 등을 빼요.
폼 점수가 아니라 '이번 영상으로 잰 숫자를 믿어도 되는지'예요. 낮음인 기록은 지표 흐름에서 기본으로 빠져요.

### 알고 있어야 할 한계

- 영상 한 개(2D)로 추정한 값이에요. 연구실 모션캡처만큼 정확하지 않아요.
- **같은 위치, 같은 각도, 같은 거리**에서 찍은 영상끼리 비교해야 의미가 있어요.
- 일반 30fps 영상은 팔 동작이 한두 프레임에 지나가요. **슬로모션(120fps 이상)** 으로 찍으면 더 정확해요.
- 아이폰 HEVC(MOV) 영상은 분석은 되지만 안드로이드·크롬에서 재생이 안 될 수 있어요.
  아이폰 설정 > 카메라 > 포맷 > "높은 호환성"으로 찍으면 어디서든 재생돼요.

## 8. 개인 정보와 안전

- 팀은 **비공개**예요. 초대 코드를 아는 사람만 들어올 수 있고, 팀 밖 사람에게는 팀이 있는지조차 보이지 않아요.
- 초대 코드가 밖으로 새면 팀장이 **새 코드로 바꿀 수** 있어요 (예전 코드는 바로 못 써요).
- 팀에 공유한 영상은 그 팀원만 볼 수 있고, 공유한 사람의 **다른 기록은 보이지 않아요**.
- 팀을 나가거나 내보내지면 그 사람이 팀에 올린 글도 함께 지워져요.
- 분석 기록을 삭제하면 팀 게시글에서도 영상이 사라지고 글만 남아요.
- 공유한 영상의 **컨디션(투구 수·피로·통증)과 메모** 는 공유할 때 '컨디션·메모도 같이 보여 주기'를 고른 경우에만 팀원·코치·AI 에게 보여요.
- 같은 팀 안에서는 **같은 닉네임을 쓸 수 없어요** (코치 이름 흉내 막기).
- 원본 영상은 **90일 뒤 자동으로 지워요**. 탈퇴하면 신고 기록에 복사된 내 글 내용도 지워요.
- 팀장은 다른 팀원에게 **팀장을 넘길** 수 있어요 (나는 코치가 돼요). 팀원이 있는 팀의 팀장은 넘긴 다음에 탈퇴할 수 있어요.
- 개인정보 처리방침은 앱의 `/privacy` 화면에 **초안**이 있어요. 실제 서비스로 열기 전에 `.env` 에 운영자 이름·연락처를 넣고 전문가 검토를 받아 주세요.
- **만 14세 미만은 가입할 수 없어요** (가입할 때 '만 14세 이상이에요' 확인).
- 팀장이 쓴 글·댓글의 신고는 팀장이 아니라 **운영자**(`PITCH_NOTE_ADMINS`)에게 가요.
- 투구 수 기록은 나만 봐요. 내가 팀마다 '코치에게 보여 주기'를 켠 경우에만 그 팀 팀장·코치가 요약 숫자를 봐요.
- 휴대폰 알림은 구글·애플·모질라 알림 서비스를 거쳐요. 그래서 댓글 내용 없이 "새 댓글이 있어요"만 보내고, 서버는 알려진 알림 서비스 주소로만 보내요.

## 9. API 목록

| 메서드 | 주소 | 설명 |
|---|---|---|
| POST | `/api/auth/signup` · `/login` · `/logout` | 회원가입 · 로그인 · 로그아웃 |
| GET | `/api/auth/me` | 지금 로그인한 사람 |
| GET | `/api/account` | 내 계정 정보 + 탈퇴 때 지워질 개수, 팀장을 넘겨야 하는 팀 |
| PATCH | `/api/account/nickname` | 닉네임 바꾸기 |
| POST | `/api/account/password` | 비밀번호 바꾸기 (지금 비밀번호 확인, 다른 기기 로그아웃) |
| POST | `/api/account/delete` | 회원 탈퇴 (비밀번호 확인, 기록·영상·글 모두 삭제, 되돌릴 수 없음) |
| GET | `/api/site` | 운영자 이름·연락처 (로그인 없이, 개인정보 처리방침 화면) |
| POST | `/api/analyses` | 영상 업로드 (form: `video`, `hand` R/L, `pitch_type`, `memo`, `recorded_on` 촬영한 날, `trim_start`·`trim_end` 분석할 구간(초)) → 분석 시작 |
| GET | `/api/analyses` | 내 기록 목록 (`?status=done`, `?kind=pitch`·`bat`, `?q=검색어` 메모·구종에서 찾기) |
| GET | `/api/analyses/export.csv` | 내 완료 기록을 CSV 로 내려받기 (`?kind=pitch`·`bat`, 엑셀에서 한글이 안 깨지게 BOM 포함) |
| GET / PATCH / DELETE | `/api/analyses/{id}` | 내 기록 하나 보기 / 메모·컨디션 고치기(`memo`, `pitch_count`, `fatigue`, `pain`, `recorded_on`) / 삭제 |
| GET | `/api/workload` | 최근 28일 하루 투구 수 + 요약 (내 것만) + 팀마다 코치에게 보여 주는지(`shares`) |
| PUT | `/api/workload/share/{group_id}` | 이 팀 팀장·코치에게 투구 수 요약 보여 주기 켜기·끄기 (`share`) |
| PUT / DELETE | `/api/workload/{YYYY-MM-DD}` | 그날 던진 공 적기(`pitches`, 0 = 쉰 날) / 지우기 |
| GET | `/api/compare?before=1&after=2` | 내 기록 두 개 비교 |
| GET / POST | `/api/groups` | 내 팀 목록 / 팀 만들기 |
| POST | `/api/groups/join` | 초대 코드로 참여 |
| GET / DELETE | `/api/groups/{id}` | 팀 정보·팀원 / 팀 삭제(팀장) |
| POST | `/api/groups/{id}/invite-code` | 초대 코드 새로 바꾸기(팀장) |
| PATCH / DELETE | `/api/groups/{id}/members/{user_id}` | 역할 바꾸기(팀장) / 내보내기·나가기 |
| POST | `/api/groups/{id}/owner` | 팀장 넘기기 (팀장, `{"user_id": 3}`) |
| GET / POST | `/api/groups/{id}/posts` | 팀 피드 (`?before_id=` 로 이전 글) / 글쓰기 (`share_condition` 컨디션도 보여 주기, 기본 false) |
| GET / DELETE | `/api/posts/{id}` | 게시글 + 댓글 / 삭제 |
| POST | `/api/posts/{id}/like` | 좋아요 누르기·취소 |
| POST | `/api/posts/{id}/comments` | 댓글 (`moment` 로 장면 지정 가능) |
| DELETE | `/api/comments/{id}` | 댓글 삭제 |
| POST | `/api/posts/{id}/report` · `/api/comments/{id}/report` | 신고 (`reason`: spam·abuse·privacy·other, `detail`) |
| GET | `/api/groups/{id}/reports` | 신고 목록 (팀장, `?status=open`·`done`, 신고한 사람은 안 나와요) |
| GET | `/api/admin/reports` | 운영자용 신고 목록 (팀장이 쓴 글·댓글, 모든 팀, `?status=open`·`done`) |
| POST | `/api/reports/{id}/resolve` | 신고 처리 (팀장, 팀장 글의 신고는 운영자, `action`: dismiss 문제없음 / remove 내용 삭제) |
| GET / POST | `/api/blocks` | 내가 차단한 사람 / 차단하기 (`user_id`, 같은 팀 사람만) |
| DELETE | `/api/blocks/{user_id}` | 차단 풀기 |
| GET | `/api/groups/{id}/overview` | 팀 한눈에 보기 (팀장·코치, 이 팀에 공유한 기록·과제만, 선수가 허락한 경우 투구 수 요약) |
| GET | `/api/groups/{id}/members/{user_id}/shared` | 한 선수가 이 팀에 공유한 영상 목록 (팀장·코치 또는 본인) |
| GET | `/api/groups/{id}/compare?before=글&after=글` | 공유 글 두 개의 영상 비교 (같은 선수·같은 종류, 팀장·코치 또는 본인) |
| GET | `/media/frames/{name}` · `/media/videos/{name}` | 장면 이미지 · 영상 (권한 확인) |
| GET / POST | `/api/groups/{id}/assignments` | 팀 과제 보기(코치: 전체 현황, 팀원: 내 것) / 과제 내기(팀장·코치) |
| DELETE | `/api/groups/{id}/assignments/{batch}` | 한 번에 낸 과제 지우기 (팀장·코치) |
| GET | `/api/assignments/mine` | 내가 받은 과제 (모든 팀) |
| POST | `/api/assignments/{id}/done` · `/undo` | 했어요 표시 / 되돌리기 (받은 사람만) |
| POST | `/api/assignments/{id}/submit` | 영상으로 제출 (`analysis_id`, `note`, `share_condition`) → 팀에 글로 공유 + 했어요 |
| GET / POST | `/api/notifications` · `/api/notifications/read` | 새 댓글·새 과제 알림 / 모두 읽음 |
| GET / POST | `/api/notifications/push` | 휴대폰 알림을 쓸 수 있는지·공개 열쇠 / 이 기기 알림 켜기 (브라우저 구독 정보) |
| POST | `/api/notifications/push/remove` | 이 기기 알림 끄기 (`endpoint`) |
| GET | `/api/ai/status` | AI(Ollama)가 준비됐는지, 모델 이름 |
| POST | `/api/ai/chat` | AI 에게 묻기 (`question`, `analysis_id` 선택, `history` 최근 대화) → 답·근거·안전 안내·먼저 볼 점 |

## 10. 다음 단계 아이디어

- 실제 투구 영상으로 분석 정확도 확인·보정
- 개인정보 처리방침 전문가 검토 (백업 보관 기간, 통증 같은 민감정보 별도 동의 여부)
- 휴대폰 앱(Capacitor) 안에서도 알림 받기 (지금 웹 푸시는 https 브라우저·홈 화면 앱만)
- https 배포 후 앱 스토어 등록 (5-1절)
