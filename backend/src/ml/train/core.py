from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal, NamedTuple

import polars as pl

from application.features.ml_worker.slim_models import ModelAlgorithm

# TODO: fix the list of features via the list in
# application.features.ml_train.features.FULL_FEATURE_SPECS
# as that list aint not updated, I will chuck it here first
NOT_FINAL_TEMPORARY_FEATURES = [
    "transaction_month",
    "transaction_year",
    "transaction_quarter",
    "town",
    "flat_type",
    "storey_mid",
    "floor_area_sqm",
    "floor_area_per_room",
    "flat_model",
    "lease_commence_year",
    "remaining_lease_years",
    "max_floor_lvl",
    "hdb_svy21_x",
    "hdb_svy21_y",
    "distance_to_nearest_ann_mrt",
    "distance_to_nearest_ann_lrt",
    "distance_to_nearest_ann_nsl",
    "distance_to_nearest_ann_crl",
    "distance_to_nearest_ann_tel",
    "distance_to_nearest_ann_swl",
    "distance_to_nearest_ann_ptl",
    "distance_to_nearest_ann_dtl",
    "distance_to_nearest_ann_jrl",
    "distance_to_nearest_ann_pel",
    "distance_to_nearest_ann_ccl",
    "distance_to_nearest_ann_sel",
    "distance_to_nearest_ann_cgl",
    "distance_to_nearest_ann_ewl",
    "distance_to_nearest_ann_pwl",
    "distance_to_nearest_ann_nel",
    "distance_to_nearest_ann_bpl",
    "ann_mrt_station_count_0400m",
    "ann_mrt_line_count_0400m",
    "ann_mrt_station_count_0800m",
    "ann_mrt_line_count_0800m",
    "ann_mrt_station_count_1200m",
    "ann_mrt_line_count_1200m",
    "distance_to_nearest_opn_mrt",
    "distance_to_nearest_opn_lrt",
    "distance_to_nearest_opn_nsl",
    "distance_to_nearest_opn_crl",
    "distance_to_nearest_opn_tel",
    "distance_to_nearest_opn_swl",
    "distance_to_nearest_opn_ptl",
    "distance_to_nearest_opn_dtl",
    "distance_to_nearest_opn_jrl",
    "distance_to_nearest_opn_pel",
    "distance_to_nearest_opn_ccl",
    "distance_to_nearest_opn_sel",
    "distance_to_nearest_opn_cgl",
    "distance_to_nearest_opn_ewl",
    "distance_to_nearest_opn_pwl",
    "distance_to_nearest_opn_nel",
    "distance_to_nearest_opn_bpl",
    "opn_mrt_station_count_0400m",
    "opn_mrt_line_count_0400m",
    "opn_mrt_station_count_0800m",
    "opn_mrt_line_count_0800m",
    "opn_mrt_station_count_1200m",
    "opn_mrt_line_count_1200m",
]

THE_ONLY_TARGET = ["resale_price"]


@dataclass(frozen=True, slots=True)
class TrainingReturn:
    algorithm: ModelAlgorithm
    model_path: Path
    metrics: dict[str, float]
    parameters: dict[str, Any]
    # TODO: make these required once every trainer runs the backtest
    backtest_metrics: dict[str, float | int] | None = None
    trained_to_month: date | None = None  # first day of the month
    predictions_path: Path | None = None


class BacktestSplit(NamedTuple):
    fit: pl.DataFrame
    validation: pl.DataFrame
    test: pl.DataFrame


def backtest_split(
    df: pl.DataFrame, backtest_year: int, validation_fraction: float, seed: int
) -> BacktestSplit:
    pre_df = (
        df.filter(pl.col("transaction_year") < backtest_year)
        .sort("transaction_id")
        .sample(fraction=1.0, shuffle=True, seed=seed)
    )
    validation_size = max(0, round(pre_df.height * validation_fraction))

    split = BacktestSplit(
        fit=pre_df.slice(validation_size),
        validation=pre_df.slice(0, validation_size),
        test=df.filter(pl.col("transaction_year") == backtest_year),
    )

    for name, slice_df in split._asdict().items():
        if slice_df.is_empty():
            raise ValueError(
                f"The {name} slice is empty "
                f"({backtest_year=}, {validation_fraction=}, rows={df.height})"
            )

    return split


def build_predictions_frame(test_df: pl.DataFrame, predictions: Any) -> pl.DataFrame:
    predicted_price = pl.Series("predicted_price", predictions).cast(pl.Float64)
    if predicted_price.len() != test_df.height:
        raise ValueError(
            f"Got {predicted_price.len()} predictions for {test_df.height} test rows"
        )

    residual_expr = pl.col("predicted_price") - pl.col("actual_price")

    return test_df.select(
        pl.col("transaction_id"),
        pl.col("transaction_year"),
        pl.col("transaction_month"),
        pl.col("town", "flat_type", "flat_model").cast(pl.String),
        pl.col("block_norm"),
        pl.col("street_norm"),
        pl.col("storey_mid"),
        pl.col("floor_area_sqm"),
        pl.col("resale_price").alias("actual_price"),
        predicted_price,
    ).with_columns((residual_expr.abs() / pl.col("actual_price")).alias("pct_error"))


def backtest_metrics(predictions_frame: pl.DataFrame) -> dict[str, float | int]:
    pct_error = pl.col("pct_error")
    pct_metrics = predictions_frame.select(
        (pct_error <= 0.10).mean().alias("within_10pct"),
        pct_error.median().alias("mdape"),
    ).row(0, named=True)

    return {
        **pct_metrics,
        **evaluate_metric(
            predictions_frame["actual_price"], predictions_frame["predicted_price"]
        ),
        "test_rows": predictions_frame.height,
    }


def train_test_xy_split(
    df: pl.DataFrame,
    test_size: float = 0.2,
    seed: int = 42,
    mode: Literal["rand", "time"] = "rand",
):
    split_idx = int(df.height * (1 - test_size))
    if mode == "rand":
        df = df.sample(fraction=1.0, shuffle=True, seed=seed)

    elif mode == "time":
        df = df.sort("transaction_year", "transaction_month")

    else:
        raise NotImplementedError()

    train_df = df.slice(0, split_idx)
    test_df = df.slice(split_idx)

    train_x = train_df.select(NOT_FINAL_TEMPORARY_FEATURES)
    train_y = train_df.select(THE_ONLY_TARGET)

    test_x = test_df.select(NOT_FINAL_TEMPORARY_FEATURES)
    test_y = test_df.select(THE_ONLY_TARGET)

    return (train_x, train_y, test_x, test_y)


def evaluate_metric(acutal: Any, predicted: Any):
    evaluation_df = pl.DataFrame({"actual": acutal, "predicted": predicted})
    residual_expr = pl.col("actual") - pl.col("predicted")
    deviation_from_mean_expr = pl.col("actual") - pl.col("actual").mean()

    mae_expr = residual_expr.abs().mean()
    rmse_expr = residual_expr.pow(2).mean().sqrt()

    unexplained_variance_expr = residual_expr.pow(2).sum()
    total_variance_expr = deviation_from_mean_expr.pow(2).sum()
    unexplained_ratio = unexplained_variance_expr / total_variance_expr
    r2_expr = 1 - unexplained_ratio

    metrics = evaluation_df.select(
        mae_expr.alias("mae"), rmse_expr.alias("rmse"), r2_expr.alias("r2")
    ).row(0, named=True)

    return metrics
