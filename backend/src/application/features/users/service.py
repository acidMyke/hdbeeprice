from uuid import UUID

from sqlalchemy import func
from sqlmodel import Session, desc, select

from application.features.users.models import CreateUser, User, UserEmail, UserName


def create_user(db: Session, payload: CreateUser):
    user = User(is_verified=False)
    db.add(user)
    user_email = UserEmail(user_id=user.id, email=payload.email.strip().lower())
    user_name = UserName(user_id=user.id, name=payload.name.strip(), is_active=True)
    db.add(user_email)
    db.add(user_name)
    return user


def get_user_emails_by_address(db: Session, email: str) -> list[UserEmail]:
    stmt = (
        select(UserEmail)
        .where(
            func.lower(UserEmail.email) == email.strip().lower(),
            UserEmail.deleted_at == None,
        )
        .order_by(desc(UserEmail.created_at))
    )
    return list(db.exec(stmt).all())


def get_user_primary_email(db: Session, user_id: UUID) -> str | None:
    stmt = (
        select(UserEmail)
        .where(
            UserEmail.user_id == user_id,
            UserEmail.deleted_at == None,
        )
        .order_by(desc(UserEmail.created_at))
    )
    user_email = db.exec(stmt).first()

    return user_email.email if user_email else None


def get_user_active_name(db: Session, user_id: UUID) -> str | None:
    stmt = (
        select(UserName)
        .where(UserName.user_id == user_id, UserName.is_active == True)
        .order_by(desc(UserName.created_at))
    )
    user_name = db.exec(stmt).first()

    return user_name.name if user_name else None
