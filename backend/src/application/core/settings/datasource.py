from typing import cast

from application.core.settings.base import BaseAppSettings


class DatasourceSettings(BaseAppSettings):
    HTTP_TIMEOUT_SECONDS: int = 180
    HTTP_MAX_ATTEMPTS: int = 5
    HTTP_RETRY_DELAY_SECONDS: int = 5

    # AWS S3 Compatible Endpoint
    # AWS_ENDPOINT_URL_S3: str
    # AWS_ACCESS_KEY_ID: str
    # AWS_SECRET_ACCESS_KEY: str

    # data.gov.sg
    DATA_GOV_API_BASE: str = "https://api-open.data.gov.sg"
    DATA_GOV_API_KEY: str | None = None
    DATA_GOV_POLL_MAX_ATTEMPTS: int = 5
    DATA_GOV_POLL_INTERVAL_SECONDS: int = 2

    # OneMap
    ONEMAP_API_BASE: str = "https://www.onemap.gov.sg"
    ONEMAP_API_EMAIL: str | None = None
    ONEMAP_API_PASSWORD: str | None = None
    ONEMAP_API_PRESET_TOKEN: str | None = None
    ONEMAP_API_HAS_TOKEN_GATEWAY: bool = False

    @property
    def is_data_gov_configured(self) -> bool:
        return bool(self.DATA_GOV_API_KEY)

    @property
    def data_gov_api_key(self) -> str:
        if not self.is_data_gov_configured:
            raise ValueError("DATA_GOV_API_KEY is not configured")
        return cast(str, self.DATA_GOV_API_KEY)

    @property
    def is_onemap_configured(self) -> bool:
        return (
            (bool(self.ONEMAP_API_EMAIL) and bool(self.ONEMAP_API_PASSWORD))
            or bool(self.ONEMAP_API_PRESET_TOKEN)
            or bool(self.ONEMAP_API_HAS_TOKEN_GATEWAY)
        )

    @property
    def onemap_credentials(self) -> tuple[str, str]:
        if not self.is_onemap_configured:
            raise ValueError(
                "ONEMAP_API_EMAIL or ONEMAP_API_PASSWORD is not configured"
            )
        return cast(str, self.ONEMAP_API_EMAIL), cast(str, self.ONEMAP_API_PASSWORD)


datasource_settings = DatasourceSettings()  # pyright: ignore[reportCallIssue]
