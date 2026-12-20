import asyncio

from unittest.mock import AsyncMock, patch

import pytest

from pydantic import ValidationError
from starlette.background import BackgroundTasks

from backend.app.code_review.api.v1.task import (
    create_code_review_task,
    create_local_staged_review,
    preview_local_staged_review,
    router,
)
from backend.app.code_review.crud.crud_task import code_review_task_dao
from backend.app.code_review.model import CodeReviewTask
from backend.app.code_review.schema.task import (
    CodeReviewTaskExecutionDetail,
    CreateCodeReviewTaskParam,
    StagedReviewResult,
)
from backend.app.code_review.security import verify_code_review_ci_token
from backend.app.code_review.service.review_service import code_review_service
from backend.app.code_review.service.task_service import code_review_task_service
from backend.common.exception import errors
from backend.core.conf import settings


def build_task_param() -> CreateCodeReviewTaskParam:
    """构造有效的代码审查任务参数。"""
    return CreateCodeReviewTaskParam(
        repository='OpenAI/AIDevFlow',
        pull_request_number=12,
        commit_sha='A' * 40,
        commit_message='feat: add code push records',
        diff='diff --git a/app.py b/app.py',
        ci_results=[
            {
                'name': 'test',
                'status': 'completed',
                'conclusion': 'success',
                'details_url': 'https://github.com/openai/aidevflow/actions/runs/1',
            },
        ],
    )


def test_ci_token_auth_accepts_configured_token() -> None:
    with patch.object(settings, 'CODE_REVIEW_CI_TOKEN', 'ci-secret'):
        asyncio.run(verify_code_review_ci_token('ci-secret'))


@pytest.mark.parametrize('token', [None, '', 'wrong-secret'])
def test_ci_token_auth_rejects_missing_or_invalid_token(token: str | None) -> None:
    with (
        patch.object(settings, 'CODE_REVIEW_CI_TOKEN', 'ci-secret'),
        pytest.raises(errors.TokenError),
    ):
        asyncio.run(verify_code_review_ci_token(token))


def test_ci_token_auth_fails_closed_without_configuration() -> None:
    with (
        patch.object(settings, 'CODE_REVIEW_CI_TOKEN', ''),
        pytest.raises(errors.TokenError),
    ):
        asyncio.run(verify_code_review_ci_token('any-token'))


@pytest.mark.parametrize(
    ('path', 'method'),
    [('', 'POST'), ('/{task_id}/ci-result', 'GET')],
)
def test_ci_routes_require_independent_token_auth(path: str, method: str) -> None:
    route = next(route for route in router.routes if route.path == path and method in route.methods)

    assert any(dependency.dependency is verify_code_review_ci_token for dependency in route.dependencies)


def test_task_param_normalizes_idempotency_fields() -> None:
    param = build_task_param()

    assert param.repository == 'openai/aidevflow'
    assert param.commit_sha == 'a' * 40
    assert param.commit_message == 'feat: add code push records'


def test_task_param_rejects_short_commit_sha() -> None:
    with pytest.raises(ValidationError):
        CreateCodeReviewTaskParam(
            repository='openai/aidevflow',
            pull_request_number=12,
            commit_sha='abc',
            diff='diff content',
        )


def test_create_returns_new_task_id() -> None:
    db = AsyncMock()
    db.scalar.return_value = 'new-task-id'

    task_id = asyncio.run(code_review_task_dao.create_or_get(db, build_task_param()))

    assert task_id == 'new-task-id'
    assert db.scalar.await_count == 1


def test_create_returns_existing_task_id_on_conflict() -> None:
    db = AsyncMock()
    db.scalar.side_effect = [None, 'existing-task-id']

    task_id = asyncio.run(code_review_task_dao.create_or_get(db, build_task_param()))

    assert task_id == 'existing-task-id'
    assert db.scalar.await_count == 2


def test_create_schedules_dispatch_after_response() -> None:
    db = AsyncMock()
    background_tasks = BackgroundTasks()

    with patch.object(
        code_review_task_service,
        'create',
        AsyncMock(return_value=type('Result', (), {'task_id': 'new-task-id'})()),
    ):
        response = asyncio.run(create_code_review_task(background_tasks, db, build_task_param()))

    assert response.data.task_id == 'new-task-id'
    db.commit.assert_awaited_once()
    assert len(background_tasks.tasks) == 1
    assert background_tasks.tasks[0].args == ('new-task-id',)


