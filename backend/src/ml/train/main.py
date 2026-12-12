from asyncio import TaskGroup
from hashlib import file_digest
from pathlib import Path

import polars as pl
from obstore.store import ObjectStore

from application.features.ml_train.slim_models import (
    RegisterModelReferenceFile,
    RegisterTrainedModelPayload,
)
from application.features.ml_worker.slim_models import (
    ClaimJobResponse,
    RegisterWorkerJobArtifect,
    TrainingConfiguration,
)
from ml.client import AppServerCallbackClient
from ml.train.core import NOT_FINAL_TEMPORARY_FEATURES
from ml.train.prepare_features import RefDataFiles, prepare_feature_frame
from ml.train.xgboost import train_xgboost_model


def get_file_checksum_n_size(file_path: Path) -> tuple[str, int]:
    size = file_path.stat().st_size
    with file_path.open("rb") as f:
        checksum = file_digest(f, "sha256").hexdigest()
    return checksum, size


async def upload_ref_files_and_prep_reg(
    store: ObjectStore, job: ClaimJobResponse, rf: RefDataFiles
):
    store_path = job.get_store_path(rf.path.name)
    checksum, size = get_file_checksum_n_size(rf.path)
    await store.put_async(store_path, rf.path)

    return RegisterModelReferenceFile(
        kind=rf.kind,
        columns=rf.columns,
        join_keys=rf.join_keys,
        artifect=RegisterWorkerJobArtifect(
            key=store_path,
            checksum=checksum,
            file_size=size,
        ),
    )


async def run_train(
    callback_client: AppServerCallbackClient, store: ObjectStore, job: ClaimJobResponse
):
    config = TrainingConfiguration.model_validate(job.configuration)

    feat_prep = await prepare_feature_frame()

    async with TaskGroup() as tg:

        async def collect_feature_frame():
            return await feat_prep.feature_lazyframe.collect_async()

        df_task = tg.create_task(collect_feature_frame())
        upload_ref_tasks = [
            tg.create_task(upload_ref_files_and_prep_reg(store, job, rf))
            for rf in feat_prep.ref_files
        ]

    df = df_task.result()

    distinct_town = df.select("town").drop_nulls().unique().to_series()
    distinct_flat_type = df.select("flat_type").drop_nulls().unique().to_series()
    distinct_flat_model = df.select("flat_model").drop_nulls().unique().to_series()

    df = df.with_columns(
        pl.col("town").cast(pl.Enum(distinct_town)),
        pl.col("flat_type").cast(pl.Enum(distinct_flat_type)),
        pl.col("flat_model").cast(pl.Enum(distinct_flat_model)),
    )

    if config.algorithm == "xgboost":
        results = train_xgboost_model(df)
    else:
        raise NotImplementedError()

    for res in results:
        store_path = job.get_store_path(res.model_path.name)
        await store.put_async(store_path, res.model_path)
        checksum, size = get_file_checksum_n_size(res.model_path)
        await callback_client.register_trained_model(
            job.id,
            RegisterTrainedModelPayload(
                artifect=RegisterWorkerJobArtifect(
                    key=store_path,
                    checksum=checksum,
                    file_size=size,
                ),
                algorithm=res.algorithm,
                features=NOT_FINAL_TEMPORARY_FEATURES,
                enum_constrains={
                    "town": distinct_town.to_list(),
                    "flat_type": distinct_flat_type.to_list(),
                    "flat_model": distinct_flat_model.to_list(),
                },
                metrics=res.metrics,
                parameters=res.parameters,
                ref_files=[t.result() for t in upload_ref_tasks],
            ),
        )
