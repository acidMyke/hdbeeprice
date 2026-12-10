from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from application.features.ml_worker.slim_models import (
    ModelAlgorithm,
    RegisterWorkerJobArtifect,
)

# Try to keep import as slim as possible, no sqlalchemy, no sqlmodel


class RegisterTrainedModelPayload(BaseModel):
    artifect: RegisterWorkerJobArtifect
    algorithm: ModelAlgorithm = Field()
    features: list[str] = Field(default_factory=list)
    enum_constrains: dict[str, list[str]] = Field(default_factory=dict)
    metrics: dict[str, float] = Field(default_factory=dict)
    parameters: dict[str, Any] = Field(default_factory=dict)


class RegisterTrainedModelResponse(BaseModel):
    id: UUID
    artifect_id: UUID
