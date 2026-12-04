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
    DATA_GOV_API_KEY: str = ""
    DATA_GOV_POLL_MAX_ATTEMPTS: int = 5
    DATA_GOV_POLL_INTERVAL_SECONDS: int = 2

    # OneMap
    ONEMAP_API_BASE: str = "https://www.onemap.gov.sg"
    ONEMAP_API_EMAIL: str
    ONEMAP_API_PASSWORD: str


datasource_settings = DatasourceSettings()  # pyright: ignore[reportCallIssue]
