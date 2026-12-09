import sys
from asyncio import run

from application.core.pathings import DATA_PROCESSED_DIR


async def test_ingest():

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


async def test_prepare_feature():
    from ml.train.prepare_features import (
        prepare_feature_frame,
    )

    feature_lf = await prepare_feature_frame()
    feature_lf.sink_parquet(DATA_PROCESSED_DIR / "feature_test.parquet")


def main():
    sys.argv = ["", "00000000-0000-0000-0000-000000000000", "0" * 32]

    run(test_prepare_feature())


if __name__ == "__main__":
    main()
