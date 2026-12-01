from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, EmailStr, field_validator, model_validator
from sqlmodel import Field, Relationship, SQLModel

from application.core.models import IdMixin, SoftDeleteMixin, TimestampMixin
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
    "admin_mfa",
]


class AdminEphemeralTokenData(SQLModel):
    purpose: AdminEphemeralTokenPurpose = Field()
    email: str = Field()
    name: str = Field()
    admin_id: UUID | None = Field(default=None)

    @model_validator(mode="after")
    def validate_purpose_requirements(self) -> AdminEphemeralTokenData:
        if self.purpose == "admin_mfa" and self.admin_id is None:
            raise ValueError("'admin_mfa' tokens require an admin_id")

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


class AdminRegisterVerifyOtpPayload(SQLModel):
    otp: str = Field()


class AdminCompleteRegistrationPayload(SQLModel):
    password: str = Field()


class AdminLoginPayload(SQLModel):
    email: str = Field()
    password: str = Field()


class AdminLoginResponse(SQLModel):
    mfa_required: bool


class AdminTotpCodePayload(SQLModel):
    code: str = Field()


class AdminTotpSetupResponse(SQLModel):
    secret: str
    otpauth_uri: str


class AdminCheckAuthResponse(SQLModel):
    is_authenticated: bool
    email: str | None = None
