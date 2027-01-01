import asyncio
import json

from unittest.mock import patch

from backend.app.code_review.agent import (
    ARCHITECTURE_RULE_PATH,
    AgentResult,
    CodeReviewInput,
    build_review_prompt,
    code_review_agent,
    load_review_context,
)
from backend.app.code_review.schema.task import CodeReviewReport, CodeReviewSuggestion
from backend.app.code_review.service.diff_service import diff_preparation_service
from backend.app.code_review.validator.report_validator import ParsedLocation, _changed_line_ranges, _parse_locations


def test_windows_diff_keeps_line_ranges_on_the_same_path() -> None:
    diff = 'diff --git a/file.py b/file.py\r\n@@ -2 +2 @@\r\n-old\r\n+new\r\n'
    assert _changed_line_ranges(diff) == {'file.py': [(2, 2)]}


def test_long_review_annotation_keeps_each_line_separate() -> None:
    agent = 'backend/backend/app/code_review/agent/review_agent.py'
    subagents = 'backend/backend/app/code_review/agent/subagents.py'
    location = (
        f'{agent} (line 7 removed deepagents import); '
        f'{subagents} (line 2 added agent_foundation import, line 26 changed return type to list[SubagentConfig])'
    )
    assert _parse_locations(location) == [
        ParsedLocation(agent, 7, 7),
        ParsedLocation(subagents, 2, 2),
        ParsedLocation(subagents, 26, 26),
    ]


def build_model_task() -> CodeReviewInput:
    return CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=12,
        commit_sha='a' * 40,
        commit_message='test worker',
        diff=('diff --git a/backend/backend/app/demo.py b/backend/backend/app/demo.py\n@@ -1 +1 @@\n-old\n+new\n'),
        ci_results=[],
    )


def test_review_prompt_requires_architecture_check_first() -> None:
    task = build_model_task()
    context = load_review_context()

    prompt = json.loads(
        build_review_prompt(task, task.diff, context=context, side='backend', batch_number=1, batch_count=1),
    )

    assert prompt['review_order'][0] == 'architecture_and_layering'
    assert prompt['review_order'][1] == 'readability_maintainability_and_extension_cost'
    assert 'static_quality_gates' in prompt['excluded_review_scope']
    assert 'problem_and_impact' in prompt['finding_requirements']
    assert prompt['architecture_rule']['path'] == ARCHITECTURE_RULE_PATH
    assert prompt['architecture_rule']['content'] == context.rule_content


def test_agent_returns_report_for_original_commit() -> None:
    task = build_model_task()
    tools = []

    class FakeAgent:
        async def ainvoke(self, _input: object) -> dict[str, object]:
            await tools[0](1)
            await tools[1](1, [])
            return {'status': 'completed', 'messages': [], 'structured_response': {'commit_sha': task.commit_sha}}

    def create_agent(**kwargs: object) -> FakeAgent:
        tools.extend(kwargs['tools'])
        return FakeAgent()

    with (
        patch('backend.app.code_review.agent.review_agent.CodeReviewAgent._create_model'),
        patch('backend.app.code_review.agent.review_agent.create_agent', side_effect=create_agent),
    ):
        result = asyncio.run(code_review_agent.run(task))

    assert result.report.commit_sha == 'a' * 40
    assert result.report.suggestions == []
    assert result.model_calls[0].model == 'gpt-5-mini'


