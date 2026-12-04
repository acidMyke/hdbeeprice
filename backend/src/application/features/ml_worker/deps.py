from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlmodel import select

from application.core.database import DatabaseSession
from application.core.security import (
    verify_password,
)
from application.features.ml_worker.models import WorkerJob, WorkerJobStatus


def get_worker_job(
    session: DatabaseSession,
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(HTTPBearer())],
    job_id: UUID,
) -> WorkerJob:
    token = credentials.credentials
    result = session.exec(select(WorkerJob).where(WorkerJob.id == job_id))

    job = result.first()

    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    if not verify_password(token, job.hashed_token):
        raise HTTPException(status_code=401, detail="Invalid worker credentials")

    if job.status != WorkerJobStatus.PROCESSING:
        raise HTTPException(status_code=409, detail="Job is not processing")

    return job


WorkerJobDep = Annotated[WorkerJob, Depends(get_worker_job)]
