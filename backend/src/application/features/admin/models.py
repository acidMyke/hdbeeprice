from typing import TYPE_CHECKING

from sqlmodel import Field, Relationship

from application.core.models import IdMixin, SoftDeleteMixin, TimestampMixin

if TYPE_CHECKING:
    from application.features.admin_auth.models import (
        AdminPassword,
        AdminSession,
    )


class Admin(IdMixin, TimestampMixin, SoftDeleteMixin, table=True):
    email: str = Field(nullable=False, unique=True)
    name: str = Field(nullable=False)

    passwords: list[AdminPassword] = Relationship(back_populates="admin")
    sessions: list[AdminSession] = Relationship(back_populates="admin")
