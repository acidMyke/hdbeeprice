import sys
from asyncio import run


async def test_ingest():
    sys.argv = ["", "00000000-0000-0000-0000-000000000000", "0" * 32]

    from ml.client import AppServerCallbackClient
    from ml.ingest.main import ClaimJobResponse

    async with AppServerCallbackClient() as client:
        from ml.ingest.main import run_ingest

        await run_ingest(
            client,
            ClaimJobResponse(
                job_type="test-ingest",
                configuration={
                    "need_download": {
                        "hdb_resale": False,
                        "hdb_info": False,
                        "hdb_building": False,
                        "mrt_exits": False,
                        "mrt_stage": False,
                    }
                },
            ),
        )


def main():
    run(test_ingest())


if __name__ == "__main__":
    main()
