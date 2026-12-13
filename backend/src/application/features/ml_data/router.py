from fastapi import APIRouter

from application.core.database import DatabaseSession, MLDatabaseSession
from application.features.ml_data.paths import (
    WORKER_GET_DATA_PATH,
    WORKER_REGISTER_DATA_PATH,
)
from application.features.ml_data.service import get_internal_ml_data
from application.features.ml_data.slim_models import (
    RegisterMlDataPayload,
    RegisterMlDataResponse,
)
from application.features.ml_worker.deps import WorkerJobDep, WorkerMachineDep

router = APIRouter()


@router.get(WORKER_GET_DATA_PATH)
def get_data(session: DatabaseSession, machine: WorkerMachineDep, dataset_id: str):
    return get_internal_ml_data(session, machine, dataset_id)


@router.post(WORKER_REGISTER_DATA_PATH)
def worker_register_ml_data(
    session: DatabaseSession,
    ml_session: MLDatabaseSession,
    job: WorkerJobDep,
    payload: RegisterMlDataPayload,
) -> RegisterMlDataResponse:
    raise NotImplementedError