def test_diff_preparation_keeps_only_documented_frontend_and_backend_scope() -> None:
    diff = (
        'diff --git a/dist/app.js b/dist/app.js\n+generated bundle\n'
        'diff --git a/assets/logo.png b/assets/logo.png\n+Binary files differ\n'
        'diff --git a/frontend/src/app.ts b/frontend/src/app.ts\n@@ -1 +1 @@\n-old\n+new\n'
        'diff --git a/backend/backend/app/demo.py b/backend/backend/app/demo.py\n@@ -1 +1 @@\n-old\n+new\n'
        'diff --git a/.github/workflows/ci.yml b/.github/workflows/ci.yml\n@@ -1 +1 @@\n-old\n+new\n'
    )

    prepared = diff_preparation_service.prepare(diff, max_tokens=1000, model='gpt-5-mini')

    assert [batch.side for batch in prepared.batches] == ['mixed']
    assert 'frontend/src/app.ts' in prepared.batches[0].content
    assert 'backend/backend/app/demo.py' in prepared.batches[0].content
    assert {item.path for item in prepared.skipped_files} == {
        'dist/app.js',
        'assets/logo.png',
        '.github/workflows/ci.yml',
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


def test_diff_preparation_keeps_complete_pr_when_it_fits() -> None:
    diff = (
        'diff --git a/backend/backend/app/a.py b/backend/backend/app/a.py\n@@ -1 +1 @@\n-a\n+b\n'
        'diff --git a/frontend/src/a.ts b/frontend/src/a.ts\n@@ -1 +1 @@\n-a\n+b\n'
    )

    prepared = diff_preparation_service.prepare(diff, max_tokens=1000, model='gpt-5-mini')

    assert len(prepared.batches) == 1
    assert prepared.batches[0].side == 'mixed'
    assert 'backend/' in prepared.batches[0].content
    assert 'frontend/' in prepared.batches[0].content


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
    diff = 'diff --git a/frontend/src/a.ts b/frontend/src/a.ts\n@@ -1,1 +1,1 @@\n-old\n' + huge_line

    prepared = diff_preparation_service.prepare(diff, max_tokens=150, model='gpt-5-mini')

    assert prepared.unreviewed_files[0].path == 'frontend/src/a.ts'
    assert all(huge_line not in batch.content for batch in prepared.batches)


def test_binary_file_is_filtered_before_review_scope() -> None:
    diff = (
        'diff --git a/backend/backend/app/payload.py b/backend/backend/app/payload.py\nGIT binary patch\nliteral 1\nA\n'
    )

    prepared = diff_preparation_service.prepare(diff, max_tokens=1000, model='gpt-5-mini')

    assert not prepared.batches
    assert prepared.skipped_files[0].path == 'backend/backend/app/payload.py'
    assert '二进制' in prepared.skipped_files[0].reason


def test_line_ranges_keep_hunks_separate_and_preserve_zero_ranges() -> None:
    diff = (
        'diff --git a/backend/backend/app/a.py b/backend/backend/app/a.py\n'
        '@@ -0,0 +1,2 @@\n+one\n+two\n'
        '@@ -10,2 +12,0 @@\n-old\n-lines\n'
    )

    prepared = diff_preparation_service.prepare(diff, max_tokens=1000, model='gpt-5-mini')

    assert list(prepared.batches[0].line_ranges) == [
        {'path': 'backend/backend/app/a.py', 'old_lines': '', 'new_lines': '1-2'},
        {'path': 'backend/backend/app/a.py', 'old_lines': '10-11', 'new_lines': ''},
    ]


def test_report_validation_rejects_location_outside_diff() -> None:
    task = build_model_task()
    result = AgentResult(
        report=CodeReviewReport(
            commit_sha=task.commit_sha,
            suggestions=[
                CodeReviewSuggestion(
                    rule='所有发现必须位于本次差异中',
                    problem_and_impact='可能出错',
                    code_location='other.py:1',
                    evidence='缺少证据',
                    recommendation='人工检查',
                    handling_level='blocking',
                    conclusion='needs_human_verification',
                )
            ],
        )
    )

    try:
        code_review_agent.validate(task, result)
    except ValueError as exc:
        assert 'outside the supplied diff' in str(exc)
    else:
        raise AssertionError('应拒绝差异外的代码位置')


def test_report_validation_accepts_multiple_deleted_locations() -> None:
    task = CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=12,
        commit_sha='a' * 40,
        commit_message='remove legacy agent',
        ci_results=[],
        diff=(
            'diff --git a/backend/backend/app/agent/code_review/__init__.py '
            'b/backend/backend/app/agent/code_review/__init__.py\n'
            'deleted file mode 100644\n'
            'diff --git a/backend/backend/app/agent/code_review/graph.py '
            'b/backend/backend/app/agent/code_review/graph.py\n'
            'deleted file mode 100644\n'
        ),
    )
    result = AgentResult(
        report=CodeReviewReport(
            commit_sha=task.commit_sha,
            suggestions=[
                CodeReviewSuggestion(
                    rule='legacy agent removal must remain complete',
                    problem_and_impact='partial removal leaves dead imports',
                    code_location=(
                        'backend/backend/app/agent/code_review/__init__.py (deleted), '
                        'backend/backend/app/agent/code_review/graph.py (deleted)'
                    ),
                    evidence='both deleted files are part of the supplied diff',
                    recommendation='remove all legacy imports in the same change',
                    handling_level='blocking',
                    conclusion='supported',
                )
            ],
        ),
    )

    code_review_agent.validate(task, result)


