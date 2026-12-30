from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Response
from fastapi.exceptions import RequestValidationError
from sqlmodel import asc, select

from application.core.database import DatabaseSession
from application.features.dev.deps import DeveloperTokenDep
from application.features.ml_worker.deps import (
    WorkerJobDep,
    WorkerMachineDep,
)
from application.features.ml_worker.models import (
    CreateJobPayload,
    CreateJobResponse,
    JobArtifectSummary,
    JobDetail,
    JobSummary,
    WorkerJob,
    WorkerJobStatus,
)
from application.features.ml_worker.paths import (
    WORKER_CALLBACK_CLAIMJOB_PATH,
    WORKER_CALLBACK_HEARTBEAT_PATH,
    WORKER_CALLBACK_STATUS_PATH,
)
from application.features.ml_worker.services import (
    JobNotFoundError,
    JobStateError,
    cancel_job,
    count_jobs,
    create_job,
    get_job,
    list_job_artifects,
    list_jobs,
)
from application.features.ml_worker.slim_models import (
    JOB_CONFIGURATIONS,
    ClaimJobResponse,
    StatusPayload,
    WorkerJobType,
)

router = APIRouter()


@router.post("/create_job", response_model=CreateJobResponse)
def post_create_job(
    _: DeveloperTokenDep, session: DatabaseSession, payload: CreateJobPayload
):
    config = JOB_CONFIGURATIONS[payload.job_type].model_validate(payload.configuration)
    if config.validation_errors:
        raise RequestValidationError(
            [
                {**err, "loc": ("body", "configuration", *err["loc"])}
                for err in config.validation_errors
            ]
        )
    config_dict = config.model_dump(mode="json", exclude_unset=True)
    job, machine, is_new_machine = create_job(
        session, payload.job_type, config_dict, new_machine=payload.new_machine
    )

    return CreateJobResponse(
        job_id=job.id,
        job_type=payload.job_type,
        configuration=job.configuration,
        machine_id=machine.id,
        is_new_machine=is_new_machine,
        machine_last_heartbeat=machine.last_heartbeat,
        pending_jobs=count_jobs(session, WorkerJobStatus.QUEUED),
        processing_jobs=count_jobs(session, WorkerJobStatus.PROCESSING),
    )


@router.get("/jobs", response_model=list[JobSummary])
def get_jobs(
    _: DeveloperTokenDep,
    session: DatabaseSession,
    status: WorkerJobStatus | None = None,
    job_type: WorkerJobType | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    return list_jobs(
        session, status=status, job_type=job_type, limit=limit, offset=offset
    )


@router.get("/jobs/{job_id}", response_model=JobDetail)
def get_job_detail(_: DeveloperTokenDep, session: DatabaseSession, job_id: UUID):
    try:
        job = get_job(session, job_id)
    except JobNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e

    artifects = [
        JobArtifectSummary.model_validate(artifect, from_attributes=True)
        for artifect in list_job_artifects(session, job_id)
    ]
    return JobDetail.model_validate(
        job, from_attributes=True, update={"artifects": artifects}
    )


@router.post("/jobs/{job_id}/cancel", response_model=JobSummary)
def delete_job(_: DeveloperTokenDep, session: DatabaseSession, job_id: UUID):
    try:
        return cancel_job(session, job_id)
    except JobNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except JobStateError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e


@router.post(WORKER_CALLBACK_HEARTBEAT_PATH)
def worker_heartbeat(session: DatabaseSession, machine: WorkerMachineDep):
    machine.last_heartbeat = datetime.now(UTC)
    session.add(machine)
    session.commit()


@router.post(WORKER_CALLBACK_STATUS_PATH)
def worker_callback_status(
    session: DatabaseSession,
    job: WorkerJobDep,
    status: WorkerJobStatus,
    payload: StatusPayload,
):
    session.refresh(job, with_for_update=True)
    if job.status == WorkerJobStatus.CANCELLED:
        return

    job.status = status
    job.error_msg = payload.error_msg
    job.error = payload.error
    job.logs = payload.logs
    job.completed_at = datetime.now(UTC)
    session.add(job)
    session.commit()


@router.post(WORKER_CALLBACK_CLAIMJOB_PATH)
def worker_callback_claim_job(session: DatabaseSession, machine: WorkerMachineDep):
    session.refresh(machine, with_for_update=True)
    if machine.suicide_at is not None:
        return Response(status_code=204)

    job = session.exec(
        select(WorkerJob)
        .where(WorkerJob.completed_at == None)
        .order_by(asc(WorkerJob.created_at))
        .limit(1)
        .with_for_update()
    ).first()

    if job is None:
        # The worker exits when there are no more jobs
        machine.suicide_at = datetime.now(UTC)
        session.add(machine)
        session.commit()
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
