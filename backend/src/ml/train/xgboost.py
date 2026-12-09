import polars as pl
from xgboost import DMatrix, train

from ml.train.core import (
    NOT_FINAL_TEMPORARY_FEATURES,
    train_test_xy_split,
)


async def train_xgboost_model(df: pl.DataFrame):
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
