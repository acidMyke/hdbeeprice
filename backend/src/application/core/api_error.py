from enum import StrEnum
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel


class ApiErrorCode(StrEnum):
    # Auth, users and admins
    EMAIL_TAKEN = "email_taken"
    INVALID_CREDENTIALS = "invalid_credentials"
    INVALID_OTP = "invalid_otp"
    VERIFICATION_EXPIRED = "verification_expired"
    USER_NOT_FOUND = "user_not_found"


class ApiErrorDetail(BaseModel):
    code: ApiErrorCode
    message: str
    field: str | None = None  # the request field to correct, if there is one


class ApiErrorResponse(BaseModel):
    detail: ApiErrorDetail


class ApiError(HTTPException):
    def __init__(
        self,
        status_code: int,
        code: ApiErrorCode,
        message: str,
        field: str | None = None,
    ) -> None:
        detail = ApiErrorDetail(code=code, message=message, field=field)
        super().__init__(status_code, detail=detail.model_dump(mode="json"))


def api_error_responses(*status_codes: int) -> dict[int | str, dict[str, Any]]:
    return {status_code: {"model": ApiErrorResponse} for status_code in status_codes}
