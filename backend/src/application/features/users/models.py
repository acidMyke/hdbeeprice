from typing import TYPE_CHECKING, Annotated, Self
from uuid import UUID

from pydantic import EmailStr, StringConstraints, field_validator, model_validator
from sqlalchemy import ARRAY, Column, String
from sqlmodel import Field, Relationship, SQLModel

from application.core.models import IdMixin, SoftDeleteMixin, TimestampMixin

if TYPE_CHECKING:
    from application.features.auth.models import (
        UserPassword,
        UserSession,
    )

# TODO: check against the towns of the ingested resale data once it is served
TownName = Annotated[str, StringConstraints(min_length=1, max_length=64)]


class User(IdMixin, TimestampMixin, SoftDeleteMixin, table=True):
    is_verified: bool = Field(default=False)
    emails: list[UserEmail] = Relationship(back_populates="user")
    names: list[UserName] = Relationship(back_populates="user")
    passwords: list[UserPassword] = Relationship(back_populates="user")
    sessions: list[UserSession] = Relationship(back_populates="user")


class UserEmail(IdMixin, TimestampMixin, SoftDeleteMixin, table=True):
    email: str = Field(nullable=False)
    is_verified: bool = Field(default=False, nullable=False)
    is_active: bool = Field(default=False, nullable=False)

    user_id: UUID = Field(nullable=False, foreign_key="user.id")
    user: User = Relationship(back_populates="emails")


class UserName(IdMixin, TimestampMixin, table=True):
    name: str = Field(nullable=False)
    is_active: bool = Field(default=False, nullable=False)

    user_id: UUID = Field(nullable=False, foreign_key="user.id")
    user: User = Relationship(back_populates="names")


class CreateUser(SQLModel):
    email: EmailStr = Field()
    name: str = Field(min_length=3)


class UserProfile(IdMixin, TimestampMixin, table=True):
    preferred_towns: list[str] = Field(sa_column=Column(ARRAY(String), nullable=False))
    near_school: bool = Field(nullable=False)
    household_type: str = Field(nullable=False)
    budget_min: int | None = Field(default=None)
    budget_max: int | None = Field(default=None)
    goal: str = Field(nullable=False)

    user_id: UUID = Field(nullable=False, foreign_key="user.id", unique=True)


class UserProfilePayload(SQLModel):
    preferred_towns: list[TownName] = Field(min_length=1)
    near_school: bool
    household_type: str
    budget_min: int | None = None
    budget_max: int | None = None
    goal: str

    @field_validator("preferred_towns")
    @classmethod
    def validate_unique_towns(cls, towns: list[str]) -> list[str]:
        if len(set(towns)) != len(towns):
            raise ValueError("Preferred towns must be different")

        return towns

    @model_validator(mode="after")
    def validate_budget_range(self) -> Self:
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_min > self.budget_max
        ):
            raise ValueError("Minimum budget cannot be more than the maximum budget")

        return self


class UserProfileResponse(SQLModel):
    preferred_towns: list[str]
    near_school: bool
    household_type: str
    budget_min: int | None = None
    budget_max: int | None = None
    goal: str
