from fastapi import APIRouter

from application.core.database import DatabaseSession
from application.features.ml_train.models import TrainedModel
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
    artifect_id = register_artifect(session, job.id, payload.artifect)
    model = TrainedModel(
        algorithm=payload.algorithm.value,
        features=payload.features,
        enum_constrains=payload.enum_constrains,
        metrics=payload.metrics,
        parameters=payload.parameters,
        artifect_id=artifect_id,
    )
    session.add(model)
    session.commit()
    return RegisterTrainedModelResponse(id=model.id, artifect_id=artifect_id)
