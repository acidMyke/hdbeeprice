import logging
from asyncio import TaskGroup

import polars as pl
from obstore.store import ObjectStore

from application.features.ml_train.slim_models import (
    BacktestMetrics,
    RegisterModelReferenceFile,
    RegisterTrainedModelPayload,
)
from application.features.ml_worker.slim_models import (
    ClaimJobResponse,
    TrainingConfiguration,
)
from ml.artifects import upload_artifect
from ml.client import AppServerCallbackClient
from ml.train.core import NOT_FINAL_TEMPORARY_FEATURES
from ml.train.prepare_features import RefDataFiles, prepare_feature_frame
from ml.train.xgboost import train_xgboost_model

logger = logging.getLogger(__name__)


async def upload_ref_files_and_prep_reg(
    store: ObjectStore, job: ClaimJobResponse, rf: RefDataFiles
):
    artifect = await upload_artifect(store, job, rf.path)

    return RegisterModelReferenceFile(
        kind=rf.kind,
        columns=rf.columns,
        join_keys=rf.join_keys,
        artifect=artifect,
    )


async def run_train(
    callback_client: AppServerCallbackClient, store: ObjectStore, job: ClaimJobResponse
):
    config = TrainingConfiguration.model_validate(job.configuration)

    feat_prep = prepare_feature_frame()

    async with TaskGroup() as tg:

        async def collect_feature_frame():
            return await feat_prep.feature_lazyframe.collect_async()

        df_task = tg.create_task(collect_feature_frame())
        upload_ref_tasks = [
            tg.create_task(upload_ref_files_and_prep_reg(store, job, rf))
            for rf in feat_prep.ref_files
        ]

    df = df_task.result().sort("transaction_id")
    logger.info(
        "Prepared %d rows, training on %d features",
        df.height,
        len(NOT_FINAL_TEMPORARY_FEATURES),
    )

    distinct_town = df.select("town").drop_nulls().unique().to_series().sort()
    distinct_flat_type = df.select("flat_type").drop_nulls().unique().to_series().sort()
    distinct_flat_model = (
        df.select("flat_model").drop_nulls().unique().to_series().sort()
    )

    df = df.with_columns(
        pl.col("town").cast(pl.Enum(distinct_town)),
        pl.col("flat_type").cast(pl.Enum(distinct_flat_type)),
        pl.col("flat_model").cast(pl.Enum(distinct_flat_model)),
    )

    if config.algorithm == "xgboost":
        results = train_xgboost_model(df, config)
    else:
        raise NotImplementedError()

    for res in results:
        artifect = await upload_artifect(store, job, res.model_path)
        backtest_predictions = await upload_artifect(store, job, res.predictions_path)
        registered = await callback_client.register_trained_model(
            job.id,
            RegisterTrainedModelPayload(
                artifect=artifect,
                algorithm=res.algorithm,
                features=NOT_FINAL_TEMPORARY_FEATURES,
                enum_constrains={
                    "town": distinct_town.to_list(),
                    "flat_type": distinct_flat_type.to_list(),
                    "flat_model": distinct_flat_model.to_list(),
                },
                metrics=res.metrics,
                parameters=res.parameters,
                backtest_metrics=BacktestMetrics.model_validate(res.backtest_metrics),
                trained_to_month=res.trained_to_month,
                backtest_predictions=backtest_predictions,
                ref_files=[t.result() for t in upload_ref_tasks],
            ),
        )
        logger.info("Registered model %s", registered.id)
