from backend.app.code_review.agent import CodeReviewInput, code_review_agent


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
