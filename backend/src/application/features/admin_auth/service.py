from datetime import UTC, datetime, timedelta
from uuid import UUID

from fastapi import Response
from sqlmodel import Session, desc, select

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
from application.features.admin.models import Admin
from application.features.admin.service import get_admin_by_email
from application.features.admin_auth.emails import (
    build_admin_login_otp_email,
    build_admin_registration_otp_email,
)
from application.features.admin_auth.models import (
    AdminEphemeralTokenData,
    AdminOtp,
    AdminPassword,
    AdminSession,
)

ADMIN_SESSION_COOKIE = "admin_session_token"
ADMIN_EPHEMERAL_COOKIE = "admin_ephemeral_token"
ADMIN_SESSION_MAX_AGE = timedelta(
    minutes=security_settings.ADMIN_SESSION_TOKEN_EXPIRE_MINUTES
)


def get_admin_session_data_by_token(db: Session, session_token: str) -> AdminSession:
    stmt = select(AdminSession).where(
        AdminSession.session_token == session_token,
        AdminSession.expires_at > datetime.now(UTC),
    )
    return db.exec(stmt).one()


def revoke_active_admin_sessions(db: Session, admin_id: UUID) -> None:
    now = datetime.now(UTC)
    stmt = select(AdminSession).where(
        AdminSession.admin_id == admin_id,
        AdminSession.expires_at > now,
    )
    for active_session in db.exec(stmt).all():
        active_session.expires_at = now
        db.add(active_session)


def create_admin_session(
    db: Session,
    *,
    admin_id: UUID,
    response: Response | None = None,
) -> AdminSession:
    revoke_active_admin_sessions(db, admin_id)

    session_token = generate_session_token()
    session = AdminSession(
        admin_id=admin_id,
        session_token=session_token,
        expires_at=datetime.now(UTC) + ADMIN_SESSION_MAX_AGE,
    )
    db.add(session)
    db.commit()

    if response:
        response.set_cookie(
            key=ADMIN_SESSION_COOKIE,
            value=session_token,
            httponly=True,
            secure=True,
            samesite="lax",
            max_age=int(ADMIN_SESSION_MAX_AGE.total_seconds()),
        )

    return session


def refresh_admin_session(
    db: Session,
    existing_session: AdminSession,
    *,
    response: Response | None = None,
) -> AdminSession:
    revoke_admin_session(db=db, session=existing_session)
    return create_admin_session(
        db, admin_id=existing_session.admin_id, response=response
    )


def revoke_admin_session(
    *,
    db: Session | None = None,
    response: Response | None = None,
    session: AdminSession | None = None,
    session_token: str | None = None,
) -> None:
    if db:
        if session_token and not session:
            session = get_admin_session_data_by_token(db, session_token)

        if session:
            session.expires_at = datetime.now(UTC)
            db.add(session)
            db.commit()

    if response:
        response.delete_cookie(ADMIN_SESSION_COOKIE)


def create_admin_otp(db: Session, email: str) -> str:
    normalized_email = email.strip().lower()
    otp_code = generate_otp_code()

    admin_otp = AdminOtp(
        email=normalized_email,
        hashed_code=hash_otp_code(otp_code),
        expires_at=datetime.now(UTC)
        + timedelta(minutes=security_settings.OTP_MAX_AGE_MINUTE),
    )
    db.add(admin_otp)

    return otp_code


def send_admin_registration_otp_email(
    *,
    recipient_email: str,
    otp_code: str,
) -> None:
    send_email_sync(
        build_admin_registration_otp_email(
            recipient_email=recipient_email,
            otp_code=otp_code,
            otp_validity_minutes=security_settings.OTP_MAX_AGE_MINUTE,
        )
    )


def send_admin_login_otp_email(
    *,
    recipient_name: str,
    recipient_email: str,
    otp_code: str,
) -> None:
    send_email_sync(
        build_admin_login_otp_email(
            recipient_name=recipient_name,
            recipient_email=recipient_email,
            otp_code=otp_code,
            otp_validity_minutes=security_settings.OTP_MAX_AGE_MINUTE,
        )
    )


def issue_admin_ephemeral_token(
    response: Response, data: AdminEphemeralTokenData
) -> None:
    max_age = timedelta(minutes=8)
    ephemeral_token = jwt_encode(
        data.model_dump(mode="json"),
        max_age=max_age,
    )
    response.set_cookie(
        key=ADMIN_EPHEMERAL_COOKIE,
        value=ephemeral_token,
        httponly=True,
        secure=True,
        samesite="lax",
        max_age=int(max_age.total_seconds()),
    )


def clear_admin_ephemeral_token(response: Response) -> None:
    response.delete_cookie(ADMIN_EPHEMERAL_COOKIE)


def verify_admin_otp(db: Session, email: str, otp_code: str) -> bool:
    now = datetime.now(UTC)
    stmt = (
        select(AdminOtp)
        .where(
            AdminOtp.email == email.strip().lower(),
            AdminOtp.used_at == None,
            AdminOtp.deleted_at == None,
            AdminOtp.expires_at > now,
        )
        .order_by(desc(AdminOtp.created_at))
    )
    admin_otp = db.exec(stmt).first()
    if not admin_otp:
        return False

    if not verify_otp_code(otp_code, admin_otp.hashed_code):
        return False

    admin_otp.used_at = now
    db.add(admin_otp)
    db.commit()
    return True


def create_admin_password(db: Session, admin_id: UUID, password: str) -> AdminPassword:
    stmt = select(AdminPassword).where(
        AdminPassword.admin_id == admin_id,
        AdminPassword.deleted_at == None,
    )
    now = datetime.now(UTC)
    for existing_password in db.exec(stmt).all():
        existing_password.deleted_at = now
        db.add(existing_password)

    admin_password = AdminPassword(
        admin_id=admin_id,
        hashed_password=get_password_hash(password),
    )
    db.add(admin_password)
    return admin_password


def authenticate_admin(db: Session, email: str, password: str) -> Admin | None:
    admin = get_admin_by_email(db, email)
    if not admin:
        return None

    stmt = (
        select(AdminPassword)
        .where(AdminPassword.admin_id == admin.id, AdminPassword.deleted_at == None)
        .order_by(desc(AdminPassword.created_at))
    )
    admin_password = db.exec(stmt).first()
    if not admin_password:
        return None

    if not verify_password(password, admin_password.hashed_password):
        return None

    admin_password.last_used_at = datetime.now(UTC)
    db.add(admin_password)
    db.commit()

    return admin
