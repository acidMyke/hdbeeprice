import logging
from typing import Literal

import polars as pl
import polars_hash as plh
import polars_st as st

from application.features.ml_data.source import NPARKS_PARK_SOURCE_SPEC
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    ensure_datasets_by_spec,
    save_dataframe_as_parquet,
)

logger = logging.getLogger(__name__)

N_RESERVE_VALUES = {0: False, 1: True}

# Offshore, so not within reach of any HDB block
ISLANDS = {
    "BETING BRONOK",
    "PULAU SEKUDU",
    "PULAU UBIN AND CHEK JAWA",
    "PULAU UNUM",
    "SISTERS' ISLAND MARINE PARK",
}


async def ingest_park(
    param: IngestParameters,
) -> IngestReturn[Literal[IngestSources.PARK]]:
    park_path = await ensure_datasets_by_spec(param, NPARKS_PARK_SOURCE_SPEC)
    raw_df = st.read_file(park_path)

    n_reserves = set(raw_df.get_column("N_RESERVE").to_list())
    if unknown_values := n_reserves - N_RESERVE_VALUES.keys():
        raise ValueError(f"park: unknown N_RESERVE {unknown_values}")

    # A renamed island would be kept as a park
    if missing_islands := ISLANDS - set(raw_df.get_column("NAME").to_list()):
        logger.warning("park: islands not in the file %s", sorted(missing_islands))

    # The stable ID is built from the name only
    stable_id_expr = plh.concat_str(
        pl.lit("park"),
        pl.col("NAME").str.to_uppercase(),
        separator=":",
    ).uuidhash.uuid5(plh.UUIDNamespace.URL)

    # Rows without a name are kept here, the check below reports them
    is_island_expr = pl.col("NAME").is_in(ISLANDS).fill_null(False)
    df = (
        raw_df.filter(~is_island_expr)
        .select(
            stable_id_expr.alias("id"),
            pl.col("NAME").alias("name"),
            pl.col("N_RESERVE")
            .replace_strict(N_RESERVE_VALUES, return_dtype=pl.Boolean)
            .alias("is_nature_reserve"),
            st.geom().alias("wgs84_geometry"),
            # Some shapes cross themselves, which breaks distances and areas
            st.geom().st.to_srid(3414).st.make_valid().alias("svy21_geometry"),
        )
        .select(
            "id",
            "name",
            "is_nature_reserve",
            st.geom("svy21_geometry").st.area().alias("area_sqm"),
            "wgs84_geometry",
            "svy21_geometry",
        )
    )

    if df.get_column("name").has_nulls() or df.get_column("id").n_unique() != df.height:
        raise ValueError("park: a name is missing or a park is repeated")

    save_dataframe_as_parquet(IngestSources.PARK, df)
    return IngestReturn(IngestSources.PARK, df)
