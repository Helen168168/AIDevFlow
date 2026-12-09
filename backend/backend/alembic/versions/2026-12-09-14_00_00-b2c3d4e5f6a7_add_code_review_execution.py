"""add code review execution records

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-12-09 14:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = 'b2c3d4e5f6a7'
down_revision: str | None = 'a1b2c3d4e5f6'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('code_review_task', sa.Column('report', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('code_review_task', sa.Column('failure_reason', sa.Text(), nullable=True))
    op.add_column('code_review_task', sa.Column('started_time', sa.DateTime(timezone=True), nullable=True))
    op.add_column('code_review_task', sa.Column('finished_time', sa.DateTime(timezone=True), nullable=True))
    op.add_column('code_review_task', sa.Column('duration_ms', sa.BigInteger(), nullable=True))

    op.create_table(
        'code_review_attempt',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('task_pk', sa.BigInteger(), nullable=False),
        sa.Column('attempt_number', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=32), nullable=False),
        sa.Column('model', sa.String(length=255), nullable=False),
        sa.Column('instruction_version', sa.String(length=64), nullable=False),
        sa.Column('tool_calls', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('failure_reason', sa.Text(), nullable=True),
        sa.Column('started_time', sa.DateTime(timezone=True), nullable=False),
        sa.Column('finished_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('duration_ms', sa.BigInteger(), nullable=True),
        sa.Column('created_time', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('deleted', sa.BigInteger(), server_default='0', nullable=False),
        sa.Column('deleted_time', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['task_pk'], ['code_review_task.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('task_pk', 'attempt_number', name='uk_code_review_attempt_task_number'),
    )
    op.create_index(op.f('ix_code_review_attempt_id'), 'code_review_attempt', ['id'], unique=True)
    op.create_index(op.f('ix_code_review_attempt_task_pk'), 'code_review_attempt', ['task_pk'], unique=False)

    op.create_table(
        'code_review_model_call',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('attempt_id', sa.BigInteger(), nullable=False),
        sa.Column('model', sa.String(length=255), nullable=False),
        sa.Column('input_tokens', sa.Integer(), nullable=True),
        sa.Column('output_tokens', sa.Integer(), nullable=True),
        sa.Column('cache_read_tokens', sa.Integer(), nullable=True),
        sa.Column('cache_write_tokens', sa.Integer(), nullable=True),
        sa.Column('duration_ms', sa.BigInteger(), nullable=False),
        sa.Column('succeeded', sa.Boolean(), nullable=False),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('created_time', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('deleted', sa.BigInteger(), server_default='0', nullable=False),
        sa.Column('deleted_time', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['attempt_id'], ['code_review_attempt.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_code_review_model_call_attempt_id'), 'code_review_model_call', ['attempt_id'], unique=False
    )
    op.create_index(op.f('ix_code_review_model_call_id'), 'code_review_model_call', ['id'], unique=True)


def downgrade() -> None:
    op.drop_table('code_review_model_call')
    op.drop_table('code_review_attempt')
    op.drop_column('code_review_task', 'duration_ms')
    op.drop_column('code_review_task', 'finished_time')
    op.drop_column('code_review_task', 'started_time')
    op.drop_column('code_review_task', 'failure_reason')
    op.drop_column('code_review_task', 'report')
