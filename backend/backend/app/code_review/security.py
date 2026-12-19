import secrets

from typing import Annotated

from fastapi import Depends, Security
from fastapi.security import APIKeyHeader

from backend.common.exception import errors
from backend.core.conf import settings

CI_TOKEN_HEADER = 'X-Code-Review-Token'
_ci_token_header = APIKeyHeader(name=CI_TOKEN_HEADER, auto_error=False)


async def verify_code_review_ci_token(  # ruff: ignore[unused-async]
    token: Annotated[str | None, Security(_ci_token_header)],
) -> None:
    """Authenticate CI callers independently from the admin JWT session."""
    expected_token = settings.CODE_REVIEW_CI_TOKEN
    if not expected_token or not token or not secrets.compare_digest(token, expected_token):
        raise errors.TokenError(headers={'WWW-Authenticate': f'ApiKey header="{CI_TOKEN_HEADER}"'})


DependsCodeReviewCiAuth = Depends(verify_code_review_ci_token)
