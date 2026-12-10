from application.core.mailer import RawHtmlEmailPayload


def build_admin_registration_otp_email(
    *,
    recipient_email: str,
    otp_code: str,
    otp_validity_minutes: int,
) -> RawHtmlEmailPayload:
    subject = "Verify your HDBee Price admin account"

    text_content = f"""Hello,

We received a request to create an admin account for HDBee Price.

To complete your registration, enter the following verification code in the admin portal:

{otp_code}

This code will expire in {otp_validity_minutes} minutes. For your security, do not share this code with anyone

If you did not initiate this request, you can safely ignore this email. No account will be created without verification

Regards,
The HDBee Price Team"""

    return RawHtmlEmailPayload(
        to_email=recipient_email,
        to_name=None,
        subject=subject,
        text_content=text_content,
    )


def build_admin_login_otp_email(
    *,
    recipient_email: str,
    recipient_name: str,
    otp_code: str,
    otp_validity_minutes: int,
) -> RawHtmlEmailPayload:
    subject = "Your HDBee Price admin login verification code"

    text_content = f"""Hello {recipient_name},

Use the following verification code to log in to your HDBee Price admin account:

{otp_code}

This code will expire in {otp_validity_minutes} minutes. For your security, do not share this code with anyone.

If you did not attempt to log in, please ignore this email. We recommend securing your account if you suspect unauthorized access.

Regards,
The HDBee Price Team"""

    return RawHtmlEmailPayload(
        to_email=recipient_email,
        to_name=None,
        subject=subject,
        text_content=text_content,
    )
