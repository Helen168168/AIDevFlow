import asyncio

from unittest.mock import AsyncMock, patch

import pytest

from pydantic import ValidationError
from starlette.background import BackgroundTasks

from backend.app.code_review.api.v1.task import create_code_review_task
from backend.app.code_review.crud.crud_task import code_review_task_dao
from backend.app.code_review.model import CodeReviewTask
from backend.app.code_review.schema.task import (
    CodeReviewReport,
    CodeReviewSuggestion,
    CodeReviewTaskExecutionDetail,
    CreateCodeReviewTaskParam,
    UnreviewedCodeReviewFile,
)
from backend.app.code_review.service.task_service import code_review_task_service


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


def test_ci_gate_blocks_findings_and_incomplete_coverage() -> None:
    report = CodeReviewReport(
        commit_sha='a' * 40,
        suggestions=[CodeReviewSuggestion(
            rule='state transitions must be validated by the service layer',
            problem_and_impact='unsafe state transition',
            code_location='backend/app.py:10',
            evidence='diff',
            recommendation='validate the state first',
            handling_level='blocking',
            conclusion='supported',
        )],
        unreviewed_files=[UnreviewedCodeReviewFile(path='frontend/src/app.ts', reason='token budget exceeded')],
    )

    reasons = code_review_task_service.get_blocking_reasons(report)

    assert reasons == [
        'backend/app.py:10: unsafe state transition',
        'frontend/src/app.ts: review incomplete (token budget exceeded)',
    ]


def test_ci_gate_allows_clean_complete_report() -> None:
    report = CodeReviewReport(commit_sha='a' * 40)

    assert code_review_task_service.get_blocking_reasons(report) == []


def test_ci_gate_does_not_block_advisory_maintainability_findings() -> None:
    report = CodeReviewReport(
        commit_sha='a' * 40,
        suggestions=[CodeReviewSuggestion(
            rule='keep service orchestration readable',
            problem_and_impact='the method has a high future extension cost',
            code_location='backend/app.py:10',
            evidence='the changed method combines three independent orchestration steps',
            recommendation='extract named orchestration helpers',
            handling_level='advisory',
            conclusion='supported',
        )],
    )

    assert code_review_task_service.get_blocking_reasons(report) == []
