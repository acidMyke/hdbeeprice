from hashlib import file_digest
from pathlib import Path

import polars as pl
from obstore.store import ObjectStore

from application.features.ml_train.slim_models import RegisterTrainedModelPayload
from application.features.ml_worker.slim_models import (
    ClaimJobResponse,
    RegisterWorkerJobArtifect,
    TrainingConfiguration,
)
from ml.client import AppServerCallbackClient
from ml.train.core import NOT_FINAL_TEMPORARY_FEATURES
from ml.train.prepare_features import prepare_feature_frame
from ml.train.xgboost import train_xgboost_model


def clean_feature(df: pl.DataFrame):
    distinct_town = df.select("town").drop_nulls().unique().to_series()
    distinct_flat_type = df.select("flat_type").drop_nulls().unique().to_series()
    distinct_flat_model = df.select("flat_model").drop_nulls().unique().to_series()

    town_enum_type = pl.Enum(distinct_town)
    flat_type_enum_type = pl.Enum(distinct_flat_type)
    flat_model_enum_type = pl.Enum(distinct_flat_model)

    return df.with_columns(
        pl.col("town").cast(town_enum_type),
        pl.col("flat_type").cast(flat_type_enum_type),
        pl.col("flat_model").cast(flat_model_enum_type),
    )


def get_file_checksum(file_path: Path) -> str:
    with file_path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


async def run_train(
    callback_client: AppServerCallbackClient, store: ObjectStore, job: ClaimJobResponse
):
    config = TrainingConfiguration.model_validate(job.configuration)

    feature_lf = await prepare_feature_frame()
    df = await feature_lf.collect_async()
    df = clean_feature(df)

    if config.algorithm == "xgboost":
        results = train_xgboost_model(df)
    else:
        raise NotImplementedError()

    for res in results:
        store_path = job.get_store_path(res.model_path.name)
        await store.put_async(
            job.get_store_path(res.model_path.name),
            res.model_path,
        )

        await callback_client.register_trained_model(
            job.id,
            RegisterTrainedModelPayload(
                artifect=RegisterWorkerJobArtifect(
                    key=store_path,
                    checksum=get_file_checksum(res.model_path),
                ),
                algorithm=res.algorithm,
                features=NOT_FINAL_TEMPORARY_FEATURES,
                enum_constrains={},  # TODO: Track enum constrain
                metrics=res.metrics,
                parameters=res.parameters,
            ),
        )
