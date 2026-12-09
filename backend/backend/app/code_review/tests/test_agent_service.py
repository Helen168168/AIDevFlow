import asyncio

from backend.app.code_review.model import CodeReviewTask
from backend.app.code_review.schema.task import CodeReviewReport, CodeReviewSuggestion
from backend.app.code_review.service.agent_service import AgentResult, ProjectRuleSearch, code_review_agent_service


def build_model_task() -> CodeReviewTask:
    return CodeReviewTask(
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
