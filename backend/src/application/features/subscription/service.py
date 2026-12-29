import logging
from typing import cast
from uuid import UUID

from sqlmodel import Session, select
from stripe import Customer, Event
from stripe import Subscription as StripeSubscription
from stripe.checkout import Session as CheckoutSession

from application.core.settings.stripe import stripe_settings
from application.features.subscription.models import Plan, Subscription

logger = logging.getLogger(__name__)


def get_subscription_by_user(db: Session, user_id: UUID) -> Subscription | None:
    return db.exec(select(Subscription).where(Subscription.user_id == user_id)).first()


def get_user_plan(db: Session, user_id: UUID) -> Plan:
    sub = get_subscription_by_user(db, user_id)
    return "premium" if sub and sub.status == "active" else "free"


def get_subscription_by_stripe_customer(
    db: Session, stripe_customer_id: str
) -> Subscription | None:
    return db.exec(
        select(Subscription).where(
            Subscription.stripe_customer_id == stripe_customer_id
        )
    ).first()


def get_subscription_by_stripe_subscription(
    db: Session, stripe_subscription_id: str
) -> Subscription | None:
    return db.exec(
        select(Subscription).where(
            Subscription.stripe_subscription_id == stripe_subscription_id
        )
    ).first()


def get_or_create_stripe_customer(db: Session, user_id: UUID, email: str) -> str:
    sub = get_subscription_by_user(db, user_id)
    if sub:
        return sub.stripe_customer_id

    customer = Customer.create(
        email=email,
        metadata={"user_id": str(user_id)},
        api_key=stripe_settings.secret_key,
    )

    subscription = Subscription(
        user_id=user_id,
        stripe_customer_id=customer.id,
    )
    db.add(subscription)
    db.commit()
    db.refresh(subscription)

    return customer.id


def create_checkout_session(
    customer_id: str,
    success_url: str,
    cancel_url: str,
) -> str:
    session = CheckoutSession.create(
        customer=customer_id,
        line_items=[{"price": stripe_settings.price_id, "quantity": 1}],
        mode="subscription",
        success_url=success_url,
        cancel_url=cancel_url,
        api_key=stripe_settings.secret_key,
    )

    if not session.url:
        raise ValueError("Stripe did not return a checkout URL")

    return session.url


def handle_checkout_completed(db: Session, stripe_session: CheckoutSession) -> None:
    customer_id = str(stripe_session.customer)
    subscription_id = str(stripe_session.subscription)

    sub = get_subscription_by_stripe_customer(db, customer_id)
    if not sub:
        logger.warning(
            "checkout.session.completed for unknown customer %s", customer_id
        )
        return

    sub.stripe_subscription_id = subscription_id
    sub.status = "active"
    db.add(sub)
    db.commit()


def handle_subscription_updated(
    db: Session, stripe_subscription: StripeSubscription
) -> None:
    sub = get_subscription_by_stripe_subscription(db, stripe_subscription.id)
    if not sub:
        logger.warning(
            "subscription updated for unknown subscription %s", stripe_subscription.id
        )
        return

    sub.status = stripe_subscription.status
    sub.cancel_at_period_end = stripe_subscription.cancel_at_period_end

    db.add(sub)
    db.commit()


def handle_subscription_deleted(
    db: Session, stripe_subscription: StripeSubscription
) -> None:
    sub = get_subscription_by_stripe_subscription(db, stripe_subscription.id)
    if not sub:
        logger.warning(
            "subscription deleted for unknown subscription %s", stripe_subscription.id
        )
        return

    sub.status = "canceled"
    sub.cancel_at_period_end = False
    db.add(sub)
    db.commit()


def process_webhook_event(db: Session, event: Event) -> None:
    event_type = event.type

    obj = event.data.object
    if event_type == "checkout.session.completed":
        handle_checkout_completed(db, cast(CheckoutSession, obj))
    elif event_type == "customer.subscription.updated":
        handle_subscription_updated(db, cast(StripeSubscription, obj))
    elif event_type == "customer.subscription.deleted":
        handle_subscription_deleted(db, cast(StripeSubscription, obj))
    else:
        logger.debug("Unhandled Stripe event type: %s", event_type)
