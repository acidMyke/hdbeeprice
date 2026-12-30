import asyncio
import json
import logging
from typing import Literal

import polars as pl
import polars_hash as plh
import polars_st as st

from application.core.datafetcher import OneMapClient
from application.core.pathings import DATA_RAW_DIR
from application.features.ml_data.source import HDB_SOURCE_SPEC
from ml.ingest.core import (
    IngestLazyReturn,
    IngestParameters,
    IngestReturn,
    IngestSources,
    save_dataframe_as_parquet,
)
from ml.ingest.plexp import norm_block, norm_street

logger = logging.getLogger(__name__)

HDB_BLOCK_CACHE_FILE = DATA_RAW_DIR / "hdb_blocks.json"

# Town names come from the resales, these towns are too new to have any
TOWNS_WITHOUT_RESALE_DF = pl.DataFrame(
    {"bldg_contract_town": ["TG"], "town": ["TENGAH"]}
)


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

    if param.should_download(HDB_SOURCE_SPEC.id):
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

        logger.info(
            "%s: found %d of %d missing blocks on OneMap",
            HDB_SOURCE_SPEC.id,
            sum(result is not None for result in fetched),
            len(missing_targets),
        )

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


def _is_name_match_expr(street_col: str, st_cod_col: str) -> pl.Expr:
    words = pl.lit(" ") + pl.col(street_col)
    word_start = pl.lit(" ") + pl.col(st_cod_col).str.slice(0, 2)
    return words.str.contains(word_start, literal=True)


