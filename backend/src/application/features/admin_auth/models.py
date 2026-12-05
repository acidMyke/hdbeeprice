from typing import Literal, Self
from uuid import UUID

from pydantic import AwareDatetime, EmailStr, field_validator, model_validator
from sqlmodel import Field, Relationship, SQLModel

from application.core.models import IdMixin, SoftDeleteMixin, TimestampMixin
from application.core.security import enforce_password_policy
from application.core.settings.security import security_settings as settings
from application.features.admin.models import Admin


class AdminPassword(IdMixin, TimestampMixin, SoftDeleteMixin, table=True):
    hashed_password: str = Field(nullable=False)
    last_used_at: AwareDatetime | None = Field(default=None)

    admin_id: UUID = Field(nullable=False, foreign_key="admin.id")
    admin: Admin = Relationship(back_populates="passwords")


class AdminSession(IdMixin, TimestampMixin, table=True):
    session_token: str = Field(index=True, unique=True, nullable=False)
    expires_at: AwareDatetime = Field()

    admin_id: UUID = Field(nullable=False, foreign_key="admin.id")
    admin: Admin = Relationship(back_populates="sessions")


class AdminOtp(IdMixin, TimestampMixin, SoftDeleteMixin, table=True):
    email: str = Field(nullable=False, index=True)
    hashed_code: str = Field(nullable=False)
    expires_at: AwareDatetime = Field()
    used_at: AwareDatetime | None = Field(default=None)


AdminEphemeralTokenPurpose = Literal[
    "admin_registration",
    "admin_complete_registration",
    "admin_complete_login",
]


class AdminEphemeralTokenData(SQLModel):
    purpose: AdminEphemeralTokenPurpose = Field()
    email: EmailStr = Field()
    name: str = Field()
    admin_id: UUID | None = Field(default=None)

    @model_validator(mode="after")
    def validate_purpose_requirements(self) -> AdminEphemeralTokenData:
        if self.purpose == "admin_complete_login" and self.admin_id is None:
            raise ValueError("missing admin_id")

        return self


class AdminRegisterPayload(SQLModel):
    email: EmailStr = Field()
    name: str = Field()

    @field_validator("email")
    @classmethod
    def check_allowed_domain(cls, value: str) -> str:
        domain = value.split("@")[1].lower()
        if domain not in settings.ADMIN_ALLOWED_EMAIL_DOMAINS:
            raise ValueError("Email domain is not allowed for admin registration")
        return value


class AdminVerifyOtpPayload(SQLModel):
    otp: str = Field(min_length=6, max_length=6)


class AdminCompleteRegistrationPayload(SQLModel):
    password: str = Field()
    confirm_password: str = Field()

    @field_validator("password")
    @classmethod
    def validate_password_strength(cls, password: str) -> str:
        enforce_password_policy(password, is_admin=True)
        return password

    @model_validator(mode="after")
    def validate_passwords_match(self) -> Self:
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")

        return self


class AdminLoginPayload(SQLModel):
    email: EmailStr = Field()
    password: str = Field(min_length=1)


class AdminCheckAuthResponse(SQLModel):
    is_authenticated: bool
    name: str | None = None
    email: EmailStr | None = None
