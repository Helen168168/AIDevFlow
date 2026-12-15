import json

from dataclasses import dataclass

from backend.app.code_review.schema.execution import CodeReviewInput
from backend.app.code_review.service.diff_service import ReviewSide
from backend.core.conf import settings
from backend.core.path_conf import BASE_PATH

ARCHITECTURE_RULE_PATH = 'docs/architecture/infrastructure.md'
ARCHITECTURE_RULE_FILE = BASE_PATH.parent / ARCHITECTURE_RULE_PATH


@dataclass(frozen=True)
class ReviewContext:
    rule_path: str
    rule_content: str


def load_review_context() -> ReviewContext:
    """Load the explicitly configured review rule once for one review task."""
    return ReviewContext(ARCHITECTURE_RULE_PATH, ARCHITECTURE_RULE_FILE.read_text(encoding='utf-8'))


def build_review_prompt(
    task: CodeReviewInput,
    diff_batch: str,
    *,
    context: ReviewContext,
    side: ReviewSide,
    batch_number: int,
    batch_count: int,
) -> str:
    focus = (
        ['module placement', 'component and composable responsibilities', 'dependency direction']
        if side == 'frontend'
        else ['module placement', 'layer responsibilities', 'dependency direction', 'architecture constraints']
    )
    if side == 'mixed':
        focus = [
            'module placement',
            'component, composable, and layer responsibilities',
            'dependency direction',
            'architecture constraints',
        ]
    focus.extend(
        [
            'reuse of shared components, methods, and infrastructure',
            'duplicate implementation, over-design, and unnecessary abstraction',
            'readability, maintainability, and extension cost',
        ]
    )
    return json.dumps(
        {
            'commit_sha': task.commit_sha,
            'review_order': ['architecture_and_layering', 'readability_maintainability_and_extension_cost'],
            'review_scope': focus,
            'excluded_review_scope': ['business_outcomes', 'test_coverage', 'static_quality_gates'],
            'finding_requirements': [
                'rule',
                'code_location',
                'problem_and_impact',
                'recommendation',
                'evidence',
                'handling_level',
                'conclusion',
            ],
            'output_language': 'zh-CN',
            'architecture_rule': {'path': context.rule_path, 'content': context.rule_content},
            'diff': diff_batch,
            'batch': {'number': batch_number, 'count': batch_count, 'side': side},
            'instruction_version': settings.CODE_REVIEW_INSTRUCTION_VERSION,
        },
        ensure_ascii=False,
    )
