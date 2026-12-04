from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import Response
from sqlmodel import desc, func, select
from sqlmodel.ext.asyncio.session import AsyncSession

from application.core.mailer import send_email_sync
from application.core.security import (
    generate_otp_code,
    generate_session_token,
    get_password_hash,
    hash_otp_code,
    jwt_encode,
    verify_otp_code,
    verify_password,
)
from application.core.settings.security import security_settings
from application.features.auth.emails import build_registration_otp_email
from application.features.auth.models import (
    UserEphemeralTokenData,
    UserOtp,
    UserPassword,
    UserSession,
)
from application.features.users.models import User, UserEmail

USER_SESSION_COOKIE = "user_session_token"
USER_EPHEMERAL_COOKIE = "user_ephemeral_token"
SESSION_MAX_AGE = timedelta(days=security_settings.USER_SESSION_TOKEN_EXPIRE_DAYS)


async def get_session_data_by_token(
    db: AsyncSession, session_token: str
) -> UserSession:
    stmt = select(UserSession).where(
        UserSession.session_token == session_token,
        UserSession.expires_at > datetime.now(UTC),
    )
    return (await db.exec(stmt)).one()


async def revoke_active_sessions(db: AsyncSession, user_id: UUID) -> None:
    now = datetime.now(UTC)
    stmt = select(UserSession).where(
        UserSession.user_id == user_id,
        UserSession.expires_at > now,
    )
    for active_session in (await db.exec(stmt)).all():
        active_session.expires_at = now
        db.add(active_session)


async def create_session(
    db: AsyncSession,
    *,
    user_id: UUID,
    response: Response | None = None,
) -> UserSession:
    session_token = generate_session_token()
    session = UserSession(
        user_id=user_id,
        session_token=session_token,
        expires_at=datetime.now(UTC) + SESSION_MAX_AGE,
    )
    db.add(session)
    await db.commit()

    if response:
        response.set_cookie(
            key=USER_SESSION_COOKIE,
            value=session_token,
            httponly=True,
            secure=True,
            samesite="lax",
            max_age=int(SESSION_MAX_AGE.total_seconds()),
        )

    return session


async def refresh_session(
    db: AsyncSession,
    existing_session: UserSession,
    *,
    response: Response | None = None,
) -> UserSession:
    await revoke_session(db=db, session=existing_session)
    return await create_session(db, user_id=existing_session.user_id, response=response)


async def revoke_session(
    *,
    db: AsyncSession | None = None,
    response: Response | None = None,
    session: UserSession | None = None,
    session_token: str | None = None,
) -> None:
    if db:
        if session_token and not session:
            session = await get_session_data_by_token(db, session_token)

        if session:
            session.expires_at = datetime.now(UTC)
            db.add(session)
            await db.commit()

    if response:
        response.delete_cookie(USER_SESSION_COOKIE)


async def create_user_password(
    db: AsyncSession,
    user_id: UUID,
    password: str,
) -> UserPassword:
    stmt = select(UserPassword).where(
        UserPassword.user_id == user_id,
        UserPassword.deleted_at == None,
    )
    now = datetime.now(UTC)
    for existing_password in (await db.exec(stmt)).all():
        existing_password.deleted_at = now
        db.add(existing_password)

    user_password = UserPassword(
        user_id=user_id,
        hashed_password=get_password_hash(password),
    )
    db.add(user_password)

    return user_password


async def create_user_otp(db: AsyncSession, user_id: UUID) -> str:
    otp_code = generate_otp_code()
    user_otp = UserOtp(
        user_id=user_id,
        hashed_code=hash_otp_code(otp_code),
        expires_at=datetime.now(UTC)
        + timedelta(minutes=security_settings.OTP_MAX_AGE_MINUTE),
    )
    db.add(user_otp)

    return otp_code


def send_registration_otp_email(
    *,
    recipient_email: str,
    otp_code: str,
) -> None:
    send_email_sync(
        build_registration_otp_email(
            recipient_email=recipient_email,
            otp_code=otp_code,
            otp_validity_minutes=security_settings.OTP_MAX_AGE_MINUTE,
        )
    )


def issue_ephemeral_token(response: Response, data: UserEphemeralTokenData):
    max_age = timedelta(minutes=8)
    ephemeral_token = jwt_encode(
        data.model_dump(mode="json"),
        max_age=max_age,
    )
    response.set_cookie(
        key=USER_EPHEMERAL_COOKIE,
        value=ephemeral_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=int(max_age.total_seconds()),
    )


def clear_ephemeral_token(response: Response) -> None:
    response.delete_cookie(USER_EPHEMERAL_COOKIE)


async def verify_user_otp(db: AsyncSession, user_id: UUID, otp_code: str) -> bool:
    now = datetime.now(UTC)
    stmt = (
        select(UserOtp)
        .where(
            UserOtp.user_id == user_id,
            UserOtp.used_at == None,
            UserOtp.deleted_at == None,
            UserOtp.expires_at > now,
        )
        .order_by(desc(UserOtp.created_at))
    )
    user_otp = (await db.exec(stmt)).first()
    if not user_otp:
        return False

    if not verify_otp_code(otp_code, user_otp.hashed_code):
        return False

    user_otp.used_at = now
    db.add(user_otp)
    await db.commit()

    return True


async def authenticate_user(
    db: AsyncSession,
    email: str,
    password: str,
) -> User | None:
    stmt = (
        select(UserEmail)
        .where(
            func.lower(UserEmail.email) == email.strip().lower(),
            UserEmail.deleted_at == None,
        )
        .order_by(desc(UserEmail.created_at))
    )
    user_email = (await db.exec(stmt)).first()
    if not user_email:
        return None

    user = await db.get(User, user_email.user_id)
    if not user or user.deleted_at is not None:
        return None

    pwd_stmt = (
        select(UserPassword)
        .where(
            UserPassword.user_id == user.id,
            UserPassword.deleted_at == None,
        )
        .order_by(desc(UserPassword.created_at))
    )
    user_password = (await db.exec(pwd_stmt)).first()
    if not user_password:
        return None

    if not verify_password(password, user_password.hashed_password):
        return None

    user_password.last_used_at = datetime.now(UTC)
    db.add(user_password)
    await db.commit()

    return user
