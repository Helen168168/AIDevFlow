import asyncio

from typing import Any

import httpx

from backend.app.code_review.schema.task import CreateCodeReviewTaskParam, GithubCiResult


class GitHubDataError(RuntimeError):
    """Raised when GitHub cannot provide the data required for a review."""


class GitHubDataService:
    """Collect code-review input through one managed GitHub API client."""

    api_url = 'https://api.github.com'

    async def collect(
        self,
        *,
        repository: str,
        pull_request_number: int,
        commit_sha: str,
        token: str,
        timeout_seconds: float = 60,
    ) -> CreateCodeReviewTaskParam:
        if timeout_seconds <= 0:
            raise ValueError('GitHub request timeout must be positive')
        headers = {
            'Accept': 'application/vnd.github+json',
            'Authorization': f'Bearer {token}',
            'X-GitHub-Api-Version': '2022-11-28',
            'User-Agent': 'AIDevFlow-code-review',
        }
        timeout = httpx.Timeout(timeout_seconds)
        try:
            async with httpx.AsyncClient(base_url=self.api_url, headers=headers, timeout=timeout) as client:
                diff, commit_message, ci_results = await asyncio.gather(
                    self._get_diff(client, repository, pull_request_number),
                    self._get_commit_message(client, repository, commit_sha),
                    self._get_check_runs(client, repository, commit_sha),
                )
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            raise GitHubDataError(
                f'GitHub data collection failed for {repository} PR #{pull_request_number} at {commit_sha}: {exc}',
            ) from exc
        return CreateCodeReviewTaskParam(
            repository=repository,
            pull_request_number=pull_request_number,
            commit_sha=commit_sha,
            commit_message=commit_message,
            diff=diff,
            ci_results=ci_results,
        )

    async def collect_pull_request(
        self,
        *,
        repository: str,
        pull_request_number: int,
        token: str,
        timeout_seconds: float = 60,
    ) -> CreateCodeReviewTaskParam:
        """Resolve a historical PR head SHA and collect the same input used by CI."""
        if timeout_seconds <= 0:
            raise ValueError('GitHub request timeout must be positive')
        headers = {
            'Accept': 'application/vnd.github+json',
            'Authorization': f'Bearer {token}',
            'X-GitHub-Api-Version': '2022-11-28',
            'User-Agent': 'AIDevFlow-code-review',
        }
        try:
            async with httpx.AsyncClient(
                base_url=self.api_url,
                headers=headers,
                timeout=httpx.Timeout(timeout_seconds),
            ) as client:
                response = await client.get(f'/repos/{repository}/pulls/{pull_request_number}')
                response.raise_for_status()
                commit_sha = response.json()['head']['sha']
                if not isinstance(commit_sha, str):
                    raise TypeError('GitHub response does not contain pull_request.head.sha')
        except (httpx.HTTPError, KeyError, TypeError, ValueError) as exc:
            raise GitHubDataError(
                f'GitHub PR lookup failed for {repository} PR #{pull_request_number}: {exc}',
            ) from exc
        return await self.collect(
            repository=repository,
            pull_request_number=pull_request_number,
            commit_sha=commit_sha,
            token=token,
            timeout_seconds=timeout_seconds,
        )

    @staticmethod
    async def _get_diff(client: httpx.AsyncClient, repository: str, pull_request_number: int) -> str:
        response = await client.get(
            f'/repos/{repository}/pulls/{pull_request_number}',
            headers={'Accept': 'application/vnd.github.diff'},
        )
        response.raise_for_status()
        if not response.text.strip():
            raise ValueError('GitHub returned an empty pull request diff')
        return response.text

    @staticmethod
    async def _get_commit_message(client: httpx.AsyncClient, repository: str, commit_sha: str) -> str:
        response = await client.get(f'/repos/{repository}/commits/{commit_sha}')
        response.raise_for_status()
        payload = response.json()
        message = payload['commit']['message']
        if not isinstance(message, str) or not message.strip():
            raise TypeError('GitHub response does not contain commit.message')
        return message

    @staticmethod
    async def _get_check_runs(
        client: httpx.AsyncClient,
        repository: str,
        commit_sha: str,
    ) -> list[GithubCiResult]:
        results: list[GithubCiResult] = []
        page = 1
        while True:
            response = await client.get(
                f'/repos/{repository}/commits/{commit_sha}/check-runs',
                params={'per_page': 100, 'page': page},
            )
            response.raise_for_status()
            payload: dict[str, Any] = response.json()
            check_runs = payload.get('check_runs')
            if not isinstance(check_runs, list):
                raise TypeError('GitHub response does not contain check_runs')
            results.extend(
                GithubCiResult.model_validate({
                    'name': check['name'],
                    'status': check['status'],
                    'conclusion': check.get('conclusion'),
                    'details_url': check.get('details_url'),
                })
                for check in check_runs
                if isinstance(check, dict)
            )
            if len(check_runs) < 100:
                return results
            page += 1


github_data_service = GitHubDataService()
