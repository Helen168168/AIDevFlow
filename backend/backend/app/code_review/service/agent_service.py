from backend.app.agent.code_review.graph import code_review_graph
from backend.app.agent.code_review.nodes import validate_review_result
from backend.app.agent.code_review.state import (
    AgentExecutionError,
    AgentResult,
    BatchProgressCallback,
    CodeReviewInput,
    CodeReviewState,
    ModelUsage,
)
from backend.app.agent.code_review.tools import ProjectRuleSearch
from backend.app.code_review.schema.task import CreateCodeReviewTaskParam


class CodeReviewAgentService:
    """Code-review service facade over the independent LangGraph agent."""

    @staticmethod
    def build_input(obj: CreateCodeReviewTaskParam) -> CodeReviewInput:
        """Convert the shared boundary schema into the runtime-neutral Agent input."""
        return CodeReviewInput(
            repository=obj.repository,
            pull_request_number=obj.pull_request_number,
            commit_sha=obj.commit_sha,
            commit_message=obj.commit_message,
            diff=obj.diff,
            ci_results=[item.model_dump(mode='json') for item in obj.ci_results],
        )

    @staticmethod
    async def run(
        task: CodeReviewInput,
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
    def validate(task: CodeReviewInput, result: AgentResult) -> None:
        """Compatibility entry point for callers that validate an externally built result."""
        state = CodeReviewState(task=task, report=result.report, tool_calls=result.tool_calls)
        validate_review_result(state)


code_review_agent_service = CodeReviewAgentService()

__all__ = [
    'AgentExecutionError',
    'AgentResult',
    'CodeReviewAgentService',
    'CodeReviewInput',
    'ModelUsage',
    'ProjectRuleSearch',
    'code_review_agent_service',
]
