import argparse
import asyncio
import json
import os
import re
import subprocess

from pathlib import Path
from typing import Any

from backend.app.agent.code_review.nodes import acquire_changes, analyze_changes
from backend.app.agent.code_review.prompts import SYSTEM_PROMPT, build_review_prompt
from backend.app.agent.code_review.state import CodeReviewState
from backend.app.code_review.schema.task import CreateCodeReviewTaskParam
from backend.app.code_review.service.agent_service import code_review_agent_service
from backend.app.code_review.service.github_service import github_data_service
from backend.common.log import log, setup_logging
from backend.core.conf import settings

FAILURE_FIXTURE_DIR = Path(__file__).resolve().parent / 'tests' / 'fixtures' / 'failures'
SAMPLE_SHA = '0' * 40
_SENSITIVE_ASSIGNMENT = re.compile(
    r'(?i)(password|passwd|secret|api[_-]?key|access[_-]?token|authorization)(\s*[:=]\s*)([^\s,;]+)',
)
_BEARER_TOKEN = re.compile(r'(?i)bearer\s+[a-z0-9._~+/-]+=*')
_PRIVATE_KEY = re.compile(
    r'-----BEGIN [^-]*PRIVATE KEY-----.*?-----END [^-]*PRIVATE KEY-----',
    re.DOTALL,
)
_EMAIL = re.compile(r'(?<![\w.-])[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}(?![\w.-])')


def _git(*args: str) -> str:
    result = subprocess.run(
        ['git', *args],
        check=True,
        capture_output=True,
        text=True,
        encoding='utf-8',
    )
    return result.stdout.strip()


def _infer_repository() -> str:
    try:
        remote = _git('config', '--get', 'remote.origin.url')
    except subprocess.CalledProcessError:
        return 'local/repository'
    normalized = remote.removesuffix('.git').replace('\\', '/')
    if normalized.startswith('git@') and ':' in normalized:
        normalized = normalized.split(':', maxsplit=1)[1]
    elif '://' in normalized:
        normalized = normalized.split('://', maxsplit=1)[1].split('/', maxsplit=1)[-1]
    parts = normalized.strip('/').split('/')
    return '/'.join(parts[-2:]) if len(parts) >= 2 else 'local/repository'


def load_local_input(*, repository: str | None, base: str, staged: bool) -> CreateCodeReviewTaskParam:
    diff = _git('diff', '--cached') if staged else _git('diff', base)
    if not diff:
        raise RuntimeError('Local Git diff is empty; stage changes or choose another --base')
    commit_message = _git('log', '-1', '--format=%B') or 'local code review'
    return CreateCodeReviewTaskParam(
        repository=repository or _infer_repository(),
        pull_request_number=1,
        commit_sha=_git('rev-parse', 'HEAD'),
        commit_message=commit_message,
        diff=diff,
        ci_results=[],
    )


def load_json_input(path: Path) -> CreateCodeReviewTaskParam:
    return CreateCodeReviewTaskParam.model_validate_json(path.read_text(encoding='utf-8'))


async def load_github_input(
    *,
    repository: str,
    pull_request_number: int,
    token: str,
    commit_sha: str | None = None,
) -> CreateCodeReviewTaskParam:
    if commit_sha is not None:
        return await github_data_service.collect(
            repository=repository,
            pull_request_number=pull_request_number,
            commit_sha=commit_sha,
            token=token,
        )
    return await github_data_service.collect_pull_request(
        repository=repository,
        pull_request_number=pull_request_number,
        token=token,
    )


def sanitize_failure_sample(obj: CreateCodeReviewTaskParam) -> CreateCodeReviewTaskParam:
    """Remove common secrets while retaining the failure-producing code shape."""
    diff = obj.diff.replace(obj.commit_sha, SAMPLE_SHA)
    diff = _PRIVATE_KEY.sub('[REDACTED_PRIVATE_KEY]', diff)
    diff = _BEARER_TOKEN.sub('Bearer [REDACTED]', diff)
    diff = _SENSITIVE_ASSIGNMENT.sub(r'\1\2[REDACTED]', diff)
    diff = _EMAIL.sub('[REDACTED_EMAIL]', diff)
    return CreateCodeReviewTaskParam(
        repository='sample/repository',
        pull_request_number=1,
        commit_sha=SAMPLE_SHA,
        commit_message='sanitized code review failure sample',
        diff=diff,
        ci_results=[
            {
                'name': item.name,
                'status': item.status,
                'conclusion': item.conclusion,
                'details_url': None,
            }
            for item in obj.ci_results
        ],
    )


