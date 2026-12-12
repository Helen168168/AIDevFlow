from langgraph.graph import END, START, StateGraph

from backend.app.agent.code_review.nodes import (
    acquire_changes,
    analyze_changes,
    evaluate_quality_gate,
    review_changes,
    validate_report,
)
from backend.app.agent.code_review.state import CodeReviewState


def build_code_review_graph():  # type: ignore[no-untyped-def]
    """Build the explicit code-review workflow."""
    builder = StateGraph(CodeReviewState)
    builder.add_node('acquire_changes', acquire_changes)
    builder.add_node('analyze_changes', analyze_changes)
    builder.add_node('review_changes', review_changes)
    builder.add_node('validate_report', validate_report)
    builder.add_node('evaluate_quality_gate', evaluate_quality_gate)
    builder.add_edge(START, 'acquire_changes')
    builder.add_edge('acquire_changes', 'analyze_changes')
    builder.add_edge('analyze_changes', 'review_changes')
    builder.add_edge('review_changes', 'validate_report')
    builder.add_edge('validate_report', 'evaluate_quality_gate')
    builder.add_edge('evaluate_quality_gate', END)
    return builder.compile()


code_review_graph = build_code_review_graph()
