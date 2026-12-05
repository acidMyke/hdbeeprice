from typing import Literal

import geopandas as gpd
import polars as pl

from application.features.ml_data.source import LTA_MRT_EXIT_SOURCE_SPEC
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    ensure_datasets_by_spec,
    save_dataframe_as_parquet,
)


async def ingest_mrt_exits(
    param: IngestParameters,
) -> IngestReturn[Literal[IngestSources.MRT_EXIT]]:
    mrt_exits_path = await ensure_datasets_by_spec(param, LTA_MRT_EXIT_SOURCE_SPEC)

    gdf = gpd.read_file(mrt_exits_path)
    gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty]
    df = pl.DataFrame(
        {
            "source_key": gdf["OBJECTID"].fillna("").astype(str).tolist(),
            "station": gdf["STATION_NA"].fillna("").astype(str).tolist(),
            "exit_code": gdf["EXIT_CODE"].fillna("").astype(str).tolist(),
            "longitude": gdf.geometry.x.tolist(),
            "latitude": gdf.geometry.y.tolist(),
        }
    )

    # TODO: Stream these mrt exits to Main app server
    save_dataframe_as_parquet(IngestSources.MRT_EXIT, df)
    return IngestReturn(IngestSources.MRT_EXIT, df)
