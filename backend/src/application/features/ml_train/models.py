from typing import Any
from uuid import UUID

from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, Relationship

from application.core.models import IdMixin, TimestampMixin
from application.features.ml_worker.models import WorkerJobArtifect


class TrainedModel(IdMixin, TimestampMixin, table=True):
    algorithm: str = Field(max_length=64, nullable=False)
    features: list[str] = Field(default_factory=list, sa_type=JSONB)
    enum_constrains: dict[str, list[str]] = Field(default_factory=dict, sa_type=JSONB)
    metrics: dict[str, float] = Field(default_factory=dict, sa_type=JSONB)
    parameters: dict[str, Any] = Field(default_factory=dict, sa_type=JSONB)

    artifect_id: UUID = Field(foreign_key="workerjobartifect.id")
    job_id: UUID = Field(foreign_key="workerjob.id")

    artifect: WorkerJobArtifect = Relationship()
    ref_files: list[ModelReferenceFile] = Relationship(back_populates="model")


class ModelReferenceFile(IdMixin, TimestampMixin, table=True):
    kind: str = Field()
    columns: list[str] = Field(default_factory=list, sa_type=JSONB)

    join_order: int = Field()
    join_keys: list[str] = Field(sa_type=JSONB)

    model_id: UUID = Field(foreign_key="trainedmodel.id")
    artifect_id: UUID = Field(foreign_key="workerjobartifect.id")

    model: TrainedModel = Relationship(back_populates="reference_frames")
    artifect: WorkerJobArtifect = Relationship()
