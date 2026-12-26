import logging
from typing import cast

from fastapi import APIRouter, HTTPException, Request, status

from application.core.database import DatabaseSession
from application.features.auth.deps import CurrentUser
from application.features.subscription.deps import StripeEvent
from application.features.subscription.models import (
    CreateCheckoutResponse,
    SubscriptionStatus,
    SubscriptionStatusResponse,
)
from application.features.subscription.service import (
    create_checkout_session,
    get_or_create_stripe_customer,
    get_subscription_by_user,
    process_webhook_event,
)

logger = logging.getLogger(__name__)

router = APIRouter()
stripe_router = APIRouter()


@stripe_router.post("/webhook")
def stripe_webhook(db: DatabaseSession, event: StripeEvent):
    process_webhook_event(db, event)
    return {"status": "ok"}


@router.get("/status", response_model=SubscriptionStatusResponse)
def subscription_status(db: DatabaseSession, user: CurrentUser):
    sub = get_subscription_by_user(db, user.id)

    if not sub or not sub.stripe_subscription_id:
        return SubscriptionStatusResponse(has_subscription=False)

    return SubscriptionStatusResponse(
        has_subscription=True,
        status=cast(SubscriptionStatus, sub.status),
        cancel_at_period_end=sub.cancel_at_period_end,
    )


@router.post("/checkout", response_model=CreateCheckoutResponse)
def create_checkout(request: Request, db: DatabaseSession, user: CurrentUser):
    existing = get_subscription_by_user(db, user.id)
    if existing and existing.status == "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already has an active subscription",
        )

    emails = [e for e in user.emails if e.is_active]
    if not emails:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User has no active email",
        )

    customer_id = get_or_create_stripe_customer(db, user.id, emails[0].email)

    base_url = str(request.base_url).rstrip("/")
    checkout_url = create_checkout_session(
        customer_id=customer_id,
        success_url=f"{base_url}/subscription/success",
        cancel_url=f"{base_url}/subscription/cancel",
    )

    return CreateCheckoutResponse(checkout_url=checkout_url)
