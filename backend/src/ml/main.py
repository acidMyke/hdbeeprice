from asyncio import run

from application.core.settings.base import common_settings
from application.core.settings.worker import worker_settings
from application.features.ml_worker.models import WorkerJobStatus
from ml.client import AppServerCallbackClient
from ml.database import prepare_ml_database


async def async_main():
    print("test")
    print(worker_settings)
    client = AppServerCallbackClient()
    await client.post_status(WorkerJobStatus.PROCESSING)


def main():
    if not common_settings.IS_PROD:
        prepare_ml_database()
    run(async_main())


if __name__ == "__main__":
    main()
