"""operator reports, workload sharing, analysis trim, web push

칸 4개 + 표 1개 추가 (기존 기록은 '비어 있음' 또는 기본값으로 채워져요)
- report.to_operator          : 신고할 때 글쓴이가 팀장이었는지 (고정, 기본 0). '지금 팀장'과 같이 봐요 (access.report_to_operator)
- membership.share_workload   : 이 팀의 팀장·코치에게 내 투구 수 요약을 보여 줄지 (기본 0 = 안 보여 줌)
- analysis.trim_start/trim_end: 분석할 구간 (초)
- pushsubscription            : 웹 푸시 알림을 받을 기기

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-14 10:00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
import sqlmodel  # noqa: F401
from alembic import op


revision: str = '0003'
down_revision: Union[str, None] = '0002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('report') as batch:
        batch.add_column(sa.Column('to_operator', sa.Boolean(), nullable=False, server_default=sa.false()))
    with op.batch_alter_table('membership') as batch:
        batch.add_column(sa.Column('share_workload', sa.Boolean(), nullable=False, server_default=sa.false()))
    with op.batch_alter_table('analysis') as batch:
        batch.add_column(sa.Column('trim_start', sa.Float(), nullable=True))
        batch.add_column(sa.Column('trim_end', sa.Float(), nullable=True))
    op.create_table('pushsubscription',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('endpoint', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('p256dh', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('auth', sqlmodel.sql.sqltypes.AutoString(), nullable=False),
    sa.Column('created_at', sqlmodel.sql.sqltypes.UTCDateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('endpoint')
    )
    with op.batch_alter_table('pushsubscription', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_pushsubscription_user_id'), ['user_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('pushsubscription', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_pushsubscription_user_id'))
    op.drop_table('pushsubscription')
    with op.batch_alter_table('analysis') as batch:
        batch.drop_column('trim_end')
        batch.drop_column('trim_start')
    with op.batch_alter_table('membership') as batch:
        batch.drop_column('share_workload')
    with op.batch_alter_table('report') as batch:
        batch.drop_column('to_operator')
