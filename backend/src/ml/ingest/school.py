import asyncio
import json
import logging
import re
from typing import Literal

import polars as pl
import polars_hash as plh
import polars_st as st
from httpx2 import HTTPError

from application.core.datafetcher import (
    OneMapClient,
    OneMapElasticSearchResponseResult,
)
from application.core.pathings import DATA_RAW_DIR
from application.features.ml_data.source import MOE_SCHOOL_SOURCE_SPEC
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    ensure_datasets_by_spec,
    save_dataframe_as_parquet,
)
from ml.ingest.plexp import norm_postal_expr, norm_street

logger = logging.getLogger(__name__)

SCHOOL_CACHE_FILE = DATA_RAW_DIR / "schools.json"

# mainlevel_code: (has_primary, has_secondary, subtype)
MAIN_LEVELS: dict[str, tuple[bool, bool, str]] = {
    "PRIMARY": (True, False, "primary"),
    "SECONDARY (S1-S5)": (False, True, "secondary"),
    "SECONDARY (S1-S4)": (False, True, "secondary"),
    "MIXED LEVEL (P1-S4)": (True, True, "primary_secondary"),
    "MIXED LEVEL (S1-JC2)": (False, True, "secondary_jc"),
    "MIXED LEVEL (S1-S5, JC1-JC2)": (False, True, "secondary_jc"),
    "JUNIOR COLLEGE": (False, False, "junior_college"),
    "CENTRALISED INSTITUTE": (False, False, "junior_college"),
}

FLAG_COLS = {
    "sap": "sap_ind",
    "autonomous": "autonomous_ind",
    "gifted": "gifted_ind",
    "ip": "ip_ind",
}


def _norm_name(val: str) -> str:
    # MOE writes "ST." or "ST", OneMap writes "SAINT"
    return norm_street(re.sub(r"\bST\b\.?", "SAINT ", norm_street(val)))


def _cache_key(name: str, postal_code: str | None) -> str:
    # With the postal code, so that a school that moves is searched again
    return f"{name}:{postal_code or ''}"


def _read_school_cache() -> dict[str, dict]:
    if not SCHOOL_CACHE_FILE.exists():
        return {}

    try:
        cache = json.loads(SCHOOL_CACHE_FILE.read_text())
    except json.JSONDecodeError, OSError:
        return {}

    if not isinstance(cache, dict):
        return {}

    return {str(key): value for key, value in cache.items() if isinstance(value, dict)}


def _write_school_cache(cache: dict[str, dict]) -> None:
    SCHOOL_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
    SCHOOL_CACHE_FILE.write_text(json.dumps(cache))


async def _search_places(
    one_map_client: OneMapClient, search_val: str
) -> list[OneMapElasticSearchResponseResult]:
    resp = await one_map_client.elastic_search(
        search_val=search_val, return_geom="Y", get_addr_details="Y", page_num=1
    )
    return [item for item in resp.results if item.LATITUDE and item.LONGITUDE]


async def fetch_school_det(
    one_map_client: OneMapClient, name: str, postal_code: str | None
) -> dict | None:
    """Search a school on OneMap; returns ``None`` if a request failed.

    A school that OneMap does not know has an answer without coordinates.
    """
    name_norm = _norm_name(name)
    match: OneMapElasticSearchResponseResult | None = None
    matched_by = None
    try:
        if postal_code:
            places = [
                item
                for item in await _search_places(one_map_client, postal_code)
                if item.POSTAL == postal_code
            ]
            named_places = [
                item
                for item in places
                if name_norm in _norm_name(item.SEARCHVAL)
                or name_norm in _norm_name(item.BUILDING or "")
            ]
            match = next(iter(named_places or places), None)
            matched_by = "postal_code" if match else None

        if match is None:
            places = await _search_places(one_map_client, name)
            match = next(
                (
                    item
                    for item in places
                    if _norm_name(item.SEARCHVAL).startswith(name_norm)
                ),
                None,
            )
            matched_by = "name" if match else None
    except (HTTPError, ValueError) as error:
        # ValueError is an answer that is not valid, or missing credentials
        logger.warning(
            "%s: OneMap search failed for %s: %s",
            MOE_SCHOOL_SOURCE_SPEC.id,
            name,
            type(error).__name__,
        )
        return None

    answer: dict = {"name": name, "postal_code": postal_code}
    if match is not None:
        answer |= {
            "latitude": match.LATITUDE,
            "longitude": match.LONGITUDE,
            "matched_by": matched_by,
            "onemap_name": match.SEARCHVAL,
            "onemap_postal_code": match.POSTAL,
        }
    return answer


async def _geocode_schools(
    param: IngestParameters, schools_df: pl.DataFrame
) -> pl.DataFrame:
    cache = _read_school_cache()
    targets = list(schools_df.select("name", "postal_code").iter_rows())

    if param.should_download(MOE_SCHOOL_SOURCE_SPEC.id):
        missing_targets = [
            (name, postal_code)
            for name, postal_code in targets
            if _cache_key(name, postal_code) not in cache
        ]
        fetched = await asyncio.gather(
            *[
                fetch_school_det(param.one_map_client, name, postal_code)
                for name, postal_code in missing_targets
            ]
        )

        for (name, postal_code), answer in zip(missing_targets, fetched):
            if answer is not None:
                cache[_cache_key(name, postal_code)] = answer

        logger.info(
            "%s: found %d of %d missing schools on OneMap",
            MOE_SCHOOL_SOURCE_SPEC.id,
            sum(answer is not None and "latitude" in answer for answer in fetched),
            len(missing_targets),
        )

        if missing_targets:
            _write_school_cache(cache)

    answers = [cache.get(_cache_key(*target), {}) for target in targets]
    return pl.DataFrame(
        {
            "name": [name for name, _ in targets],
            "latitude_onemap": [answer.get("latitude") for answer in answers],
            "longitude_onemap": [answer.get("longitude") for answer in answers],
        },
        schema={
            "name": pl.String,
            "latitude_onemap": pl.Float64,
            "longitude_onemap": pl.Float64,
        },
    )


