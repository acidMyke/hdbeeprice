from uuid import UUID

from pydantic import BaseModel, Field

from application.features.ml_data.source import IngestSources
from application.features.ml_worker.slim_models import RegisterWorkerJobArtifect

# Try to keep import as slim as possible, no sqlalchemy, no sqlmodel


class RegisterMlDataPayload(BaseModel):
    source: IngestSources = Field()
    artifect: RegisterWorkerJobArtifect
    row_count: int = Field()


class RegisterMlDataResponse(BaseModel):
    id: UUID
    source: IngestSources
    artifect_id: UUID
    num_row_imported: int
