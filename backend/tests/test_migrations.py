"""Alembic 마이그레이션 테스트.

가장 중요한 것: '마이그레이션 파일을 처음부터 끝까지 적용한 DB 모양 = models.py 모양'.
models.py 를 바꾸고 마이그레이션 파일을 안 만들면 test_migrations_match_models 가 실패해요.
→ backend 폴더에서  alembic revision --autogenerate -m "설명"  (migrations/README.md)
"""
import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlmodel import SQLModel

from app import db as app_db
from app import models  # noqa: F401


def _engine(tmp_path, name="m.db"):
    return create_engine(f"sqlite:///{tmp_path / name}")


def _head() -> str:
    return ScriptDirectory.from_config(app_db.alembic_config()).get_current_head()


def _version(engine) -> str | None:
    with engine.connect() as conn:
        return MigrationContext.configure(conn).get_current_revision()


def test_migrations_match_models(tmp_path):
    engine = _engine(tmp_path)
    with engine.begin() as conn:
        command.upgrade(app_db.alembic_config(conn), "head")
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), SQLModel.metadata)
    assert diff == [], (
        "models.py 와 마이그레이션 결과가 달라요. backend 폴더에서 "
        "alembic revision --autogenerate -m \"설명\" 으로 마이그레이션 파일을 만들어 주세요.\n" + repr(diff)
    )
    assert _version(engine) == _head()


def test_check_rules_come_with_migrations(tmp_path):
    """CHECK 규칙(정해진 값만)도 마이그레이션으로 만든 DB 에 들어 있어요."""
    engine = _engine(tmp_path)
    with engine.begin() as conn:
        command.upgrade(app_db.alembic_config(conn), "head")
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(text("INSERT INTO \"group\" (name, kind, description, invite_code, owner_id, created_at) "
                              "VALUES ('x', 'stadium', '', 'ABCDEF', 1, '2026-01-01')"))


def test_init_db_stamps_old_db_then_upgrades_next_time(tmp_path, monkeypatch):
    """Alembic 전에 만든 DB(버전 기록 없음): 빠진 칸을 채우고 '최신'이라고 적어요. 다음부터는 upgrade."""
    engine = _engine(tmp_path, "old.db")
    SQLModel.metadata.create_all(engine)
    with engine.begin() as conn:                      # 예전 DB 처럼 최근에 생긴 칸을 빼요
        conn.execute(text('ALTER TABLE "user" DROP COLUMN privacy_agreed_at'))
    assert _version(engine) is None

    monkeypatch.setattr(app_db, "engine", engine)
    app_db.init_db()
    assert _version(engine) == _head()
    assert "privacy_agreed_at" in {c["name"] for c in inspect(engine).get_columns("user")}

    app_db.init_db()                                  # 두 번째부터는 upgrade 길로 가요 (오류 없이)
    assert _version(engine) == _head()


def test_alembic_ini_is_ascii():
    """Windows 에서 Alembic 이 alembic.ini 를 cp949 로 읽어서, 한글이 있으면 모든 명령이 실패해요."""
    from app.config import BASE_DIR
    (BASE_DIR / "alembic.ini").read_bytes().decode("ascii")
