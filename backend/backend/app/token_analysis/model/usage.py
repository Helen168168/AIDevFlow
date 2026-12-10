from datetime import datetime

import sqlalchemy as sa

from sqlalchemy.orm import Mapped, mapped_column

from backend.common.model import Base, id_key


class TokenUsage(Base):
    """One provider model call imported from a Codex session log."""

    __tablename__ = 'token_usage'
    __table_args__ = (
        sa.UniqueConstraint('provider_call_id', name='uk_token_usage_provider_call_id'),
        {'comment': 'Token usage records'},
    )

    id: Mapped[id_key] = mapped_column(init=False)
    provider_call_id: Mapped[str] = mapped_column(sa.String(255), index=True)
    project_id: Mapped[str] = mapped_column(sa.String(255), index=True)
    project_name: Mapped[str] = mapped_column(sa.String(255))
    model: Mapped[str] = mapped_column(sa.String(255), index=True)
    occurred_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), index=True)
    task_id: Mapped[str | None] = mapped_column(sa.String(255), default=None, index=True)
    task_name: Mapped[str | None] = mapped_column(sa.String(500), default=None)
    input_tokens: Mapped[int | None] = mapped_column(sa.BigInteger, default=None)
    output_tokens: Mapped[int | None] = mapped_column(sa.BigInteger, default=None)
    cached_input_tokens: Mapped[int | None] = mapped_column(sa.BigInteger, default=None)
    cache_included_in_input: Mapped[bool | None] = mapped_column(default=True)
    strategy: Mapped[str | None] = mapped_column(sa.String(32), default=None)
    experiment_id: Mapped[str | None] = mapped_column(sa.String(255), default=None)
    retry_of: Mapped[str | None] = mapped_column(sa.String(255), default=None)
    duration_seconds: Mapped[float | None] = mapped_column(default=None)