def test_report_validation_accepts_deleted_location_with_model_summary_suffix() -> None:
    task = CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=12,
        commit_sha='a' * 40,
        commit_message='remove legacy order module',
        ci_results=[],
        diff=(
            'diff --git a/backend/backend/app/order/api/__init__.py '
            'b/backend/backend/app/order/api/__init__.py\n'
            'deleted file mode 100644\n'
        ),
    )
    result = AgentResult(
        report=CodeReviewReport(
            commit_sha=task.commit_sha,
            suggestions=[
                CodeReviewSuggestion(
                    rule='legacy module removal must remain complete',
                    problem_and_impact='partial removal leaves dead imports',
                    code_location=(
                        'backend/backend/app/order/api/__init__.py (deleted) '
                        '+ 6 other order module files deleted'
                    ),
                    evidence='the explicit deleted file is part of the supplied diff',
                    recommendation='remove all legacy imports in the same change',
                    handling_level='blocking',
                    conclusion='supported',
                )
            ],
        ),
    )

    code_review_agent.validate(task, result)


def test_report_validation_accepts_common_location_formats_and_renames() -> None:
    task = CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=12,
        commit_sha='a' * 40,
        commit_message='rename module',
        ci_results=[],
        diff=(
            'diff --git a/backend/backend/app/old_name.py b/backend/backend/app/new_name.py\n'
            'similarity index 90%\n'
            'rename from backend/backend/app/old_name.py\n'
            'rename to backend/backend/app/new_name.py\n'
            '@@ -1 +1 @@\n-old\n+new\n'
        ),
    )

    for code_location in (
        'backend/backend/app/new_name.py:1',
        '`b/backend/backend/app/new_name.py#L1`',
        'backend/backend/app/new_name.py (new)',
        'backend/backend/app/new_name.py [added]',
        'backend/backend/app/new_name.py (modified)',
        'backend/backend/app/new_name.py (新增文件)',
        'backend/backend/app/new_name.py [created by this change]',
        'backend/backend/app/new_name.py, line 1 (import statement)',
        'backend/backend/app/new_name.py (new route block, lines 1-1)',
        'backend/backend/app/old_name.py (renamed)',
        'backend/backend/app/old_name.py [renamed]; backend/backend/app/new_name.py:L1',
        'backend/backend/app/old_name.py (renamed) and backend/backend/app/new_name.py:1',
    ):
        result = AgentResult(
            report=CodeReviewReport(
                commit_sha=task.commit_sha,
                suggestions=[
                    CodeReviewSuggestion(
                        rule='renames must preserve behavior',
                        problem_and_impact='the renamed module changes behavior',
                        code_location=code_location,
                        evidence='the supplied diff changes the implementation',
                        recommendation='keep the behavior stable',
                        handling_level='blocking',
                        conclusion='supported',
                    )
                ],
            ),
        )

        code_review_agent.validate(task, result)


def test_report_validation_rejects_one_outside_location_among_valid_locations() -> None:
    task = build_model_task()
    result = AgentResult(
        report=CodeReviewReport(
            commit_sha=task.commit_sha,
            suggestions=[
                CodeReviewSuggestion(
                    rule='all locations must be changed',
                    problem_and_impact='one cited file is outside the diff',
                    code_location='backend/backend/app/demo.py:1, backend/backend/app/other.py:2',
                    evidence='the finding cites two files',
                    recommendation='cite only changed files',
                    handling_level='blocking',
                    conclusion='supported',
                )
            ],
        ),
    )

    try:
        code_review_agent.validate(task, result)
    except ValueError as exc:
        assert 'outside the supplied diff' in str(exc)
    else:
        raise AssertionError('all reported locations must belong to the diff')


