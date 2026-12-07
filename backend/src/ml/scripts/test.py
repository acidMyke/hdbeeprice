import sys
from asyncio import run


async def test_ingest():
    sys.argv = ["", "00000000-0000-0000-0000-000000000000", "0" * 32]

    from application.features.ml_worker.slim_models import ClaimJobResponse
    from ml.client import AppServerCallbackClient

    async with AppServerCallbackClient() as client:
        from ml.ingest.main import run_ingest

        await run_ingest(
            client,
            ClaimJobResponse(
                job_type="test-ingest",
                configuration={"need_download": False},
            ),
        )


def main():
    run(test_ingest())


if __name__ == "__main__":
    main()
