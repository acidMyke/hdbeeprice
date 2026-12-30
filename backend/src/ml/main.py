import logging
import os
from asyncio import run
from dataclasses import dataclass
from threading import Event, Thread
from time import monotonic
from uuid import UUID

from application.core.settings.storage import storage_settings
from application.core.settings.worker import worker_settings
from application.features.ml_worker.slim_models import WorkerJobStatus
from ml.client import AppServerCallbackClient
from ml.job_logs import job_log_handler, setup_logging

logger = logging.getLogger(__name__)

HEARTBEAT_INTERVAL_SECONDS = 3 * 60


@dataclass
class CurrentJob:
    id: UUID | None = None
    started_at: float = 0


async def send_heartbeat(current: CurrentJob):
    job_id = current.id
    limit = worker_settings.JOB_TIME_LIMIT_MINUTES
    is_hung = job_id is not None and monotonic() - current.started_at > limit * 60

    # Not shared with the jobs, an async client only works in its own event loop
    async with AppServerCallbackClient() as client:
        if not is_hung:
            await client.post_heartbeat()
            return

        error = TimeoutError(f"Job ({job_id}) ran longer than {limit} minutes")
        logger.error("%s, stopping the worker", error)
        try:
            if isinstance(job_id, UUID):
                await client.post_status(
                    job_id,
                    WorkerJobStatus.FAILED,
                    error=error,
                    logs=job_log_handler.get_text(),
                )
        finally:
            os._exit(1)


def heart(stop: Event, current: CurrentJob):
    while not stop.is_set():
        try:
            run(send_heartbeat(current))
        except Exception:
            logger.warning("Heartbeat failed", exc_info=True)
        stop.wait(HEARTBEAT_INTERVAL_SECONDS)


async def process_jobs(client: AppServerCallbackClient, current: CurrentJob):
    storage = storage_settings.create_store()
    while True:
        job_det = await client.claim_job()

        if job_det is None:
            logger.info("No more jobs")
            break

        current.started_at = monotonic()
        current.id = job_det.id
        job_log_handler.clear()
        logger.info(
            "Started %s job %s with configuration %s",
            job_det.job_type,
            job_det.id,
            job_det.configuration,
        )
        try:
            if job_det.job_type == "ingest":
                from ml.ingest.main import run_ingest

                await run_ingest(client, storage, job_det)
            elif job_det.job_type == "train":
                from ml.train.main import run_train

                await run_train(client, storage, job_det)
            else:
                raise NotImplementedError()

            logger.info("Finished in %.1fs", monotonic() - current.started_at)
            await client.post_status(
                job_det.id,
                WorkerJobStatus.SUCCEEDED,
                logs=job_log_handler.get_text(),
            )
        except Exception as error:
            logger.exception("Failed after %.1fs", monotonic() - current.started_at)
            await client.post_status(
                job_det.id,
                WorkerJobStatus.FAILED,
                error=error,
                logs=job_log_handler.get_text(),
            )
        except:  # noqa: E722
            logger.warning("Interrupted")
            await client.post_status(
                job_det.id, WorkerJobStatus.FAILED, logs=job_log_handler.get_text()
            )
        finally:
            current.id = None


async def async_main(current: CurrentJob):
    async with AppServerCallbackClient() as client:
        await process_jobs(client, current)


def main():
    setup_logging()
    stop = Event()
    current = CurrentJob()
    Thread(target=heart, args=(stop, current), name="heartbeat", daemon=True).start()
    try:
        run(async_main(current))
    finally:
        stop.set()


if __name__ == "__main__":
    main()
