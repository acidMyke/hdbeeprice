import polars as pl
from xgboost import DMatrix, train

from application.core.pathings import DATA_MODEL_DIR
from application.features.ml_worker.slim_models import ModelAlgorithm
from ml.train.core import (
    NOT_FINAL_TEMPORARY_FEATURES,
    TrainingReturn,
    evaluate_metric,
    train_test_xy_split,
)


def train_xgboost_model(df: pl.DataFrame) -> list[TrainingReturn]:
    train_x, train_y, test_x, test_y = train_test_xy_split(df)

    dtrain = DMatrix(
        train_x,
        label=train_y,
        feature_names=NOT_FINAL_TEMPORARY_FEATURES,
        enable_categorical=True,
    )

    dtest = DMatrix(
        test_x,
        label=test_y,
        feature_names=NOT_FINAL_TEMPORARY_FEATURES,
        enable_categorical=True,
    )

    params = {
        "objective": "reg:squarederror",
        "eval_metric": "rmse",
        "max_depth": 8,
        "eta": 0.05,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "seed": 42,
    }

    model = train(
        params=params,
        dtrain=dtrain,
        num_boost_round=1000,
        evals=[(dtrain, "train"), (dtest, "test")],
        early_stopping_rounds=50,
        verbose_eval=100,
    )

    predictions = model.predict(dtest, iteration_range=(0, model.best_iteration + 1))
    metrics = evaluate_metric(test_y, predictions)
    model_path = DATA_MODEL_DIR / "resale_xgboost.ubj"
    model.save_model(model_path)
    return [
        TrainingReturn(
            algorithm=ModelAlgorithm.XGBoost,
            parameters=params,
            metrics=metrics,
            model_path=model_path,
        )
    ]
