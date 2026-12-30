from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from application.core.database import DatabaseSession
from application.features.dev.models import DeveloperToken
from application.features.dev.service import get_developer_token


def require_developer_token(
    session: DatabaseSession,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ],
) -> DeveloperToken:
    token = credentials and get_developer_token(session, credentials.credentials)
    if not token:
        raise HTTPException(
            status_code=401,
            detail="Invalid developer credentials",
        )
    return token


DeveloperTokenDep = Annotated[DeveloperToken, Depends(require_developer_token)]
