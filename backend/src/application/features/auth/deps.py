from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Response, status
from jwt import PyJWTError
from pydantic import ValidationError
from sqlalchemy.exc import NoResultFound

from application.core.api_error import ApiError, ApiErrorCode
from application.core.database import DatabaseSession
from application.core.security import jwt_decode
from application.features.auth.models import (
    User,
    UserEphemeralTokenData,
    UserEphemeralTokenPurpose,
    UserSession,
)
from application.features.auth.service import (
    USER_EPHEMERAL_COOKIE,
    USER_SESSION_COOKIE,
    clear_ephemeral_token,
    get_session_data_by_token,
    refresh_session,
    revoke_session,
)

SESSION_REFRESH_THRESHOLD = timedelta(days=1)


@dataclass
class UserSessionState:
    session: UserSession | None
    user: User | None
    ephemeral_token_data: UserEphemeralTokenData | None = None


def get_session_state(
    request: Request,
    response: Response,
    db: DatabaseSession,
) -> UserSessionState:
    ephemeral_token = request.cookies.get(USER_EPHEMERAL_COOKIE)

    if ephemeral_token:
        try:
            raw_token_data = jwt_decode(ephemeral_token)
            token_data = UserEphemeralTokenData.model_validate(raw_token_data)
            return UserSessionState(None, None, token_data)
        except PyJWTError, ValidationError:
            clear_ephemeral_token(response)

    session_token = request.cookies.get(USER_SESSION_COOKIE)

    if not session_token:
        return UserSessionState(None, None)

    try:
        session = get_session_data_by_token(db, session_token)
    except NoResultFound:
        revoke_session(response=response)
        return UserSessionState(None, None)

    if datetime.now(UTC) + SESSION_REFRESH_THRESHOLD > session.expires_at:
        session = refresh_session(db, session, response=response)

    user = db.get(User, session.user_id)
    if not user or user.deleted_at is not None:
        return UserSessionState(None, None)

    return UserSessionState(session, user)


SessionStateDep = Annotated[UserSessionState, Depends(get_session_state)]


def get_current_user(
    session_user: Annotated[
        UserSessionState,
        Depends(get_session_state),
    ],
) -> User:
    user = session_user.user

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def decode_ephemeral_token(
    request: Request,
    expected_purpose: UserEphemeralTokenPurpose,
) -> UserEphemeralTokenData:
    expired_error = ApiError(
        status.HTTP_401_UNAUTHORIZED,
        ApiErrorCode.VERIFICATION_EXPIRED,
        "Your verification has expired. Please start again.",
    )
    ephemeral_token = request.cookies.get(USER_EPHEMERAL_COOKIE)

    if not ephemeral_token:
        raise expired_error

    try:
        raw_token_data = jwt_decode(ephemeral_token)
        token_data = UserEphemeralTokenData.model_validate(raw_token_data)
    except (PyJWTError, ValidationError) as error:
        raise expired_error from error

    if token_data.purpose != expected_purpose:
        raise expired_error

    return token_data


def get_registration_token(request: Request) -> UserEphemeralTokenData:
    return decode_ephemeral_token(request, "registration")


RegistrationToken = Annotated[UserEphemeralTokenData, Depends(get_registration_token)]