def test_report_validation_parses_rule_paths_next_to_chinese_punctuation() -> None:
    task = build_model_task()
    result = AgentResult(
        report=CodeReviewReport(
            commit_sha=task.commit_sha,
            suggestions=[
                CodeReviewSuggestion(
                    rule='architecture layering',
                    problem_and_impact='business logic is in the API layer',
                    code_location='backend/backend/app/demo.py:1',
                    evidence=f'违反 {ARCHITECTURE_RULE_PATH}，应移动到 Service。',
                    recommendation='move the logic to a service',
                    handling_level='blocking',
                    conclusion='supported',
                )
            ],
        ),
    )

    code_review_agent.validate(task, result)


def test_report_validation_accepts_mandatory_architecture_rule_citation() -> None:
    task = build_model_task()
    result = AgentResult(
        report=CodeReviewReport(
            commit_sha=task.commit_sha,
            suggestions=[
                CodeReviewSuggestion(
                    rule='API / Router → Service → CRUD → Model → 数据库',
                    problem_and_impact='API 层包含业务逻辑，破坏分层依赖方向',
                    code_location='backend/backend/app/demo.py:1',
                    evidence=f'{ARCHITECTURE_RULE_PATH} 要求业务逻辑放在 Service 层',
                    recommendation='将业务逻辑移动到 Service 层',
                    handling_level='blocking',
                    conclusion='supported',
                )
            ],
        ),
    )

    code_review_agent.validate(task, result)


def test_agent_records_planned_and_completed_batches() -> None:
    task = build_model_task()
    task = CodeReviewInput(
        repository=task.repository,
        pull_request_number=task.pull_request_number,
        commit_sha=task.commit_sha,
        commit_message=task.commit_message,
        ci_results=task.ci_results,
        diff=('diff --git a/frontend/src/app.ts b/frontend/src/app.ts\n@@ -1 +1 @@\n-old\n+new\n'),
    )
    snapshots: list[list[dict[str, object]]] = []

    async def record(batch_executions: list[dict[str, object]]) -> None:  # ruff: ignore[unused-async]
        snapshots.append([dict(item) for item in batch_executions])

    tools = []

    class FakeAgent:
        async def ainvoke(self, _input: object) -> dict[str, object]:
            await tools[0](1)
            await tools[1](1, [])
            return {'status': 'completed', 'messages': [], 'structured_response': {'commit_sha': task.commit_sha}}

    def create_agent(**kwargs: object) -> FakeAgent:
        tools.extend(kwargs['tools'])
        return FakeAgent()

    with (
        patch('backend.app.code_review.agent.review_agent.CodeReviewAgent._create_model'),
        patch('backend.app.code_review.agent.review_agent.create_agent', side_effect=create_agent),
    ):
        asyncio.run(code_review_agent.run(task, batch_progress=record))

    assert snapshots[0][0]['status'] == 'not_started'
    assert snapshots[-1][0]['status'] == 'completed'
    assert snapshots[-1][0]['side'] == 'frontend'
    assert snapshots[-1][0]['estimated_input_tokens']
    assert snapshots[-1][0]['files'] == [{'path': 'frontend/src/app.ts', 'old_lines': '1', 'new_lines': '1'}]


