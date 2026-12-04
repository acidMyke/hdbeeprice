from datetime import UTC, datetime
from enum import StrEnum
from uuid import UUID

from pydantic import AwareDatetime
from sqlalchemy import Column, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, Relationship

from application.core.models import AppSQLModel, IdMixin, TimestampMixin


class WorkerMachine(IdMixin, TimestampMixin, table=True):
    hashed_token: str = Field(nullable=False)
    flyio_machine_id: str | None = Field(default=None, max_length=100)
    current_job_id: UUID | None = Field(default=None)

    last_heartbeat: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))
    suicide_at: AwareDatetime | None = Field(default=None)

    jobs: list[WorkerJob] = Relationship(back_populates="machine_id")


class WorkerJobStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class WorkerJob(IdMixin, TimestampMixin, table=True):
    claimed_by_machine_id: UUID | None = Field(
        nullable=True, default=True, foreign_key="workermachine.id"
    )
    job_type: str = Field(index=True)
    status: WorkerJobStatus = Field(
        default=WorkerJobStatus.QUEUED,
        sa_column=Column(String(20), nullable=False, index=True),
    )

    configuration: dict = Field(default_factory=dict, sa_type=JSONB)
    error_msg: str | None = Field(default=None, nullable=True)
    error: dict | None = Field(default=None, nullable=True, sa_type=JSONB)

    started_at: AwareDatetime | None = Field(default=None)
    completed_at: AwareDatetime | None = Field(default=None)


class ClaimJobResponse(AppSQLModel):
    job_type: str = Field()
    configuration: dict = Field()
