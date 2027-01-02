from typing import Self
from uuid import UUID

from httpx2 import AsyncClient

from application.core.datafetcher import BaseHTTPClient
from application.core.settings.base import common_settings
from application.core.settings.worker import worker_settings
from application.features.ml_data.paths import (
    WORKER_GET_DATA_PATH,
    WORKER_REGISTER_DATA_PATH,
)
from application.features.ml_data.slim_models import (
    MlDataIngestStatus,
    RegisterMlDataPayload,
    RegisterMlDataResponse,
)
from application.features.ml_train.paths import WORKER_MODEL_VERSION_PATH
from application.features.ml_train.slim_models import (
    RegisterTrainedModelPayload,
    RegisterTrainedModelResponse,
)
from application.features.ml_worker.paths import (
    WORKER_CALLBACK_BASE_PATH,
    WORKER_CALLBACK_CLAIMJOB_PATH,
    WORKER_CALLBACK_HEARTBEAT_PATH,
    WORKER_CALLBACK_STATUS_PATH,
    WORKER_MACHINE_ID_HEADER,
)
from application.features.ml_worker.slim_models import (
    ClaimJobResponse,
    StatusPayload,
    WorkerJobStatus,
)


class AppServerCallbackClient(BaseHTTPClient):
    def __init__(self, client: AsyncClient | None = None) -> None:
        headers = {}
        if worker_settings.TOKEN:
            headers["Authorization"] = "Bearer " + worker_settings.TOKEN

        if worker_settings.MACHINE_ID:
            headers[WORKER_MACHINE_ID_HEADER] = str(worker_settings.MACHINE_ID)

        super().__init__(
            client=client,
            base_url=common_settings.SERVER_URL + WORKER_CALLBACK_BASE_PATH,
            headers=headers,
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

    async def post_status(
        self,
        job_id: UUID,
        status: WorkerJobStatus,
        *,
        error: Exception | None = None,
        logs: str | None = None,
    ):
        path = WORKER_CALLBACK_STATUS_PATH.format(job_id=job_id, status=status)
        if error:
            payload = StatusPayload.from_exception(error)
        else:
            payload = StatusPayload()
        payload.logs = logs

        res = await self.post(path, json=payload.model_dump(mode="json"))
        res.raise_for_status()

    async def post_progress(self, progress: str):
        raise NotImplementedError()

    async def __aenter__(self) -> Self:
        await self.client.__aenter__()
        return self

    async def __aexit__(self, *args: object, **kwargs) -> None:
        await self.client.__aexit__(*args, **kwargs)  # pyright: ignore[reportArgumentType]

    async def download_dataset(self, dataset_id: str) -> bytes:
        path = WORKER_GET_DATA_PATH.format(dataset_id=dataset_id)
        res = await self.get(path)
        res.raise_for_status()
        return res.content

    async def register_ml_data(
        self, job_id: UUID, payload: RegisterMlDataPayload
    ) -> RegisterMlDataResponse:
        path = WORKER_REGISTER_DATA_PATH.format(job_id=job_id)
        data = payload.model_dump(mode="json")
        # Not retried: every call records a new artifect and ingest
        res = await self.post(path, json=data, retry=False)
        res.raise_for_status()
        return RegisterMlDataResponse.model_validate(res.json())

    async def get_ml_data_statuses(self, job_id: UUID) -> list[MlDataIngestStatus]:
        res = await self.get(WORKER_REGISTER_DATA_PATH.format(job_id=job_id))
        res.raise_for_status()
        return [MlDataIngestStatus.model_validate(item) for item in res.json()]

    async def register_trained_model(
        self, job_id: UUID, payload: RegisterTrainedModelPayload
    ) -> RegisterTrainedModelResponse:
        path = WORKER_MODEL_VERSION_PATH.format(job_id=job_id)
        data = payload.model_dump(mode="json")
        res = await self.post(path, json=data)
        res.raise_for_status()
        return RegisterTrainedModelResponse.model_validate(res.json())
