import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any


GITHUB_API_URL = 'https://api.github.com'


def require_environment_variable(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f'Required environment variable is missing: {name}')
    return value


def request(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    payload: dict[str, Any] | None = None,
) -> bytes:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode('utf-8')
    request_headers = dict(headers or {})
    if data is not None:
        request_headers['Content-Type'] = 'application/json; charset=utf-8'

    http_request = urllib.request.Request(
        url,
        data=data,
        headers=request_headers,
        method='POST' if data is not None else 'GET',
    )
    try:
        with urllib.request.urlopen(http_request, timeout=60) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        response_body = exc.read().decode('utf-8', errors='replace')
        raise RuntimeError(f'{exc.code} response from {url}: {response_body}') from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f'Failed to request {url}: {exc.reason}') from exc


def request_json(
    url: str,
    *,
    headers: dict[str, str] | None = None,
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    response = request(url, headers=headers, payload=payload)
    try:
        result = json.loads(response.decode('utf-8'))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise RuntimeError(f'Invalid JSON response from {url}') from exc
    if not isinstance(result, dict):
        raise RuntimeError(f'Expected a JSON object from {url}')
    return result


def main() -> None:
    repository = require_environment_variable('REPOSITORY')
    pull_request_number = int(require_environment_variable('PR_NUMBER'))
    commit_sha = require_environment_variable('COMMIT_SHA')
    github_token = require_environment_variable('GH_TOKEN')
    code_review_api_url = require_environment_variable('CODE_REVIEW_API_URL')

    repository_path = urllib.parse.quote(repository, safe='/')
    github_headers = {
        'Accept': 'application/vnd.github+json',
        'Authorization': f'Bearer {github_token}',
        'X-GitHub-Api-Version': '2022-11-28',
        'User-Agent': 'AIDevFlow-code-review-CI',
    }

    diff_headers = {**github_headers, 'Accept': 'application/vnd.github.diff'}
    diff_url = f'{GITHUB_API_URL}/repos/{repository_path}/pulls/{pull_request_number}'
    diff = request(diff_url, headers=diff_headers).decode('utf-8')
    print(f'Collected PR diff: {len(diff)} characters')

    commit_url = f'{GITHUB_API_URL}/repos/{repository_path}/commits/{commit_sha}'
    commit = request_json(commit_url, headers=github_headers)

    ci_results: list[dict[str, Any]] = []
    page = 1
    while True:
        checks_url = (
            f'{GITHUB_API_URL}/repos/{repository_path}/commits/{commit_sha}'
            f'/check-runs?per_page=100&page={page}'
        )
        checks = request_json(checks_url, headers=github_headers)
        check_runs = checks.get('check_runs')
        if not isinstance(check_runs, list):
            raise RuntimeError('GitHub response does not contain check_runs')
        ci_results.extend(
            {
                'name': check.get('name'),
                'status': check.get('status'),
                'conclusion': check.get('conclusion'),
                'details_url': check.get('details_url'),
            }
            for check in check_runs
            if isinstance(check, dict)
        )
        if len(check_runs) < 100:
            break
        page += 1

    commit_details = commit.get('commit')
    if not isinstance(commit_details, dict) or not isinstance(commit_details.get('message'), str):
        raise RuntimeError('GitHub response does not contain commit.message')

    payload = {
        'repository': repository,
        'pull_request_number': pull_request_number,
        'commit_sha': commit_sha,
        'commit_message': commit_details['message'],
        'diff': diff,
        'ci_results': ci_results,
    }
    response = request_json(code_review_api_url, payload=payload)
    response_data = response.get('data')
    task_id = response_data.get('task_id') if isinstance(response_data, dict) else None
    if not task_id:
        raise RuntimeError('FastAPI response does not contain data.task_id')
    print(f'Code review task ID: {task_id}')
    poll_review_result(code_review_api_url, str(task_id))


def poll_review_result(code_review_api_url: str, task_id: str) -> None:
    """Wait for the stored Agent report and fail CI when it blocks the build."""
    timeout_seconds = float(os.environ.get('CODE_REVIEW_POLL_TIMEOUT_SECONDS', '1800'))
    interval_seconds = float(os.environ.get('CODE_REVIEW_POLL_INTERVAL_SECONDS', '5'))
    if timeout_seconds <= 0 or interval_seconds <= 0:
        raise RuntimeError('Code review polling timeout and interval must be positive')

    result_url = f'{code_review_api_url.rstrip("/")}/{urllib.parse.quote(task_id, safe="")}/ci-result'
    deadline = time.monotonic() + timeout_seconds
    last_status = None
    while time.monotonic() < deadline:
        response = request_json(result_url)
        data = response.get('data')
        if not isinstance(data, dict):
            raise RuntimeError('FastAPI response does not contain a result object')
        status = data.get('status')
        if status != last_status:
            print(f'Code review status: {status}')
            last_status = status
        if status == 'failed':
            reason = data.get('failure_reason') or 'Code review execution failed'
            raise RuntimeError(str(reason))
        if status == 'succeeded':
            reasons = data.get('blocking_reasons')
            if data.get('build_allowed') is True:
                print('Code review passed; build is allowed')
                return
            if not isinstance(reasons, list):
                reasons = ['Code review did not allow the build']
            formatted = '\n'.join(f'- {reason}' for reason in reasons)
            raise RuntimeError(f'Code review blocked the build:\n{formatted}')
        if status not in {'pending', 'running'}:
            raise RuntimeError(f'Unexpected code review status: {status!r}')
        time.sleep(min(interval_seconds, max(0, deadline - time.monotonic())))

    raise TimeoutError(f'Code review did not finish within {timeout_seconds:g} seconds')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'Failed to submit code review: {exc}', file=sys.stderr)
        raise
