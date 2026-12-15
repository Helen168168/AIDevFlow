import json

from backend.app.code_review.schema.execution import CodeReviewInput
from backend.app.code_review.service.diff_service import ReviewSide
from backend.core.conf import settings
from backend.core.path_conf import BASE_PATH

ARCHITECTURE_RULE_PATH = 'docs/architecture/框架代码逻辑说明.md'
ARCHITECTURE_RULE_FILE = BASE_PATH.parent / ARCHITECTURE_RULE_PATH


def build_review_prompt(
    task: CodeReviewInput,
    diff_batch: str,
    *,
    side: ReviewSide,
    batch_number: int,
    batch_count: int,
) -> str:
    focus = (
        'module placement, component and composable responsibilities, dependency direction, readability, maintainability, and extension cost'
        if side == 'frontend'
        else 'module placement, layer responsibilities, dependency direction, readability, maintainability, and extension cost'
    )
    return json.dumps(
        {
            'commit_sha': task.commit_sha,
            'review_order': ['architecture_and_layering', 'readability_maintainability_and_extension_cost'],
            'excluded_review_scope': ['business_outcomes', 'test_coverage'],
            'conditional_review_scope': {
                'areas': ['security', 'reliability', 'compatibility'],
                'required_basis': ['concrete_architecture_boundary', 'active_team_rule', 'public_interface_contract'],
            },
            'finding_requirements': ['rule', 'code_location', 'evidence', 'handling_level'],
            'output_language': 'zh-CN',
            'mandatory_architecture_rule': {
                'path': ARCHITECTURE_RULE_PATH,
                'content': ARCHITECTURE_RULE_FILE.read_text(encoding='utf-8'),
            },
            'diff': diff_batch,
            'ci_results': task.ci_results,
            'batch': {'number': batch_number, 'count': batch_count, 'side': side},
            'review_focus': focus,
            'instruction_version': settings.CODE_REVIEW_INSTRUCTION_VERSION,
        },
        ensure_ascii=False,
    )
