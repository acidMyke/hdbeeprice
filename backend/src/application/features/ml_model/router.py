from typing import cast
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, HTTPException

from application.core.database import DatabaseSession
from application.core.storage import ObjectStoreDep
from application.features.dev.deps import DeveloperTokenDep
from application.features.ml_model.deps import ModelRegistryDep
from application.features.ml_model.loader import load_published_model_in_background
from application.features.ml_model.models import (
    ModelLoadStatusResponse,
    PublishModelResponse,
    TrainedModelSummary,
)
from application.features.ml_model.service import (
    ModelNotFoundError,
    PublishError,
    get_load_status,
    list_models,
    publish_model,
)
from application.features.ml_train.models import TrainedModel

router = APIRouter()


def _summarize(model: TrainedModel) -> TrainedModelSummary:
    metrics = model.backtest_metrics or {}
    return TrainedModelSummary(
        id=model.id,
        created_at=model.created_at,
        trained_to_month=model.trained_to_month,
        within_10pct=metrics.get("within_10pct"),
        test_rows=cast(int | None, metrics.get("test_rows")),
        reference_file_count=len(model.ref_files),
        is_published=model.is_published,
    )


@router.get("/models", response_model=list[TrainedModelSummary])
def get_models(_: DeveloperTokenDep, session: DatabaseSession):
    return [_summarize(model) for model in list_models(session)]


@router.get("/load-status", response_model=ModelLoadStatusResponse)
def read_load_status(
    _: DeveloperTokenDep, session: DatabaseSession, registry: ModelRegistryDep
):
    return get_load_status(session, registry)


@router.post("/models/{model_id}/publish", response_model=PublishModelResponse)
def post_publish_model(
    _: DeveloperTokenDep,
    session: DatabaseSession,
    store: ObjectStoreDep,
    registry: ModelRegistryDep,
    background_tasks: BackgroundTasks,
    model_id: UUID,
):
    try:
        published, replaced = publish_model(session, store, model_id)
    except ModelNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except PublishError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e

    background_tasks.add_task(load_published_model_in_background, registry, store)
    return PublishModelResponse(
        published=_summarize(published),
        replaced=_summarize(replaced) if replaced else None,
    )
