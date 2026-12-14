import asyncio
import os

from backend.app.code_review.service.review_service import code_review_service
from backend.common.log import log, setup_logging
from backend.database.db import dispose_database


def require_environment_variable(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f'Required environment variable is missing: {name}')
    return value


async def run() -> int:
    repository = require_environment_variable('REPOSITORY')
    pull_request_number = int(require_environment_variable('PR_NUMBER'))
    commit_sha = require_environment_variable('COMMIT_SHA')
    github_token = require_environment_variable('GH_TOKEN')

    try:
        result = await code_review_service.review_pull_request(
            repository=repository,
            pull_request_number=pull_request_number,
            commit_sha=commit_sha,
            github_token=github_token,
        )
    finally:
        await dispose_database()

    if result.status != 'succeeded':
        log.error(
            f'[agent_execution] Code review failed task={result.task_id}: '
            f'{result.failure_reason or "; ".join(result.blocking_reasons)}',
        )
        return 2
    if not result.build_allowed:
        log.error(
            f'[quality_gate] Code review rejected task={result.task_id}: '
            f'{"; ".join(result.blocking_reasons)}',
        )
        return 1

    log.info(f'[quality_gate] Code review passed task={result.task_id}')
    return 0


def main() -> None:
    setup_logging()
    try:
        exit_code = asyncio.run(run())
    except Exception:
        log.exception('[code_review_ci] Code review service invocation failed')
        exit_code = 2
    raise SystemExit(exit_code)


if __name__ == '__main__':
    main()
