from datetime import datetime
from typing import Literal, Self
from uuid import UUID

from pydantic import EmailStr, field_validator, model_validator
from sqlalchemy import Column, DateTime
from sqlmodel import Field, Relationship, SQLModel

from application.core.models import IdMixin, SoftDeleteMixin, TimestampMixin
from application.features.users.models import User

TIMEZONE_AWARE_DATETIME = DateTime(timezone=True)


class UserPassword(IdMixin, TimestampMixin, SoftDeleteMixin, table=True):
    hashed_password: str = Field(nullable=False)
    last_used_at: datetime | None = Field(
        default=None,
        sa_column=Column(TIMEZONE_AWARE_DATETIME, nullable=True),
    )

    user_id: UUID = Field(nullable=False, foreign_key="user.id")
    user: User = Relationship(back_populates="passwords")


class UserSession(IdMixin, TimestampMixin, table=True):
    session_token: str = Field(index=True, unique=True, nullable=False)
    expires_at: datetime = Field(
        sa_column=Column(TIMEZONE_AWARE_DATETIME, nullable=False),
    )

    user_id: UUID = Field(nullable=False, foreign_key="user.id")
    user: User = Relationship(back_populates="sessions")


class UserOtp(IdMixin, TimestampMixin, SoftDeleteMixin, table=True):
    hashed_code: str = Field(nullable=False)
    expires_at: datetime = Field(
        sa_column=Column(TIMEZONE_AWARE_DATETIME, nullable=False),
    )
    used_at: datetime | None = Field(
        default=None,
        sa_column=Column(TIMEZONE_AWARE_DATETIME, nullable=True),
    )

    user_id: UUID = Field(nullable=False, foreign_key="user.id")


UserEphemeralTokenPurpose = Literal["registration", "complete_registration"]


class UserEphemeralTokenData(SQLModel):
    user_id: UUID = Field()
    purpose: UserEphemeralTokenPurpose = Field()


class RegisterPayload(SQLModel):
    email: EmailStr = Field()
    password: str = Field()
    confirm_password: str = Field()

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, password: str) -> str:
        # TODO: @acidmyke add password policy checking
        return password

    @model_validator(mode="after")
    def validate_passwords_match(self) -> Self:
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")

        return self


class RegisterVerifyOtpPayload(SQLModel):
    otp: str = Field(min_length=6, max_length=6)


class RegisterResponse(SQLModel):
    message: str
    email: str


class LoginPayload(SQLModel):
    email: str = Field()
    password: str = Field()


class CheckAuthResponse(SQLModel):
    is_authenticated: bool
    email: str | None = None
