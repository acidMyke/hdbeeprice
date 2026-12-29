from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, Field

from application.features.ml_data.source import IngestSources
from application.features.ml_worker.slim_models import RegisterWorkerJobArtifect

# Try to keep import as slim as possible, no sqlalchemy, no sqlmodel


class IngestStatus(StrEnum):
    PENDING = "pending"
    IMPORTING = "importing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class RegisterMlDataPayload(BaseModel):
    source: IngestSources = Field()
    artifect: RegisterWorkerJobArtifect
    row_count: int


class RegisterMlDataResponse(BaseModel):
    id: UUID
    source: IngestSources
    artifect_id: UUID
    status: IngestStatus


class MlDataIngestStatus(BaseModel):
    source: IngestSources
    status: IngestStatus
    error_msg: str | None = None
