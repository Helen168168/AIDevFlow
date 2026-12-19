import asyncio

from unittest.mock import AsyncMock, MagicMock, patch

from backend.app.token_analysis.service.usage_service import TokenUsageService


def test_sync_does_not_rewrite_existing_usage_records() -> None:
    record = {
        'provider_call_id': 'response-1',
        'project_id': 'project',
        'project_name': 'project',
        'task_id': None,
        'task_name': None,
        'model': 'model',
        'input_tokens': 10,
        'output_tokens': 5,
        'cached_input_tokens': 0,
        'cache_included_in_input': True,
        'occurred_at': None,
    }
    db = AsyncMock()
    persisted_rows = MagicMock()
    persisted_rows.all.return_value = []
    db.scalars.side_effect = [['response-1'], persisted_rows]

    with patch.object(TokenUsageService, '_collect', return_value=[record]):
        result = asyncio.run(TokenUsageService().sync_and_get(db))

    db.execute.assert_not_awaited()
    db.commit.assert_not_awaited()
    assert result.imported_count == 1


def test_sync_sets_created_time_for_bulk_insert() -> None:
    record = {
        'provider_call_id': 'response-1',
        'project_id': 'project',
        'project_name': 'project',
        'task_id': None,
        'task_name': None,
        'model': 'model',
        'input_tokens': 10,
        'output_tokens': 5,
        'cached_input_tokens': 0,
        'cache_included_in_input': True,
        'occurred_at': None,
    }
    db = AsyncMock()
    persisted_rows = MagicMock()
    persisted_rows.all.return_value = []
    db.scalars.side_effect = [[], persisted_rows]

    with patch.object(TokenUsageService, '_collect', return_value=[record]):
        asyncio.run(TokenUsageService().sync_and_get(db))

    statement = db.execute.await_args.args[0]
    assert any(key.startswith('created_time') for key in statement.compile().params)
    db.commit.assert_awaited_once()


def test_path_key_matches_windows_paths_case_insensitively() -> None:
    service = TokenUsageService()

    assert service._path_key('D:\\AIDevFlow') == service._path_key('d:\\AIDevFlow\\')
