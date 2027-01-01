from datetime import date
from enum import StrEnum
from uuid import UUID

from pydantic import AwareDatetime
from sqlmodel import SQLModel


class AccuracySummary(SQLModel):
    within_10pct: float
    flats_in_10: int
    test_year: int
    test_rows: int


class TrainedModelSummary(SQLModel):
    id: UUID
    created_at: AwareDatetime
    trained_to_month: date | None
    within_10pct: float | None
    test_rows: int | None
    reference_file_count: int
    is_published: bool


class ModelLoadStatus(StrEnum):
    NOT_PUBLISHED = "not_published"
    PENDING = "pending"
    LOADED = "loaded"
    FAILED = "failed"


class ModelLoadStatusResponse(SQLModel):
    status: ModelLoadStatus
    published_model_id: UUID | None
    loaded_model_id: UUID | None
    error: str | None


class PublishModelResponse(SQLModel):
    published: TrainedModelSummary
    replaced: TrainedModelSummary | None
