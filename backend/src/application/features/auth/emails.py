from application.core.mailer import RawHtmlEmailPayload


def build_registration_otp_email(
    *,
    recipient_email: str,
    otp_code: str,
    otp_validity_minutes: int,
) -> RawHtmlEmailPayload:
    subject = "Verify your HDBee Price account"

    text_content = f"""Hello,

Thank you for signing up for HDBee Price!

To complete your registration, please enter the following verification code:

{otp_code}

This code will expire in {otp_validity_minutes} minutes. For your security, do not share this code with anyone

If you did not create an account with HDBee Price, you can safely ignore this email

Regards,
The HDBee Price Team"""

    return RawHtmlEmailPayload(
        to_email=recipient_email,
        to_name=None,
        subject=subject,
        text_content=text_content,
    )
