import asyncio

from pathlib import Path
from unittest.mock import patch

from dulwich import porcelain

from backend.app.code_review.service.local_staged_service import read_staged_review
from backend.common.exception import errors
from backend.core.conf import settings


def test_read_staged_review_requires_configured_repository() -> None:
    with patch.object(settings, 'CODE_REVIEW_LOCAL_REPOSITORY_PATH', ''):
        try:
            asyncio.run(read_staged_review())
        except errors.ForbiddenError as exc:
            assert 'CODE_REVIEW_LOCAL_REPOSITORY_PATH' in str(exc)
        else:
            raise AssertionError('read_staged_review should reject an unconfigured repository')


def test_read_staged_review_keeps_temporary_objects_in_memory(tmp_path: Path) -> None:
    source = tmp_path / 'backend' / 'backend' / 'app' / 'example.py'
    source.parent.mkdir(parents=True)
    source.write_text('value = 1\n', encoding='utf-8')

    repo = porcelain.init(tmp_path)
    porcelain.add(repo, paths=[str(source.relative_to(tmp_path))])
    porcelain.commit(
        repo,
        message=b'initial commit',
        author=b'Test <test@example.com>',
        committer=b'Test <test@example.com>',
    )
    source.write_text('value = 2\n', encoding='utf-8')
    porcelain.add(repo, paths=[str(source.relative_to(tmp_path))])
    object_files_before = sorted(
        path.relative_to(repo.path) for path in Path(repo.path, 'objects').rglob('*') if path.is_file()
    )

    with patch.object(settings, 'CODE_REVIEW_LOCAL_REPOSITORY_PATH', str(tmp_path)):
        result = asyncio.run(read_staged_review())

    object_files_after = sorted(
        path.relative_to(repo.path) for path in Path(repo.path, 'objects').rglob('*') if path.is_file()
    )

    assert result.files == ['backend/backend/app/example.py']
    assert result.snapshot is not None
    assert result.task is not None
    assert result.task.repository == 'local/staged'
    assert result.task.diff.startswith('diff --git')
    assert object_files_after == object_files_before
