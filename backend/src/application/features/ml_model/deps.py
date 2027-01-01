import logging
from typing import Annotated

from fastapi import Depends, Request, status

from application.core.api_error import ApiError, ApiErrorCode
from application.core.database import DatabaseSession
from application.core.storage import ObjectStoreDep
from application.features.ml_model.loader import (
    ModelUnavailableError,
    ensure_published_model,
)
from application.features.ml_model.singleton import LoadedModel, ModelRegistry

logger = logging.getLogger(__name__)


def get_model_registry(request: Request) -> ModelRegistry:
    return request.app.state.model_registry


ModelRegistryDep = Annotated[ModelRegistry, Depends(get_model_registry)]


def get_loaded_model(
    session: DatabaseSession, store: ObjectStoreDep, registry: ModelRegistryDep
) -> LoadedModel:
    try:
        return ensure_published_model(session, store, registry)
    except ModelUnavailableError as e:
        logger.error("Estimates are not available: %s", e, exc_info=e.__cause__)
        raise ApiError(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            ApiErrorCode.NO_PUBLISHED_MODEL,
            "Estimates are not available right now, please try again later",
        ) from e


LoadedModelDep = Annotated[LoadedModel, Depends(get_loaded_model)]
