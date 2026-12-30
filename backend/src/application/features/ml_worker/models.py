from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from pydantic import AwareDatetime
from sqlalchemy import Column, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel

from application.core.models import IdMixin, TimestampMixin
from application.features.ml_worker.slim_models import WorkerJobStatus, WorkerJobType


class WorkerMachine(IdMixin, TimestampMixin, table=True):
    hashed_token: str = Field(nullable=False)
    flyio_machine_id: str | None = Field(default=None, max_length=100)
    current_job_id: UUID | None = Field(default=None)

    last_heartbeat: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))
    suicide_at: AwareDatetime | None = Field(default=None)


class WorkerJob(IdMixin, TimestampMixin, table=True):
    claimed_by_machine_id: UUID | None = Field(
        nullable=True, default=None, foreign_key="workermachine.id"
    )
    job_type: str = Field(index=True)
    status: WorkerJobStatus = Field(
        default=WorkerJobStatus.QUEUED,
        sa_column=Column(String(20), nullable=False, index=True),
    )

    configuration: dict = Field(default_factory=dict, sa_type=JSONB)
    error_msg: str | None = Field(default=None, nullable=True)
    error: dict | None = Field(default=None, nullable=True, sa_type=JSONB)
    logs: str | None = Field(default=None, nullable=True, sa_type=Text)

    started_at: AwareDatetime | None = Field(default=None)
    completed_at: AwareDatetime | None = Field(default=None)


class WorkerJobArtifect(IdMixin, TimestampMixin, table=True):
    job_id: UUID = Field(foreign_key="workerjob.id")
    key: str = Field(nullable=False, index=True)
    checksum: str = Field(max_length=64, nullable=False)
    file_size: int = Field()


class CreateJobPayload(SQLModel):
    job_type: WorkerJobType
    configuration: dict[str, Any] = Field(default_factory=dict)
    new_machine: bool = False


class CreateJobResponse(SQLModel):
    job_id: UUID
    job_type: WorkerJobType
    configuration: dict[str, Any]
    machine_id: UUID
    is_new_machine: bool
    machine_last_heartbeat: AwareDatetime
    pending_jobs: int
    processing_jobs: int


class JobSummary(SQLModel):
    id: UUID
    job_type: str
    status: WorkerJobStatus
    configuration: dict[str, Any]
    claimed_by_machine_id: UUID | None
    created_at: AwareDatetime
    started_at: AwareDatetime | None
    completed_at: AwareDatetime | None
    error_msg: str | None


class JobArtifectSummary(SQLModel):
    id: UUID
    key: str
    checksum: str
    file_size: int
    created_at: AwareDatetime


class JobDetail(JobSummary):
    error: dict[str, Any] | None
    logs: str | None
    artifects: list[JobArtifectSummary]
