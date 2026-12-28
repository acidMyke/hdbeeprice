import sys
import time
from asyncio import run
from uuid import uuid4

from application.core.pathings import DATA_PROCESSED_DIR
from application.core.settings.storage import storage_settings


async def test_ingest():

    from application.features.ml_worker.slim_models import ClaimJobResponse
    from ml.client import AppServerCallbackClient

    async with AppServerCallbackClient() as client:
        store = storage_settings.create_store()
        from ml.ingest.main import run_ingest

        await run_ingest(
            client,
            store,
            ClaimJobResponse(
                id=uuid4(),
                job_type="test-ingest",
                configuration={"need_download": False, "need_register": False},
            ),
        )


async def test_prepare_feature():
    from ml.train.prepare_features import (
        prepare_feature_frame,
    )

    feat_prep = prepare_feature_frame()
    feat_prep.feature_lazyframe.sink_parquet(
        DATA_PROCESSED_DIR / "feature_test.parquet"
    )


async def test_train():
    from application.features.ml_worker.slim_models import ClaimJobResponse
    from ml.client import AppServerCallbackClient

    async with AppServerCallbackClient() as client:
        store = storage_settings.create_store()
        from ml.train.main import run_train

        await run_train(
            client,
            store,
            ClaimJobResponse(
                id=uuid4(),
                job_type="train",
                configuration={},
            ),
        )


def main():
    sys.argv = ["", "00000000-0000-0000-0000-000000000000", "0" * 43]

    start = time.perf_counter()
    run(test_ingest())
    elapsed = time.perf_counter() - start
    print(f"Elapsed: {elapsed:.4f}s")


if __name__ == "__main__":
    main()
