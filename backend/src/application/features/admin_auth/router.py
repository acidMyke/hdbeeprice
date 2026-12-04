from fastapi import APIRouter, Depends, HTTPException, Response, status

from application.core.database import AsyncSessionDep
from application.features.admin.service import create_admin, get_admin_by_email
from application.features.admin_auth.deps import (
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
    AdminRegisterVerifyOtpPayload,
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
    send_admin_registration_otp_email,
    verify_admin_otp,
)

router = APIRouter()


@router.post("/register", status_code=status.HTTP_204_NO_CONTENT)
async def register_admin(
    db: AsyncSessionDep,
    payload: AdminRegisterPayload,
    response: Response,
) -> None:
    if await get_admin_by_email(db, payload.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An admin with this email already exists",
        )

    otp_code = await create_admin_otp(db, payload.email)
    await db.commit()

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


@router.post("/register/verify-otp", status_code=status.HTTP_204_NO_CONTENT)
async def register_verify_otp_admin(
    db: AsyncSessionDep,
    payload: AdminRegisterVerifyOtpPayload,
    registration_token: AdminRegistrationToken,
    response: Response,
) -> None:
    if not await verify_admin_otp(db, registration_token.email, payload.otp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP",
        )

    issue_admin_ephemeral_token(
        response,
        AdminEphemeralTokenData(
            purpose="admin_complete_registration",
            email=registration_token.email,
            name=registration_token.name,
        ),
    )


@router.post("/register/complete", status_code=status.HTTP_204_NO_CONTENT)
async def register_complete_admin(
    db: AsyncSessionDep,
    payload: AdminCompleteRegistrationPayload,
    complete_registration_token: AdminCompleteRegistrationToken,
    response: Response,
) -> None:

    if await get_admin_by_email(db, complete_registration_token.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An admin with this email already exists",
        )

    admin = await create_admin(
        db,
        complete_registration_token.email,
        complete_registration_token.name,
    )
    await create_admin_password(db, admin.id, payload.password)
    await db.commit()

    await create_admin_session(db, admin_id=admin.id, response=response)
    clear_admin_ephemeral_token(response)


@router.post("/login", status_code=status.HTTP_204_NO_CONTENT)
async def login_admin(
    db: AsyncSessionDep,
    payload: AdminLoginPayload,
    response: Response,
) -> None:
    admin = await authenticate_admin(db, str(payload.email), payload.password)
    if not admin:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password"
        )

    await create_admin_session(db, admin_id=admin.id, response=response)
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
async def logout_admin(
    db: AsyncSessionDep,
    response: Response,
    session_admin=Depends(get_optional_current_admin),
):
    session = session_admin[0]
    await revoke_admin_session(db=db, response=response, session=session)
    response.delete_cookie(ADMIN_EPHEMERAL_COOKIE)
