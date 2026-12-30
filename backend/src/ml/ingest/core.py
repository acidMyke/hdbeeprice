import logging
from dataclasses import dataclass
from pathlib import Path

from polars import DataFrame, LazyFrame, read_parquet, scan_parquet
from polars import len as pl_len

from application.core.datafetcher import DataGovClient, OneMapClient
from application.core.pathings import DATA_PROCESSED_DIR, DATA_RAW_DIR
from application.features.ml_data.source import DatasetSpec, IngestSources, SourceSpec
from ml.client import AppServerCallbackClient

logger = logging.getLogger(__name__)


@dataclass
class IngestParameters:
    callback_client: AppServerCallbackClient
    data_gov_client: DataGovClient
    one_map_client: OneMapClient
    need_download: bool | dict[IngestSources, bool] = True
    need_register: bool | dict[IngestSources, bool] = True

    def should_download(self, source: IngestSources) -> bool:
        if isinstance(self.need_download, dict):
            return bool(self.need_download.get(source, True))
        return bool(self.need_download)

    def should_register(self, source: IngestSources) -> bool:
        if isinstance(self.need_register, dict):
            return bool(self.need_register.get(source, True))
        return bool(self.need_register)


@dataclass
class IngestLazyReturn[T: str = IngestSources]:
    source: T


@dataclass
class IngestReturn[T: str = IngestSources](IngestLazyReturn[T]):
    dataframe: DataFrame


def get_path_by_source(source: IngestSources) -> Path:
    return DATA_PROCESSED_DIR / f"{source}.parquet"


def get_lazyframe_by_source(source: IngestSources):
    return scan_parquet(get_path_by_source(source))


def get_dataframe_by_source(source: IngestSources):
    return read_parquet(get_path_by_source(source))


def save_dataframe_as_parquet(
    source: IngestSources,
    someframe: DataFrame | LazyFrame,
) -> Path:
    path = get_path_by_source(source)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(someframe, DataFrame):
        someframe.write_parquet(path, mkdir=True)
    elif isinstance(someframe, LazyFrame):
        someframe.sink_parquet(path, mkdir=True)

    row_count = scan_parquet(path).select(pl_len()).collect().item()
    logger.info("%s: saved %d rows", source, row_count)
    return path


async def ensure_datasets_by_spec(
    param: IngestParameters,
    source: SourceSpec,
    dataset: DatasetSpec | None = None,
) -> Path:
    if dataset is None:
        dataset = source.datasets[0]

    if dataset is None:
        raise ValueError(f"Source {source.id} no datasets")

    if dataset.filename is None:
        raise ValueError(f"Dataset {dataset.id!r} no filename")

    path = DATA_RAW_DIR / dataset.filename
    if param.should_download(source.id) or not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        logger.info("%s: downloading %s", source.id, dataset.filename)
        if source.provider == "data.gov.sg":
            content = await param.data_gov_client.download_dataset(dataset.id)
        elif source.provider == "internal":
            content = await param.callback_client.download_dataset(dataset.id)
        else:
            raise NotImplementedError(f"provider ${source.provider} not implemented")

        path.write_bytes(content)
        logger.info(
            "%s: downloaded %s (%d bytes)", source.id, dataset.filename, len(content)
        )
    else:
        logger.info("%s: using the existing %s", source.id, dataset.filename)
    return path
