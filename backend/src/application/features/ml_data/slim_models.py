from uuid import UUID

from pydantic import BaseModel, Field

from application.features.ml_data.source import IngestSources
from application.features.ml_worker.slim_models import RegisterWorkerJobArtifect

# Try to keep import as slim as possible, no sqlalchemy, no sqlmodel


class RegisterMlDataPayload(BaseModel):
    source: IngestSources = Field()
    artifect: RegisterWorkerJobArtifect


class RegisterMlDataResponse(BaseModel):
    id: UUID
    source: IngestSources
    row_count: int
    artifect_id: UUID