def test_review_context_is_loaded_once_and_reused_for_all_batches() -> None:
    task = build_model_task()
    task = CodeReviewInput(
        repository=task.repository,
        pull_request_number=task.pull_request_number,
        commit_sha=task.commit_sha,
        commit_message=task.commit_message,
        ci_results=[],
        diff=(
            'diff --git a/frontend/src/app.ts b/frontend/src/app.ts\n@@ -1 +1 @@\n-old\n+new\n'
            'diff --git a/backend/backend/app/demo.py b/backend/backend/app/demo.py\n@@ -1 +1 @@\n-old\n+new\n'
        ),
    )
    context = load_review_context()
    tools = []

    class FakeAgent:
        async def ainvoke(self, _input: object) -> dict[str, object]:
            await tools[0](1)
            await tools[1](1, [])
            return {'status': 'completed', 'messages': [], 'structured_response': {'commit_sha': task.commit_sha}}

    def create_agent(**kwargs: object) -> FakeAgent:
        tools.extend(kwargs['tools'])
        return FakeAgent()

    with (
        patch('backend.app.code_review.agent.review_agent.load_review_context', return_value=context) as load,
        patch('backend.app.code_review.agent.review_agent.CodeReviewAgent._create_model'),
        patch('backend.app.code_review.agent.review_agent.create_agent', side_effect=create_agent) as create,
    ):
        asyncio.run(code_review_agent.run(task))

    load.assert_called_once_with()
    create.assert_called_once()
    assert tools[0].__self__.rule_content == context.rule_content


def test_report_validation_rejects_line_outside_changed_range() -> None:
    task = build_model_task()
    result = AgentResult(
        report=CodeReviewReport(
            commit_sha=task.commit_sha,
            suggestions=[
                CodeReviewSuggestion(
                    rule='architecture layering',
                    problem_and_impact='location is not changed',
                    code_location='backend/backend/app/demo.py:2',
                    evidence=ARCHITECTURE_RULE_PATH,
                    recommendation='cite the changed line',
                    handling_level='blocking',
                    conclusion='supported',
                )
            ],
        ),
    )

    try:
        code_review_agent.validate(task, result)
    except ValueError as exc:
        assert 'line is outside' in str(exc)
    else:
        raise AssertionError('a finding line must belong to the supplied diff')


def test_report_validation_accepts_location_range_containing_changed_lines() -> None:
    task = CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=12,
        commit_sha='a' * 40,
        commit_message='change usage service',
        ci_results=[],
        diff=(
            'diff --git a/backend/backend/app/token_analysis/service/usage_service.py '
            'b/backend/backend/app/token_analysis/service/usage_service.py\n'
            '@@ -29,2 +29,2 @@\n-old\n+new\n context\n'
            '@@ -59,2 +59,2 @@\n-old\n+new\n context\n'
        ),
    )
    result = AgentResult(
        report=CodeReviewReport(
            commit_sha=task.commit_sha,
            suggestions=[
                CodeReviewSuggestion(
                    rule='architecture layering',
                    problem_and_impact='the changed method crosses layer boundaries',
                    code_location='backend/backend/app/token_analysis/service/usage_service.py (lines 19-78)',
                    evidence=ARCHITECTURE_RULE_PATH,
                    recommendation='keep persistence behind the CRUD layer',
                    handling_level='blocking',
                    conclusion='supported',
                )
            ],
            reviewed_files=[
                {
                    'path': 'backend/backend/app/token_analysis/service/usage_service.py',
                    'line_ranges': [
                        {'old_lines': '29-30', 'new_lines': '29-30'},
                        {'old_lines': '59-60', 'new_lines': '59-60'},
                    ],
                }
            ],
        )
    )

    code_review_agent.validate(task, result)


def test_report_validation_rejects_rule_that_was_not_loaded() -> None:
    task = build_model_task()
    result = AgentResult(
        report=CodeReviewReport(
            commit_sha=task.commit_sha,
            suggestions=[
                CodeReviewSuggestion(
                    rule='architecture layering',
                    problem_and_impact='an unspecified rule was cited',
                    code_location='backend/backend/app/demo.py:1',
                    evidence='docs/standards/naming.md',
                    recommendation='cite only the loaded architecture rule',
                    handling_level='advisory',
                    conclusion='needs_human_verification',
                )
            ],
        ),
    )

    try:
        code_review_agent.validate(task, result)
    except ValueError as exc:
        assert 'was not loaded' in str(exc)
    else:
        raise AssertionError('an unloaded rule citation must be rejected')
