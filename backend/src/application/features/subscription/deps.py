from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from stripe import Event, SignatureVerificationError, Webhook

from application.core.settings.stripe import stripe_settings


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
