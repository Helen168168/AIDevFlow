import asyncio

from typing import Self
from unittest.mock import patch

import httpx
import pytest

from backend.app.code_review.service.github_service import GitHubDataError, github_data_service


class FakeGitHubClient:
    def __init__(self, *args: object, **kwargs: object) -> None:
        self.check_page = 0

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(self, *args: object) -> None:
        return None

    async def get(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        params: dict[str, int] | None = None,
    ) -> httpx.Response:
        request = httpx.Request('GET', f'https://api.github.com{url}')
        if url.endswith('/pulls/12'):
            if headers is None:
                return httpx.Response(200, json={'head': {'sha': 'a' * 40}}, request=request)
            assert headers == {'Accept': 'application/vnd.github.diff'}
            return httpx.Response(200, text='diff --git a/a.py b/a.py\n', request=request)
        if url.lower().endswith('/commits/' + 'a' * 40):
            return httpx.Response(200, json={'commit': {'message': 'feat: review'}}, request=request)
        if url.endswith('/check-runs'):
            self.check_page += 1
            assert params == {'per_page': 100, 'page': self.check_page}
            runs = [
                {
                    'name': f'check-{index}',
                    'status': 'completed',
                    'conclusion': 'success',
                    'details_url': 'https://github.com/example/repo/actions',
                }
                for index in range(100 if self.check_page == 1 else 1)
            ]
            return httpx.Response(200, json={'check_runs': runs}, request=request)
        raise AssertionError(f'Unexpected URL: {url}')


def test_github_data_service_collects_diff_commit_and_paginated_checks() -> None:
    with patch('backend.app.code_review.service.github_service.httpx.AsyncClient', FakeGitHubClient):
        result = asyncio.run(
            github_data_service.collect(
                repository='Example/Repo',
                pull_request_number=12,
                commit_sha='A' * 40,
                token='token',
            )
        )

    assert result.repository == 'example/repo'
    assert result.commit_sha == 'a' * 40
    assert result.commit_message == 'feat: review'
    assert result.diff.startswith('diff --git')
    assert len(result.ci_results) == 101


def test_github_data_service_reports_repository_context_on_failure() -> None:
    class FailingClient(FakeGitHubClient):
        async def get(
            self,
            url: str,
            *,
            headers: dict[str, str] | None = None,
            params: dict[str, int] | None = None,
        ) -> httpx.Response:
            request = httpx.Request('GET', f'https://api.github.com{url}')
            return httpx.Response(403, text='forbidden', request=request)

    with (
        patch('backend.app.code_review.service.github_service.httpx.AsyncClient', FailingClient),
        pytest.raises(GitHubDataError, match=r'example/repo PR #12'),
    ):
        asyncio.run(
            github_data_service.collect(
                repository='example/repo',
                pull_request_number=12,
                commit_sha='a' * 40,
                token='token',
            )
        )


def test_github_data_service_resolves_historical_pull_request_head() -> None:
    with patch('backend.app.code_review.service.github_service.httpx.AsyncClient', FakeGitHubClient):
        result = asyncio.run(
            github_data_service.collect_pull_request(
                repository='example/repo',
                pull_request_number=12,
                token='token',
            )
        )

    assert result.commit_sha == 'a' * 40
    assert result.diff.startswith('diff --git')
