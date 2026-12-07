from typing import Literal

import polars as pl
import polars_st as st

from application.features.ml_data.source import HDB_EXISTING_BUILDING_SOURCE_SPEC
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    ensure_datasets_by_spec,
    save_dataframe_as_parquet,
)
from ml.ingest.plexp import norm_block_expr, norm_postal_expr


async def ingest_hdb_existing_building(
    param: IngestParameters,
) -> IngestReturn[Literal[IngestSources.HDB_BUILDING]]:
    hdb_existing_building_path = await ensure_datasets_by_spec(
        param,
        HDB_EXISTING_BUILDING_SOURCE_SPEC,
    )

    stcod_expr = pl.col("ST_COD").cast(pl.String).str.strip_chars().str.to_uppercase()
    bldg_df = (
        st.read_file(hdb_existing_building_path)
        .with_columns(
            pl.col("BLK_NO", "POSTAL_COD").cast(pl.String),
            centroids=st.geom().st.centroid(),
        )
        .select(
            stcod_expr.alias("st_cod"),
            norm_block_expr("BLK_NO").alias("block_norm"),
            norm_postal_expr("POSTAL_COD").alias("postal_code"),
            pl.col("ENTITYID").cast(pl.Int64).alias("entity_id"),
            st.geom("centroids").st.y().alias("latitude"),
            st.geom("centroids").st.x().alias("longitude"),
        )
        .unique(subset=["block_norm", "st_cod"], keep="first")
    )

    # TODO: Stream these building data to Main app server
    save_dataframe_as_parquet(IngestSources.HDB_BUILDING, bldg_df)
    return IngestReturn(IngestSources.HDB_BUILDING, bldg_df)
