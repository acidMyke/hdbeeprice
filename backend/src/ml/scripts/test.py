import sys
import time
from asyncio import run

from application.core.pathings import DATA_PROCESSED_DIR
from application.features.ml_data.source import IngestSources


async def test_ingest():

    from application.features.ml_worker.slim_models import ClaimJobResponse
    from ml.client import AppServerCallbackClient

    async with AppServerCallbackClient() as client:
        from ml.ingest.main import run_ingest

        await run_ingest(
            client,
            ClaimJobResponse(
                job_type="test-ingest",
                configuration={"need_download": {IngestSources.MRT_STAGE: False}},
            ),
        )


async def test_prepare_feature():
    from ml.train.prepare_features import (
        prepare_feature_frame,
    )

    feature_lf = await prepare_feature_frame()
    feature_lf.sink_parquet(DATA_PROCESSED_DIR / "feature_test.parquet")


async def test_train():
    from application.features.ml_worker.slim_models import ClaimJobResponse
    from ml.client import AppServerCallbackClient

    async with AppServerCallbackClient() as client:
        from ml.train.main import run_train

        await run_train(
            client,
            ClaimJobResponse(
                job_type="train",
                configuration={},
            ),
        )


def main():
    sys.argv = ["", "00000000-0000-0000-0000-000000000000", "0" * 32]

    start = time.perf_counter()
    run(test_train())
    elapsed = time.perf_counter() - start
    print(f"Elapsed: {elapsed:.4f}s")


if __name__ == "__main__":
    main()
