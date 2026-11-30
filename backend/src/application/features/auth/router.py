from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlmodel import desc, select

from application.core.database import DatabaseSession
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
        user = create_user(db, CreateUser(email=payload.email))

    create_user_password(db, user.id, payload.password)
    otp_code = create_user_otp(db, user.id)
    db.commit()

    issue_ephemeral_token(
        response,
        UserEphemeralTokenData(purpose="registration", user_id=user.id),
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
        message="Registration completed",
        email=get_user_primary_email(db, user.id) or "",
    )


@router.post("/login")
def login_user(
    request: Request,
    db: DatabaseSession,
    payload: LoginPayload,
    response: Response,
):
    user = authenticate_user(db, payload.email, payload.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )

    if not user.is_verified:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is not verified",
        )

    ip_address = request.headers.get("x-forwarded-for")
    user_agent = request.headers.get("user-agent")

    if ip_address:
        ip_address = ip_address.split(",")[0].strip()

    if (not ip_address or ip_address == "") and request.client:
        ip_address = request.client.host

    create_session(
        db,
        user_id=user.id,
        login_method_type=AuthMethodType.PASSWORD,
        user_agent=user_agent,
        ip_address=ip_address,
        response=response,
    )

    response.delete_cookie("ephemeral_token")


@router.get("/me", response_model=CheckAuthResponse)
def check_auth(
    db: DatabaseSession, user=Depends(get_optional_current_user)
) -> CheckAuthResponse:
    if not user or not user.is_verified:
        return CheckAuthResponse(is_authenticated=False, email=None)

    stmt = (
        select(UserEmail)
        .where(
            UserEmail.user_id == user.id,
            UserEmail.deleted_at == None,
        )
        .order_by(
            desc(UserEmail.is_active),
            desc(UserEmail.is_verified),
            desc(UserEmail.created_at),
        )
    )
    user_email = db.exec(stmt).first()
    email = user_email.email if user_email else None

    return CheckAuthResponse(
        is_authenticated=True,
        email=email,
    )
