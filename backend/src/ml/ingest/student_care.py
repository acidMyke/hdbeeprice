from typing import Literal

import polars as pl
import polars_hash as plh
import polars_st as st

from application.features.ml_data.source import MSF_STUDENT_CARE_SOURCE_SPEC
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    ensure_datasets_by_spec,
    save_dataframe_as_parquet,
)
from ml.ingest.plexp import norm_postal_expr


async def ingest_student_care(
    param: IngestParameters,
) -> IngestReturn[Literal[IngestSources.STUDENT_CARE]]:
    student_care_path = await ensure_datasets_by_spec(
        param, MSF_STUDENT_CARE_SOURCE_SPEC
    )
    raw_df = st.read_file(student_care_path)

    # The stable ID is built from UNIQUE_ID only
    unique_id = raw_df.get_column("UNIQUE_ID")
    if unique_id.has_nulls() or unique_id.n_unique() != raw_df.height:
        raise ValueError("student_care: UNIQUE_ID is missing or repeated on some rows")

    stable_id_expr = plh.concat_str(
        pl.lit("student-care"),
        pl.col("UNIQUE_ID").cast(pl.String),
        separator=":",
    ).uuidhash.uuid5(plh.UUIDNamespace.URL)

    df = raw_df.select(
        stable_id_expr.alias("id"),
        pl.col("OBJECTID").cast(pl.Int64).alias("object_id"),
        pl.col("NAME_OF_STUDENT_CARE_CENTRE").cast(pl.String).alias("name"),
        pl.col("SCC_ADDRESS").cast(pl.String).alias("address"),
        norm_postal_expr("SCC_POSTAL_CODE").alias("postal_code"),
        pl.col("ENROLMENT").cast(pl.Int32).alias("enrolment"),
        st.geom().st.y().alias("latitude"),
        st.geom().st.x().alias("longitude"),
    )

    # Rows without coordinates get null points, not POINT(0 0)
    has_coord = pl.col("longitude").is_not_null() & pl.col("latitude").is_not_null()
    wgs84_point_expr = st.point(pl.concat_arr(["longitude", "latitude"]), srid=4326)
    df = df.with_columns(
        pl.when(has_coord).then(wgs84_point_expr).alias("wgs84_point"),
        pl.when(has_coord).then(wgs84_point_expr.st.to_srid(3414)).alias("svy21_point"),
    )

    save_dataframe_as_parquet(IngestSources.STUDENT_CARE, df)
    return IngestReturn(IngestSources.STUDENT_CARE, df)
