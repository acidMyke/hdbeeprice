# Adapted based on https://github.com/caprolt/ModelSwitch/blob/main/app/model_loader.py
# and https://github.com/danielmaddaleno/fastapi-ml-serving/blob/main/app/models/registry.py


from asyncio import Lock, to_thread
from pathlib import Path
from typing import TYPE_CHECKING

import xgboost as xgb
from obstore.store import ObjectStore
from sqlmodel import Session

from application.core.pathings import TMP_DIR
from application.features.ml_train.models import TrainedModel
from application.features.ml_worker.slim_models import ModelAlgorithm

if TYPE_CHECKING:
    from fastapi import FastAPI

# EVERYTHING IS NAME MODEL MDEL....
type ActualModel = xgb.Booster  # TODO add lightgbm later


class ModelRegistry:
    def __init__(self) -> None:
        self.model_info: TrainedModel | None = None
        self.actual_model: ActualModel | None = None
        self._lock = Lock()

    async def load_modal(
        self, session: Session, store: ObjectStore, model_info: TrainedModel
    ):
        local_model_path = TMP_DIR / model_info.artifect.key.replace("/", "-")

        async with self._lock:
            if local_model_path.is_file():
                await to_thread(self._load_from_disk, local_model_path, model_info)
            else:
                resp = await store.get_async(model_info.artifect.key)
                raw_bytes = bytes(resp.bytes())

                self.actual_model = self._load_from_bytes(raw_bytes, model_info)
                local_model_path.write_bytes(raw_bytes)

        self.model_info = model_info

    def _load_from_disk(self, path: Path, model_info: TrainedModel) -> ActualModel:
        if model_info.algorithm == ModelAlgorithm.XGBoost:
            booster = xgb.Booster()
            booster.load_model(path)
            return booster

        # TODO implement lightgbm
        raise NotImplementedError()

    def _load_from_bytes(self, raw: bytes, model_info: TrainedModel) -> ActualModel:
        if model_info.algorithm == ModelAlgorithm.XGBoost:
            booster = xgb.Booster()
            booster.load_model(bytearray(raw))
            return booster

        # TODO implement lightgbm
        raise NotImplementedError()


def add_singleton_model_registry(app: FastAPI):
    app.state.model_registry = ModelRegistry()
