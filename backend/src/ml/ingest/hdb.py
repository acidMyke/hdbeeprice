from uuid import NAMESPACE_URL, uuid5

import polars as pl

from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    save_dataframe_as_parquet,
)
from ml.ingest.hdb_existing_bldg import ingest_hdb_existing_building
from ml.ingest.hdb_info import ingest_hdb_info
from ml.ingest.hdb_resale import ingest_hdb_resale


async def ingest_hdb(
    param: IngestParameters,
) -> list[IngestReturn]:

    resale_res = await ingest_hdb_resale(param)
    info_res = await ingest_hdb_info(param)

    normed_steet_blocks = pl.concat(
        [
            info_res.dataframe.select("street_norm", "block_norm"),
            resale_res.dataframe.select("street_norm", "block_norm"),
        ]
    ).unique()

    building_res = await ingest_hdb_existing_building(param)
    st_cod_blocks = building_res.dataframe.select("st_cod", "block_norm")

    streets_df = (
        normed_steet_blocks.filter(
            (pl.col("street_norm") != "") & (pl.col("block_norm") != "")
        )
        .select("street_norm", "block_norm")
        .unique()
    )

    codes_df = (
        st_cod_blocks.filter((pl.col("st_cod") != "") & (pl.col("block_norm") != ""))
        .select("st_cod", "block_norm")
        .unique()
    )

    # Start of Jaccard ilarity matching
    matched_blocks = streets_df.join(codes_df, on="block_norm", how="inner")

    # shared_block_count = |A ∩ B|
    intersections = matched_blocks.group_by(["street_norm", "st_cod"]).agg(
        pl.len().alias("shared_block_count")
    )

    # street_block_count = |A|
    street_counts = streets_df.group_by("street_norm").agg(
        pl.len().alias("street_block_count")
    )
    with_street_totals = intersections.join(street_counts, on="street_norm")

    # st_cod_block_count = |B|
    code_counts = codes_df.group_by("st_cod").agg(pl.len().alias("st_cod_block_count"))
    with_all_totals = with_street_totals.join(code_counts, on="st_cod")

    # |A ∪ B|           = |A|                + |B|                - |A ∩ B|
    # union_block_count = street_block_count + st_cod_block_count - shared_block_count
    with_union = with_all_totals.with_columns(
        (
            pl.col("street_block_count")
            + pl.col("st_cod_block_count")
            - pl.col("shared_block_count")
        ).alias("union_block_count")
    )

    # jaccard_score = |A ∩ B|            / |A ∪ B|
    #               = shared_block_count / union_block_count
    candidates = with_union.with_columns(
        (pl.col("shared_block_count") / pl.col("union_block_count")).alias(
            "jaccard_score"
        )
    )

    # Find the highest scores
    with_count_diff = candidates.with_columns(
        (pl.col("street_block_count") - pl.col("st_cod_block_count"))
        .abs()
        .alias("_count_diff")
    )

    ranked_candidates = with_count_diff.sort(
        [
            "street_norm",
            "jaccard_score",
            "shared_block_count",
            "_count_diff",
            "st_cod",
        ],
        descending=[False, True, True, False, False],
    ).drop("_count_diff")

    street_map_df = (
        ranked_candidates.group_by("street_norm", maintain_order=True)
        .first()
        .with_columns(
            pl.lit("auto_block_set").alias("mapping_source"),
            (pl.col("jaccard_score") >= 0.8).alias("is_verified"),
        )
    )

    # There is still more by the way
    # FUCK MY LIFE, I WANNA SLEEP, its 3am already
    # Note to future self:
    # street_map_df serves as a junction table to related those part of
    # normed_steet_blocks to existingBuilding.geojson with the lat lng

    verified_street_map_df = street_map_df.filter(
        pl.col("is_verified") & pl.col("st_cod").is_not_null()
    ).select(pl.col("street_norm"), pl.col("st_cod"))

    hdb_with_coord_df = (
        normed_steet_blocks.join(
            info_res.dataframe, on=["block_norm", "street_norm"], how="left"
        )
        .join(verified_street_map_df, on="street_norm", how="left")
        .join(building_res.dataframe, on=["block_norm", "st_cod"], how="left")
        .with_columns(pl.lit("hdb_existing_building").alias("geocode_source"))
    )

    # Create a stable ID
    hdb = hdb_with_coord_df.with_columns(
        pl.concat_str(
            [
                pl.lit("hdb-building:"),
                pl.col("block_norm"),
                pl.lit(":"),
                pl.col("street_norm"),
            ]
        )
        .map_batches(
            lambda s: pl.Series(
                [str(uuid5(NAMESPACE_URL, value)) for value in s],
                dtype=pl.String,
            ),
            return_dtype=pl.String,
        )
        .alias("id")
    )

    # TODO: Stream these hdb data to Main app server
    save_dataframe_as_parquet(IngestSources.HDB_GEOCODE, hdb)

    return [
        resale_res,
        info_res,
        building_res,
        IngestReturn(source=IngestSources.HDB_GEOCODE, is_success=True, dataframe=hdb),
    ]
