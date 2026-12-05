from typing import Literal

import geopandas as gpd
import polars as pl

from application.core.datafetcher import LTA_MRT_EXIT_ID
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    ensure_raw_dataset,
    save_dataframe_as_parquet,
)


async def ingest_mrt_exits(
    param: IngestParameters,
) -> IngestReturn[Literal[IngestSources.MRT_EXIT]]:
    mrt_exits_path = await ensure_raw_dataset(
        param,
        IngestSources.MRT_EXIT,
        LTA_MRT_EXIT_ID,
        "mrt_exits.geojson",
    )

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

    return IngestReturn(source=IngestSources.MRT_EXIT, is_success=True, dataframe=df)
