# Adapted based on https://github.com/caprolt/ModelSwitch/blob/main/app/model_loader.py
# and https://github.com/danielmaddaleno/fastapi-ml-serving/blob/main/app/models/registry.py


import logging
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import TYPE_CHECKING
from uuid import UUID

import polars as pl
import xgboost as xgb
from obstore.store import ObjectStore

from application.core.pathings import TMP_DIR
from application.core.storage import stream_store_to_local_sync
from application.features.ml_model.models import AccuracySummary
from application.features.ml_model.service import get_accuracy
from application.features.ml_train.models import TrainedModel
from application.features.ml_worker.slim_models import ModelAlgorithm

if TYPE_CHECKING:
    from fastapi import FastAPI

logger = logging.getLogger(__name__)

# EVERYTHING IS NAME MODEL MDEL....
type ActualModel = xgb.Booster  # TODO add lightgbm later


@dataclass(frozen=True)
class ModelInfo:
    id: UUID
    trained_to_month: date
    backtest_metrics: dict[str, float | int]
    accuracy: AccuracySummary
    features: list[str]
    categories: dict[str, list[str]]


@dataclass(frozen=True)
class ModelReference:
    kind: str
    join_keys: list[str]
    frame: pl.DataFrame


@dataclass(frozen=True)
class LoadedModel:
    model_info: ModelInfo
    actual_model: ActualModel
    references: list[ModelReference]  # in join order


@dataclass(frozen=True)
class LoadFailure:
    model_id: UUID
    message: str


class ModelRegistry:
    def __init__(self) -> None:
        # Replaced as a whole, so read it once per request
        self.current: LoadedModel | None = None
        self.last_failure: LoadFailure | None = None

    def load(self, store: ObjectStore, model: TrainedModel) -> LoadedModel:
        started_at = perf_counter()
        if model.algorithm != ModelAlgorithm.XGBoost:
            raise NotImplementedError(model.algorithm)  # TODO implement lightgbm
        if model.trained_to_month is None or model.backtest_metrics is None:
            raise ValueError("The model was trained without a backtest")

        model_info = ModelInfo(
            id=model.id,
            trained_to_month=model.trained_to_month,
            backtest_metrics=model.backtest_metrics,
            accuracy=get_accuracy(model),
            features=model.features,
            categories=model.enum_constrains,
        )

        with TemporaryDirectory(dir=TMP_DIR, prefix="model-") as tmp:
            booster = xgb.Booster()
            booster.load_model(_download(store, model.artifect.key, Path(tmp)))
            references = [
                ModelReference(
                    kind=rf.kind,
                    join_keys=rf.join_keys,
                    frame=pl.read_parquet(
                        _download(store, rf.artifect.key, Path(tmp)), memory_map=False
                    ),
                )
                for rf in sorted(model.ref_files, key=lambda rf: rf.join_order)
            ]

        self.current = LoadedModel(model_info, booster, references)
        self.last_failure = None
        logger.info(
            "Loaded model %s with %d reference files in %.2f seconds",
            model_info.id,
            len(references),
            perf_counter() - started_at,
        )
        return self.current


def _download(store: ObjectStore, key: str, directory: Path) -> Path:
    local_path = directory / key.replace("/", "-")
    stream_store_to_local_sync(store.get(key), local_path)
    return local_path


def add_singleton_model_registry(app: FastAPI) -> ModelRegistry:
    app.state.model_registry = ModelRegistry()
    return app.state.model_registry
