from fastapi import APIRouter, status

from application.core.api_error import api_error_responses
from application.features.auth.deps import CurrentUser
from application.features.predict.models import (
    EstimateOptions,
    EstimateRequest,
    EstimateResponse,
)

router = APIRouter()


@router.post(
    "",
    response_model=EstimateResponse,
    responses=api_error_responses(
        status.HTTP_422_UNPROCESSABLE_CONTENT, status.HTTP_503_SERVICE_UNAVAILABLE
    ),
)
def create_estimate(
    _user: CurrentUser,
    payload: EstimateRequest,
) -> EstimateResponse:
    raise NotImplementedError()


@router.get(
    "/options",
    response_model=EstimateOptions,
    responses=api_error_responses(status.HTTP_503_SERVICE_UNAVAILABLE),
)
def read_estimate_options(_user: CurrentUser) -> EstimateOptions:
    raise NotImplementedError()
