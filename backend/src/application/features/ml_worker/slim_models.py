from enum import StrEnum

from pydantic import BaseModel, Field


class WorkerJobStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ClaimJobResponse(BaseModel):
    job_type: str = Field()
    configuration: dict = Field()
