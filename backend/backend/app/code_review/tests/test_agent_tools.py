from backend.app.agent.code_review.state import CodeReviewInput
from backend.app.agent.code_review.tools import ProjectRuleSearch, get_pull_request_diff


def test_get_pull_request_diff_reuses_persisted_task_input() -> None:
    task = CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=1,
        commit_sha='a' * 40,
        commit_message='test tool',
        diff='diff --git a/a.py b/a.py\n',
        ci_results=[],
    )

    assert get_pull_request_diff(task) == task.diff


def test_project_rule_search_records_retrieved_paths() -> None:
    search = ProjectRuleSearch()

    result = search.search('命名')

    assert 'docs/standards' in result
    assert search.calls[0]['succeeded'] is True
    assert search.calls[0]['matched_paths']
