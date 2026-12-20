import asyncio

from unittest.mock import patch

from backend.app.code_review.agent import CodeReviewInput, code_review_agent


def test_code_review_agent_runs_all_business_steps() -> None:
    task = CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=1,
        commit_sha='a' * 40,
        commit_message='test graph',
        diff=('diff --git a/backend/backend/app/demo.py b/backend/backend/app/demo.py\n@@ -1 +1 @@\n-old\n+new\n'),
        ci_results=[],
    )

    class FakeAgent:
        async def ainvoke(self, _input: object) -> dict[str, object]:
            batch = await tools[0](1)
            retried_batch = await tools[0](1)
            assert retried_batch == batch
            await tools[1](1, [])
            completed_batch = await tools[0](1)
            assert completed_batch == batch
            return {'messages': [], 'structured_response': {'commit_sha': batch['commit_sha']}}

    tools = []

    def create_agent(**kwargs: object) -> FakeAgent:
        tools.extend(kwargs['tools'])
        return FakeAgent()

    with (
        patch('backend.app.code_review.agent.review_agent.CodeReviewAgent._create_model'),
        patch('backend.app.code_review.agent.review_agent.create_deep_agent', side_effect=create_agent),
    ):
        result = asyncio.run(code_review_agent.run(task))

    assert result.report.commit_sha == task.commit_sha
    assert result.report.reviewed_files[0].path == 'backend/backend/app/demo.py'


def test_code_review_agent_can_retry_a_rejected_batch_submission() -> None:
    task = CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=1,
        commit_sha='b' * 40,
        commit_message='test rejected finding retry',
        diff=('diff --git a/backend/backend/app/demo.py b/backend/backend/app/demo.py\n@@ -1 +1 @@\n-old\n+new\n'),
        ci_results=[],
    )

    class FakeAgent:
        async def ainvoke(self, _input: object) -> dict[str, object]:
            await tools[0](1)
            rejected = await tools[1](
                1,
                [
                    {
                        'rule': 'docs/architecture/infrastructure.md',
                        'code_location': 'backend/backend/app/outside.py:1',
                        'problem_and_impact': 'invalid location',
                        'recommendation': 'retry',
                        'evidence': 'docs/architecture/infrastructure.md',
                        'handling_level': 'advisory',
                        'conclusion': 'needs_human_verification',
                    }
                ],
            )
            assert rejected['accepted'] is False
            assert rejected['allowed_line_ranges'] == [
                {'path': 'backend/backend/app/demo.py', 'old_lines': '1', 'new_lines': '1'}
            ]
            accepted = await tools[1](1, [])
            assert accepted['accepted'] is True
            return {'messages': []}

    tools = []

    def create_agent(**kwargs: object) -> FakeAgent:
        tools.extend(kwargs['tools'])
        return FakeAgent()

    with (
        patch('backend.app.code_review.agent.review_agent.CodeReviewAgent._create_model'),
        patch('backend.app.code_review.agent.review_agent.create_deep_agent', side_effect=create_agent),
    ):
        result = asyncio.run(code_review_agent.run(task))

    assert result.report.reviewed_files[0].path == 'backend/backend/app/demo.py'


def test_code_review_agent_stops_retrying_rejected_batch_submissions() -> None:
    task = CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=1,
        commit_sha='c' * 40,
        commit_message='test bounded rejected finding retries',
        diff=('diff --git a/backend/backend/app/demo.py b/backend/backend/app/demo.py\n@@ -1 +1 @@\n-old\n+new\n'),
        ci_results=[],
    )
    invalid_suggestion = {
        'rule': 'docs/architecture/infrastructure.md',
        'code_location': 'backend/backend/app/outside.py:1',
        'problem_and_impact': 'invalid location',
        'recommendation': 'retry',
        'evidence': 'docs/architecture/infrastructure.md',
        'handling_level': 'advisory',
        'conclusion': 'needs_human_verification',
    }

    class FakeAgent:
        async def ainvoke(self, _input: object) -> dict[str, object]:
            await tools[0](1)
            first = await tools[1](1, [invalid_suggestion])
            assert first['accepted'] is False
            assert first['remaining_attempts'] == 1
            second = await tools[1](1, [invalid_suggestion])
            assert second['accepted'] is True
            assert second['completed_as'] == 'unreviewed'
            return {'messages': []}

    tools = []

    def create_agent(**kwargs: object) -> FakeAgent:
        tools.extend(kwargs['tools'])
        return FakeAgent()

    with (
        patch('backend.app.code_review.agent.review_agent.CodeReviewAgent._create_model'),
        patch('backend.app.code_review.agent.review_agent.create_deep_agent', side_effect=create_agent),
    ):
        result = asyncio.run(code_review_agent.run(task))

    assert result.report.reviewed_files == []
    assert result.report.unreviewed_files[0].path == 'backend/backend/app/demo.py'
    assert 'validation failed after 2 submissions' in result.report.unreviewed_files[0].reason
