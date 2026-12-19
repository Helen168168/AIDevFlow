import asyncio

from pathlib import Path
from unittest.mock import AsyncMock, patch

from backend.app.code_review.service.local_staged_service import read_staged_review
from backend.common.exception import errors
from backend.core.conf import settings


class _Process:
    def __init__(self, stdout: bytes) -> None:
        self.returncode = 0
        self._stdout = stdout

    async def communicate(self) -> tuple[bytes, bytes]:
        return self._stdout, b''


def test_read_staged_review_requires_configured_repository() -> None:
    with patch.object(settings, 'CODE_REVIEW_LOCAL_REPOSITORY_PATH', ''):
        try:
            asyncio.run(read_staged_review())
        except errors.ForbiddenError as exc:
            assert 'CODE_REVIEW_LOCAL_REPOSITORY_PATH' in str(exc)
        else:
            raise AssertionError('read_staged_review should reject an unconfigured repository')


def test_read_staged_review_uses_read_only_git_commands(tmp_path: Path) -> None:
    (tmp_path / '.git').mkdir()
    outputs = iter(
        (
            b'backend/backend/app/example.py\0',
            b'diff --git a/backend/backend/app/example.py b/backend/backend/app/example.py\n+new file mode 100644\n',
            b'0123456789abcdef0123456789abcdef01234567\n',
        )
    )
    commands: list[tuple[str, ...]] = []

    async def create_process(*args: str, **_kwargs: object) -> _Process:  # ruff: ignore[unused-async]
        commands.append(args)
        return _Process(next(outputs))

    with (
        patch.object(settings, 'CODE_REVIEW_LOCAL_REPOSITORY_PATH', str(tmp_path)),
        patch('asyncio.create_subprocess_exec', AsyncMock(side_effect=create_process)),
    ):
        files, snapshot, task = asyncio.run(read_staged_review())

    assert files == ['backend/backend/app/example.py']
    assert snapshot is not None
    assert task is not None
    assert task.repository == 'local/staged'
    assert task.diff.startswith('diff --git')
    git_arguments = [command[6:] for command in commands]
    assert git_arguments == [
        ('diff', '--cached', '--name-only', '-z', '--'),
        (
            'diff',
            '--cached',
            '--no-ext-diff',
            '--no-textconv',
            '--',
            ':(glob)frontend/src/**/*.vue',
            ':(glob)frontend/src/**/*.ts',
            ':(glob)frontend/src/**/*.js',
            ':(glob)backend/backend/app/**/*.py',
        ),
        ('rev-parse', 'HEAD'),
    ]
    assert all('update-index' not in command and 'add' not in command for command in git_arguments)
