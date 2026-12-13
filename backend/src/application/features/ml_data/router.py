from fastapi import APIRouter

from application.core.database import DatabaseSession
from application.features.ml_data.paths import WORKER_GET_DATA_PATH
from application.features.ml_data.service import get_internal_ml_data
from application.features.ml_worker.deps import WorkerMachineDep

router = APIRouter()


@router.get(WORKER_GET_DATA_PATH)
def get_data(session: DatabaseSession, machine: WorkerMachineDep, dataset_id: str):
    return get_internal_ml_data(session, machine, dataset_id)
