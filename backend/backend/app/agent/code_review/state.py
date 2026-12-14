from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import TypedDict

from backend.app.code_review.schema.task import CodeReviewReport
from backend.app.code_review.service.diff_service import PreparedDiff

BatchProgressCallback = Callable[[list[dict[str, object]]], Awaitable[None]]


@dataclass(frozen=True)
class CodeReviewInput:
    """Runtime-neutral input consumed by the code-review agent."""

    repository: str
    pull_request_number: int
    commit_sha: str
    commit_message: str
    diff: str
    ci_results: list[dict[str, object]] = field(default_factory=list)


@dataclass
class ModelUsage:
    """Observable data for one model call."""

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
    """Public result returned by the code review agent."""

    report: CodeReviewReport
    tool_calls: list[dict[str, object]] = field(default_factory=list)
    model_calls: list[ModelUsage] = field(default_factory=list)
    build_allowed: bool = True
    blocking_reasons: list[str] = field(default_factory=list)


class AgentExecutionError(Exception):
    """Agent failure carrying model and tool-call telemetry."""

    def __init__(self, message: str, *, model_usage: ModelUsage, tool_calls: list[dict[str, object]]) -> None:
        super().__init__(message)
        self.model_usage = model_usage
        self.tool_calls = tool_calls


class CodeReviewState(TypedDict, total=False):
    """State passed between the explicit LangGraph workflow nodes."""

    task: CodeReviewInput
    batch_progress: BatchProgressCallback | None
    pull_request_diff: str
    prepared_diff: PreparedDiff
    batch_executions: list[dict[str, object]]
    report: CodeReviewReport
    tool_calls: list[dict[str, object]]
    model_calls: list[ModelUsage]
    build_allowed: bool
    blocking_reasons: list[str]


def quality_gate_reasons(report: CodeReviewReport) -> list[str]:
    """Return deterministic reasons that block the code-quality gate."""
    reasons = [f'{item.code_location}: {item.problem_and_impact}' for item in report.suggestions]
    reasons.extend(f'{item.path}: review incomplete ({item.reason})' for item in report.unreviewed_files)
    return reasons
