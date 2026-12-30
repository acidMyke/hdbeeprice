from enum import StrEnum
from traceback import format_exception
from typing import Any, Self
from uuid import UUID

from pydantic import BaseModel, Field, ValidationError, model_validator
from pydantic_core import ErrorDetails

from application.features.ml_data.source import IngestSources

# Try to keep import as slim as possible, no sqlalchemy, no sqlmodel


class WorkerJobStatus(StrEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"


class WorkerJobType(StrEnum):
    INGEST = "ingest"
    TRAIN = "train"


class ClaimJobResponse(BaseModel):
    id: UUID = Field()
    job_type: str = Field()
    configuration: dict = Field()

    def get_store_path(self, path: str):
        return f"{self.job_type}/{self.id}/{path}"


class StatusPayload(BaseModel):
    error_msg: str | None = None
    error: dict[str, Any] | None = None
    logs: str | None = None

    @classmethod
    def from_exception(cls, err: Exception) -> Self:
        error_details: dict[str, Any] = {
            "type": type(err).__name__,
            "args": [str(arg) for arg in err.args],
        }
        error_details["traceback"] = "".join(format_exception(err))
        return cls(error_msg=str(err) or type(err).__name__, error=error_details)


class SafeConfiguration(BaseModel):
    validation_errors: list[ErrorDetails] = Field(default_factory=list, exclude=True)

    @model_validator(mode="wrap")
    @classmethod
    def catch_errors(cls, value: Any, handler: Any) -> SafeConfiguration:
        try:
            return handler(value)
        except ValidationError as exc:
            if not isinstance(value, dict):
                raise

            invalid_fields = {err["loc"][0] for err in exc.errors() if err["loc"]}
            cleaned = {k: v for k, v in value.items() if k not in invalid_fields}
            instance = handler(cleaned)
            instance.validation_errors = exc.errors()
            return instance


class IngestingConfiguration(SafeConfiguration):
    need_download: bool | dict[IngestSources, bool] = True
    need_register: bool | dict[IngestSources, bool] = True


class ModelAlgorithm(StrEnum):
    XGBoost = "xgboost"


class TrainingConfiguration(SafeConfiguration):
    algorithm: ModelAlgorithm = ModelAlgorithm.XGBoost
    backtest_year: int = 2026
    validation_fraction: float = 0.1


JOB_CONFIGURATIONS: dict[WorkerJobType, type[SafeConfiguration]] = {
    WorkerJobType.INGEST: IngestingConfiguration,
    WorkerJobType.TRAIN: TrainingConfiguration,
}


class RegisterWorkerJobArtifect(BaseModel):
    key: str
    checksum: str
    file_size: int
