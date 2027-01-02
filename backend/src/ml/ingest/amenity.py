import logging
from typing import Literal

import polars as pl

from application.features.ml_data.source import (
    MOE_SCHOOL_DIRECTORY_ID,
    MSF_STUDENT_CARE_ID,
    NEA_HAWKER_CENTRE_ID,
)
from ml.ingest.core import (
    IngestLazyReturn,
    IngestParameters,
    IngestReturn,
    IngestSources,
    save_dataframe_as_parquet,
)

logger = logging.getLogger(__name__)


async def ingest_amenity(
    param: IngestParameters,
    hawker_centre_res: IngestReturn[Literal[IngestSources.HAWKER_CENTRE]],
    student_care_res: IngestReturn[Literal[IngestSources.STUDENT_CARE]],
    school_res: IngestReturn[Literal[IngestSources.SCHOOL]],
) -> IngestLazyReturn[Literal[IngestSources.AMENITY]]:
    school_postal_codes = (
        school_res.dataframe.get_column("postal_code").drop_nulls().unique().to_list()
    )

    all_df = pl.concat(
        [
            hawker_centre_res.dataframe.with_columns(
                pl.lit("hawker_centre").alias("type"),
                pl.lit(NEA_HAWKER_CENTRE_ID).alias("source_dataset_id"),
            ),
            student_care_res.dataframe.with_columns(
                pl.lit("student_care").alias("type"),
                pl.when(pl.col("postal_code").is_in(school_postal_codes))
                .then(pl.lit("school_based"))
                .otherwise(pl.lit("community_based"))
                .alias("subtype"),
                pl.lit("existing").alias("status"),
                pl.lit(MSF_STUDENT_CARE_ID).alias("source_dataset_id"),
            ),
            school_res.dataframe.with_columns(
                pl.lit("school").alias("type"),
                pl.lit("existing").alias("status"),
                pl.lit(MOE_SCHOOL_DIRECTORY_ID).alias("source_dataset_id"),
            ),
        ],
        how="diagonal",
    ).select(
        "id",
        "type",
        "subtype",
        "name",
        "status",
        "opened_year",
        "address",
        "postal_code",
        "latitude",
        "longitude",
        "source_dataset_id",
        "wgs84_point",
        "svy21_point",
    )

    has_coord = pl.col("latitude").is_not_null() & pl.col("longitude").is_not_null()
    counts_df = all_df.group_by("type", maintain_order=True).agg(
        has_coord.sum().alias("placed"), pl.len().alias("total")
    )
    for amenity_type, placed, total in counts_df.iter_rows():
        logger.info(
            "%s: %d of %d %s rows, %d left out without coordinates",
            IngestSources.AMENITY,
            placed,
            total,
            amenity_type,
            total - placed,
        )

    amenity_df = all_df.filter(has_coord)
    amenity_id = amenity_df.get_column("id")
    if amenity_id.has_nulls() or amenity_id.n_unique() != amenity_df.height:
        raise ValueError("amenity: an id is missing or repeated")

    save_dataframe_as_parquet(IngestSources.AMENITY, amenity_df)
    return IngestLazyReturn(IngestSources.AMENITY)
