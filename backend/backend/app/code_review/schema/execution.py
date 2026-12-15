from dataclasses import dataclass, field

from backend.app.code_review.schema.task import CodeReviewReport


@dataclass(frozen=True)
class CodeReviewInput:
    repository: str
    pull_request_number: int
    commit_sha: str
    commit_message: str
    diff: str
    ci_results: list[dict[str, object]] = field(default_factory=list)


@dataclass
class ModelUsage:
    model: str
    duration_ms: int
    input_tokens: int | None = None
    output_tokens: int | None = None
    cache_read_tokens: int | None = None
    cache_write_tokens: int | None = None
    succeeded: bool = True
    error: str | None = None


@dataclass
class AgentResult:
    report: CodeReviewReport
    tool_calls: list[dict[str, object]] = field(default_factory=list)
    model_calls: list[ModelUsage] = field(default_factory=list)
    build_allowed: bool = True
    blocking_reasons: list[str] = field(default_factory=list)


class AgentExecutionError(Exception):
    def __init__(self, message: str, *, model_usage: ModelUsage, tool_calls: list[dict[str, object]]) -> None:
        super().__init__(message)
        self.model_usage = model_usage
        self.tool_calls = tool_calls
