from typing import Literal

import polars as pl
import polars_hash as plh
import polars_st as st

from application.features.ml_data.source import NEA_HAWKER_CENTRE_SOURCE_SPEC
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    ensure_datasets_by_spec,
    save_dataframe_as_parquet,
)
from ml.ingest.plexp import norm_postal_expr

STATUSES = {
    "Existing": "existing",
    "Existing (new)": "existing",
    "Existing (replacement)": "existing",
    "Interim Centre": "existing",
    "Under Construction": "under_construction",
}


async def ingest_hawker_centre(
    param: IngestParameters,
) -> IngestReturn[Literal[IngestSources.HAWKER_CENTRE]]:
    hawker_centre_path = await ensure_datasets_by_spec(
        param, NEA_HAWKER_CENTRE_SOURCE_SPEC
    )
    raw_df = st.read_file(hawker_centre_path)

    statuses = set(raw_df.get_column("STATUS").to_list())
    if unknown_statuses := statuses - STATUSES.keys():
        raise ValueError(f"hawker_centre: unknown STATUS {unknown_statuses}")

    # The stable ID is built from the name and the postal code
    stable_id_expr = plh.concat_str(
        pl.lit("hawker-centre"),
        pl.col("NAME").str.to_uppercase(),
        norm_postal_expr("ADDRESSPOSTALCODE").fill_null(""),
        separator=":",
    ).uuidhash.uuid5(plh.UUIDNamespace.URL)

    df = raw_df.select(
        stable_id_expr.alias("id"),
        pl.col("NAME").alias("name"),
        pl.col("STATUS")
        .replace_strict(STATUSES, return_dtype=pl.String)
        .alias("status"),
        # "1965", "1969-01-01" or "Pre-War", the expected year if not built yet
        pl.col("EST_ORIGINAL_COMPLETION_DATE")
        .cast(pl.String)
        .str.extract(r"\b(\d{4})\b", 1)
        .cast(pl.Int32)
        .alias("opened_year"),
        pl.col("HUP_COMPLETION_DATE")
        .cast(pl.String)
        .str.to_date("%d/%m/%Y", strict=False)
        .alias("upgraded_date"),
        pl.col("NUMBER_OF_COOKED_FOOD_STALLS")
        .cast(pl.Int32)
        .alias("cooked_food_stalls"),
        pl.col("ADDRESS_MYENV").alias("address"),
        norm_postal_expr("ADDRESSPOSTALCODE").alias("postal_code"),
        st.geom().st.y().alias("latitude"),
        st.geom().st.x().alias("longitude"),
    )

    if df.get_column("name").has_nulls() or df.get_column("id").n_unique() != df.height:
        raise ValueError("hawker_centre: a name is missing or a centre is repeated")

    # Rows without coordinates get null points, not POINT(0 0)
    has_coord = pl.col("longitude").is_not_null() & pl.col("latitude").is_not_null()
    wgs84_point_expr = st.point(pl.concat_arr(["longitude", "latitude"]), srid=4326)
    df = df.with_columns(
        pl.when(has_coord).then(wgs84_point_expr).alias("wgs84_point"),
        pl.when(has_coord).then(wgs84_point_expr.st.to_srid(3414)).alias("svy21_point"),
    )

    save_dataframe_as_parquet(IngestSources.HAWKER_CENTRE, df)
    return IngestReturn(IngestSources.HAWKER_CENTRE, df)
