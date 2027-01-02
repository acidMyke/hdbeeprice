from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from sqlmodel import Session
from stripe import Event, SignatureVerificationError, Webhook

from application.core.api_error import ApiError, ApiErrorCode
from application.core.database import DatabaseSession
from application.core.settings.stripe import stripe_settings
from application.features.auth.deps import CurrentUser
from application.features.subscription.service import get_user_plan
from application.features.users.models import User


async def verify_stripe_signature(request: Request) -> Event:
    payload = await request.body()
    sig_header = request.headers.get("stripe-signature")

    if not sig_header:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing Stripe signature header",
        )

    try:
        event = Webhook.construct_event(
            payload,
            sig_header,
            stripe_settings.webhook_secret,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid payload",
        ) from exc
    except SignatureVerificationError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid signature",
        ) from exc

    return event


StripeEvent = Annotated[Event, Depends(verify_stripe_signature)]


def require_premium(db: Session, user: User) -> None:
    if get_user_plan(db, user.id) != "premium":
        raise ApiError(
            status.HTTP_403_FORBIDDEN,
            ApiErrorCode.PREMIUM_REQUIRED,
            "This is a Premium feature",
        )


def get_current_premium_user(db: DatabaseSession, user: CurrentUser) -> User:
    require_premium(db, user)
    return user


CurrentPremiumUser = Annotated[User, Depends(get_current_premium_user)]
