from backend.app.code_review.agent import CodeReviewInput, ProjectRuleSearch, code_review_agent


def test_get_pull_request_diff_reuses_persisted_task_input() -> None:
    task = CodeReviewInput(
        repository='openai/aidevflow',
        pull_request_number=1,
        commit_sha='a' * 40,
        commit_message='test tool',
        diff=(
            'diff --git a/backend/backend/app/a.py b/backend/backend/app/a.py\n'
            '@@ -1 +1 @@\n-old\n+new\n'
        ),
        ci_results=[],
    )

    assert code_review_agent.prepare(task).batches


def test_project_rule_search_records_retrieved_paths() -> None:
    search = ProjectRuleSearch()

    result = search.search('命名')

    assert 'docs/standards' in result
    assert search.calls[0]['succeeded'] is True
    assert search.calls[0]['matched_paths']
