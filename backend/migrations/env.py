"""Alembic 실행 환경: 어떤 DB 에, 어떤 표 정의(models.py)를 기준으로 마이그레이션할지 정해요.

- 명령줄(alembic upgrade head 등)에서 부르면 app/config.py 의 DB_PATH 에 연결해요.
- 서버가 켜질 때(app/db.py 의 init_db) 부르면 이미 연결된 connection 을 넘겨받아 써요.
- SQLite 는 칸 이름 바꾸기·지우기를 바로 못 해서, render_as_batch=True 로
  '새 표를 만들어 옮겨 담는' 방식(batch)을 자동으로 써요.
"""
from logging.config import fileConfig

from alembic import context
from sqlmodel import SQLModel

from app import models  # noqa: F401  (표 정의를 등록하려고 불러와요)
from app.db import engine

config = context.config

# 명령줄에서 실행할 때만 alembic.ini 의 로그 설정을 써요 (서버 로그 설정을 덮어쓰지 않게)
if config.config_file_name and "connection" not in config.attributes:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

target_metadata = SQLModel.metadata


def run_migrations_offline() -> None:
    """DB 에 연결하지 않고 SQL 문만 출력 (alembic upgrade head --sql)."""
    context.configure(url=str(engine.url), target_metadata=target_metadata,
                      literal_binds=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connection = config.attributes.get("connection")
    if connection is not None:
        _run(connection)
    else:
        with engine.connect() as conn:
            _run(conn)
            conn.commit()


def _run(connection) -> None:
    sqlite = connection.dialect.name == "sqlite"
    if sqlite:
        # batch 방식은 표를 새로 만들어 옮겨 담아요. 그동안 참조키 검사가 켜져 있으면
        # '다른 표가 가리키는 표를 지운다'고 막혀서, 마이그레이션하는 동안만 꺼요.
        connection.exec_driver_sql("PRAGMA foreign_keys=OFF")
    context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()
    if sqlite:
        connection.exec_driver_sql("PRAGMA foreign_keys=ON")


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
