from typing import Annotated
from uuid import NIL, UUID

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from application.core.database import DatabaseSession
from application.core.security import (
    verify_password,
)
from application.core.settings.base import common_settings
from application.features.ml_worker.models import (
    WorkerJob,
    WorkerMachine,
)
from application.features.ml_worker.paths import WORKER_MACHINE_ID_HEADER


def _get_optional_worker_job_unsafe(request: Request, session: DatabaseSession):
    job_id = request.path_params.get("job_id")

    if job_id is not None:
        job_id = UUID(job_id)
        job = session.get(WorkerJob, job_id)

        if not job:
            raise HTTPException(status_code=404, detail=f"Job ({job_id}) not found")
        return job


def _get_worker_machine_unsafe(
    request: Request,
    session: DatabaseSession,
    job: Annotated[WorkerJob | None, Depends(_get_optional_worker_job_unsafe)],
) -> WorkerMachine:
    machine_id = request.path_params.get("machine_id")

    if machine_id is None:
        machine_id = request.headers.get(WORKER_MACHINE_ID_HEADER)

    if machine_id is not None:
        machine_id = UUID(machine_id)
    elif job is not None:
        if not job.claimed_by_machine_id:
            raise HTTPException(status_code=401, detail=f"Job ({job.id}) not claimed")
        machine_id = job.claimed_by_machine_id

    if not isinstance(machine_id, UUID):
        raise HTTPException(status_code=401, detail="Who are you")

    machine = session.get(WorkerMachine, machine_id)
    if not machine:
        if not common_settings.IS_PROD and machine_id == NIL:
            return WorkerMachine(id=NIL, hashed_token="")
        raise HTTPException(status_code=404, detail=f"Machine ({machine_id}) not found")

    return machine


def get_worker_machine(
    session: DatabaseSession,
    machine: Annotated[WorkerMachine, Depends(_get_worker_machine_unsafe)],
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())],
) -> WorkerMachine:
    if not common_settings.IS_PROD and machine.id == NIL:
        return machine

    token = credentials.credentials
    if not verify_password(token, machine.hashed_token):
        raise HTTPException(status_code=401, detail="Invalid worker credentials")

    return machine


WorkerMachineDep = Annotated[WorkerMachine, Depends(get_worker_machine)]


def get_worker_job(
    machine: WorkerMachineDep,
    job: Annotated[WorkerJob | None, Depends(_get_optional_worker_job_unsafe)],
) -> WorkerJob:
    if not machine or not job:
        raise HTTPException(status_code=401, detail="Who are you")

    return job


WorkerJobDep = Annotated[WorkerJob, Depends(get_worker_job)]
