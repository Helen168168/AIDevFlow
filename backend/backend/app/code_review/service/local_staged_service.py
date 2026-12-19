import asyncio
import hashlib
from io import BytesIO
from pathlib import Path

from dulwich import porcelain
from dulwich.repo import Repo

from backend.app.code_review.schema.task import (
    CreateCodeReviewTaskParam,
    StagedReviewResult,
)
from backend.common.exception import errors
from backend.core.conf import settings


LOCAL_REPOSITORY = 'local/staged'


def _read_staged_review() -> StagedReviewResult:
    """读取本地 Git 暂存区。"""

    # 1. 获取并校验仓库路径
    configured_path = settings.CODE_REVIEW_LOCAL_REPOSITORY_PATH

    if not configured_path:
        raise errors.ForbiddenError(
            msg='未配置本地 Git 仓库路径'
        )

    root = Path(configured_path).resolve()

    if not root.is_dir() or not (root / '.git').exists():
        raise errors.RequestError(
            msg='配置的本地路径不是 Git 工作区根目录'
        )

    with Repo(str(root)) as repo:

        # 2. 获取暂存区文件状态
        status = porcelain.status(repo)

        files = [
            path.decode('utf-8', errors='replace')
            for paths in status.staged.values()
            for path in paths
        ]

        if not files:
            return StagedReviewResult(files=[])

        # 3. 获取暂存区完整 Diff
        output = BytesIO()

        porcelain.diff(
            repo,
            staged=True,
            outstream=output,
        )

        diff = output.getvalue().decode(
            'utf-8',
            errors='replace',
        )

        if not diff.strip():
            return StagedReviewResult(files=files)

        # 4. 获取当前 HEAD
        head = repo.head().decode('ascii')

        # 5. 生成暂存区快照标识
        snapshot = hashlib.sha256(
            f'{head}\0{diff}'.encode()
        ).hexdigest()[:40]

        # 6. 构建代码审查任务
        task = CreateCodeReviewTaskParam(
            repository=LOCAL_REPOSITORY,
            pull_request_number=1,
            commit_sha=snapshot,
            commit_message=f'本地暂存区快照（基于 {head[:12]}）',
            diff=diff,
        )

        return StagedReviewResult(
            files=files,
            snapshot=snapshot,
            task=task,
        )


async def read_staged_review() -> StagedReviewResult:
    return await asyncio.to_thread(_read_staged_review)