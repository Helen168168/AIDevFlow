"""add persisted token usage

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
"""
from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = 'd4e5f6a7b8c9'
down_revision: str | None = 'c3d4e5f6a7b8'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        'token_usage',
        sa.Column('id', sa.BigInteger(), primary_key=True),
        sa.Column('provider_call_id', sa.String(255), nullable=False),
        sa.Column('project_id', sa.String(255), nullable=False),
        sa.Column('project_name', sa.String(255), nullable=False),
        sa.Column('task_id', sa.String(255)), sa.Column('task_name', sa.String(500)),
        sa.Column('model', sa.String(255), nullable=False),
        sa.Column('input_tokens', sa.BigInteger()), sa.Column('output_tokens', sa.BigInteger()),
        sa.Column('cached_input_tokens', sa.BigInteger()), sa.Column('cache_included_in_input', sa.Boolean()),
        sa.Column('strategy', sa.String(32)), sa.Column('experiment_id', sa.String(255)),
        sa.Column('retry_of', sa.String(255)), sa.Column('duration_seconds', sa.Float()),
        sa.Column('occurred_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('created_time', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_time', sa.DateTime(timezone=True)),
        sa.Column('deleted', sa.BigInteger(), server_default='0', nullable=False),
        sa.Column('deleted_time', sa.DateTime(timezone=True)),
        sa.UniqueConstraint('provider_call_id', name='uk_token_usage_provider_call_id'),
    )
    for column in ('provider_call_id', 'project_id', 'task_id', 'model', 'occurred_at'):
        op.create_index(f'ix_token_usage_{column}', 'token_usage', [column])


def downgrade() -> None:
    op.drop_table('token_usage')
