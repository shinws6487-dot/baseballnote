"""share condition, video retention, recorded date, assignment post

칸 4개 추가 (기존 기록은 모두 '비어 있음' 또는 기본값으로 채워져요)
- analysis.video_deleted_at : 오래된 원본 영상을 정리한 시각 (90일, app/retention.py)
- analysis.recorded_on      : 촬영한 날 (누적 투구 수를 올린 날 대신 찍은 날로 세려고)
- post.share_condition      : 공유한 영상의 컨디션(통증 등)을 팀원에게 보여 줄지 (기본 0 = 안 보여 줌)
- assignment.post_id        : 과제를 영상으로 제출한 게시글

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-10 10:00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel  # noqa: F401
from alembic import op


revision: str = '0002'
down_revision: Union[str, None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('analysis') as batch:
        batch.add_column(sa.Column('video_deleted_at', sqlmodel.sql.sqltypes.UTCDateTime(), nullable=True))
        batch.add_column(sa.Column('recorded_on', sa.Date(), nullable=True))
    # 이미 있는 글은 모두 '컨디션 안 보여 줌'(0)으로 채워요 (건강 정보는 동의한 경우에만 보여요)
    with op.batch_alter_table('post') as batch:
        batch.add_column(sa.Column('share_condition', sa.Boolean(), nullable=False, server_default=sa.false()))
    with op.batch_alter_table('assignment') as batch:
        batch.add_column(sa.Column('post_id', sa.Integer(), nullable=True))
        batch.create_foreign_key('fk_assignment_post_id_post', 'post', ['post_id'], ['id'])


def downgrade() -> None:
    with op.batch_alter_table('assignment') as batch:
        batch.drop_constraint('fk_assignment_post_id_post', type_='foreignkey')
        batch.drop_column('post_id')
    with op.batch_alter_table('post') as batch:
        batch.drop_column('share_condition')
    with op.batch_alter_table('analysis') as batch:
        batch.drop_column('recorded_on')
        batch.drop_column('video_deleted_at')
