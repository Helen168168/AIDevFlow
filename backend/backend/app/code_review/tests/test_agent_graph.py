import asyncio
from unittest.mock import AsyncMock, patch

from backend.app.code_review.agent import AgentResult, CodeReviewInput, ModelUsage, code_review_agent
from backend.app.code_review.schema.task import CodeReviewReport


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

    batch_result = AgentResult(
        report=CodeReviewReport(commit_sha=task.commit_sha),
        model_calls=[ModelUsage(model='test', duration_ms=0)],
    )
    with patch('backend.app.code_review.agent._review_batch', AsyncMock(return_value=batch_result)):
        result = asyncio.run(code_review_agent.run(task))

    assert result.report.commit_sha == task.commit_sha
    assert result.report.reviewed_files[0].path == 'backend/backend/app/demo.py'
    assert result.build_allowed is True
    assert result.blocking_reasons == []
