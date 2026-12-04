from uuid import UUID

from sqlalchemy import func
from sqlmodel import desc, select
from sqlmodel.ext.asyncio.session import AsyncSession

from application.core.database import selectinload
from application.features.users.models import CreateUser, User, UserEmail


async def create_user(db: AsyncSession, payload: CreateUser) -> User:
    user = User(is_verified=False)
    db.add(user)
    user_email = UserEmail(user_id=user.id, email=payload.email.strip().lower())
    db.add(user_email)
    return user


async def get_user_emails_by_address(db: AsyncSession, email: str) -> list[UserEmail]:
    stmt = (
        select(UserEmail)
        .options(selectinload(UserEmail.user))
        .where(
            func.lower(UserEmail.email) == email.strip().lower(),
            UserEmail.deleted_at == None,
        )
        .order_by(desc(UserEmail.created_at))
    )
    return list((await db.exec(stmt)).all())


async def get_user_primary_email(db: AsyncSession, user_id: UUID) -> str | None:
    stmt = (
        select(UserEmail)
        .where(
            UserEmail.user_id == user_id,
            UserEmail.deleted_at == None,
        )
        .order_by(desc(UserEmail.created_at))
    )
    user_email = (await db.exec(stmt)).first()

    return user_email.email if user_email else None
