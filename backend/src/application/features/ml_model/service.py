from uuid import UUID

from obstore.store import ObjectStore
from sqlalchemy.orm import selectinload
from sqlmodel import Session, desc, select

from application.features.ml_train.models import ModelReferenceFile, TrainedModel


class PublishError(Exception):
    pass


class ModelNotFoundError(PublishError):
    pass


_WITH_FILES = (
    selectinload(TrainedModel.artifect),  # type: ignore[arg-type]
    selectinload(TrainedModel.ref_files).selectinload(  # type: ignore[arg-type]
        ModelReferenceFile.artifect  # type: ignore[arg-type]
    ),
)


def get_published_model(session: Session) -> TrainedModel | None:
    stmt = select(TrainedModel).where(TrainedModel.is_published).options(*_WITH_FILES)
    return session.exec(stmt).one_or_none()


# TODO (feature 5): add load_published_model(session, store, registry) here, for the estimate endpoint to call with the registry from get_model_registry.
# It calls registry.load() when the published id differs from the loaded one, so a publish needs no restart.


def list_models(session: Session) -> list[TrainedModel]:
    stmt = (
        select(TrainedModel)
        .order_by(desc(TrainedModel.created_at))
        .options(selectinload(TrainedModel.ref_files))  # type: ignore[arg-type]
    )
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
    """Returns the published model and the one it replaced, if any."""
    model = session.get(TrainedModel, model_id, options=_WITH_FILES)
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
    # TODO (feature 5): the model is not loaded into memory here, that would only update this server process
    return model, replaced
