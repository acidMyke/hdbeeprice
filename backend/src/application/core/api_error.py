from enum import StrEnum
from typing import Any

from fastapi import HTTPException, status
from pydantic import BaseModel


class ApiErrorCode(StrEnum):
    # Auth, users and admins
    EMAIL_TAKEN = "email_taken"
    INVALID_CREDENTIALS = "invalid_credentials"
    INVALID_OTP = "invalid_otp"
    VERIFICATION_EXPIRED = "verification_expired"
    USER_NOT_FOUND = "user_not_found"

    # User profile
    PROFILE_NOT_COMPLETED = "profile_not_completed"
    TOO_MANY_TOWNS = "too_many_towns"
    BUDGET_OUT_OF_RANGE = "budget_out_of_range"

    # Price estimate and block lookup
    POSTAL_CODE_NOT_FOUND = "postal_code_not_found"
    FLOOR_AREA_OUT_OF_RANGE = "floor_area_out_of_range"
    STOREY_ABOVE_BLOCK = "storey_above_block"
    LEASE_COMMENCE_YEAR_OUT_OF_RANGE = "lease_commence_year_out_of_range"
    FLAT_MODEL_REQUIRED = "flat_model_required"
    LEASE_COMMENCE_YEAR_REQUIRED = "lease_commence_year_required"
    BLOCK_NOT_SUPPORTED = "block_not_supported"
    NO_PUBLISHED_MODEL = "no_published_model"

    # Transaction history
    PLACE_REQUIRED = "place_required"

    # Subscription
    PREMIUM_REQUIRED = "premium_required"

    # Shared
    VALUE_NOT_SUPPORTED = "value_not_supported"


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
    responses: dict[int | str, dict[str, Any]] = {
        status_code: {"model": ApiErrorResponse} for status_code in status_codes
    }
    if status.HTTP_422_UNPROCESSABLE_CONTENT in responses:
        # Also the validation error of FastAPI, which a `model` would replace
        schemas = ("HTTPValidationError", "ApiErrorResponse")
        refs = [{"$ref": f"#/components/schemas/{name}"} for name in schemas]
        responses[status.HTTP_422_UNPROCESSABLE_CONTENT] = {
            "description": "Validation Error or API Error",
            "content": {"application/json": {"schema": {"anyOf": refs}}},
        }
    return responses
