import asyncio

from unittest.mock import patch

from backend.app.code_review.agent import CodeReviewInput, code_review_agent


def test_code_review_agent_runs_all_business_steps() -> None:
    task = CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=1,
        commit_sha='a' * 40,
        commit_message='test graph',
        diff=(
            'diff --git a/backend/backend/app/demo.py b/backend/backend/app/demo.py\n'
            '@@ -1 +1 @@\n-old\n+new\n'
        ),
        ci_results=[],
    )

    class FakeAgent:
        async def ainvoke(self, _input: object) -> dict[str, object]:
            batch = await tools[0](1)
            retried_batch = await tools[0](1)
            assert retried_batch == batch
            await tools[1](1, [])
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
