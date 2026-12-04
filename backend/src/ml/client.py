from httpx2 import AsyncClient

from application.core.datafetcher import BaseHTTPClient
from application.core.settings.base import common_settings
from application.core.settings.worker import worker_settings
from application.features.ml_worker.models import WorkerJobStatus
from application.features.ml_worker.paths import (
    WORKER_CALLBACK_BASE_PATH,
    WORKER_CALLBACK_STATUS_PATH,
)


class AppServerCallbackClient(BaseHTTPClient):
    def __init__(self, client: AsyncClient | None = None) -> None:
        super().__init__(
            client=client,
            base_url=common_settings.SERVER_URL + "/" + WORKER_CALLBACK_BASE_PATH,
            headers={"Authorization": worker_settings.TOKEN},
        )

    async def post_status(self, status: WorkerJobStatus):
        path = WORKER_CALLBACK_STATUS_PATH.format(
            job_id=worker_settings.JOB_ID, status=status
        )
        await self.post(path)

    async def post_progress(self, progress: str):
        raise NotImplementedError()

    async def get_artifacts(self):
        raise NotImplementedError()

    async def stream_artifact(self, filepath: str):
        raise NotImplementedError()
