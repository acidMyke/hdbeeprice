from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlmodel import select

from application.core.database import AsyncSessionDep
from application.features.auth.deps import (
    RegistrationToken,
    get_optional_current_user,
)
from application.features.auth.models import (
    CheckAuthResponse,
    LoginPayload,
    RegisterPayload,
    RegisterResponse,
    RegisterVerifyOtpPayload,
    UserEphemeralTokenData,
)
from application.features.auth.service import (
    authenticate_user,
    clear_ephemeral_token,
    create_session,
    create_user_otp,
    create_user_password,
    issue_ephemeral_token,
    revoke_session,
    send_registration_otp_email,
    verify_user_otp,
)
from application.features.users.models import CreateUser, User, UserEmail
from application.features.users.service import (
    create_user,
    get_user_emails_by_address,
    get_user_primary_email,
)

router = APIRouter()


@router.post("/register", status_code=status.HTTP_204_NO_CONTENT)
async def register_user(
    db: AsyncSessionDep,
    payload: RegisterPayload,
    response: Response,
) -> None:
    user_emails = await get_user_emails_by_address(db, str(payload.email))
    if user_emails:
        user = user_emails[0].user
        if user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already registered",
            )
    else:
        user = await create_user(db, CreateUser(email=payload.email))

    await create_user_password(db, user.id, payload.password)
    otp_code = await create_user_otp(db, user.id)
    await db.commit()

    issue_ephemeral_token(
        response,
        UserEphemeralTokenData(purpose="registration", user_id=user.id),
    )
    send_registration_otp_email(
        recipient_email=payload.email.strip().lower(),
        otp_code=otp_code,
    )


@router.post("/register/verify-otp", response_model=RegisterResponse)
async def register_verify_otp_user(
    db: AsyncSessionDep,
    payload: RegisterVerifyOtpPayload,
    registration_token: RegistrationToken,
    response: Response,
) -> RegisterResponse:
    user = await db.get(User, registration_token.user_id)
    if not user or user.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if not await verify_user_otp(db, user.id, payload.otp):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OTP",
        )

    user.is_verified = True
    db.add(user)

    stmt = select(UserEmail).where(
        UserEmail.user_id == user.id,
        UserEmail.deleted_at == None,
    )
    for user_email in (await db.exec(stmt)).all():
        user_email.is_verified = True
        user_email.is_active = True
        db.add(user_email)

    await db.commit()

    await create_session(db, user_id=user.id, response=response)
    clear_ephemeral_token(response)

    return RegisterResponse(
        message="Registration completed",
        email=await get_user_primary_email(db, user.id) or "",
    )


@router.post("/login", status_code=status.HTTP_204_NO_CONTENT)
async def login_user(
    db: AsyncSessionDep,
    payload: LoginPayload,
    response: Response,
) -> None:
    user = await authenticate_user(db, str(payload.email), payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is not verified",
        )

    await create_session(db, user_id=user.id, response=response)
    clear_ephemeral_token(response)


@router.get("/me", response_model=CheckAuthResponse)
async def check_auth(
    db: AsyncSessionDep,
    session_user=Depends(get_optional_current_user),
) -> CheckAuthResponse:
    user = session_user[1]

    if not user or not user.is_verified:
        return CheckAuthResponse(is_authenticated=False, email=None)

    return CheckAuthResponse(
        is_authenticated=True,
        email=await get_user_primary_email(db, user.id),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout_user(
    db: AsyncSessionDep,
    response: Response,
    session_user=Depends(get_optional_current_user),
) -> None:
    session = session_user[0]

    await revoke_session(db=db, response=response, session=session)
    clear_ephemeral_token(response)
