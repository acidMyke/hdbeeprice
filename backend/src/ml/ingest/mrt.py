import asyncio
import json
import logging
import re
from typing import Literal, cast

import polars as pl
import polars_st as st

from application.core.datafetcher import OneMapClient
from application.core.pathings import DATA_RAW_DIR
from application.features.ml_data.source import MRT_SOURCE_SPEC
from ml.ingest.core import (
    IngestLazyReturn,
    IngestParameters,
    IngestReturn,
    IngestSources,
    save_dataframe_as_parquet,
)
from ml.ingest.plexp import station_code_to_line_code, station_name_to_type

logger = logging.getLogger(__name__)

# MARINE PARADE MRT STATION (TE26) extract TE26
STATION_CODE_PATTERN = re.compile(
    r"\(([A-Z]{2}\d*[A-Z]?(?:\s*/\s*[A-Z]{2}\d*[A-Z]?)*)\)"
)

MRT_STATION_CACHE_FILE = DATA_RAW_DIR / "mrt_stations.json"


def _read_station_cache() -> dict[str, dict]:
    if not MRT_STATION_CACHE_FILE.exists():
        return {}

    try:
        cache = json.loads(MRT_STATION_CACHE_FILE.read_text())
    except json.JSONDecodeError, OSError:
        return {}

    if not isinstance(cache, dict):
        return {}

    return {
        str(name): value for name, value in cache.items() if isinstance(value, dict)
    }


def _write_station_cache(cache: dict[str, dict]) -> None:
    MRT_STATION_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    MRT_STATION_CACHE_FILE.write_text(json.dumps(cache))


async def fetch_station_det(
    one_map_client: OneMapClient, station_name: str
) -> dict | None:
    """Fetch station details from OneMap; returns ``None`` on failure."""
    base_clean = station_name.strip().upper()
    try:
        resp = await one_map_client.elastic_search(
            search_val=station_name, return_geom="Y", get_addr_details="Y", page_num=1
        )
        codes: list[str] = []
        lats: list[float] = []
        longs: list[float] = []

        for item in resp.results:
            search_val = item.SEARCHVAL
            contains_mrt = "MRT STATION" in search_val
            contains_lrt = "LRT STATION" in search_val

            if search_val.upper().startswith(base_clean) and (
                contains_mrt or contains_lrt
            ):
                matches = STATION_CODE_PATTERN.findall(search_val)
                for match in matches:
                    for code in match.split("/"):
                        c = code.strip()
                        if c and c not in codes and item.LATITUDE and item.LONGITUDE:
                            codes.append(c)
                            lats.append(float(item.LATITUDE))
                            longs.append(float(item.LONGITUDE))

        return {
            "station": station_name,
            "station_codes": codes,
            "station_lats": lats,
            "station_longs": longs,
        }
    except Exception:
        return None


MRT_STAGE_BASELINE_DATE = pl.date(2015, 1, 1)


