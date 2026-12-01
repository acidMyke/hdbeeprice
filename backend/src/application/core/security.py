# If there is any changes that needed to be done here, please discuss with JJ
# Otherwise, the changes you made may be refactored/excluded
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from re import search
from typing import Any

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from jwt import decode, encode

from application.core.settings.security import security_settings as settings

ph = PasswordHasher()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return ph.verify(hashed_password, plain_password)
    except VerifyMismatchError:
        return False


def get_password_hash(password: str) -> str:
    return ph.hash(password)


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)


def jwt_encode(payload: dict[str, Any], *, max_age: timedelta):
    now = datetime.now(UTC)
    payload["iss"] = settings.JWT_ISSUER
    payload["iat"] = int(now.timestamp())
    payload["exp"] = int((now + max_age).timestamp())

    return encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )


def jwt_decode(token: str):
    return decode(
        token,
        settings.JWT_SECRET_KEY,
        issuer=[settings.JWT_ISSUER],
        algorithms=[settings.JWT_ALGORITHM],
    )


def generate_otp_code() -> str:
    return "".join(secrets.choice("0123456789") for _ in range(6))


def hash_otp_code(otp_code: str) -> str:
    return hmac.new(
        settings.OTP_HMAC_SECRET_KEY.encode("utf-8"),
        otp_code.strip().encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def verify_otp_code(otp_code: str, hashed_otp_code: str) -> bool:
    if not otp_code or not otp_code.isdigit() or len(otp_code) != 6:
        return False

    return hmac.compare_digest(hash_otp_code(otp_code), hashed_otp_code)


MAX_PASSWORD_LENGTH = 128


def enforce_password_policy(password: str, is_admin: bool) -> None:
    if len(password) > MAX_PASSWORD_LENGTH:
        raise ValueError(f"Maximum length is {MAX_PASSWORD_LENGTH}")

    policy = (
        settings.ADMIN_PASSWORD_POLICY if is_admin else settings.USER_PASSWORD_POLICY
    )
    for rule, val in policy.items():
        if rule == "min_length" and len(password) < int(val):
            raise ValueError(f"Minimum length is {val}")
        elif rule == "letter" and val and not search(r"[A-Za-z]", password):
            raise ValueError("Letter required")
        elif rule == "uppercase" and val and not search(r"[A-Z]", password):
            raise ValueError("Uppercase letter required")
        elif rule == "lowercase" and val and not search(r"[a-z]", password):
            raise ValueError("Lowercase letter required")
        elif rule == "digit" and val and not search(r"\d", password):
            raise ValueError("Digit required")
        elif rule == "special" and val and not search(r"[^A-Za-z0-9]", password):
            raise ValueError("Special character required")
