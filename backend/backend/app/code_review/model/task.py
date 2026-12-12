from datetime import datetime

import sqlalchemy as sa

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.common.model import Base, id_key
from backend.database.db import uuid4_str


class CodeReviewTask(Base):
    """代码审查任务表。"""

    __tablename__ = 'code_review_task'
    __table_args__ = (
        sa.UniqueConstraint(
            'repository',
            'pull_request_number',
            'commit_sha',
            name='uk_code_review_task_repository_pr_sha',
        ),
        {'comment': '代码审查任务表'},
    )

    id: Mapped[id_key] = mapped_column(init=False)
    task_id: Mapped[str] = mapped_column(
        sa.String(36),
        init=False,
        default_factory=uuid4_str,
        unique=True,
        index=True,
        comment='任务 ID',
    )
    repository: Mapped[str] = mapped_column(sa.String(255), index=True, comment='GitHub 仓库全名')
    pull_request_number: Mapped[int] = mapped_column(index=True, comment='Pull Request 编号')
    commit_sha: Mapped[str] = mapped_column(sa.String(40), index=True, comment='提交 SHA')
    commit_message: Mapped[str] = mapped_column(sa.String(2000), comment='提交信息')
    diff: Mapped[str] = mapped_column(sa.Text, comment='代码差异')
    ci_results: Mapped[list[dict[str, object]]] = mapped_column(JSONB, default_factory=list, comment='已有 CI 检查结果')
    status: Mapped[str] = mapped_column(
        sa.String(32),
        init=False,
        default='pending',
        server_default='pending',
        comment='任务状态',
    )
    report: Mapped[dict[str, object] | None] = mapped_column(JSONB, init=False, default=None, comment='结构化审查报告')
    failure_reason: Mapped[str | None] = mapped_column(sa.Text, init=False, default=None, comment='最近失败原因')
    started_time: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True), init=False, default=None, comment='开始时间'
    )
    finished_time: Mapped[datetime | None] = mapped_column(
        sa.DateTime(timezone=True), init=False, default=None, comment='结束时间'
    )
    duration_ms: Mapped[int | None] = mapped_column(sa.BigInteger, init=False, default=None, comment='执行耗时（毫秒）')
    attempts: Mapped[list['CodeReviewAttempt']] = relationship(init=False, back_populates='task')


class CodeReviewAttempt(Base):
    """代码审查执行尝试。"""

    __tablename__ = 'code_review_attempt'
    __table_args__ = (
        sa.UniqueConstraint('task_pk', 'attempt_number', name='uk_code_review_attempt_task_number'),
        {'comment': '代码审查执行尝试表'},
    )

    id: Mapped[id_key] = mapped_column(init=False)
    task_pk: Mapped[int] = mapped_column(sa.ForeignKey('code_review_task.id', ondelete='CASCADE'), index=True)
    attempt_number: Mapped[int] = mapped_column(comment='任务内执行序号')
    model: Mapped[str] = mapped_column(sa.String(255), comment='模型名称')
    instruction_version: Mapped[str] = mapped_column(sa.String(64), comment='审查指令版本')
    started_time: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), comment='开始时间')
    status: Mapped[str] = mapped_column(sa.String(32), default='running', comment='执行状态')
    tool_calls: Mapped[list[dict[str, object]]] = mapped_column(JSONB, default_factory=list, comment='工具调用轨迹')
    batch_executions: Mapped[list[dict[str, object]]] = mapped_column(
        JSONB,
        default_factory=list,
        comment='审查批次执行轨迹',
    )
    failure_reason: Mapped[str | None] = mapped_column(sa.Text, default=None, comment='失败原因')
    finished_time: Mapped[datetime | None] = mapped_column(sa.DateTime(timezone=True), default=None, comment='结束时间')
    duration_ms: Mapped[int | None] = mapped_column(sa.BigInteger, default=None, comment='执行耗时（毫秒）')
    task: Mapped[CodeReviewTask] = relationship(init=False, back_populates='attempts')
    model_calls: Mapped[list['CodeReviewModelCall']] = relationship(init=False, back_populates='attempt')


class CodeReviewModelCall(Base):
    """代码审查模型调用用量。"""

    __tablename__ = 'code_review_model_call'

    id: Mapped[id_key] = mapped_column(init=False)
    attempt_id: Mapped[int] = mapped_column(sa.ForeignKey('code_review_attempt.id', ondelete='CASCADE'), index=True)
    model: Mapped[str] = mapped_column(sa.String(255), comment='供应商模型名称')
    duration_ms: Mapped[int] = mapped_column(sa.BigInteger, comment='模型调用耗时（毫秒）')
    input_tokens: Mapped[int | None] = mapped_column(default=None, comment='输入 Token')
    output_tokens: Mapped[int | None] = mapped_column(default=None, comment='输出 Token')
    cache_read_tokens: Mapped[int | None] = mapped_column(default=None, comment='缓存读取 Token')
    cache_write_tokens: Mapped[int | None] = mapped_column(default=None, comment='缓存写入 Token')
    succeeded: Mapped[bool] = mapped_column(default=True, comment='调用是否成功')
    error: Mapped[str | None] = mapped_column(sa.Text, default=None, comment='调用错误')
    attempt: Mapped[CodeReviewAttempt] = relationship(init=False, back_populates='model_calls')