def save_failure_sample(obj: CreateCodeReviewTaskParam, name: str) -> Path:
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]*', name):
        raise ValueError('Sample name must contain only lowercase letters, numbers, underscores, and hyphens')
    FAILURE_FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    destination = FAILURE_FIXTURE_DIR / f'{name}.json'
    destination.write_text(
        sanitize_failure_sample(obj).model_dump_json(indent=2),
        encoding='utf-8',
    )
    return destination


async def run_debug(obj: CreateCodeReviewTaskParam, *, stage: str) -> dict[str, Any]:
    agent_input = code_review_agent_service.build_input(obj)
    state = CodeReviewState(task=agent_input, batch_progress=None)
    acquired = await acquire_changes(state)
    if stage == 'acquire':
        return acquired
    state.update(acquired)  # type: ignore[typeddict-item]
    analyzed = await analyze_changes(state)
    if stage == 'analyze':
        prepared = analyzed['prepared_diff']
        return {
            'batch_count': len(prepared.batches),
            'batches': [
                {'side': batch.side, 'paths': batch.paths, 'input_tokens': batch.input_tokens}
                for batch in prepared.batches
            ],
            'skipped_files': [item.__dict__ for item in prepared.skipped_files],
            'unreviewed_files': [item.__dict__ for item in prepared.unreviewed_files],
        }
    if stage == 'prompt':
        prepared = analyzed['prepared_diff']
        if not prepared.batches:
            raise RuntimeError('No reviewable batch is available for prompt construction')
        batch = prepared.batches[0]
        return {
            'system_prompt': SYSTEM_PROMPT,
            'user_prompt': build_review_prompt(
                agent_input,
                batch.content,
                side=batch.side,
                batch_number=1,
                batch_count=len(prepared.batches),
            ),
        }

    result = await code_review_agent_service.run(agent_input)
    code_review_agent_service.validate(agent_input, result)
    return {
        'report': result.report.model_dump(mode='json'),
        'build_allowed': result.build_allowed,
        'blocking_reasons': result.blocking_reasons,
        'tool_calls': result.tool_calls,
        'model_calls': [usage.__dict__ for usage in result.model_calls],
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description='Run Code Review locally without FastAPI, Celery, or GitHub writes')
    parser.add_argument('source', choices=['local', 'pr', 'json', 'ci'])
    parser.add_argument('--mode', choices=['mock', 'openai'], default='mock')
    parser.add_argument('--stage', choices=['agent', 'acquire', 'analyze', 'prompt'], default='agent')
    parser.add_argument('--repository')
    parser.add_argument('--pull-request', type=int)
    parser.add_argument('--commit-sha')
    parser.add_argument('--base', default='HEAD')
    parser.add_argument('--staged', action='store_true')
    parser.add_argument('--file', type=Path)
    parser.add_argument('--save-sample')
    return parser


async def _load_input(args: argparse.Namespace) -> CreateCodeReviewTaskParam:
    if args.source == 'local':
        return load_local_input(repository=args.repository, base=args.base, staged=args.staged)
    if args.source == 'json':
        if args.file is None:
            raise ValueError('--file is required for JSON input')
        return load_json_input(args.file)
    if args.source == 'pr':
        if not args.repository or not args.pull_request:
            raise ValueError('--repository and --pull-request are required for PR input')
        token = os.environ.get('GH_TOKEN')
        if not token:
            raise RuntimeError('GH_TOKEN is required for PR input')
        return await load_github_input(
            repository=args.repository,
            pull_request_number=args.pull_request,
            token=token,
            commit_sha=args.commit_sha,
        )
    return await load_github_input(
        repository=os.environ['REPOSITORY'],
        pull_request_number=int(os.environ['PR_NUMBER']),
        commit_sha=os.environ['COMMIT_SHA'],
        token=os.environ['GH_TOKEN'],
    )


async def async_main(args: argparse.Namespace) -> int:
    settings.CODE_REVIEW_AGENT_MODE = args.mode
    if args.mode == 'openai' and not settings.OPENAI_API_KEY:
        raise RuntimeError('OPENAI_API_KEY is required for --mode openai')
    obj = await _load_input(args)
    try:
        output = await run_debug(obj, stage=args.stage)
    except Exception:
        if args.save_sample:
            path = save_failure_sample(obj, args.save_sample)
            log.error(f'[code_review_debug] Saved sanitized failure sample: {path}')
        raise
    if args.save_sample:
        path = save_failure_sample(obj, args.save_sample)
        log.info(f'[code_review_debug] Saved sanitized sample: {path}')
    print(json.dumps(output, ensure_ascii=False, indent=2, default=str))
    return 0 if output.get('build_allowed', True) else 1


def main() -> None:
    setup_logging()
    args = build_parser().parse_args()
    try:
        exit_code = asyncio.run(async_main(args))
    except Exception:
        log.exception('[code_review_debug] Local code review failed')
        exit_code = 2
    raise SystemExit(exit_code)


if __name__ == '__main__':
    main()
