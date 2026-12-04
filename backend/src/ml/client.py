from typing import Self

from httpx2 import AsyncClient

from application.core.datafetcher import BaseHTTPClient
from application.core.settings.base import common_settings
from application.core.settings.worker import worker_settings
from application.features.ml_worker.models import ClaimJobResponse, WorkerJobStatus
from application.features.ml_worker.paths import (
    WORKER_CALLBACK_BASE_PATH,
    WORKER_CALLBACK_CLAIMJOB_PATH,
    WORKER_CALLBACK_HEARTBEAT_PATH,
    WORKER_CALLBACK_STATUS_PATH,
)


class AppServerCallbackClient(BaseHTTPClient):
    def __init__(self, client: AsyncClient | None = None) -> None:
        super().__init__(
            client=client,
            base_url=common_settings.SERVER_URL + "/" + WORKER_CALLBACK_BASE_PATH,
            headers={"Authorization": worker_settings.TOKEN},
        )

    async def post_heartbeat(self):
        path = WORKER_CALLBACK_HEARTBEAT_PATH.format(
            machine_id=worker_settings.MACHINE_ID
        )
        res = await self.post(path)
        res.raise_for_status()

    async def claim_job(self) -> ClaimJobResponse | None:
        path = WORKER_CALLBACK_CLAIMJOB_PATH.format(
            machine_id=worker_settings.MACHINE_ID
        )
        res = await self.post(path)
        res.raise_for_status()

        if res.status_code == 204:
            return None

        return ClaimJobResponse.model_validate(res.json())

    async def post_status(self, job_id: str, status: WorkerJobStatus):
        path = WORKER_CALLBACK_STATUS_PATH.format(job_id=job_id, status=status)
        res = await self.post(path)
        res.raise_for_status()

    async def post_progress(self, progress: str):
        raise NotImplementedError()

    async def get_artifacts(self):
        raise NotImplementedError()

    async def stream_artifact(self, filepath: str):
        raise NotImplementedError()

    async def __aenter__(self) -> Self:
        await self.client.__aenter__()
        return self

    async def __aexit__(self, *args: object, **kwargs) -> None:
        await self.client.__aexit__(*args, **kwargs)  # pyright: ignore[reportArgumentType]
