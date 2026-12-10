from pathlib import Path

from obstore.store import LocalStore, ObjectStore, S3Store
from pydantic import Field, HttpUrl, SecretStr, model_validator

from application.core.pathings import DATA_STORAGE_DIR
from application.core.settings.base import BaseAppSettings


class StorageSettings(BaseAppSettings):
    BUCKET_NAME: str | None = None
    ENDPOINT_URL_S3: HttpUrl | None = None
    ACCESS_KEY_ID: str | None = None
    SECRET_ACCESS_KEY: SecretStr | None = None
    REGION: str = Field(default="auto")

    LOCAL_STORAGE_PATH: Path = Field(default=DATA_STORAGE_DIR)

    @property
    def is_s3(self) -> bool:
        return all(
            [
                self.BUCKET_NAME,
                self.ENDPOINT_URL_S3,
                self.ACCESS_KEY_ID,
                self.SECRET_ACCESS_KEY,
            ]
        )

    @model_validator(mode="after")
    def validate_s3_completeness(self) -> StorageSettings:
        is_maybe_s3 = any(
            [
                self.BUCKET_NAME,
                self.ENDPOINT_URL_S3,
                self.ACCESS_KEY_ID,
                self.SECRET_ACCESS_KEY,
            ]
        )
        if not self.is_s3 and is_maybe_s3:
            raise ValueError("Incomplete S3 configuration")
        return self

    def create_store(self) -> ObjectStore:
        if self.is_s3:
            assert (
                self.BUCKET_NAME
                and self.ENDPOINT_URL_S3
                and self.ACCESS_KEY_ID
                and self.SECRET_ACCESS_KEY
            )
            return S3Store(
                bucket=self.BUCKET_NAME,
                endpoint=str(self.ENDPOINT_URL_S3),
                region=self.REGION,
                access_key_id=self.ACCESS_KEY_ID,
                secret_access_key=self.SECRET_ACCESS_KEY.get_secret_value(),
            )

        self.LOCAL_STORAGE_PATH.mkdir(parents=True, exist_ok=True)
        return LocalStore(prefix=self.LOCAL_STORAGE_PATH, mkdir=True)


storage_settings = StorageSettings()  # pyright: ignore[reportCallIssue]
