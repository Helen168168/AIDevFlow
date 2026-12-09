import sqlalchemy as sa

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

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
