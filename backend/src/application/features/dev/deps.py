import secrets
from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from application.core.settings.security import security_settings


def require_developer_token(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ],
) -> None:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid developer credentials",
        )

    token = credentials.credentials
    token_bytes = token.encode()
    is_developer_token = any(
        secrets.compare_digest(token_bytes, allowed.encode())
        for allowed in security_settings.DEVELOPER_TOKENS
    )

    if credentials is None or not is_developer_token:
        raise HTTPException(
            status_code=401,
            detail="Invalid developer credentials",
        )


DeveloperTokenDep = Annotated[None, Depends(require_developer_token)]
