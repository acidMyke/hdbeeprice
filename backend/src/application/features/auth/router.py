from fastapi import APIRouter, HTTPException, Response, status
from sqlmodel import select

from application.core.database import DatabaseSession
from application.features.auth.deps import (
    RegistrationToken,
    SessionStateDep,
)
from application.features.auth.models import (
    CheckAuthResponse,
    LoginPayload,
    LoginResponse,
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
from application.features.subscription.service import get_user_plan
from application.features.users.models import User, UserEmail
from application.features.users.service import (
    create_user,
    get_user_active_name,
    get_user_emails_by_address,
    get_user_primary_email,
    get_user_profile,
    is_profile_complete,
    is_profile_skipped,
)

router = APIRouter()


@router.post("/register", status_code=status.HTTP_204_NO_CONTENT)
def register_user(
    db: DatabaseSession,
    payload: RegisterPayload,
    response: Response,
) -> None:
    user_emails = get_user_emails_by_address(db, str(payload.email))
    if user_emails:
        user = user_emails[0].user
        if user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email is already registered",
            )
    else:
        user = create_user(db, payload)

    create_user_password(db, user.id, payload.password)
    otp_code = create_user_otp(db, user.id)
    db.commit()

    issue_ephemeral_token(
        response,
        UserEphemeralTokenData(
            purpose="registration", user_id=user.id, user_email=payload.email
        ),
    )
    send_registration_otp_email(
        recipient_email=payload.email.strip().lower(),
        otp_code=otp_code,
    )


@router.post("/register/verify-otp", response_model=RegisterResponse)
def register_verify_otp_user(
    db: DatabaseSession,
    payload: RegisterVerifyOtpPayload,
    registration_token: RegistrationToken,
    response: Response,
) -> RegisterResponse:
    user = db.get(User, registration_token.user_id)
    if not user or user.deleted_at is not None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if not verify_user_otp(db, user.id, payload.otp):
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
    for user_email in db.exec(stmt).all():
        user_email.is_verified = True
        user_email.is_active = True
        db.add(user_email)

    db.commit()

    create_session(db, user_id=user.id, response=response)
    clear_ephemeral_token(response)

    return RegisterResponse(
        is_success=True,
        message="Registration completed",
        email=get_user_primary_email(db, user.id) or "",
        username=get_user_active_name(db, user.id) or "",
    )


@router.post("/login", response_model=LoginResponse)
def login_user(
    db: DatabaseSession,
    payload: LoginPayload,
    response: Response,
) -> LoginResponse:
    user = authenticate_user(db, str(payload.email), payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_verified:
        otp_code = create_user_otp(db, user.id)
        db.commit()
        issue_ephemeral_token(
            response,
            UserEphemeralTokenData(
                purpose="registration",
                user_id=user.id,
                user_email=payload.email,
            ),
        )
        send_registration_otp_email(
            recipient_email=payload.email.strip().lower(),
            otp_code=otp_code,
        )
        return LoginResponse(requires_verify_otp=True)

    create_session(db, user_id=user.id, response=response)
    clear_ephemeral_token(response)
    return LoginResponse(requires_verify_otp=False)


@router.get("/me", response_model=CheckAuthResponse)
def check_auth(
    db: DatabaseSession,
    session_state: SessionStateDep,
) -> CheckAuthResponse:
    user = session_state.user

    if not user:
        if session_state.ephemeral_token_data:
            return CheckAuthResponse(
                is_authenticated=False,
                email=session_state.ephemeral_token_data.user_email,
                ephemeral_purpose=session_state.ephemeral_token_data.purpose,
            )
        return CheckAuthResponse(is_authenticated=False, email=None)

    if not user.is_verified:
        return CheckAuthResponse(is_authenticated=False, email=None)

    return CheckAuthResponse(
        is_authenticated=True,
        email=get_user_primary_email(db, user.id),
        username=get_user_active_name(db, user.id),
        plan=get_user_plan(db, user.id),
        profile_completed=is_profile_complete(get_user_profile(db, user.id)),
        profile_skipped=is_profile_skipped(user),
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout_user(
    db: DatabaseSession,
    response: Response,
    session_state: SessionStateDep,
) -> None:
    session = session_state.session

    revoke_session(db=db, response=response, session=session)
    clear_ephemeral_token(response)
