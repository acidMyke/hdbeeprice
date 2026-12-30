from pydantic import Field, field_validator

from application.core.settings.base import BaseAppSettings


class SecuritySettings(BaseAppSettings):
    JWT_ISSUER: str = "hdbeeprice"
    JWT_SECRET_KEY: str = Field(min_length=64, pattern=r"^[0-9a-fA-F]+$")
    JWT_ALGORITHM: str = "HS256"
    OTP_HMAC_SECRET_KEY: str = Field(min_length=64, pattern=r"^[0-9a-fA-F]+$")
    OTP_MAX_AGE_MINUTE: int = 5

    USER_SESSION_TOKEN_EXPIRE_DAYS: int = 7
    USER_PASSWORD_POLICY: dict[str, int | bool] = Field(
        default_factory=lambda: {
            "min_length": 8,
            "letter": True,
            "digit": True,
        }
    )

    ADMIN_SESSION_TOKEN_EXPIRE_MINUTES: int = 20
    ADMIN_ALLOWED_EMAIL_DOMAINS: list[str] = Field(
        default_factory=lambda: [
            "acidmyke.link",
            "uowmail.edu.au",
            "sim.edu.sg",
        ]
    )
    ADMIN_PASSWORD_POLICY: dict[str, int | bool] = Field(
        default_factory=lambda: {
            "min_length": 12,
            "uppercase": True,
            "lowercase": True,
            "digit": True,
            "special": True,
        }
    )

    DEVELOPER_TOKENS: list[str] = Field(default_factory=list)

    # Counted from the last heartbeat, which the worker sends every 3 minutes
    WORKER_TOKEN_EXPIRE_MINUTES: int = Field(default=12, gt=0)

    @field_validator("ADMIN_ALLOWED_EMAIL_DOMAINS", mode="after")
    @classmethod
    def normalize_admin_allowed_email_domains(cls, v: list[str]) -> list[str]:
        return [domain.strip().lower() for domain in v if domain.strip()]

    @field_validator("DEVELOPER_TOKENS", mode="after")
    @classmethod
    def normalize_developer_tokens(cls, v: list[str]) -> list[str]:
        return [token.strip() for token in v if token.strip()]


security_settings = SecuritySettings()  # pyright: ignore[reportCallIssue]
