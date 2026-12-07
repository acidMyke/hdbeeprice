from typing import Literal

import polars as pl
import polars_st as st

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

    is_invalid_geom_expr = st.geom().is_not_null() & st.geom().st.is_empty().not_()

    df = (
        st.read_file(mrt_exits_path)
        .filter(is_invalid_geom_expr)
        .select(
            pl.col("OBJECTID").cast(pl.String).fill_null("").alias("source_key"),
            pl.col("STATION_NA").cast(pl.String).fill_null("").alias("station"),
            pl.col("EXIT_CODE").cast(pl.String).fill_null("").alias("exit_code"),
            st.geom().st.x().alias("longitude"),
            st.geom().st.y().alias("latitude"),
        )
    )

    # TODO: Stream these mrt exits to Main app server
    save_dataframe_as_parquet(IngestSources.MRT_EXIT, df)
    return IngestReturn(IngestSources.MRT_EXIT, df)
