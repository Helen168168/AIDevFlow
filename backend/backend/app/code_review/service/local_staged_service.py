import asyncio
import hashlib

from io import BytesIO
from pathlib import Path

from dulwich.diff import write_object_diff
from dulwich.index import commit_index
from dulwich.object_store import MemoryObjectStore, OverlayObjectStore
from dulwich.objects import Commit
from dulwich.repo import Repo

from backend.app.code_review.schema.task import (
    CreateCodeReviewTaskParam,
    StagedReviewResult,
)
from backend.common.exception import errors
from backend.core.conf import settings

LOCAL_REPOSITORY = 'local/staged'


def _is_reviewable(path: bytes) -> bool:
    normalized = path.decode('utf-8', errors='replace').replace('\\', '/')
    return (normalized.startswith('frontend/src/') and normalized.endswith(('.vue', '.ts', '.js'))) or (
        normalized.startswith('backend/backend/app/') and normalized.endswith('.py')
    )


def _read_staged_review() -> StagedReviewResult:
    """Read the staged snapshot with Dulwich without writing to ``.git``."""
    configured_path = settings.CODE_REVIEW_LOCAL_REPOSITORY_PATH
    if not configured_path:
        raise errors.ForbiddenError(msg='未配置 CODE_REVIEW_LOCAL_REPOSITORY_PATH 本地 Git 仓库路径')

    root = Path(configured_path).resolve()
    if not root.is_dir() or not (root / '.git').exists():
        raise errors.RequestError(msg='配置的本地路径不是 Git 工作区根目录')

    with Repo(str(root)) as repo:
        try:
            head = repo.head()
            commit = repo[head]
        except KeyError as exc:
            raise errors.RequestError(msg='本地 Git 仓库没有可比较的 HEAD') from exc
        if not isinstance(commit, Commit):
            raise errors.RequestError(msg='本地 Git 仓库 HEAD 不是提交对象')
        followed_refs, _ = repo.refs.follow(b'HEAD')
        branch_ref = followed_refs[-1] if followed_refs else b'HEAD'
        branch = branch_ref.removeprefix(b'refs/heads/').decode('utf-8', errors='replace')

        # commit_index builds temporary tree objects. Keep those objects in memory;
        # the mounted repository object store remains strictly read-only.
        memory_store = MemoryObjectStore()
        object_store = OverlayObjectStore(
            [memory_store, repo.object_store],
            add_store=memory_store,
        )
        index_tree = commit_index(object_store, repo.open_index())
        changes = list(object_store.tree_changes(commit.tree, index_tree))
        reviewable_changes = [change for change in changes if _is_reviewable(change[0][1] or change[0][0])]

        files = sorted({
            (new_path or old_path).decode('utf-8', errors='replace')
            for (old_path, new_path), _, _ in reviewable_changes
        })
        if not reviewable_changes:
            return StagedReviewResult(files=files)

        output = BytesIO()
        for (old_path, new_path), (old_mode, new_mode), (old_sha, new_sha) in reviewable_changes:
            write_object_diff(
                output,
                object_store,
                (old_path, old_mode, old_sha),
                (new_path, new_mode, new_sha),
            )
        diff = output.getvalue().decode('utf-8', errors='replace')
        if not diff.strip():
            return StagedReviewResult(files=files)

        snapshot = hashlib.sha256(f'{head.decode()}\0{diff}'.encode()).hexdigest()[:40]
        task = CreateCodeReviewTaskParam(
            repository=LOCAL_REPOSITORY,
            pull_request_number=1,
            commit_sha=snapshot,
            commit_message=f'本地暂存区快照 · 提交分支：{branch} · 基于 {head.decode()[:12]}',
            diff=diff,
        )
        return StagedReviewResult(files=files, snapshot=snapshot, task=task)


async def read_staged_review() -> StagedReviewResult:
    return await asyncio.to_thread(_read_staged_review)
