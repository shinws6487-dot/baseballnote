# DB 마이그레이션 (Alembic)

`models.py` 의 표 모양을 바꿀 때, 이미 쓰고 있는 DB(`backend/data/pitch_note.db`)도
**기록을 지우지 않고** 같은 모양으로 바꿔 주는 도구예요.

## 서버가 켜질 때 자동으로 하는 일 (`app/db.py` 의 `init_db`)
- DB 에 "몇 번째 마이그레이션까지 했는지"(`alembic_version` 표)가 있으면 → 그 뒤 파일만 실행 (`upgrade head`)
- 없으면 (새 DB, 또는 Alembic 전에 만든 DB) → 지금 `models.py` 모양으로 만들고 "최신"이라고 적어요 (`stamp head`)

## models.py 를 바꿨을 때 (backend 폴더에서)
```powershell
C:\SWS\penv\Scripts\activate
alembic revision --autogenerate -m "add weather to analysis"
```
1. `migrations/versions/` 에 새 파일이 생겨요. **꼭 열어서 확인**해 주세요 (자동으로 만든 거라 틀릴 수 있어요).
   - 칸 이름 바꾸기는 '지우고 새로 만들기'로 잘못 잡힐 수 있어요 → `op.alter_column(..., new_column_name=...)` 로 고쳐요.
   - 이미 기록이 있는 표에 **필수 칸**을 넣을 때는 `server_default=` 로 기존 기록에 넣을 값을 정해요.
   - CHECK 규칙 바꾸기는 자동으로 안 잡혀요 → 직접 써 줘요.
2. 서버를 다시 켜면 자동으로 적용돼요. 직접 하려면 `alembic upgrade head`.
3. `pytest` 를 돌려요. `tests/test_migrations.py` 가 "마이그레이션을 다 적용한 모양 = models.py 모양"인지 확인해요.

## 자주 쓰는 명령
| 명령 | 하는 일 |
|---|---|
| `alembic current` | 지금 DB 가 몇 번째까지 했는지 |
| `alembic history` | 마이그레이션 목록 |
| `alembic upgrade head` | 최신까지 적용 |
| `alembic downgrade -1` | 하나 되돌리기 (되돌리기 전에 `python scripts/check_data.py --backup` 으로 백업!) |

## 주의
- 마이그레이션 설명(`-m`)과 파일 맨 첫 줄은 **영어**로 써 주세요. Alembic 이 Windows 콘솔에 출력할 때 한글이 깨져요 (파일 안의 다른 주석은 한글 괜찮아요).
- `alembic.ini` 에는 **한글을 쓰지 마세요.** Windows 에서 Alembic 이 이 파일을 cp949 로 읽어서 한글이 있으면 모든 명령이 실패해요.
- SQLite 는 칸 지우기·이름 바꾸기를 바로 못 해서 `env.py` 의 `render_as_batch=True` 가 '새 표로 옮겨 담기'로 바꿔 줘요.
