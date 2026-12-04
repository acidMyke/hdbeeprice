import uuid

from fastapi import HTTPException
from sqlmodel import Session, select

from application.core.security import (
    generate_session_token,
    get_password_hash,
    verify_password,
)
from application.features.ml_worker.models import WorkerJob, WorkerJobStatus


def generate_worker_token():
    token = generate_session_token()
    hashed_token = get_password_hash(token)
    return token, hashed_token


def authenticate_worker(session: Session, job_id: uuid.UUID, token: str) -> WorkerJob:
    result = session.exec(select(WorkerJob).where(WorkerJob.id == job_id))

    job = result.first()

    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")

    if not verify_password(token, job.hashed_token):
        raise HTTPException(status_code=401, detail="Invalid worker credentials")

    if job.status != WorkerJobStatus.PROCESSING:
        raise HTTPException(status_code=409, detail="Job is not processing")

    return job
