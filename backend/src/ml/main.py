from asyncio import create_task, run, sleep

from application.core.settings.storage import storage_settings
from application.features.ml_worker.slim_models import WorkerJobStatus
from ml.client import AppServerCallbackClient


async def heart(client: AppServerCallbackClient):
    while True:
        try:
            await client.post_heartbeat()
        except:  # noqa: E722
            print("Heartbeat failed")
        finally:
            await sleep(3 * 60)


async def process_jobs(client: AppServerCallbackClient):
    storage = storage_settings.create_store()
    while True:
        job_det = await client.claim_job()

        if job_det is None:
            break

        try:
            if job_det.job_type == "ingest":
                from ml.ingest.main import run_ingest

                await run_ingest(client, storage, job_det)
            elif job_det.job_type == "train":
                from ml.train.main import run_train

                await run_train(client, storage, job_det)
            else:
                raise NotImplementedError()

            await client.post_status(job_det.id, WorkerJobStatus.SUCCEEDED)
        except Exception as error:  # noqa: BLE001
            await client.post_status(job_det.id, WorkerJobStatus.FAILED, error=error)
        except:  # noqa: E722
            await client.post_status(job_det.id, WorkerJobStatus.FAILED)


async def async_main():
    async with AppServerCallbackClient() as client:
        heart_task = create_task(heart(client))
        try:
            await process_jobs(client)
        finally:
            heart_task.cancel()


def main():
    run(async_main())


if __name__ == "__main__":
    main()
