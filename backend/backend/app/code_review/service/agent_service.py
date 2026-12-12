from backend.app.agent.code_review.graph import code_review_graph
from backend.app.agent.code_review.nodes import validate_review_result
from backend.app.agent.code_review.state import (
    AgentExecutionError,
    AgentResult,
    BatchProgressCallback,
    CodeReviewState,
    ModelUsage,
)
from backend.app.agent.code_review.tools import ProjectRuleSearch
from backend.app.code_review.model import CodeReviewTask


class CodeReviewAgentService:
    """Code-review service facade over the independent LangGraph agent."""

    @staticmethod
    async def run(
        task: CodeReviewTask,
        *,
        batch_progress: BatchProgressCallback | None = None,
    ) -> AgentResult:
        final_state = await code_review_graph.ainvoke({'task': task, 'batch_progress': batch_progress})
        return AgentResult(
            report=final_state['report'],
            tool_calls=final_state.get('tool_calls', []),
            model_calls=final_state.get('model_calls', []),
            build_allowed=final_state['build_allowed'],
            blocking_reasons=final_state['blocking_reasons'],
        )

    @staticmethod
    def validate(task: CodeReviewTask, result: AgentResult) -> None:
        """Compatibility entry point for callers that validate an externally built result."""
        state = CodeReviewState(task=task, report=result.report, tool_calls=result.tool_calls)
        validate_review_result(state)


code_review_agent_service = CodeReviewAgentService()

__all__ = [
    'AgentExecutionError',
    'AgentResult',
    'CodeReviewAgentService',
    'ModelUsage',
    'ProjectRuleSearch',
    'code_review_agent_service',
]
