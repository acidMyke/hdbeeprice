from application.core.settings.base import BaseAppSettings


class FlyIoSettings(BaseAppSettings):
    FLY_API_HOSTNAME = "https://api.machines.dev"
    FLY_API_TOKEN: str | None = None

    FLY_MACHINES_WORKER_NAME = "hdbeeprice-worker"
    FLY_MACHINES_WORKER_REGION = "sin"
    FLY_MACHINES_WORKER_IMAGE: str | None = None

    @property
    def is_configured(self) -> bool:
        return bool(self.FLY_API_TOKEN) and bool(self.FLY_MACHINES_WORKER_IMAGE)


flyio_settings = FlyIoSettings()
