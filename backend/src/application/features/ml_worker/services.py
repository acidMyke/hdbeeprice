from datetime import UTC, datetime
from uuid import UUID

from sqlmodel import Session, asc, desc, func, select, update

from application.core.security import generate_session_token, get_password_hash
from application.core.settings.flyio import flyio_settings
from application.features.ml_worker.models import (
    WorkerJob,
    WorkerJobArtifect,
    WorkerMachine,
)
from application.features.ml_worker.slim_models import (
    RegisterWorkerJobArtifect,
    WorkerJobStatus,
    WorkerJobType,
)


class JobNotFoundError(Exception):
    pass


class JobStateError(Exception):
    pass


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


def _retire_active_machines(session: Session):
    session.exec(
        update(WorkerMachine)
        .where(WorkerMachine.suicide_at == None)  # type: ignore[arg-type]
        .values(suicide_at=datetime.now(UTC))
    )


def create_job(
    session: Session,
    job_type: str,
    configuration: dict,
    *,
    new_machine: bool = False,
) -> tuple[WorkerJob, WorkerMachine, bool]:
    job = WorkerJob(job_type=job_type, configuration=configuration)

    if new_machine:
        _retire_active_machines(session)

    machine = _get_active_machine(session)
    is_new_machine = machine is None
    if machine is None:
        machine = _create_worker_machine(session)

    session.add(job)
    session.commit()
    return job, machine, is_new_machine


def count_jobs(session: Session, status: WorkerJobStatus) -> int:
    stmt = select(func.count()).select_from(WorkerJob).where(WorkerJob.status == status)
    return session.exec(stmt).one()


def list_jobs(
    session: Session,
    *,
    status: WorkerJobStatus | None = None,
    job_type: WorkerJobType | None = None,
    limit: int,
    offset: int,
) -> list[WorkerJob]:
    stmt = select(WorkerJob).order_by(desc(WorkerJob.created_at), desc(WorkerJob.id))
    if status is not None:
        stmt = stmt.where(WorkerJob.status == status)
    if job_type is not None:
        stmt = stmt.where(WorkerJob.job_type == job_type)
    return list(session.exec(stmt.limit(limit).offset(offset)).all())


def get_job(session: Session, job_id: UUID, *, for_update: bool = False) -> WorkerJob:
    job = session.get(WorkerJob, job_id, with_for_update=for_update)
    if job is None:
        raise JobNotFoundError(f"Job ({job_id}) not found")
    return job


def list_job_artifects(session: Session, job_id: UUID) -> list[WorkerJobArtifect]:
    stmt = (
        select(WorkerJobArtifect)
        .where(WorkerJobArtifect.job_id == job_id)
        .order_by(asc(WorkerJobArtifect.created_at))
    )
    return list(session.exec(stmt).all())


def cancel_job(session: Session, job_id: UUID) -> WorkerJob:
    job = get_job(session, job_id, for_update=True)
    if job.completed_at is not None:
        raise JobStateError(f"Job ({job_id}) is already {job.status}")

    job.status = WorkerJobStatus.CANCELLED
    job.completed_at = datetime.now(UTC)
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
