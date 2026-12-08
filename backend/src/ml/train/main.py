from application.features.ml_worker.slim_models import (
    ClaimJobResponse,
    TrainingConfiguration,
)
from ml.client import AppServerCallbackClient
from ml.train.prepare_features import prepare_feature_frame


async def run_train(callback_client: AppServerCallbackClient, job: ClaimJobResponse):
    config = TrainingConfiguration.model_validate(job.configuration)

    feature_lf = await prepare_feature_frame()
    feature_lf = feature_lf.drop("hdb_id", "hdb_point", "anmds", "opnds")
