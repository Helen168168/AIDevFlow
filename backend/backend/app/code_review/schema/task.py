from typing import Literal

from pydantic import Field, HttpUrl, field_validator

from backend.common.schema import SchemaBase


class GithubCiResult(SchemaBase):
    """GitHub Actions 已有 CI 检查结果。"""

    name: str = Field(min_length=1, max_length=255, description='检查名称')
    status: Literal['queued', 'in_progress', 'completed'] = Field(description='检查状态')
    conclusion: Literal[
        'action_required',
        'cancelled',
        'failure',
        'neutral',
        'skipped',
        'stale',
        'startup_failure',
        'success',
        'timed_out',
    ] | None = Field(None, description='检查结论，未完成时为空')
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


class CreateCodeReviewTaskResult(SchemaBase):
    """创建代码审查任务结果。"""

    task_id: str = Field(description='任务 ID')
