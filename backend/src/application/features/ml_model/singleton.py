# Adapted based on https://github.com/caprolt/ModelSwitch/blob/main/app/model_loader.py
# and https://github.com/danielmaddaleno/fastapi-ml-serving/blob/main/app/models/registry.py


from asyncio import Lock, TaskGroup, to_thread
from pathlib import Path
from typing import TYPE_CHECKING

import polars as pl
import xgboost as xgb
from obstore import GetResult
from obstore.store import ObjectStore
from sqlmodel import Session

from application.core.pathings import TMP_DIR
from application.features.ml_train.models import ModelReferenceFile, TrainedModel
from application.features.ml_worker.slim_models import ModelAlgorithm

if TYPE_CHECKING:
    from fastapi import FastAPI

# EVERYTHING IS NAME MODEL MDEL....
type ActualModel = xgb.Booster  # TODO add lightgbm later


class ModelRegistry:
    def __init__(self) -> None:
        self.model_info: TrainedModel | None = None
        self.actual_model: ActualModel | None = None
        self.ref_lazyframes: list[pl.LazyFrame] = []
        self._lock = Lock()

    async def load(
        self, session: Session, store: ObjectStore, model_info: TrainedModel
    ):
        async with TaskGroup() as tg:
            model_task = tg.create_task(self._load_model(store, model_info))
            rf_tasks = [
                tg.create_task(self._load_ref_file(store, rf))
                for rf in model_info.ref_files
            ]

        self.actual_model = model_task.result()
        self.ref_lazyframes = [t.result() for t in rf_tasks]

    async def _load_model(self, store: ObjectStore, model_info: TrainedModel):
        local_model_path = TMP_DIR / model_info.artifect.key.replace("/", "-")

        if not local_model_path.is_file():
            resp = await store.get_async(model_info.artifect.key)
            await self._stream_to_disk(resp, local_model_path)

        return await to_thread(self._load_from_disk, local_model_path, model_info)

    async def _load_ref_file(self, store: ObjectStore, ref_file: ModelReferenceFile):
        local_parquet_path = TMP_DIR / ref_file.artifect.key.replace("/", "-")
        if not local_parquet_path.is_file():
            resp = await store.get_async(ref_file.artifect.key)
            await self._stream_to_disk(resp, local_parquet_path)

        return pl.scan_parquet(local_parquet_path)

    def _load_from_disk(self, path: Path, model_info: TrainedModel) -> ActualModel:
        if model_info.algorithm == ModelAlgorithm.XGBoost:
            booster = xgb.Booster()
            booster.load_model(path)
            return booster

        # TODO implement lightgbm
        raise NotImplementedError()

    async def _stream_to_disk(self, resp: GetResult, local_path: Path) -> None:
        tmp_path = local_path.with_suffix(f"{local_path.suffix}.tmp")
        try:
            with tmp_path.open("wb") as f:
                async for chunk in resp:
                    f.write(chunk)
            tmp_path.replace(local_path)
        except Exception:
            tmp_path.unlink(missing_ok=True)
            raise


def add_singleton_model_registry(app: FastAPI):
    app.state.model_registry = ModelRegistry()
