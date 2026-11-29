# If there is any changes that needed to be done here, please discuss with JJ
# Otherwise, the changes you made may be refactored/excluded
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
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
