from uuid import UUID

from pydantic import Field
from pydantic_settings import CliPositionalArg, SettingsConfigDict

from application.core.settings.base import BaseAppSettings


class WorkerSettings(BaseAppSettings):
    model_config = SettingsConfigDict(
        cli_parse_args=True,
        cli_implicit_flags=True,
        cli_kebab_case=True,
    )
    MACHINE_ID: CliPositionalArg[UUID]
    TOKEN: CliPositionalArg[str] = Field(min_length=32, max_length=32)


worker_settings = WorkerSettings()  # pyright: ignore[reportCallIssue]
