from pydantic_settings import BaseSettings, SettingsConfigDict


class BaseAppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


class CommonSettings(BaseAppSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )
    IS_PROD: bool = False
    DEBUG: bool = True
    SERVER_URL: str = "http://localhost:5000"


common_settings = CommonSettings()  # pyright: ignore[reportCallIssue]
