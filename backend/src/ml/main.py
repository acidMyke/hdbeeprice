from asyncio import run
from threading import Event, Thread

from application.core.settings.storage import storage_settings
from application.features.ml_worker.slim_models import WorkerJobStatus
from ml.client import AppServerCallbackClient

HEARTBEAT_INTERVAL_SECONDS = 3 * 60


async def send_heartbeat():
    # Not shared with the jobs, an async client only works in its own event loop
    async with AppServerCallbackClient() as client:
        await client.post_heartbeat()


def heart(stop: Event):
    """Runs in a thread: a job can block the event loop until the token expires."""
    while not stop.is_set():
        try:
            run(send_heartbeat())
        except Exception:  # noqa: BLE001
            print("Heartbeat failed")
        stop.wait(HEARTBEAT_INTERVAL_SECONDS)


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
        await process_jobs(client)


def main():
    stop = Event()
    Thread(target=heart, args=(stop,), name="heartbeat", daemon=True).start()
    try:
        run(async_main())
    finally:
        stop.set()


if __name__ == "__main__":
    main()
