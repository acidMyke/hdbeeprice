from typing import Self
from uuid import UUID

from pydantic import Field, model_validator
from pydantic_settings import CliPositionalArg, SettingsConfigDict

from application.core.settings.base import BaseAppSettings


class WorkerSettings(BaseAppSettings):
    model_config = SettingsConfigDict(
        cli_parse_args=True,
        cli_implicit_flags=True,
        cli_kebab_case=True,
    )
    MACHINE_ID: CliPositionalArg[UUID | None] = None
    TOKEN: CliPositionalArg[str | None] = Field(
        default=None, min_length=43, max_length=43
    )
    JOB_TIME_LIMIT_MINUTES: int = Field(default=30, gt=0)

    @model_validator(mode="after")
    def validate_machine_id(self) -> Self:
        if self.MACHINE_ID is None:
            raise ValueError("MACHINE_ID not provided")
        if self.TOKEN is None:
            raise ValueError("TOKEN not provided")
        return self


worker_settings = WorkerSettings()  # pyright: ignore[reportCallIssue]
