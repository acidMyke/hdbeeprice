from dataclasses import dataclass
from enum import StrEnum
from typing import Literal


class IngestSources(StrEnum):
    HDB_BUILDING = "hdb_building"
    HDB_INFO = "hdb_info"
    HDB_RESALE = "hdb_resale"
    HDB = "hdb"
    MRT_EXIT = "mrt_exit"
    MRT = "mrt"
    HDB_RESALE_CLEAN = "hdb_resale_clean"


@dataclass(frozen=True, slots=True)
class DatasetSpec:
    id: str
    filename: str | None = None


@dataclass(frozen=True, slots=True)
class SourceSpec:
    id: IngestSources
    description: str
    kind: Literal["primary", "derived"]
    provider: Literal["data.gov.sg", "onemap", "derived"]
    format: Literal["csv", "geojson", "parquet"]
    datasets: tuple[DatasetSpec, ...] = ()
    depends_on: tuple[IngestSources, ...] = ()
