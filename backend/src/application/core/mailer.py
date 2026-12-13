import asyncio
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr
from smtplib import SMTP
from typing import cast

from application.core.settings.email import email_settings as settings
from mailjet_send_client.api.send_emails import post_send_v31
from mailjet_send_client.client import (
    AuthenticatedClient as MailjetClient,
)
from mailjet_send_client.models.post_send_v31_body import PostSendV31Body
from mailjet_send_client.models.post_send_v31_body_messages_item import (
    PostSendV31BodyMessagesItem,
)
from mailjet_send_client.models.post_send_v31_body_messages_item_from import (
    PostSendV31BodyMessagesItemFrom,
)
from mailjet_send_client.models.post_send_v31_body_messages_item_to_item import (
    PostSendV31BodyMessagesItemToItem,
)
from mailjet_send_client.types import UNSET

mailjet_client = cast(
    MailjetClient,
    MailjetClient(
        base_url="https://api.mailjet.com",
        auth_header_name="Authorization",
        prefix="Basic",
        token=settings.mailjet_auth_token,
    )
    if settings.is_mailjet_configured
    else None,
)


@dataclass
class RawHtmlEmailPayload:
    to_email: str
    to_name: str | None
    subject: str
    html_content: str | None = None
    text_content: str | None = None


async def send_email_asyncio(payload: RawHtmlEmailPayload):
    if settings.is_mailjet_configured:
        res = await post_send_v31.asyncio(
            client=mailjet_client,
            body=_build_mailjet_body(payload),
        )
        print(res)
    else:
        await asyncio.to_thread(_send_via_mailpit_smtp, payload)


def send_email_sync(payload: RawHtmlEmailPayload) -> None:
    if settings.is_mailjet_configured:
        res = post_send_v31.sync(
            client=mailjet_client,
            body=_build_mailjet_body(payload),
        )
        print(res)
    else:
        _send_via_mailpit_smtp(payload)


def _build_mailjet_body(payload: RawHtmlEmailPayload) -> PostSendV31Body:
    return PostSendV31Body(
        messages=[
            PostSendV31BodyMessagesItem(
                from_=PostSendV31BodyMessagesItemFrom(
                    email=settings.FROM_EMAIL, name=settings.FROM_NAME
                ),
                to=[
                    PostSendV31BodyMessagesItemToItem(
                        email=payload.to_email,
                        name=payload.to_name if payload.to_name else UNSET,
                    )
                ],
                subject=payload.subject,
                text_part=payload.text_content if payload.text_content else UNSET,
                html_part=payload.html_content if payload.html_content else UNSET,
            )
        ]
    )


def _send_via_mailpit_smtp(payload: RawHtmlEmailPayload) -> None:
    message = EmailMessage()
    message["Subject"] = payload.subject
    message["From"] = formataddr((settings.FROM_NAME, settings.FROM_EMAIL))
    message["To"] = (
        formataddr((payload.to_name, payload.to_email))
        if payload.to_name
        else payload.to_email
    )

    if payload.text_content and payload.html_content:
        message.set_content(payload.text_content)
        message.add_alternative(payload.html_content, subtype="html")
    elif payload.html_content:
        message.set_content(payload.html_content, subtype="html")
    elif payload.text_content:
        message.set_content(payload.text_content)

    with SMTP(settings.MAILPIT_HOST, settings.MAILPIT_SMTP_PORT, timeout=10) as smtp:
        smtp.send_message(message)
