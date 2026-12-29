# Adapted based on https://github.com/caprolt/ModelSwitch/blob/main/app/model_loader.py
# and https://github.com/danielmaddaleno/fastapi-ml-serving/blob/main/app/models/registry.py


from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import polars as pl
import xgboost as xgb
from obstore.store import ObjectStore

from application.core.pathings import TMP_DIR
from application.core.storage import stream_store_to_local_sync
from application.features.ml_train.models import ModelReferenceFile, TrainedModel
from application.features.ml_worker.slim_models import ModelAlgorithm

if TYPE_CHECKING:
    from fastapi import FastAPI

# EVERYTHING IS NAME MODEL MDEL....
type ActualModel = xgb.Booster  # TODO add lightgbm later


@dataclass(frozen=True)
class LoadedModel:
    info: TrainedModel
    actual_model: ActualModel
    references: list[tuple[ModelReferenceFile, pl.LazyFrame]]  # in join order


class ModelRegistry:
    def __init__(self) -> None:
        # Replaced as a whole, so read it once per request
        self.current: LoadedModel | None = None

    def load(self, store: ObjectStore, info: TrainedModel) -> None:
        if info.algorithm != ModelAlgorithm.XGBoost:
            raise NotImplementedError(info.algorithm)  # TODO implement lightgbm

        booster = xgb.Booster()
        booster.load_model(_download(store, info.artifect.key))
        references = [
            (rf, pl.scan_parquet(_download(store, rf.artifect.key)))
            for rf in sorted(info.ref_files, key=lambda rf: rf.join_order)
        ]
        self.current = LoadedModel(info, booster, references)


def _download(store: ObjectStore, key: str) -> Path:
    local_path = TMP_DIR / key.replace("/", "-")
    if not local_path.is_file():
        stream_store_to_local_sync(store.get(key), local_path)
    return local_path


def add_singleton_model_registry(app: FastAPI) -> ModelRegistry:
    app.state.model_registry = ModelRegistry()
    return app.state.model_registry
