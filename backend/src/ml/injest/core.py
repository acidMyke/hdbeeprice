from dataclasses import dataclass
from datetime import UTC, datetime

from polars import DataFrame
from pydantic import AwareDatetime
from sqlmodel import Field

from application.core.datafetcher import DataGovClient, OneMapClient
from application.core.models import JsonDict, MlIdMixin, MlTimestampMixin
from ml.client import AppServerCallbackClient


class RawRecordMixin(MlIdMixin, MlTimestampMixin):
    source: str = Field(max_length=64, index=True)
    source_dataset_id: str = Field(max_length=64, index=True)
    row_checksum: str = Field(max_length=64, index=True)
    source_updated_at: AwareDatetime | None = Field(default=None)
    ingested_at: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))
    payload: JsonDict


@dataclass
class IngestParameters:
    callback_client: AppServerCallbackClient
    data_gov_client: DataGovClient
    one_map_client: OneMapClient
    need_download: bool = False


@dataclass
class IngestReturn:
    source: str
    dataframe: DataFrame
    is_success: bool = False