def _score_street_codes(
    street_blocks_df: pl.DataFrame, codes_df: pl.DataFrame
) -> pl.DataFrame:
    streets_df = (
        street_blocks_df.filter(
            (pl.col("street_norm") != "") & (pl.col("block_norm") != "")
        )
        .select("street_norm", "block_norm")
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

    return candidates.with_columns(
        (pl.col("street_block_count") - pl.col("st_cod_block_count"))
        .abs()
        .alias("_count_diff"),
        _is_name_match_expr("street_norm", "st_cod").alias("is_name_match"),
    )


async def ingest_hdb(
    param: IngestParameters,
    resale_res: IngestReturn[Literal[IngestSources.HDB_RESALE]],
    info_res: IngestReturn[Literal[IngestSources.HDB_INFO]],
    building_res: IngestReturn[Literal[IngestSources.HDB_BUILDING]],
) -> IngestLazyReturn[Literal[IngestSources.HDB]]:
    current_blocks_df = info_res.dataframe.select("street_norm", "block_norm")
    normed_steet_blocks = pl.concat(
        [
            current_blocks_df,
            resale_res.dataframe.select("street_norm", "block_norm"),
        ]
    ).unique()

    st_cod_blocks = building_res.dataframe.select("st_cod", "block_norm")

    codes_df = (
        st_cod_blocks.filter((pl.col("st_cod") != "") & (pl.col("block_norm") != ""))
        .select("st_cod", "block_norm")
        .unique()
    )

    # Demolished blocks are only in the resales and may or may not be in the
    # building data, so score with and without them and keep the better score
    scored_candidates = pl.concat(
        [
            _score_street_codes(normed_steet_blocks, codes_df),
            _score_street_codes(current_blocks_df, codes_df),
        ]
    )

    # Find the highest scores
    ranked_candidates = scored_candidates.sort(
        [
            "street_norm",
            "jaccard_score",
            "is_name_match",
            "shared_block_count",
            "_count_diff",
            "st_cod",
        ],
        descending=[False, True, True, True, False, False],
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

    # A st_cod belongs to one street only, the other streets are geocoded instead
    verified_street_map_df = (
        street_map_df.filter(pl.col("is_verified") & pl.col("st_cod").is_not_null())
        .sort(
            ["st_cod", "is_name_match", "jaccard_score", "street_norm"],
            descending=[False, True, True, False],
        )
        .unique(subset=["st_cod"], keep="first", maintain_order=True)
        .select("street_norm", "st_cod")
    )

    # Blocks on an unmatched street, or not in the building data
    unverified_blocks_df = (
        normed_steet_blocks.join(verified_street_map_df, on="street_norm", how="left")
        .join(codes_df, on=["st_cod", "block_norm"], how="anti")
        .filter((pl.col("street_norm") != "") & (pl.col("block_norm") != ""))
        .select("block_norm", "street_norm")
        .unique()
    )

    onemap_df = await _geocode_unverified_blocks(param, unverified_blocks_df)

    town_code_to_town_df = (
        info_res.dataframe.join(resale_res.dataframe, on=["block_norm", "street_norm"])
        .select("bldg_contract_town", "town")
        .unique()
    )
    town_code_to_town_df = pl.concat(
        [
            town_code_to_town_df,
            TOWNS_WITHOUT_RESALE_DF.join(
                town_code_to_town_df, on="bldg_contract_town", how="anti"
            ),
        ]
    )

    known_leases_df = resale_res.dataframe.group_by(["block_norm", "street_norm"]).agg(
        pl.col("lease_commence_date").mode().first().alias("lease_commence_year")
    )

    lease_offset_expr = pl.col("lease_commence_year") - pl.col("year_completed")
    lease_offset_df = info_res.dataframe.join(
        known_leases_df, on=["block_norm", "street_norm"]
    ).with_columns(lease_offset_expr.alias("lease_offset"))
    estimated_offset_cols = ["bldg_contract_town", "year_completed"]
    estimated_offset_by_town_df = lease_offset_df.group_by(estimated_offset_cols).agg(
        pl.col("lease_offset")
        .median()
        .cast(pl.Int32)
        .alias("_estimated_lease_offset_by_town")
    )

    hdb_with_coord_df = (
        normed_steet_blocks.join(
            info_res.dataframe, on=["block_norm", "street_norm"], how="left"
        )
        .join(town_code_to_town_df, on="bldg_contract_town")
        .join(known_leases_df, on=["block_norm", "street_norm"], how="left")
        .join(estimated_offset_by_town_df, on=estimated_offset_cols, how="left")
        .join(verified_street_map_df, on="street_norm", how="left")
        .join(building_res.dataframe, on=["block_norm", "st_cod"], how="left")
        .join(onemap_df, on=["block_norm", "street_norm"], how="left")
        .with_columns(
            pl.coalesce("latitude", "latitude_onemap").alias("latitude"),
            pl.coalesce("longitude", "longitude_onemap").alias("longitude"),
            pl.coalesce("postal_code", "postal_code_onemap").alias("postal_code"),
            (
                pl.when(
                    pl.col("latitude").is_null()
                    & pl.col("latitude_onemap").is_not_null()
                )
                .then(pl.lit("onemap"))
                .otherwise(pl.lit("hdb_existing_building"))
            ).alias("geocode_source"),
            (
                pl.coalesce(
                    pl.col("lease_commence_year"),
                    pl.col("year_completed")
                    + pl.col("_estimated_lease_offset_by_town").fill_null(1),
                )
            ).alias("lease_commence_year"),
        )
        .drop(
            "latitude_onemap",
            "longitude_onemap",
            "postal_code_onemap",
            "_estimated_lease_offset_by_town",
        )
    )

    # Create a stable ID
    key_cols_expr = plh.concat_str(
        pl.lit("hdb-building"),
        pl.col("block_norm").fill_null(""),
        pl.col("street_norm").fill_null(""),
        separator=":",
    )
    stable_id_expr = key_cols_expr.uuidhash.uuid5(plh.UUIDNamespace.URL)
    hdb_df = hdb_with_coord_df.with_columns(stable_id_expr.alias("id"))

    # Blocks that could not be geocoded get null points, not POINT(0 0)
    has_coord = pl.col("longitude").is_not_null() & pl.col("latitude").is_not_null()
    wgs84_point_expr = st.point(pl.concat_arr(["longitude", "latitude"]), srid=4326)
    hdb_df = hdb_df.with_columns(
        pl.when(has_coord).then(wgs84_point_expr).alias("wgs84_point"),
        pl.when(has_coord).then(wgs84_point_expr.st.to_srid(3414)).alias("svy21_point"),
    )

    # TODO: Stream these hdb data to Main app server
    save_dataframe_as_parquet(IngestSources.HDB, hdb_df)
    return IngestLazyReturn(IngestSources.HDB)
