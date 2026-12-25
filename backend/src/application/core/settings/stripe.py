from typing import cast

from application.core.settings.base import BaseAppSettings


class StripeSettings(BaseAppSettings):
    STRIPE_SECRET_KEY: str | None = None
    STRIPE_WEBHOOK_SECRET: str | None = None
    STRIPE_PRICE_ID: str | None = None

    @property
    def is_configured(self) -> bool:
        return (
            bool(self.STRIPE_SECRET_KEY)
            and bool(self.STRIPE_WEBHOOK_SECRET)
            and bool(self.STRIPE_PRICE_ID)
        )

    @property
    def secret_key(self) -> str:
        if not self.STRIPE_SECRET_KEY:
            raise ValueError("STRIPE_SECRET_KEY is not configured")
        return cast(str, self.STRIPE_SECRET_KEY)

    @property
    def webhook_secret(self) -> str:
        if not self.STRIPE_WEBHOOK_SECRET:
            raise ValueError("STRIPE_WEBHOOK_SECRET is not configured")
        return cast(str, self.STRIPE_WEBHOOK_SECRET)

    @property
    def price_id(self) -> str:
        if not self.STRIPE_PRICE_ID:
            raise ValueError("STRIPE_PRICE_ID is not configured")
        return cast(str, self.STRIPE_PRICE_ID)


stripe_settings = StripeSettings()  # pyright: ignore[reportCallIssue]
