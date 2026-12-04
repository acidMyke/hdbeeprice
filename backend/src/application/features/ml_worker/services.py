from sqlmodel import Session

from application.core.security import generate_session_token, get_password_hash
from application.core.settings.flyio import flyio_settings
from application.features.ml_worker.models import WorkerJob


def generate_worker_token():
    token = generate_session_token()
    hashed_token = get_password_hash(token)
    return token, hashed_token


def create_worker_job(session: Session, job_type: str):
    token, hashed_token = generate_worker_token()
    job = WorkerJob(job_type=job_type, hashed_token=hashed_token)
    session.add(job)
    session.commit()

    if flyio_settings.is_configured:
        _create_fly_machines(job)
    else:
        print("Fly.io not configured")
        print("Please run the following command in a separate terminal: ")
        print(f"\tuv run worker {job.id} {token}")


def _create_fly_machines(job: WorkerJob):
    raise NotImplementedError()
