from uuid import UUID

from fastapi import APIRouter

from application.features.ml_worker.models import WorkerJobStatus
from application.features.ml_worker.paths import (
    WORKER_CALLBACK_STATUS_PATH,
)

router = APIRouter()


@router.post(WORKER_CALLBACK_STATUS_PATH)
def worker_callback_status(job_id: UUID, status: WorkerJobStatus):
    print(f"{job_id} = {status}")
