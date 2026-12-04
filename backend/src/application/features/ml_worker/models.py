from enum import StrEnum

from pydantic import AwareDatetime
from sqlalchemy import Column, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from application.core.models import IdMixin, TimestampMixin


class WorkerJobStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class WorkerJob(IdMixin, TimestampMixin, table=True):
    job_type: str = Field(index=True)
    status: WorkerJobStatus = Field(
        default=WorkerJobStatus.QUEUED,
        sa_column=Column(String(20), nullable=False, index=True),
    )
    hashed_token: str = Field(nullable=False)
    flyio_machine_id: str | None = Field(default=None, max_length=100)

    configuration: dict = Field(default_factory=dict, sa_type=JSONB)
    error: dict | None = Field(default=None, nullable=True, sa_type=JSONB)

    started_at: AwareDatetime | None = Field(default=None)
    completed_at: AwareDatetime | None = Field(default=None)
