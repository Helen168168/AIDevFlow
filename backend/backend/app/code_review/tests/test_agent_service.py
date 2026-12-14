import asyncio

from backend.app.agent.code_review.state import CodeReviewInput
from backend.app.code_review.schema.task import CodeReviewReport, CodeReviewSuggestion
from backend.app.code_review.service.agent_service import AgentResult, ProjectRuleSearch, code_review_agent_service
from backend.app.code_review.service.diff_service import diff_preparation_service


def build_model_task() -> CodeReviewInput:
    return CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=12,
        commit_sha='a' * 40,
        commit_message='test worker',
        diff='diff --git a/app.py b/app.py',
        ci_results=[],
    )


def test_rule_search_returns_real_path_and_records_trace() -> None:
    search = ProjectRuleSearch()

    result = search.search('命名')

    assert 'docs/standards' in result
    assert search.calls[0]['query'] == '命名'
    assert search.calls[0]['succeeded'] is True
    assert search.calls[0]['matched_paths']


def test_mock_agent_returns_report_for_original_commit() -> None:
    result = asyncio.run(code_review_agent_service.run(build_model_task()))

    assert result.report.commit_sha == 'a' * 40
    assert result.report.suggestions == []
    assert result.model_calls[0].model == 'mock'


def test_diff_preparation_keeps_only_documented_frontend_and_backend_scope() -> None:
    diff = ''.join([
        'diff --git a/dist/app.js b/dist/app.js\n+generated bundle\n',
        'diff --git a/assets/logo.png b/assets/logo.png\n+Binary files differ\n',
        'diff --git a/frontend/src/app.ts b/frontend/src/app.ts\n@@ -1 +1 @@\n-old\n+new\n',
        'diff --git a/backend/backend/app/demo.py b/backend/backend/app/demo.py\n@@ -1 +1 @@\n-old\n+new\n',
        'diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml\n@@ -1 +1 @@\n-old\n+new\n',
    ])

    prepared = diff_preparation_service.prepare(diff, max_tokens=1000, model='gpt-5-mini')

    assert [batch.side for batch in prepared.batches] == ['frontend', 'backend']
    assert 'frontend/src/app.ts' in prepared.batches[0].content
    assert 'backend/backend/app/demo.py' in prepared.batches[1].content
    assert {item.path for item in prepared.skipped_files} == {
        'dist/app.js', 'assets/logo.png', '.github/workflows/ci.yml'
    }


def test_diff_preparation_splits_batches_by_token_budget() -> None:
    diff = ''.join(
        f'diff --git a/backend/backend/app/file{index}.py b/backend/backend/app/file{index}.py\n'
        f'@@ -1 +1 @@\n-old\n+{"new " * 10}\n'
        for index in range(3)
    )

    prepared = diff_preparation_service.prepare(diff, max_tokens=70, model='gpt-5-mini')

    assert len(prepared.batches) >= 2
    assert all(batch.content.startswith('diff --git ') for batch in prepared.batches)
    assert all(batch.side == 'backend' for batch in prepared.batches)


def test_diff_preparation_never_mixes_frontend_and_backend() -> None:
    diff = ''.join([
        'diff --git a/backend/backend/app/a.py b/backend/backend/app/a.py\n@@ -1 +1 @@\n-a\n+b\n',
        'diff --git a/frontend/src/a.ts b/frontend/src/a.ts\n@@ -1 +1 @@\n-a\n+b\n',
    ])

    prepared = diff_preparation_service.prepare(diff, max_tokens=1000, model='gpt-5-mini')

    assert len(prepared.batches) == 2
    assert 'backend/' not in prepared.batches[0].content
    assert 'frontend/' not in prepared.batches[1].content


def test_large_hunk_is_split_with_reconstructed_line_ranges() -> None:
    body = ''.join(f' line {index}\n' for index in range(20))
    diff = (
        'diff --git a/backend/backend/app/a.py b/backend/backend/app/a.py\n'
        '--- a/backend/backend/app/a.py\n+++ b/backend/backend/app/a.py\n'
        f'@@ -10,20 +20,20 @@ def demo():\n{body}'
    )

    prepared = diff_preparation_service.prepare(diff, max_tokens=80, model='gpt-5-mini')

    assert len(prepared.batches) > 1
    headers = [line for batch in prepared.batches for line in batch.content.splitlines() if line.startswith('@@ ')]
    assert headers[0].startswith('@@ -10,')
    assert any('+20,' not in header for header in headers[1:])
    assert prepared.batches[0].line_ranges[0]['path'] == 'backend/backend/app/a.py'
    assert prepared.batches[0].line_ranges[0]['new_lines'].startswith('20')
    assert not prepared.unreviewed_files


def test_oversized_single_line_is_recorded_as_unreviewed_without_fragmenting_it() -> None:
    huge_line = '+' + ('x' * 1000) + '\n'
    diff = (
        'diff --git a/frontend/src/a.ts b/frontend/src/a.ts\n'
        '@@ -1,1 +1,1 @@\n-old\n' + huge_line
    )

    prepared = diff_preparation_service.prepare(diff, max_tokens=150, model='gpt-5-mini')

    assert prepared.unreviewed_files[0].path == 'frontend/src/a.ts'
    assert all(huge_line not in batch.content for batch in prepared.batches)


def test_report_validation_rejects_location_outside_diff() -> None:
    task = build_model_task()
    result = AgentResult(
        report=CodeReviewReport(
            commit_sha=task.commit_sha,
            suggestions=[
                CodeReviewSuggestion(
                    problem_and_impact='可能出错',
                    code_location='other.py:1',
                    evidence='缺少证据',
                    recommendation='人工检查',
                    conclusion='needs_human_verification',
                )
            ],
        )
    )

    try:
        code_review_agent_service.validate(task, result)
    except ValueError as exc:
        assert '不属于本次差异' in str(exc)
    else:
        raise AssertionError('应拒绝差异外的代码位置')


def test_mock_agent_records_planned_and_completed_batches() -> None:
    task = build_model_task()
    task = CodeReviewInput(
        repository=task.repository,
        pull_request_number=task.pull_request_number,
        commit_sha=task.commit_sha,
        commit_message=task.commit_message,
        ci_results=task.ci_results,
        diff=(
            'diff --git a/frontend/src/app.ts b/frontend/src/app.ts\n'
            '@@ -1 +1 @@\n-old\n+new\n'
        ),
    )
    snapshots: list[list[dict[str, object]]] = []

    async def record(batch_executions: list[dict[str, object]]) -> None:
        snapshots.append([dict(item) for item in batch_executions])

    asyncio.run(code_review_agent_service.run(task, batch_progress=record))

    assert snapshots[0][0]['status'] == 'not_started'
    assert snapshots[-1][0]['status'] == 'completed'
    assert snapshots[-1][0]['side'] == 'frontend'
    assert snapshots[-1][0]['estimated_input_tokens']
    assert snapshots[-1][0]['files'] == [
        {'path': 'frontend/src/app.ts', 'old_lines': '1', 'new_lines': '1'}
    ]
