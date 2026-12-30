import logging

from obstore.store import ObjectStore
from sqlmodel import Session, select

from application.core.database import database_engine
from application.core.heavy_work import heavy_work_lock
from application.features.ml_model.singleton import ModelRegistry
from application.features.ml_train.models import TrainedModel

logger = logging.getLogger(__name__)


def load_published_model(registry: ModelRegistry, store: ObjectStore) -> None:
    with heavy_work_lock, Session(database_engine) as session:
        try:
            info = session.exec(
                select(TrainedModel).where(TrainedModel.is_published)
            ).one_or_none()
            current = registry.current
            if info is not None and (current is None or current.info.id != info.id):
                registry.load(store, info)
        except Exception:
            logger.exception("Failed to load the published model")
