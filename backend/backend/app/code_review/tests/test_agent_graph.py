import asyncio

from backend.app.agent.code_review.graph import code_review_graph
from backend.app.agent.code_review.state import CodeReviewInput


def test_code_review_graph_runs_all_business_steps_in_mock_mode() -> None:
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

    result = asyncio.run(code_review_graph.ainvoke({'task': task, 'batch_progress': None}))

    assert result['pull_request_diff'] == task.diff
    assert result['report'].commit_sha == task.commit_sha
    assert result['report'].reviewed_files[0].path == 'backend/backend/app/demo.py'
    assert result['build_allowed'] is True
    assert result['blocking_reasons'] == []


def test_code_review_graph_has_explicit_workflow_nodes() -> None:
    node_names = set(code_review_graph.get_graph().nodes)

    assert {
        'acquire_changes',
        'analyze_changes',
        'review_changes',
        'validate_report',
        'evaluate_quality_gate',
    } <= node_names
