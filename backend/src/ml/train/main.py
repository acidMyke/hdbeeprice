from application.features.ml_worker.slim_models import (
    ClaimJobResponse,
    TrainingConfiguration,
)
from ml.client import AppServerCallbackClient
from ml.train.prepare_features import prepare_feature_frame
from ml.train.xgboost import train_xgboost_model


async def run_train(callback_client: AppServerCallbackClient, job: ClaimJobResponse):
    config = TrainingConfiguration.model_validate(job.configuration)

    feature_lf = await prepare_feature_frame()
    df = await feature_lf.collect_async()

    if config.algorithm == "xgboost":
        await train_xgboost_model(df)
    else:
        raise NotImplementedError()
