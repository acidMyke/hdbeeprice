import polars as pl

from application.features.ml_worker.slim_models import (
    ClaimJobResponse,
    TrainingConfiguration,
)
from ml.client import AppServerCallbackClient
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


async def run_train(callback_client: AppServerCallbackClient, job: ClaimJobResponse):
    config = TrainingConfiguration.model_validate(job.configuration)

    feature_lf = await prepare_feature_frame()
    df = await feature_lf.collect_async()
    df = clean_feature(df)

    if config.algorithm == "xgboost":
        result = train_xgboost_model(df)
    else:
        raise NotImplementedError()

    # TODO upload to storage
    # TODO register with app server