def test_create_local_staged_review_persists_pending_without_dispatch() -> None:
    db = AsyncMock()
    local_task = CreateCodeReviewTaskParam(
        repository='local/staged',
        pull_request_number=1,
        commit_sha='b' * 40,
        commit_message='本地暂存区快照',
        diff='diff --git a/backend/app.py b/backend/app.py',
    )

    with (
        patch(
            'backend.app.code_review.api.v1.task.read_staged_review',
            AsyncMock(
                return_value=StagedReviewResult(
                    files=['backend/app.py'],
                    snapshot='b' * 40,
                    task=local_task,
                )
            ),
        ),
        patch.object(
            code_review_service,
            'create',
            AsyncMock(return_value=type('Result', (), {'task_id': 'local-task-id'})()),
        ) as create_mock,
        patch(
            'backend.app.task.tasks.code_review.tasks.dispatch_code_review',
        ) as dispatch_mock,
    ):
        response = asyncio.run(create_local_staged_review(db))

    assert response.data.task_id == 'local-task-id'
    create_mock.assert_awaited_once_with(db=db, obj=local_task)
    db.commit.assert_awaited_once()
    dispatch_mock.assert_not_called()


def test_preview_local_staged_review_serializes_result_model() -> None:
    staged_review = StagedReviewResult(
        files=['backend/app.py'],
        snapshot='b' * 40,
    )

    with patch(
        'backend.app.code_review.api.v1.task.read_staged_review',
        AsyncMock(return_value=staged_review),
    ):
        response = asyncio.run(preview_local_staged_review())

    assert response.data.files == ['backend/app.py']
    assert response.data.snapshot == 'b' * 40


def test_task_list_orders_latest_first() -> None:
    statement = asyncio.run(code_review_task_dao.get_select())
    sql = str(statement)

    assert 'code_review_task.deleted' in sql
    assert 'ORDER BY code_review_task.created_time DESC' in sql


def test_task_list_transforms_orm_rows_before_pagination_serialization() -> None:
    db = AsyncMock()
    task = CodeReviewTask(
        repository='openai/aidevflow',
        pull_request_number=12,
        commit_sha='a' * 40,
        commit_message='feat: add code push records',
        diff='diff content',
        ci_results=[],
    )
    task.id = 1

    with (
        patch.object(code_review_task_dao, 'get_select', AsyncMock(return_value='statement')),
        patch(
            'backend.app.code_review.service.task_service.paging_data',
            AsyncMock(return_value={'items': []}),
        ) as paging_mock,
    ):
        asyncio.run(code_review_task_service.get_list(db=db))

    transformer = paging_mock.await_args.kwargs['transformer']
    item = transformer([task])[0]
    assert item.task_id == task.task_id
    assert 'attempts' not in item.model_dump()


def test_execution_detail_contract_includes_batch_data() -> None:
    detail = CodeReviewTaskExecutionDetail.model_validate({
        'id': 1,
        'task_id': 'task-id',
        'repository': 'openai/aidevflow',
        'pull_request_number': 12,
        'commit_sha': 'a' * 40,
        'commit_message': 'feat: add code push records',
        'ci_results': [],
        'status': 'failed',
        'created_time': '2026-12-10T04:53:02Z',
        'failure_reason': '模型调用超时',
        'attempts': [{
            'attempt_number': 1,
            'status': 'failed',
            'model': 'test-model',
            'instruction_version': 'v1',
            'tool_calls': [],
            'batch_executions': [{
                'batch_number': 1,
                'side': 'backend',
                'files': [{'path': 'backend/app.py', 'old_lines': '1-3', 'new_lines': '1-4'}],
                'estimated_input_tokens': 128,
                'status': 'failed',
                'duration_ms': 120_000,
                'error': '模型调用超时',
            }],
            'failure_reason': '模型调用超时',
            'started_time': '2026-12-10T04:53:03Z',
            'finished_time': '2026-12-10T04:55:03Z',
            'duration_ms': 120_000,
        }],
        'usage': {'model_duration_ms': 120_000},
    })

    batch = detail.attempts[0].batch_executions[0]
    assert batch.files[0].path == 'backend/app.py'
    assert batch.status == 'failed'
    assert detail.usage.model_duration_ms == 120_000
