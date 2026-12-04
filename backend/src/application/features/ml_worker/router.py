from datetime import UTC, datetime

from fastapi import APIRouter

from application.core.database import DatabaseSession
from application.features.ml_worker.deps import WorkerJobDep, WorkerMachineDep
from application.features.ml_worker.models import WorkerJobStatus
from application.features.ml_worker.paths import (
    WORKER_CALLBACK_HEARTBEAT_PATH,
    WORKER_CALLBACK_STATUS_PATH,
)

router = APIRouter()


@router.post(WORKER_CALLBACK_HEARTBEAT_PATH)
def worker_heartbeat(session: DatabaseSession, machine: WorkerMachineDep):
    machine.last_heartbeat = datetime.now(UTC)
    session.add(machine)
    session.commit()


@router.post(WORKER_CALLBACK_STATUS_PATH)
def worker_callback_status(
    session: DatabaseSession, job: WorkerJobDep, status: WorkerJobStatus
):
    job.status = status
    session.add(job)
    print(f"{job.id} = {status}")
