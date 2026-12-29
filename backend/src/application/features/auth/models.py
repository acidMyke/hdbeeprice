from typing import Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, EmailStr, field_validator, model_validator
from sqlmodel import Field, Relationship, SQLModel

from application.core.models import IdMixin, SoftDeleteMixin, TimestampMixin
from application.core.security import enforce_password_policy
from application.features.subscription.models import Plan
from application.features.users.models import CreateUser, User


class UserPassword(IdMixin, TimestampMixin, SoftDeleteMixin, table=True):
    hashed_password: str = Field(nullable=False)
    last_used_at: AwareDatetime | None = Field(default=None)

    user_id: UUID = Field(nullable=False, foreign_key="user.id")
    user: User = Relationship(back_populates="passwords")


class UserSession(IdMixin, TimestampMixin, table=True):
    session_token: str = Field(index=True, unique=True, nullable=False)
    expires_at: AwareDatetime = Field()

    user_id: UUID = Field(nullable=False, foreign_key="user.id")
    user: User = Relationship(back_populates="sessions")


class UserOtp(IdMixin, TimestampMixin, SoftDeleteMixin, table=True):
    hashed_code: str = Field(nullable=False)
    expires_at: AwareDatetime = Field()
    used_at: AwareDatetime | None = Field(default=None)

    user_id: UUID = Field(nullable=False, foreign_key="user.id")


UserEphemeralTokenPurpose = Literal["registration", "complete_registration"]


class UserEphemeralTokenData(SQLModel):
    user_id: UUID = Field()
    user_email: EmailStr = Field()
    purpose: UserEphemeralTokenPurpose = Field()


class RegisterPayload(CreateUser):
    password: str = Field()
    confirm_password: str = Field()

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, password: str) -> str:
        enforce_password_policy(password, is_admin=False)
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
    username: str
    is_success: bool


class LoginPayload(SQLModel):
    email: str = Field()
    password: str = Field()


class LoginResponse(SQLModel):
    requires_verify_otp: bool = Field()


class CheckAuthResponse(SQLModel):
    is_authenticated: bool
    ephemeral_purpose: UserEphemeralTokenPurpose | None = None
    email: EmailStr | None = None
    username: str | None = None
    plan: Plan = "free"
    profile_completed: bool = False
    profile_skipped: bool = False
