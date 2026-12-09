from polars import DataFrame
from xgboost import DMatrix

from ml.train.core import (
    NOT_FINAL_TEMPORARY_FEATURES,
    train_test_xy_split,
)


async def train_xgboost_model(df: DataFrame):

    train_x, train_y, test_x, test_y = train_test_xy_split(df)

    dtrain = DMatrix(
        train_x,
        label=train_y,
        feature_names=NOT_FINAL_TEMPORARY_FEATURES,
    )

    dtest = DMatrix(
        test_x,
        label=test_y,
        feature_names=NOT_FINAL_TEMPORARY_FEATURES,
    )
