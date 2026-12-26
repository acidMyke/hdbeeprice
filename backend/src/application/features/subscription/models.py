from typing import TYPE_CHECKING, Literal
from uuid import UUID

from sqlalchemy import Column, String
from sqlmodel import Field, Relationship, SQLModel

from application.core.models import IdMixin, TimestampMixin

if TYPE_CHECKING:
    from application.features.users.models import User

SubscriptionStatus = Literal[
    "active",
    "past_due",
    "canceled",
    "incomplete",
    "incomplete_expired",
    "trialing",
    "unpaid",
    "paused",
]


Plan = Literal["free", "premium"]


class Subscription(IdMixin, TimestampMixin, table=True):
    user_id: UUID = Field(nullable=False, foreign_key="user.id", unique=True)
    stripe_customer_id: str = Field(nullable=False, index=True)
    stripe_subscription_id: str | None = Field(default=None, unique=True, index=True)
    status: str = Field(
        default="incomplete",
        sa_column=Column(String, nullable=False, default="incomplete"),
    )
    cancel_at_period_end: bool = Field(default=False)

    user: User = Relationship()


class SubscriptionStatusResponse(SQLModel):
    has_subscription: bool
    status: SubscriptionStatus | None = None
    cancel_at_period_end: bool | None = None


class CreateCheckoutResponse(SQLModel):
    checkout_url: str
