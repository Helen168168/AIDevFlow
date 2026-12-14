import asyncio

from pathlib import Path
from unittest.mock import AsyncMock, patch

from backend.app.agent.code_review.state import AgentExecutionError, ModelUsage
from backend.app.code_review.debug import (
    SAMPLE_SHA,
    load_json_input,
    load_local_input,
    run_debug,
    sanitize_failure_sample,
)
from backend.app.code_review.schema.task import CreateCodeReviewTaskParam
from backend.core.conf import settings

FIXTURE = Path(__file__).parent / 'fixtures' / 'failures' / 'sanitized_model_failure.json'


def test_json_fixture_uses_shared_schema() -> None:
    result = load_json_input(FIXTURE)

    assert isinstance(result, CreateCodeReviewTaskParam)
    assert result.repository == 'sample/repository'
    assert result.commit_sha == SAMPLE_SHA


def test_local_diff_uses_read_only_git_data() -> None:
    def fake_git(*args: str) -> str:
        values = {
            ('diff', 'HEAD~1'): 'diff --git a/backend/backend/app/a.py b/backend/backend/app/a.py\n+new',
            ('log', '-1', '--format=%B'): 'local change',
            ('rev-parse', 'HEAD'): 'a' * 40,
        }
        return values[args]

    with patch('backend.app.code_review.debug._git', side_effect=fake_git):
        result = load_local_input(repository='example/repo', base='HEAD~1', staged=False)

    assert result.repository == 'example/repo'
    assert result.commit_message == 'local change'
    assert result.diff.startswith('diff --git')


def test_failure_sample_removes_identifiers_and_common_secrets() -> None:
    source = CreateCodeReviewTaskParam(
        repository='private/repository',
        pull_request_number=42,
        commit_sha='a' * 40,
        commit_message='developer@example.com changed a secret',
        diff=(
            'diff --git a/backend/backend/app/a.py b/backend/backend/app/a.py\n'
            '@@ -1 +1 @@\n-password=visible\n+authorization=Bearer abc.def\n'
        ),
        ci_results=[{
            'name': 'test',
            'status': 'completed',
            'conclusion': 'failure',
            'details_url': 'https://github.com/private/repository/actions/1',
        }],
    )

    sanitized = sanitize_failure_sample(source)
    serialized = sanitized.model_dump_json()

    assert sanitized.repository == 'sample/repository'
    assert sanitized.commit_sha == SAMPLE_SHA
    assert 'visible' not in serialized
    assert 'abc.def' not in serialized
    assert 'developer@example.com' not in serialized
    assert 'github.com/private' not in serialized


def test_prompt_stage_runs_without_model_call() -> None:
    source = load_json_input(FIXTURE)

    output = asyncio.run(run_debug(source, stage='prompt'))

    assert 'code-review agent' in output['system_prompt']
    assert SAMPLE_SHA in output['user_prompt']


def test_mocked_llm_failure_is_reproducible_without_model_cost() -> None:
    source = load_json_input(FIXTURE)
    failure = AgentExecutionError(
        'simulated model timeout',
        model_usage=ModelUsage(model='mock-llm', duration_ms=10, succeeded=False, error='timeout'),
        tool_calls=[],
    )

    with (
        patch.object(settings, 'CODE_REVIEW_AGENT_MODE', 'openai'),
        patch('backend.app.agent.code_review.nodes._review_batch', AsyncMock(side_effect=failure)),
    ):
        output = asyncio.run(run_debug(source, stage='agent'))

    assert output['build_allowed'] is False
    assert output['report']['unreviewed_files'][0]['reason'].startswith('Batch execution failed')
