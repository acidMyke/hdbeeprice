import logging
from datetime import date

import polars as pl
from xgboost import DMatrix, train
from xgboost.callback import EvaluationMonitor

from application.core.pathings import DATA_MODEL_DIR
from application.features.ml_worker.slim_models import (
    ModelAlgorithm,
    TrainingConfiguration,
)
from ml.train.core import (
    NOT_FINAL_TEMPORARY_FEATURES,
    THE_ONLY_TARGET,
    TrainingReturn,
    backtest_metrics,
    backtest_split,
    build_predictions_frame,
    evaluate_metric,
)

logger = logging.getLogger(__name__)


def _to_dmatrix(df: pl.DataFrame) -> DMatrix:
    return DMatrix(
        df.select(NOT_FINAL_TEMPORARY_FEATURES),
        # A Series, because XGBoost converts a DataFrame label through pandas,
        # which the worker image does not have
        label=df.select(THE_ONLY_TARGET).to_series(),
        feature_names=NOT_FINAL_TEMPORARY_FEATURES,
        enable_categorical=True,
    )


def _latest_month(df: pl.DataFrame) -> date:
    year, month = (
        df.filter(pl.col("transaction_year") == pl.col("transaction_year").max())
        .select(pl.col("transaction_year").max(), pl.col("transaction_month").max())
        .row(0)
    )
    return date(year, month, 1)


def train_xgboost_model(
    df: pl.DataFrame, config: TrainingConfiguration
) -> list[TrainingReturn]:
    params = {
        "objective": "reg:squarederror",
        "eval_metric": "rmse",
        "max_depth": 8,
        "eta": 0.05,
        "subsample": 0.8,
        "colsample_bytree": 0.8,
        "seed": 42,
    }

    split = backtest_split(
        df,
        backtest_year=config.backtest_year,
        validation_fraction=config.validation_fraction,
        seed=params["seed"],
    )

    logger.info(
        "Backtest on %d: %d fit, %d validation and %d test rows",
        config.backtest_year,
        split.fit.height,
        split.validation.height,
        split.test.height,
    )

    # Fit 1: only for the metrics and the number of rounds
    dvalidation = _to_dmatrix(split.validation)
    backtest_model = train(
        params=params,
        dtrain=_to_dmatrix(split.fit),
        num_boost_round=1000,
        evals=[(dvalidation, "validation")],
        early_stopping_rounds=50,
        verbose_eval=False,
        callbacks=[
            EvaluationMonitor(period=100, logger=lambda msg: logger.info(msg.strip()))
        ],
    )
    best_rounds = backtest_model.best_iteration + 1

    validation_metrics = evaluate_metric(
        split.validation.select(THE_ONLY_TARGET).to_series(),
        backtest_model.predict(dvalidation, iteration_range=(0, best_rounds)),
    )
    predictions_df = build_predictions_frame(
        split.test,
        backtest_model.predict(
            _to_dmatrix(split.test), iteration_range=(0, best_rounds)
        ),
    )
    predictions_path = DATA_MODEL_DIR / "backtest_predictions.parquet"
    predictions_df.write_parquet(predictions_path)
    del backtest_model, dvalidation

    test_metrics = backtest_metrics(predictions_df)
    logger.info("Best at %d rounds, validation %s", best_rounds, validation_metrics)
    logger.info("Backtest %s", test_metrics)

    # Fit 2: the model that is served, trained on all rows
    model = train(params=params, dtrain=_to_dmatrix(df), num_boost_round=best_rounds)
    model_path = DATA_MODEL_DIR / "xgboost_0.ubj"
    model.save_model(model_path)
    logger.info("Trained the final model on %d rows", df.height)

    return [
        TrainingReturn(
            algorithm=ModelAlgorithm.XGBoost,
            model_path=model_path,
            metrics=validation_metrics,
            parameters={
                **params,
                "num_boost_round": best_rounds,
                "backtest_year": config.backtest_year,
                "validation_fraction": config.validation_fraction,
            },
            backtest_metrics=test_metrics,
            trained_to_month=_latest_month(df),
            predictions_path=predictions_path,
        )
    ]
