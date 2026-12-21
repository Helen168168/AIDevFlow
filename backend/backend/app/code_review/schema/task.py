from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

from backend.common.schema import SchemaBase


class GithubCiResult(SchemaBase):
    """GitHub Actions 已有 CI 检查结果。"""

    name: str = Field(min_length=1, max_length=255, description='检查名称')
    status: Literal['queued', 'in_progress', 'completed'] = Field(description='检查状态')
    conclusion: (
        Literal[
            'action_required',
            'cancelled',
            'failure',
            'neutral',
            'skipped',
            'stale',
            'startup_failure',
            'success',
            'timed_out',
        ]
        | None
    ) = Field(None, description='检查结论，未完成时为空')
    details_url: HttpUrl | None = Field(None, description='检查详情地址')


class CreateCodeReviewTaskParam(SchemaBase):
    """创建代码审查任务参数。"""

    repository: str = Field(
        min_length=3,
        max_length=255,
        pattern=r'^[^/\s]+/[^/\s]+$',
        description='GitHub 仓库全名，例如 owner/repository',
    )
    pull_request_number: int = Field(gt=0, description='Pull Request 编号')
    commit_sha: str = Field(
        min_length=40,
        max_length=40,
        pattern=r'^[0-9a-fA-F]{40}$',
        description='本次提交的完整 Git SHA',
    )
    commit_message: str = Field(min_length=1, max_length=2000, description='提交信息')
    diff: str = Field(min_length=1, description='本次提交对应的代码差异')
    ci_results: list[GithubCiResult] = Field(default_factory=list, description='已有 CI 检查结果')

    @field_validator('repository')
    @classmethod
    def normalize_repository(cls, value: str) -> str:
        """仓库全名统一转为小写，避免 GitHub 大小写差异破坏幂等。"""
        return value.lower()

    @field_validator('commit_sha')
    @classmethod
    def normalize_commit_sha(cls, value: str) -> str:
        """提交 SHA 统一转为小写。"""
        return value.lower()


class LocalStagedReviewPreview(SchemaBase):
    files: list[str]
    snapshot: str | None


class CreateCodeReviewTaskResult(SchemaBase):
    """创建代码审查任务结果。"""

    task_id: str = Field(description='任务 ID')


class GetCodeReviewTaskDetail(SchemaBase):
    """代码审查任务列表详情。"""

    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description='任务主键')
    task_id: str = Field(description='任务 ID')
    repository: str = Field(description='GitHub 仓库全名')
    pull_request_number: int = Field(description='Pull Request 编号')
    commit_sha: str = Field(description='提交 SHA')
    commit_message: str = Field(description='提交信息')
    ci_results: list[GithubCiResult] = Field(description='已有 CI 检查结果')
    status: str = Field(description='任务状态')
    created_time: datetime = Field(description='创建时间')


class CodeReviewSuggestion(SchemaBase):
    """单条代码审查建议。"""

    rule: str
    problem_and_impact: str
    code_location: str
    evidence: str
    recommendation: str
    handling_level: Literal['blocking', 'advisory']
    conclusion: Literal['supported', 'needs_human_verification']
    dimension: Literal[
        'frontend_code',
        'backend_code',
        'frontend_security',
        'backend_security',
    ] | None = None


class SkippedCodeReviewFile(SchemaBase):
    """A file excluded from model review, with an auditable reason."""

    path: str
    reason: str


class ReviewedCodeReviewFile(SchemaBase):
    """A file whose every planned fragment was reviewed successfully."""

    path: str
    line_ranges: list[dict[str, str]] = Field(default_factory=list)


class UnreviewedCodeReviewFile(SchemaBase):
    """An in-scope file or fragment that could not be reviewed."""

    path: str
    reason: str
    line_ranges: list[dict[str, str]] = Field(default_factory=list)


class CodeReviewReport(SchemaBase):
    """Agent 结构化审查报告。"""

    commit_sha: str
    suggestions: list[CodeReviewSuggestion] = Field(default_factory=list)
    reviewed_files: list[ReviewedCodeReviewFile] = Field(default_factory=list)
    skipped_files: list[SkippedCodeReviewFile] = Field(default_factory=list)
    unreviewed_files: list[UnreviewedCodeReviewFile] = Field(default_factory=list)


class CodeReviewCiResult(SchemaBase):
    """Minimal review state consumed by the GitHub Actions polling client."""

    task_id: str
    status: Literal['pending', 'running', 'succeeded', 'failed']
    report: CodeReviewReport | None = None
    failure_reason: str | None = None


class DispatchCodeReviewTaskResult(SchemaBase):
    """代码审查任务派发结果。"""

    task_id: str
    dispatched: bool


class CodeReviewBatchFile(SchemaBase):
    """A file and its changed line range in one review batch."""

    path: str
    old_lines: str
    new_lines: str


class CodeReviewBatchExecution(SchemaBase):
    """Observable execution state for one diff review batch."""

    batch_number: int
    dimension: Literal[
        'frontend_code',
        'backend_code',
        'frontend_security',
        'backend_security',
    ] | None = None
    side: Literal['frontend', 'backend', 'mixed']
    files: list[CodeReviewBatchFile] = Field(default_factory=list)
    estimated_input_tokens: int
    status: Literal['not_started', 'running', 'completed', 'failed', 'skipped']
    duration_ms: int | None = None
    error: str | None = None


class CodeReviewAttemptDetail(SchemaBase):
    """One task attempt shown in the execution detail drawer."""

    attempt_number: int
    status: str
    model: str
    instruction_version: str
    tool_calls: list[dict[str, object]] = Field(default_factory=list)
    batch_executions: list[CodeReviewBatchExecution] = Field(default_factory=list)
    failure_reason: str | None = None
    started_time: datetime
    finished_time: datetime | None = None
    duration_ms: int | None = None


class CodeReviewUsage(SchemaBase):
    """Aggregated model usage for all attempts of a review task."""

    input_tokens: int | None = None
    output_tokens: int | None = None
    cache_read_tokens: int | None = None
    cache_write_tokens: int | None = None
    model_duration_ms: int | None = None


class CodeReviewTaskExecutionDetail(GetCodeReviewTaskDetail):
    """包含执行结果和用量汇总的任务详情。"""

    report: CodeReviewReport | None = None
    failure_reason: str | None = None
    started_time: datetime | None = None
    finished_time: datetime | None = None
    duration_ms: int | None = None
    attempts: list[CodeReviewAttemptDetail] = Field(default_factory=list)
    usage: CodeReviewUsage = Field(default_factory=CodeReviewUsage)


class StagedReviewResult(BaseModel):
    files: list[str]
    snapshot: str | None = None
    task: CreateCodeReviewTaskParam | None = None
