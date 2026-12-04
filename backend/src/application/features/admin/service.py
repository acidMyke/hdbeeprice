from sqlmodel import func, select
from sqlmodel.ext.asyncio.session import AsyncSession

from application.features.admin.models import Admin


async def get_admin_by_email(db: AsyncSession, email: str) -> Admin | None:
    stmt = select(Admin).where(
        func.lower(Admin.email) == email.strip().lower(),
        Admin.deleted_at == None,
    )
    return (await db.exec(stmt)).first()


async def create_admin(db: AsyncSession, email: str, name: str) -> Admin:
    admin = Admin(email=email.strip().lower(), name=name.strip())
    db.add(admin)
    return admin
