from uuid import UUID

from fastapi import APIRouter

from application.core.database import DatabaseSession
from application.features.ml_train.models import ModelReferenceFile, TrainedModel
from application.features.ml_train.paths import (
    WORKER_MODEL_VERSION_PATH,
)
from application.features.ml_train.slim_models import (
    RegisterTrainedModelPayload,
    RegisterTrainedModelResponse,
)
from application.features.ml_worker.deps import WorkerJobDep
from application.features.ml_worker.services import register_artifect

router = APIRouter()


@router.post(WORKER_MODEL_VERSION_PATH)
def worker_register_model_version(
    session: DatabaseSession,
    job: WorkerJobDep,
    payload: RegisterTrainedModelPayload,
):
    model_artifect_id = register_artifect(
        session, job.id, payload.artifect, commit=False
    )
    register_artifect(session, job.id, payload.backtest_predictions, commit=False)
    model = TrainedModel(
        algorithm=payload.algorithm.value,
        features=payload.features,
        enum_constrains=payload.enum_constrains,
        metrics=payload.metrics,
        parameters=payload.parameters,
        trained_to_month=payload.trained_to_month,
        backtest_metrics=payload.backtest_metrics.model_dump(),
        artifect_id=model_artifect_id,
        job_id=job.id,
    )
    session.add(model)
    ref_file_ids: dict[UUID, UUID] = {}
    for order, ref_file in enumerate(payload.ref_files):
        ref_file_artifect_id = register_artifect(
            session, job.id, ref_file.artifect, commit=False
        )
        ref_file = ModelReferenceFile(
            join_order=order,
            kind=ref_file.kind,
            columns=ref_file.columns,
            join_keys=ref_file.join_keys,
            model_id=model.id,
            artifect_id=ref_file_artifect_id,
        )
        ref_file_ids[ref_file.id] = ref_file_artifect_id
        session.add(ref_file)

    session.commit()
    return RegisterTrainedModelResponse(
        id=model.id,
        artifect_id=model_artifect_id,
        ref_file_ids=ref_file_ids,
    )
