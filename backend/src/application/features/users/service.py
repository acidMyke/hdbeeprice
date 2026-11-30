from sqlalchemy import func
from sqlmodel import Session, desc, select

from application.features.users.models import CreateUser, User, UserEmail


def create_user(db: Session, payload: CreateUser):
    user = User(is_verified=False)
    db.add(user)
    user_email = UserEmail(user_id=user.id, email=payload.email.strip().lower())
    db.add(user_email)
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
