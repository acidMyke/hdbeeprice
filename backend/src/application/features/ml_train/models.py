from typing import Any
from uuid import UUID

from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from application.core.models import IdMixin, TimestampMixin


class TrainedModel(IdMixin, TimestampMixin, table=True):
    algorithm: str = Field(max_length=64, nullable=False)
    features: list[str] = Field(default_factory=list, sa_type=JSONB)
    enum_constrains: dict[str, list[str]] = Field(default_factory=dict, sa_type=JSONB)
    metrics: dict[str, float] = Field(default_factory=dict, sa_type=JSONB)
    parameters: dict[str, Any] = Field(default_factory=dict, sa_type=JSONB)

    artifect_id: UUID = Field(foreign_key="workerjobartifect.id")
