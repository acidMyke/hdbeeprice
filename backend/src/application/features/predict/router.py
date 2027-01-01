from datetime import UTC, datetime

from fastapi import APIRouter, status

from application.core.api_error import api_error_responses
from application.core.database import DatabaseSession, MLDatabaseSession
from application.features.auth.deps import CurrentUser
from application.features.market.service import summarize_block
from application.features.ml_data.service import get_last_ingested_at
from application.features.ml_model.deps import LoadedModelDep, ModelRegistryDep
from application.features.predict.estimate import estimate, get_estimate_options
from application.features.predict.models import (
    EstimateOptions,
    EstimateRequest,
    EstimateResponse,
    ModelSummary,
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
    _model: LoadedModelDep,
    registry: ModelRegistryDep,
    session: DatabaseSession,
    ml_session: MLDatabaseSession,
    payload: EstimateRequest,
) -> EstimateResponse:
    result = estimate(ml_session, registry, payload)
    # TODO: add the audit log record here, once the log exists

    info = result.model_info
    return EstimateResponse(
        estimated_price=result.price,
        price_per_sqm=result.price_per_sqm,
        remaining_lease_years=result.remaining_lease_years,
        valuation_month=result.valuation_month,
        estimated_at=datetime.now(UTC),
        inputs=result.resolved.inputs,
        block=summarize_block(result.resolved.block, payload.postal_code),
        model=ModelSummary(
            id=info.id, trained_to_month=info.trained_to_month, accuracy=info.accuracy
        ),
        data_updated_at=get_last_ingested_at(session),
        warnings=result.resolved.warnings,
    )


@router.get(
    "/options",
    response_model=EstimateOptions,
    responses=api_error_responses(status.HTTP_503_SERVICE_UNAVAILABLE),
)
def read_estimate_options(
    _user: CurrentUser, model: LoadedModelDep, ml_session: MLDatabaseSession
) -> EstimateOptions:
    return get_estimate_options(ml_session, model)
