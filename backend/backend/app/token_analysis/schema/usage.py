from datetime import datetime

from pydantic import Field

from backend.common.schema import SchemaBase


class TokenCall(SchemaBase):
    id: str
    provider_call_id: str
    project_id: str
    project_name: str
    task_id: str | None
    task_name: str | None
    member_id: str | None = None
    member_name: str | None = None
    model: str
    input_tokens: int | None
    output_tokens: int | None
    cached_input_tokens: int | None
    cache_included_in_input: bool | None
    strategy: str | None
    experiment_id: str | None
    retry_of: str | None
    duration_seconds: float | None
    created_at: datetime


class TokenAnalysisData(SchemaBase):
    generated_at: datetime
    source: str = 'Codex logs persisted in database'
    imported_count: int = Field(ge=0)
    duplicate_count: int = Field(ge=0)
    calls: list[TokenCall]
    files: list[dict[str, object]] = Field(default_factory=list)
