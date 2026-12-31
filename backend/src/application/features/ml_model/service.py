from math import floor
from typing import TYPE_CHECKING
from uuid import UUID

from obstore.store import ObjectStore
from sqlmodel import Session, desc, select

from application.features.ml_model.models import (
    AccuracySummary,
    ModelLoadStatus,
    ModelLoadStatusResponse,
)
from application.features.ml_train.models import TrainedModel

if TYPE_CHECKING:
    from application.features.ml_model.singleton import ModelRegistry


class PublishError(Exception):
    pass


class ModelNotFoundError(PublishError):
    pass


def get_published_model(session: Session) -> TrainedModel | None:
    stmt = select(TrainedModel).where(TrainedModel.is_published)
    return session.exec(stmt).one_or_none()


def get_published_id(session: Session) -> UUID | None:
    stmt = select(TrainedModel.id).where(TrainedModel.is_published)
    return session.exec(stmt).one_or_none()


def get_load_status(
    session: Session, registry: ModelRegistry
) -> ModelLoadStatusResponse:
    published_id = get_published_id(session)
    current, failure = registry.current, registry.last_failure
    loaded_id = current.model_info.id if current else None

    error = None
    if published_id is None:
        status = ModelLoadStatus.NOT_PUBLISHED
    elif loaded_id == published_id:
        status = ModelLoadStatus.LOADED
    elif failure is not None and failure.model_id == published_id:
        status = ModelLoadStatus.FAILED
        error = failure.message
    else:
        status = ModelLoadStatus.PENDING

    return ModelLoadStatusResponse(
        status=status,
        published_model_id=published_id,
        loaded_model_id=loaded_id,
        error=error,
    )


def get_accuracy(model: TrainedModel) -> AccuracySummary:
    if model.backtest_metrics is None:
        raise ValueError(f"Model ({model.id}) has no backtest metrics")

    within_10pct = model.backtest_metrics["within_10pct"]
    return AccuracySummary(
        within_10pct=within_10pct,
        flats_in_10=floor(within_10pct * 10),
        test_year=model.parameters["backtest_year"],
        test_rows=int(model.backtest_metrics["test_rows"]),
    )


def list_models(session: Session) -> list[TrainedModel]:
    stmt = select(TrainedModel).order_by(desc(TrainedModel.created_at))
    return list(session.exec(stmt).all())


def _check_publishable(store: ObjectStore, model: TrainedModel) -> None:
    if model.backtest_metrics is None:
        raise PublishError(
            f"Model ({model.id}) has no backtest metrics, its accuracy is unknown"
        )
    if not model.ref_files:
        raise PublishError(f"Model ({model.id}) has no reference files")

    files = [("model file", model.artifect.key)]
    files += [(f"{rf.kind} reference file", rf.artifect.key) for rf in model.ref_files]
    for name, key in files:
        try:
            store.head(key)
        except FileNotFoundError:
            raise PublishError(
                f"The {name} of model ({model.id}) is missing from storage: {key}"
            ) from None


def publish_model(
    session: Session, store: ObjectStore, model_id: UUID
) -> tuple[TrainedModel, TrainedModel | None]:
    model = session.get(TrainedModel, model_id)
    if model is None:
        raise ModelNotFoundError(f"Model ({model_id}) not found")
    if model.is_published:
        return model, None

    _check_publishable(store, model)

    replaced = get_published_model(session)
    if replaced is not None:
        replaced.is_published = False
        # Must reach the database first: in a single flush the UPDATEs run in primary key order, and the unique index rejects a second published row
        session.flush()

    model.is_published = True
    # TODO: add the audit log record here, in the same transaction, once the log exists
    session.commit()
    return model, replaced
