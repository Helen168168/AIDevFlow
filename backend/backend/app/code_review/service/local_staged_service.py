import asyncio
import hashlib

from pathlib import Path

from backend.app.code_review.schema.task import CreateCodeReviewTaskParam
from backend.common.exception import errors
from backend.core.conf import settings

LOCAL_REPOSITORY = 'local/staged'


def _repository_root(configured_path: str) -> Path:
    return Path(configured_path).resolve()


async def read_staged_review() -> tuple[list[str], str | None, CreateCodeReviewTaskParam | None]:
    configured_path = settings.CODE_REVIEW_LOCAL_REPOSITORY_PATH
    if not configured_path:
        raise errors.ForbiddenError(msg='本地暂存区审查未启用')
    root = await asyncio.to_thread(_repository_root, configured_path)
    is_git_worktree = await asyncio.to_thread(lambda: root.is_dir() and (root / '.git').exists())
    if not is_git_worktree:
        raise errors.RequestError(msg='配置的本地路径不是 Git 工作区根目录')

    async def git(*args: str) -> str:
        try:
            process = await asyncio.create_subprocess_exec(
                'git',
                '--no-optional-locks',
                '-c',
                f'safe.directory={root}',
                '-C',
                str(root),
                *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except OSError as exc:
            raise errors.RequestError(msg='后端无法启动 Git') from exc
        try:
            stdout, _ = await asyncio.wait_for(process.communicate(), timeout=10)
        except TimeoutError as exc:
            process.kill()
            await process.communicate()
            raise errors.RequestError(msg='读取本地暂存区超时') from exc
        if process.returncode:
            raise errors.RequestError(msg='读取本地暂存区失败，请检查仓库和 Git 权限')
        return stdout.decode('utf-8', errors='replace')

    paths = await git('diff', '--cached', '--name-only', '-z', '--')
    diff = await git(
        'diff',
        '--cached',
        '--no-ext-diff',
        '--no-textconv',
        '--',
        ':(glob)frontend/src/**/*.vue',
        ':(glob)frontend/src/**/*.ts',
        ':(glob)frontend/src/**/*.js',
        ':(glob)backend/backend/app/**/*.py',
    )
    files = [path for path in paths.split('\0') if path]
    if not diff.strip():
        return files, None, None

    head = (await git('rev-parse', 'HEAD')).strip()
    snapshot = hashlib.sha256(f'{head}\0{diff}'.encode()).hexdigest()[:40]
    task = CreateCodeReviewTaskParam(
        repository=LOCAL_REPOSITORY,
        pull_request_number=1,
        commit_sha=snapshot,
        commit_message=f'本地暂存区快照（基于 {head[:12]}）',
        diff=diff,
    )
    return files, snapshot, task
