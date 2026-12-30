import logging

from obstore.store import ObjectStore
from sqlmodel import Session

from application.core.database import database_engine
from application.core.heavy_work import heavy_work_lock
from application.features.ml_model.service import (
    get_published_id,
    get_published_model,
)
from application.features.ml_model.singleton import (
    LoadedModel,
    LoadFailure,
    ModelRegistry,
)

logger = logging.getLogger(__name__)


class ModelUnavailableError(Exception):
    pass


def ensure_published_model(
    session: Session, store: ObjectStore, registry: ModelRegistry
) -> LoadedModel:
    published_id = get_published_id(session)
    if published_id is None:
        raise ModelUnavailableError("No model is published")

    current = registry.current
    if current is not None and current.model_info.id == published_id:
        return current

    with heavy_work_lock:
        model = get_published_model(session)
        if model is None:
            raise ModelUnavailableError("No model is published")
        current = registry.current
        if current is not None and current.model_info.id == model.id:
            return current

        try:
            return registry.load(store, model)
        except Exception as e:
            registry.last_failure = LoadFailure(model.id, str(e) or type(e).__name__)
            raise ModelUnavailableError(
                f"Model ({model.id}) cannot be loaded: {e}"
            ) from e


def load_published_model_in_background(
    registry: ModelRegistry, store: ObjectStore
) -> None:
    with Session(database_engine) as session:
        try:
            ensure_published_model(session, store, registry)
        except ModelUnavailableError as e:
            logger.error("Estimates are not available: %s", e, exc_info=e.__cause__)
        except Exception:
            logger.exception("Failed to load the published model")
