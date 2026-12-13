from datetime import UTC, datetime

from fastapi import APIRouter, Response
from sqlmodel import asc, select

from application.core.database import DatabaseSession
from application.features.ml_data.service import get_internal_ml_data
from application.features.ml_worker.deps import (
    WorkerJobDep,
    WorkerMachineDep,
)
from application.features.ml_worker.models import WorkerJob, WorkerJobStatus
from application.features.ml_worker.paths import (
    WORKER_CALLBACK_CLAIMJOB_PATH,
    WORKER_CALLBACK_HEARTBEAT_PATH,
    WORKER_CALLBACK_STATUS_PATH,
    WORKER_GET_DATA_PATH,
)
from application.features.ml_worker.slim_models import ClaimJobResponse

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
    job.completed_at = datetime.now(UTC)
    session.add(job)
    session.commit()


@router.post(WORKER_CALLBACK_CLAIMJOB_PATH)
def worker_callback_claim_job(session: DatabaseSession, machine: WorkerMachineDep):
    job = session.exec(
        select(WorkerJob)
        .where(WorkerJob.completed_at == None)
        .order_by(asc(WorkerJob.created_at))
        .limit(1)
    ).first()

    if job is None:
        return Response(status_code=204)

    job.status = WorkerJobStatus.PROCESSING
    job.started_at = datetime.now(UTC)
    job.claimed_by_machine_id = machine.id
    machine.current_job_id = job.id
    session.add(machine)
    session.add(job)
    session.commit()

    return ClaimJobResponse(
        id=job.id,
        job_type=job.job_type,
        configuration=job.configuration,
    )


@router.get(WORKER_GET_DATA_PATH)
def get_data(session: DatabaseSession, machine: WorkerMachineDep, dataset_id: str):
    return get_internal_ml_data(session, machine, dataset_id)