def _check_schools(raw_df: pl.DataFrame) -> None:
    name = raw_df.get_column("school_name")
    if name.has_nulls() or name.n_unique() != raw_df.height:
        raise ValueError("school: school_name is missing or repeated on some rows")

    levels = set(raw_df.get_column("mainlevel_code").to_list())
    if unknown_levels := levels - MAIN_LEVELS.keys():
        raise ValueError(f"school: unknown mainlevel_code {unknown_levels}")

    for col_name in FLAG_COLS.values():
        flags = set(raw_df.get_column(col_name).to_list())
        if unknown_flags := flags - {"Yes", "No"}:
            raise ValueError(f"school: unknown {col_name} {unknown_flags}")


async def ingest_school(
    param: IngestParameters,
    student_care_res: IngestReturn[Literal[IngestSources.STUDENT_CARE]],
) -> IngestReturn[Literal[IngestSources.SCHOOL]]:
    schools_path = await ensure_datasets_by_spec(param, MOE_SCHOOL_SOURCE_SPEC)

    # Everything is read as text, the postal codes have leading zeros
    raw_df = pl.read_csv(schools_path, infer_schema=False).with_columns(
        pl.col(pl.String).str.strip_chars()
    )
    _check_schools(raw_df)

    # The stable ID is built from the school name only
    stable_id_expr = plh.concat_str(
        pl.lit("school"), pl.col("school_name"), separator=":"
    ).uuidhash.uuid5(plh.UUIDNamespace.URL)

    main_level = pl.col("mainlevel_code")
    schools_df = raw_df.select(
        stable_id_expr.alias("id"),
        pl.col("school_name").alias("name"),
        "address",
        norm_postal_expr("postal_code").alias("postal_code"),
        main_level.alias("main_level"),
        main_level.replace_strict(
            {level: values[0] for level, values in MAIN_LEVELS.items()},
            return_dtype=pl.Boolean,
        ).alias("has_primary"),
        main_level.replace_strict(
            {level: values[1] for level, values in MAIN_LEVELS.items()},
            return_dtype=pl.Boolean,
        ).alias("has_secondary"),
        main_level.replace_strict(
            {level: values[2] for level, values in MAIN_LEVELS.items()},
            return_dtype=pl.String,
        ).alias("subtype"),
        "type_code",
        "nature_code",
        "zone_code",
        "dgp_code",
        *[(pl.col(col) == "Yes").alias(alias) for alias, col in FLAG_COLS.items()],
    )

    # A student care centre inside a school has the postal code of the school
    student_care_df = (
        student_care_res.dataframe.filter(
            pl.col("postal_code").is_not_null()
            & pl.col("latitude").is_not_null()
            & pl.col("longitude").is_not_null()
        )
        .sort("object_id")
        .unique(subset=["postal_code"], keep="first", maintain_order=True)
        .select("postal_code", "latitude", "longitude")
    )
    schools_df = schools_df.join(
        student_care_df, on="postal_code", how="left", maintain_order="left"
    )

    onemap_df = await _geocode_schools(
        param, schools_df.filter(pl.col("latitude").is_null())
    )
    schools_df = (
        schools_df.join(onemap_df, on="name", how="left", maintain_order="left")
        .with_columns(
            pl.coalesce("latitude", "latitude_onemap").alias("latitude"),
            pl.coalesce("longitude", "longitude_onemap").alias("longitude"),
            pl.when(pl.col("latitude").is_not_null())
            .then(pl.lit("student_care"))
            .when(pl.col("latitude_onemap").is_not_null())
            .then(pl.lit("onemap"))
            .alias("geocode_source"),
        )
        .drop("latitude_onemap", "longitude_onemap")
    )

    unplaced = schools_df.filter(pl.col("geocode_source").is_null())
    if unplaced.height:
        logger.warning(
            "%s: no coordinates for %d schools: %s",
            MOE_SCHOOL_SOURCE_SPEC.id,
            unplaced.height,
            ", ".join(unplaced.get_column("name")),
        )

    # Schools without coordinates get null points, not POINT(0 0)
    has_coord = pl.col("longitude").is_not_null() & pl.col("latitude").is_not_null()
    wgs84_point_expr = st.point(pl.concat_arr(["longitude", "latitude"]), srid=4326)
    schools_df = schools_df.with_columns(
        pl.when(has_coord).then(wgs84_point_expr).alias("wgs84_point"),
        pl.when(has_coord).then(wgs84_point_expr.st.to_srid(3414)).alias("svy21_point"),
    )

    save_dataframe_as_parquet(IngestSources.SCHOOL, schools_df)
    return IngestReturn(IngestSources.SCHOOL, schools_df)
