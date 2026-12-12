from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from application.features.ml_worker.slim_models import (
    ModelAlgorithm,
    RegisterWorkerJobArtifect,
)

# Try to keep import as slim as possible, no sqlalchemy, no sqlmodel


class RegisterTrainedModelPayload(BaseModel):
    algorithm: ModelAlgorithm = Field()
    features: list[str] = Field()
    enum_constrains: dict[str, list[str]] = Field()
    metrics: dict[str, float] = Field()
    parameters: dict[str, Any] = Field()

    artifect: RegisterWorkerJobArtifect
    ref_files: list[RegisterModelReferenceFile]


class RegisterModelReferenceFile(BaseModel):
    kind: str = Field()
    columns: list[str]
    join_keys: list[str]

    artifect: RegisterWorkerJobArtifect


class RegisterTrainedModelResponse(BaseModel):
    id: UUID
    artifect_id: UUID
    ref_file_ids: dict[UUID, UUID]