async def ingest_mrt(
    param: IngestParameters,
    mrt_exit_res: IngestReturn[Literal[IngestSources.MRT_EXIT]],
    mrt_stage_res: IngestReturn[Literal[IngestSources.MRT_STAGE]],
) -> IngestLazyReturn[Literal[IngestSources.MRT]]:
    one_map_client = param.one_map_client
    stage_df = mrt_stage_res.dataframe

    exit_stn_names = cast(
        list[str],
        mrt_exit_res.dataframe.get_column("station").drop_nulls().unique().to_list(),
    )
    stage_stn_names = cast(
        list[str],
        stage_df.get_column("seed_station_name").drop_nulls().unique().to_list(),
    )
    station_names = sorted({*exit_stn_names, *stage_stn_names})

    cache = _read_station_cache()
    if param.should_download(MRT_SOURCE_SPEC.id):
        # Also retry names without codes, OneMap may have added the station since
        missing_stations = [
            name
            for name in station_names
            if not cache.get(name, {}).get("station_codes")
        ]

        fetched = await asyncio.gather(
            *[fetch_station_det(one_map_client, name) for name in missing_stations]
        )

        for name, result in zip(missing_stations, fetched):
            if result is not None:
                cache[name] = result

        logger.info(
            "%s: found %d of %d missing stations on OneMap",
            MRT_SOURCE_SPEC.id,
            sum(result is not None for result in fetched),
            len(missing_stations),
        )

        _write_station_cache(cache)

    mrt_df = pl.DataFrame(
        [cache[name] for name in station_names if name in cache],
        schema={
            "station": pl.String,
            "station_codes": pl.List(pl.String),
            "station_lats": pl.List(pl.Float64),
            "station_longs": pl.List(pl.Float64),
        },
    )
    mrt_df = mrt_df.explode(["station_codes", "station_lats", "station_longs"])
    mrt_df = mrt_df.rename(
        {
            "station": "station_name",
            "station_codes": "station_code",
            "station_lats": "latitude",
            "station_longs": "longitude",
        }
    )
    mrt_df = mrt_df.filter(pl.col("station_code").is_not_null())
    mrt_df = mrt_df.sort(
        pl.col("station_name").str.len_chars(),
        "station_name",
        descending=[True, False],
    )
    mrt_df = mrt_df.unique(subset=["station_code"], keep="first", maintain_order=True)

    # Add supplementary data from mrt_stage
    seed_df = (
        stage_df.filter(pl.col("seed_latitude").is_not_null())
        .select("station_code", "seed_station_name", "seed_latitude", "seed_longitude")
        .unique(subset=["station_code"], keep="first", maintain_order=True)
    )

    name_source_expr = (
        pl.when(pl.col("station_name").is_in(exit_stn_names))
        .then(pl.lit("mrt_exits"))
        .otherwise(pl.lit("mrt_stage"))
    )
    onemap_or_stage_expr = (
        pl.when(pl.col("latitude").is_not_null())
        .then(pl.lit("onemap"))
        .otherwise(pl.lit("mrt_stage"))
    )
    mrt_df = (
        mrt_df.join(seed_df, on="station_code", how="full", coalesce=True)
        .with_columns(
            name_source_expr.alias("name_source"),
            onemap_or_stage_expr.alias("stationcode_source"),
            onemap_or_stage_expr.alias("geocode_source"),
        )
        .with_columns(
            pl.coalesce("station_name", "seed_station_name").alias("station_name"),
            pl.coalesce("latitude", "seed_latitude").alias("latitude"),
            pl.coalesce("longitude", "seed_longitude").alias("longitude"),
        )
        .drop("seed_station_name", "seed_latitude", "seed_longitude")
        .sort("station_code")
    )

    mrt_df = mrt_df.join(
        stage_df.select("station_code", "announced_date", "operation_date"),
        how="left",
        on="station_code",
    )

    announced_date_expr = pl.max_horizontal("announced_date", MRT_STAGE_BASELINE_DATE)
    operation_date_expr = (
        pl.when(pl.col("announced_date").is_null() & pl.col("operation_date").is_null())
        .then(MRT_STAGE_BASELINE_DATE)
        .otherwise(pl.col("operation_date"))
    )
    mrt_df = mrt_df.with_columns(
        station_name_to_type("station_name").alias("type"),
        station_code_to_line_code("station_code").alias("line_code"),
        announced_date_expr.alias("announced_date"),
        operation_date_expr.alias("operation_date"),
    )

    wgs84_point_expr = st.point(pl.concat_arr(["longitude", "latitude"]), srid=4326)
    mrt_df = mrt_df.with_columns(
        wgs84_point_expr.alias("wgs84_point"),
        wgs84_point_expr.st.to_srid(3414).alias("svy21_point"),
    )

    # TODO: Stream these mrt to Main app server
    save_dataframe_as_parquet(IngestSources.MRT, mrt_df)
    return IngestLazyReturn(IngestSources.MRT)
