from pathlib import Path

from backend.app.code_review.agent.review_session import ReviewSession

from agent_foundation import SubagentConfig

# 获取当前文件所在目录下的 prompts 目录
PROMPT_DIR = Path(__file__).resolve().parent / 'prompts'


def load_prompt(filename: str) -> str:
    """读取提示词文件。"""
    return (PROMPT_DIR / filename).read_text(encoding='utf-8')


# 主 Agent 提示词
SUPERVISOR_PROMPT = load_prompt('supervisor.md')

# 子 Agent 公共提示词
COMMON_PROMPT = load_prompt('common.md')


def build_subagents(
    *,
    frontend_session: ReviewSession,
    backend_session: ReviewSession,
    frontend_security_session: ReviewSession,
    backend_security_session: ReviewSession,
) -> list[SubagentConfig]:
    """构建四个专业审查子 Agent。"""

    return [
        {
            'name': 'frontend-reviewer',
            'description': 'Review frontend architecture and coding standards.',
            'system_prompt': (
                load_prompt('frontend_review.md')
                + '\n\n'
                + COMMON_PROMPT
            ),
            'tools': [
                frontend_session.get_review_batch,
                frontend_session.submit_batch_review,
                frontend_session.mark_batch_unreviewed,
            ],
        },
        {
            'name': 'backend-reviewer',
            'description': 'Review backend architecture and coding standards.',
            'system_prompt': (
                load_prompt('backend_review.md')
                + '\n\n'
                + COMMON_PROMPT
            ),
            'tools': [
                backend_session.get_review_batch,
                backend_session.submit_batch_review,
                backend_session.mark_batch_unreviewed,
            ],
        },
        {
            'name': 'frontend-security-reviewer',
            'description': 'Review frontend security issues.',
            'system_prompt': (
                load_prompt('frontend_security.md')
                + '\n\n'
                + COMMON_PROMPT
            ),
            'tools': [
                frontend_security_session.get_review_batch,
                frontend_security_session.submit_batch_review,
                frontend_security_session.mark_batch_unreviewed,
            ],
        },
        {
            'name': 'backend-security-reviewer',
            'description': 'Review backend security issues.',
            'system_prompt': (
                load_prompt('backend_security.md')
                + '\n\n'
                + COMMON_PROMPT
            ),
            'tools': [
                backend_security_session.get_review_batch,
                backend_security_session.submit_batch_review,
                backend_security_session.mark_batch_unreviewed,
            ],
        },
    ]