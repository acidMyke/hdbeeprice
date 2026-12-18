from typing import Literal

import polars as pl

from application.features.ml_data.source import POI_SOURCE_SPEC
from ml.ingest.core import (
    IngestLazyReturn,
    IngestParameters,
    IngestSources,
    ensure_datasets_by_spec,
    save_dataframe_as_parquet,
)


async def ingest_poi(
    param: IngestParameters,
) -> IngestLazyReturn[Literal[IngestSources.POI]]:
    poi_path = await ensure_datasets_by_spec(param, POI_SOURCE_SPEC)

    poi_df = pl.read_json(
        poi_path,
        schema_overrides={
            "category": pl.String,
            "name": pl.String,
            "latitude": pl.Float64,
            "longitude": pl.Float64,
        },
    )

    save_dataframe_as_parquet(IngestSources.POI, poi_df)
    return IngestLazyReturn(IngestSources.POI)
