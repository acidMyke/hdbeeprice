from enum import StrEnum

from sqlalchemy import UniqueConstraint
from sqlmodel import Field, SQLModel

from application.core.models import IdMixin, TimestampMixin


class LookupCategory(StrEnum):
    TEST_DO_NOT_USE = "test_do_not_use"
    HOUSEHOLD_TYPE = "household_type"
    USER_GOAL = "user_goal"
    PROFILE_LIMIT = "profile_limit"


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
