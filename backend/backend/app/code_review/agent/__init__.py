from backend.app.code_review.agent.prompt_builder import (
    ARCHITECTURE_RULE_PATH,
    ReviewContext,
    build_review_prompt,
    load_review_context,
)
from backend.app.code_review.agent.review_agent import SYSTEM_PROMPT, CodeReviewAgent, code_review_agent
from backend.app.code_review.schema.execution import AgentExecutionError, AgentResult, CodeReviewInput, ModelUsage

# Backward-compatible test seam for callers that patch the former module-level function.
_review_batch = __import__(
    'backend.app.code_review.agent.review_agent', fromlist=['_review_batch']
)._review_batch

__all__ = [
    'ARCHITECTURE_RULE_PATH',
    'SYSTEM_PROMPT',
    'AgentExecutionError',
    'AgentResult',
    'CodeReviewAgent',
    'CodeReviewInput',
    'ModelUsage',
    'ReviewContext',
    '_review_batch',
    'build_review_prompt',
    'code_review_agent',
    'load_review_context',
]
