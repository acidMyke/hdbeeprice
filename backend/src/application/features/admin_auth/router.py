from typing import cast
from uuid import UUID

from fastapi import APIRouter, Depends, Response, status

from application.core.api_error import ApiError, ApiErrorCode, api_error_responses
from application.core.database import DatabaseSession
from application.features.admin.service import create_admin, get_admin_by_email
from application.features.admin_auth.deps import (
    AdminCompleteLoginToken,
    AdminCompleteRegistrationToken,
    AdminRegistrationToken,
    get_optional_current_admin,
)
from application.features.admin_auth.models import (
    AdminCheckAuthResponse,
    AdminCompleteRegistrationPayload,
    AdminEphemeralTokenData,
    AdminLoginPayload,
    AdminRegisterPayload,
    AdminVerifyOtpPayload,
)
from application.features.admin_auth.service import (
    ADMIN_EPHEMERAL_COOKIE,
    authenticate_admin,
    clear_admin_ephemeral_token,
    create_admin_otp,
    create_admin_password,
    create_admin_session,
    issue_admin_ephemeral_token,
    revoke_admin_session,
    send_admin_login_otp_email,
    send_admin_registration_otp_email,
    verify_admin_otp,
)

router = APIRouter()


@router.post(
    "/register",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=api_error_responses(status.HTTP_409_CONFLICT),
)
def register_admin(
    db: DatabaseSession,
    payload: AdminRegisterPayload,
    response: Response,
) -> None:
    if get_admin_by_email(db, payload.email):
        raise ApiError(
            status.HTTP_409_CONFLICT,
            ApiErrorCode.EMAIL_TAKEN,
            "An admin with this email already exists",
            "email",
        )

    otp_code = create_admin_otp(db, payload.email)
    db.commit()

    issue_admin_ephemeral_token(
        response,
        AdminEphemeralTokenData(
            purpose="admin_registration",
            email=payload.email.lower().strip(),
            name=payload.name.strip(),
        ),
    )
    send_admin_registration_otp_email(
        recipient_email=payload.email.lower().strip(),
        otp_code=otp_code,
    )


@router.post(
    "/register/verify-otp",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=api_error_responses(
        status.HTTP_400_BAD_REQUEST, status.HTTP_401_UNAUTHORIZED
    ),
)
def register_verify_otp_admin(
    db: DatabaseSession,
    payload: AdminVerifyOtpPayload,
    registration_token: AdminRegistrationToken,
    response: Response,
) -> None:
    if not verify_admin_otp(db, registration_token.email, payload.otp):
        raise ApiError(
            status.HTTP_400_BAD_REQUEST,
            ApiErrorCode.INVALID_OTP,
            "Invalid or expired OTP",
            "otp",
        )

    issue_admin_ephemeral_token(
        response,
        AdminEphemeralTokenData(
            purpose="admin_complete_registration",
            email=registration_token.email,
            name=registration_token.name,
        ),
    )


@router.post(
    "/register/complete",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=api_error_responses(
        status.HTTP_401_UNAUTHORIZED, status.HTTP_409_CONFLICT
    ),
)
def register_complete_admin(
    db: DatabaseSession,
    payload: AdminCompleteRegistrationPayload,
    complete_registration_token: AdminCompleteRegistrationToken,
    response: Response,
) -> None:

    if get_admin_by_email(db, complete_registration_token.email):
        raise ApiError(
            status.HTTP_409_CONFLICT,
            ApiErrorCode.EMAIL_TAKEN,
            "An admin with this email already exists",
        )

    admin = create_admin(
        db,
        complete_registration_token.email,
        complete_registration_token.name,
    )
    create_admin_password(db, admin.id, payload.password)
    db.commit()

    create_admin_session(db, admin_id=admin.id, response=response)
    clear_admin_ephemeral_token(response)


@router.post(
    "/login",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=api_error_responses(status.HTTP_401_UNAUTHORIZED),
)
def login_admin(
    db: DatabaseSession,
    payload: AdminLoginPayload,
    response: Response,
) -> None:
    admin = authenticate_admin(db, str(payload.email), payload.password)
    if not admin:
        raise ApiError(
            status.HTTP_401_UNAUTHORIZED,
            ApiErrorCode.INVALID_CREDENTIALS,
            "Invalid email or password",
        )

    otp_code = create_admin_otp(db, payload.email)
    db.commit()

    issue_admin_ephemeral_token(
        response,
        AdminEphemeralTokenData(
            purpose="admin_complete_login",
            email=admin.email,
            name=admin.name,
            admin_id=admin.id,
        ),
    )

    send_admin_login_otp_email(
        otp_code=otp_code,
        recipient_name=admin.name,
        recipient_email=admin.email.lower().strip(),
    )


@router.post(
    "/login/verify-otp",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=api_error_responses(
        status.HTTP_400_BAD_REQUEST, status.HTTP_401_UNAUTHORIZED
    ),
)
def login_verify_otp_admin(
    db: DatabaseSession,
    payload: AdminVerifyOtpPayload,
    login_token: AdminCompleteLoginToken,
    response: Response,
) -> None:
    if not verify_admin_otp(db, login_token.email, payload.otp):
        raise ApiError(
            status.HTTP_400_BAD_REQUEST,
            ApiErrorCode.INVALID_OTP,
            "Invalid or expired OTP",
            "otp",
        )

    create_admin_session(
        db,
        admin_id=cast(UUID, login_token.admin_id),
        response=response,
    )
    clear_admin_ephemeral_token(response)


@router.get("/me", response_model=AdminCheckAuthResponse)
def check_admin_auth(
    session_admin=Depends(get_optional_current_admin),
) -> AdminCheckAuthResponse:
    admin = session_admin[1]

    if admin is None:
        return AdminCheckAuthResponse(is_authenticated=False, email=None)

    return AdminCheckAuthResponse(is_authenticated=True, email=admin.email)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout_admin(
    db: DatabaseSession,
    response: Response,
    session_admin=Depends(get_optional_current_admin),
):
    session = session_admin[0]
    revoke_admin_session(db=db, response=response, session=session)
    response.delete_cookie(ADMIN_EPHEMERAL_COOKIE)
