from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from pathlib import Path
from typing import Any

from polars import DataFrame
from pydantic import AwareDatetime
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field

from application.core.datafetcher import DataGovClient, OneMapClient
from application.core.models import MlIdMixin, MlTimestampMixin
from application.core.pathings import DATA_PROCESSED_DIR, DATA_RAW_DIR
from ml.client import AppServerCallbackClient


class RawRecordMixin(MlIdMixin, MlTimestampMixin):
    source: str = Field(max_length=64, index=True)
    source_dataset_id: str = Field(max_length=64, index=True)
    row_checksum: str = Field(max_length=64, index=True)
    source_updated_at: AwareDatetime | None = Field(default=None)
    ingested_at: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: dict[str, Any] = Field(sa_type=JSONB, nullable=False)


class IngestSources(StrEnum):
    HDB_BUILDING = "hdb_building"
    HDB_INFO = "hdb_info"
    HDB_RESALE = "hdb_resale"
    HDB = "hdb"
    MRT_EXIT = "mrt_exit"
    MRT = "mrt"
    CLEANED_HDB_RESALE = "cleaned_hdb_resale"


@dataclass
class IngestParameters:
    callback_client: AppServerCallbackClient
    data_gov_client: DataGovClient
    one_map_client: OneMapClient
    need_download: bool | dict[IngestSources, bool] = True

    def should_download(self, source: IngestSources) -> bool:
        if isinstance(self.need_download, dict):
            return bool(self.need_download.get(source, True))
        return bool(self.need_download)


@dataclass
class IngestReturn[T: str = IngestSources]:
    source: T
    dataframe: DataFrame
    is_success: bool = False


def save_dataframe_as_parquet(source: IngestSources, dataframe: DataFrame) -> Path:
    path = DATA_PROCESSED_DIR / f"{source}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    dataframe.write_parquet(path)
    return path


async def ensure_raw_dataset(
    param: IngestParameters,
    source: IngestSources,
    dataset_id: str,
    filename: str,
) -> Path:
    path = DATA_RAW_DIR / filename
    if param.should_download(source) or not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(await param.data_gov_client.download_dataset(dataset_id))
    return path
