from datetime import datetime

from pydantic import Field

from backend.common.schema import SchemaBase


class TokenCall(SchemaBase):
    id: str
    providerCallId: str
    projectId: str
    projectName: str
    taskId: str | None
    taskName: str | None
    memberId: str | None = None
    memberName: str | None = None
    model: str
    inputTokens: int | None
    outputTokens: int | None
    cachedInputTokens: int | None
    cacheIncludedInInput: bool | None
    strategy: str | None
    experimentId: str | None
    retryOf: str | None
    durationSeconds: float | None
    createdAt: datetime


class TokenAnalysisData(SchemaBase):
    generatedAt: datetime
    source: str = 'Codex logs persisted in database'
    importedCount: int = Field(ge=0)
    duplicateCount: int = Field(ge=0)
    calls: list[TokenCall]
    files: list[dict[str, object]] = Field(default_factory=list)
