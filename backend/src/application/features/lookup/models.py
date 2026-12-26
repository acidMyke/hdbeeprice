from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel

from application.core.models import IdMixin, TimestampMixin


class LookupValue(IdMixin, TimestampMixin, table=True):
    __table_args__ = (UniqueConstraint("category", "code"),)

    category: str = Field(max_length=64, nullable=False)
    code: str = Field(max_length=64, nullable=False)
    label: str = Field(max_length=128, nullable=False)
    sort_order: int = Field(nullable=False)
    is_active: bool = Field(default=True, nullable=False)


class LookupValueResponse(SQLModel):
    code: str
    label: str
    is_active: bool
