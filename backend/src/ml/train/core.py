from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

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
