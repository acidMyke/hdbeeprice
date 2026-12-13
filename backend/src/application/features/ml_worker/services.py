from uuid import UUID

from sqlmodel import Session, desc, select

from application.core.security import generate_session_token, get_password_hash
from application.core.settings.flyio import flyio_settings
from application.features.ml_worker.models import (
    WorkerJob,
    WorkerJobArtifect,
    WorkerMachine,
)
from application.features.ml_worker.slim_models import RegisterWorkerJobArtifect


def generate_worker_token():
    token = generate_session_token()
    hashed_token = get_password_hash(token)
    return token, hashed_token


def _create_fly_machines(machine: WorkerMachine):
    # TODO: trigger flyio to create machines base on config in flyio_settings
    # TODO: set flyio_machine_id
    raise NotImplementedError()


def _create_worker_machine(session: Session) -> WorkerMachine:
    token, hashed_token = generate_worker_token()
    machine = WorkerMachine(hashed_token=hashed_token)
    session.add(machine)
    session.commit()

    if flyio_settings.is_configured:
        _create_fly_machines(machine)
    else:
        print("Fly.io not configured")
        print("Please run the following command in a separate terminal: ")
        print(f"\tuv run worker {machine.id} {token}")

    return machine


def _get_active_machine(session: Session) -> WorkerMachine | None:
    stmt = (
        select(WorkerMachine)
        .where(WorkerMachine.suicide_at == None)
        .order_by(desc(WorkerMachine.last_heartbeat))
    )
    return session.exec(stmt).first()


def create_job(session: Session, job_type: str, configuration: dict):
    job = WorkerJob(job_type=job_type, configuration=configuration)

    machine = _get_active_machine(session)
    if machine is None:
        machine = _create_worker_machine(session)

    session.add(job)
    session.commit()
    return job


def register_artifect(
    session: Session,
    job_id: UUID,
    det: RegisterWorkerJobArtifect,
    *,
    commit=False,
) -> UUID:
    artifect = WorkerJobArtifect(
        job_id=job_id,
        key=det.key,
        checksum=det.checksum,
        file_size=det.file_size,
    )
    session.add(artifect)
    if commit:
        session.commit()
    return artifect.id
