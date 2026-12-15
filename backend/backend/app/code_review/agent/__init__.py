from backend.app.code_review.agent.prompt_builder import build_review_prompt
from backend.app.code_review.agent.review_agent import SYSTEM_PROMPT, CodeReviewAgent, code_review_agent
from backend.app.code_review.agent.tools.rule_search import ProjectRuleSearch
from backend.app.code_review.schema.execution import AgentExecutionError, AgentResult, CodeReviewInput, ModelUsage
from backend.app.code_review.service.quality_gate import quality_gate_reasons

# Backward-compatible test seam for callers that patch the former module-level function.
_review_batch = __import__(
    'backend.app.code_review.agent.review_agent', fromlist=['_review_batch']
)._review_batch

__all__ = [
    'AgentExecutionError', 'AgentResult', 'CodeReviewAgent', 'CodeReviewInput', 'ModelUsage',
    'ProjectRuleSearch', 'SYSTEM_PROMPT', '_review_batch', 'build_review_prompt',
    'code_review_agent', 'quality_gate_reasons',
]
