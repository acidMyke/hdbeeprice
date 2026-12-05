from asyncio import create_task, run, sleep

from application.core.settings.base import common_settings
from ml.client import AppServerCallbackClient
from ml.database import prepare_ml_database


async def heart(client: AppServerCallbackClient):
    while True:
        try:
            await client.post_heartbeat()
        except:  # noqa: E722
            print("Heartbeat failed")
        finally:
            await sleep(3 * 60)


async def process_jobs(client: AppServerCallbackClient):
    while True:
        try:
            job_det = await client.claim_job()

            if job_det is None:
                raise SystemExit()

            if job_det.job_type == "ingest":
                from ml.ingest.main import run_ingest

                await run_ingest(client, job_det)
            # TODO: run job
            # TODO: callback status done
        except Exception as error:
            if isinstance(error, SystemExit):
                raise
            # TODO: callback failed


async def async_main():
    async with AppServerCallbackClient() as client:
        heart_task = create_task(heart(client))
        try:
            await process_jobs(client)
        finally:
            heart_task.cancel()


def main():
    if not common_settings.IS_PROD:
        prepare_ml_database()
    run(async_main())


if __name__ == "__main__":
    main()
