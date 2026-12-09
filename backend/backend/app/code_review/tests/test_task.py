import asyncio
from unittest.mock import AsyncMock

import pytest

from pydantic import ValidationError

from backend.app.code_review.crud.crud_task import code_review_task_dao
from backend.app.code_review.schema.task import CreateCodeReviewTaskParam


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


def test_task_list_orders_latest_first() -> None:
    statement = asyncio.run(code_review_task_dao.get_select())
    sql = str(statement)

    assert 'code_review_task.deleted' in sql
    assert 'ORDER BY code_review_task.created_time DESC' in sql
