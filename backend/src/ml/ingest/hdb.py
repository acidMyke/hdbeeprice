import asyncio
import json
from typing import Literal
from uuid import NAMESPACE_URL, uuid5

import polars as pl
from backend.src.ml.ingest.plexp import norm_block, norm_street

from application.core.datafetcher import OneMapClient
from application.core.pathings import DATA_RAW_DIR
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    save_dataframe_as_parquet,
)

HDB_BLOCK_CACHE_FILE = DATA_RAW_DIR / "hdb_blocks.json"


def _block_street(block: str, street: str) -> str:
    return f"{block} {street}"


def _read_block_cache() -> dict[str, dict]:
    if not HDB_BLOCK_CACHE_FILE.exists():
        return {}

    try:
        cache = json.loads(HDB_BLOCK_CACHE_FILE.read_text())
    except json.JSONDecodeError, OSError:
        return {}

    if not isinstance(cache, dict):
        return {}

    return {str(key): value for key, value in cache.items() if isinstance(value, dict)}


def _write_block_cache(cache: dict[str, dict]) -> None:
    HDB_BLOCK_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    HDB_BLOCK_CACHE_FILE.write_text(json.dumps(cache))


async def fetch_block_det(one_map_client: OneMapClient, block: str, street: str):
    search_val = _block_street(block, street)
    try:
        resp = await one_map_client.elastic_search(
            search_val=search_val, return_geom="Y", get_addr_details="Y", page_num=1
        )
    except Exception:
        return None

    for item in resp.results:
        if (
            not item.LATITUDE
            or not item.LONGITUDE
            or not item.BLK_NO
            or not item.ROAD_NAME
        ):
            continue

        is_exact_match = (
            item.BLK_NO is not None
            and norm_block(item.BLK_NO) == block
            and item.ROAD_NAME is not None
            and norm_street(item.ROAD_NAME) == street
        )
        is_address_match = norm_street(item.SEARCHVAL).startswith(f"{search_val} ")

        if is_exact_match or is_address_match:
            return {
                "block": block,
                "street": street,
                "latitude": float(item.LATITUDE),
                "longitude": float(item.LONGITUDE),
                "postal_code": item.POSTAL,
            }

    return {"block": block, "street": street}


async def _geocode_unverified_blocks(
    param: IngestParameters, blocks_df: pl.DataFrame
) -> pl.DataFrame:
    cache = _read_block_cache()
    targets = [(str(block), str(street)) for block, street in blocks_df.iter_rows()]

    missing_targets = [
        (block, street)
        for block, street in targets
        if _block_street(block, street) not in cache
    ]

    fetched = await asyncio.gather(
        *[
            fetch_block_det(param.one_map_client, block, street)
            for block, street in missing_targets
        ]
    )

    for (block, street), result in zip(missing_targets, fetched):
        if result is not None:
            cache[_block_street(block, street)] = result

    _write_block_cache(cache)

    rows = [
        cache[_block_street(block, street)]
        for block, street in targets
        if _block_street(block, street) in cache
    ]

    return pl.DataFrame(
        {
            "block_norm": [row["block"] for row in rows],
            "street_norm": [row["street"] for row in rows],
            "latitude_onemap": [row.get("latitude") for row in rows],
            "longitude_onemap": [row.get("longitude") for row in rows],
            "postal_code_onemap": [row.get("postal_code") for row in rows],
        },
        schema_overrides={
            "block_norm": pl.String,
            "street_norm": pl.String,
            "latitude_onemap": pl.Float64,
            "longitude_onemap": pl.Float64,
            "postal_code_onemap": pl.String,
        },
    )


async def ingest_hdb(
    param: IngestParameters,
    resale_res: IngestReturn[Literal[IngestSources.HDB_RESALE]],
    info_res: IngestReturn[Literal[IngestSources.HDB_INFO]],
    building_res: IngestReturn[Literal[IngestSources.HDB_BUILDING]],
) -> IngestReturn[Literal[IngestSources.HDB]]:
    normed_steet_blocks = pl.concat(
        [
            info_res.dataframe.select("street_norm", "block_norm"),
            resale_res.dataframe.select("street_norm", "block_norm"),
        ]
    ).unique()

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

    unverified_blocks_df = (
        normed_steet_blocks.join(
            verified_street_map_df.select("street_norm"), on="street_norm", how="anti"
        )
        .filter((pl.col("street_norm") != "") & (pl.col("block_norm") != ""))
        .select("block_norm", "street_norm")
        .unique()
    )

    onemap_df = await _geocode_unverified_blocks(param, unverified_blocks_df)

    hdb_with_coord_df = (
        normed_steet_blocks.join(
            info_res.dataframe, on=["block_norm", "street_norm"], how="left"
        )
        .join(verified_street_map_df, on="street_norm", how="left")
        .join(building_res.dataframe, on=["block_norm", "st_cod"], how="left")
        .join(onemap_df, on=["block_norm", "street_norm"], how="left")
        .with_columns(
            pl.coalesce("latitude", "latitude_onemap").alias("latitude"),
            pl.coalesce("longitude", "longitude_onemap").alias("longitude"),
            pl.coalesce("postal_code", "postal_code_onemap").alias("postal_code"),
            pl.when(
                pl.col("latitude").is_null() & pl.col("latitude_onemap").is_not_null()
            )
            .then(pl.lit("onemap"))
            .otherwise(pl.lit("hdb_existing_building"))
            .alias("geocode_source"),
        )
        .drop("latitude_onemap", "longitude_onemap", "postal_code_onemap")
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
    save_dataframe_as_parquet(IngestSources.HDB, hdb)

    return IngestReturn(
        source=IngestSources.HDB,
        is_success=True,
        dataframe=hdb,
    )
