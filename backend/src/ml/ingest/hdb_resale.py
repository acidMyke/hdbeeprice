from asyncio import sleep
from datetime import date
from decimal import Decimal
from typing import Literal

import polars as pl
import polars_hash as plh
from polars._typing import PolarsDataType
from sqlmodel import Field

from application.core.datafetcher import RESALE_2015_2016_ID, RESALE_2017_ONWARDS_ID
from ml.ingest.core import (
    IngestLazyReturn,
    IngestParameters,
    IngestReturn,
    IngestSources,
    RawRecordMixin,
    ensure_raw_dataset,
    save_dataframe_as_parquet,
)
from ml.ingest.plexp import (
    flat_type_to_room_count_expr,
    norm_block_expr,
    norm_street_expr,
    parse_remaining_lease_expr,
)


# resale_prices_2015_2016.csv & resale_prices_2017_onwards.csv
# motnh,town,flat_type,block,street_name,storey_range,floor_area_sqm,flat_model,lease_commence_date,remaining_lease,resale_price
class RawHDBResaleTransaction(RawRecordMixin, table=True):
    transaction_month: date = Field(index=True)
    town: str = Field(index=True)
    flat_type: str
    block: str = Field(index=True)
    street_name: str
    storey_range: str
    floor_area_sqm: Decimal = Field(max_digits=8, decimal_places=2, nullable=False)
    flat_model: str
    lease_commence_date: int
    remaining_lease: str | None = Field(default=None)
    resale_price: Decimal = Field(max_digits=14, decimal_places=2, nullable=False)


_schema_overrides: dict[str, PolarsDataType] = {
    "month": pl.String,
    "town": pl.String,
    "flat_type": pl.String,
    "block": pl.String,
    "street_name": pl.String,
    "storey_range": pl.String,
    "floor_area_sqm": pl.Float64,
    "flat_model": pl.String,
    "lease_commence_date": pl.Int32,
    "remaining_lease": pl.String,
    "resale_price": pl.Float64,
}


async def ingest_hdb_resale(
    param: IngestParameters,
) -> IngestReturn[Literal[IngestSources.HDB_RESALE]]:
    resale_0_data_path = await ensure_raw_dataset(
        param,
        IngestSources.HDB_RESALE,
        RESALE_2015_2016_ID,
        "resale_prices_2015_2016.csv",
    )
    await sleep(0.3)
    resale_1_data_path = await ensure_raw_dataset(
        param,
        IngestSources.HDB_RESALE,
        RESALE_2017_ONWARDS_ID,
        "resale_prices_2017_onwards.csv",
    )

    r_2015 = pl.read_csv(
        resale_0_data_path, schema_overrides=_schema_overrides
    ).with_columns(pl.lit("resale_2015_2016").alias("source_dataset"))
    r_2017 = pl.read_csv(
        resale_1_data_path, schema_overrides=_schema_overrides
    ).with_columns(pl.lit("resale_2017_onwards").alias("source_dataset"))

    resale_df = pl.concat([r_2015, r_2017], how="vertical").with_columns(
        norm_block_expr("block").alias("block_norm"),
        norm_street_expr("street_name").alias("street_norm"),
    )

    # TODO: Stream these resale transaction to Main app server
    save_dataframe_as_parquet(IngestSources.HDB_RESALE, resale_df)
    return IngestReturn(IngestSources.HDB_RESALE, resale_df)


TXN_KEY_COLS = [
    "month",
    "town",
    "flat_type",
    "block_norm",
    "street_norm",
    "storey_range",
    "floor_area_sqm",
    "flat_model",
    "lease_commence_year",
    "resale_price",
]


async def clean_hdb_resale(
    param: IngestParameters,
    resale_res: IngestReturn[Literal[IngestSources.HDB_RESALE]],
    hdb_res: IngestReturn[Literal[IngestSources.HDB]],
) -> IngestLazyReturn[Literal[IngestSources.HDB_RESALE_CLEAN]]:
    resale_lf = resale_res.dataframe.lazy()
    story_rage_expr = pl.col("storey_range").cast(pl.String).str.strip_chars().str
    storey_min_expr = story_rage_expr.extract(r"^(\d+)\s+TO\s+\d+$", 1).cast(pl.Int32)
    storey_max_expr = story_rage_expr.extract(r"^\d+\s+TO\s+(\d+)$", 1).cast(pl.Int32)
    storey_mid_expr = (storey_min_expr + storey_max_expr) / 2.0

    resale_lf = resale_lf.with_columns(
        pl.col("month").str.slice(0, 4).cast(pl.Int32).alias("transaction_year"),
        pl.col("month").str.slice(5, 2).cast(pl.Int32).alias("transaction_month"),
        pl.col("town").str.strip_chars().str.to_uppercase().alias("town"),
        pl.col("flat_type").str.strip_chars().str.to_uppercase().alias("flat_type"),
        pl.col("flat_model").str.strip_chars().alias("flat_model"),
        pl.col("lease_commence_date").cast(pl.Int32).alias("lease_commence_year"),
        pl.col("remaining_lease").cast(pl.String).alias("remaining_lease_raw"),
        parse_remaining_lease_expr("remaining_lease").alias("remaining_lease_years"),
        flat_type_to_room_count_expr("flat_type").alias("room_count"),
        storey_min_expr.alias("storey_min"),
        storey_max_expr.alias("storey_max"),
        storey_mid_expr.alias("storey_mid"),
    )

    trx_quater_expr = (((pl.col("transaction_month") - 1) // 3) + 1).cast(pl.Int32)
    flat_age_expr = (
        (pl.col("transaction_year") - pl.col("lease_commence_year"))
        .clip(lower_bound=0)
        .cast(pl.Int32)
    )
    sqm_per_room = pl.col("floor_area_sqm") / pl.col("room_count").cast(pl.Float64)
    price_per_room = pl.col("resale_price") / pl.col("room_count").cast(pl.Float64)
    price_per_sqm = pl.col("resale_price") / pl.col("floor_area_sqm")

    resale_lf = resale_lf.with_columns(
        trx_quater_expr.alias("transaction_quarter"),
        flat_age_expr.alias("flat_age"),
        sqm_per_room.alias("floor_area_per_room"),
        price_per_room.alias("price_per_room"),
        price_per_sqm.alias("price_per_sqm"),
        # Make sure each transactions have a distinct uuid
        pl.int_range(pl.len()).over(TXN_KEY_COLS).alias("txn_occurrence_idx"),
    )

    # Generate a stable id using the uuidhash.uuid5, part of polars-hash
    key_col_exprs = [pl.col(cn).fill_null("") for cn in TXN_KEY_COLS]
    cc_txn_key_expr = plh.concat_str(key_col_exprs, "txn_occurrence_idx", separator="|")
    stable_id_expr = cc_txn_key_expr.uuidhash.uuid5(plh.UUIDNamespace.URL)
    hash_expr = cc_txn_key_expr.chash.sha2_256()

    resale_lf = resale_lf.with_columns(
        stable_id_expr.alias("id"),
        hash_expr.alias("transaction_hash"),
    )

    # left join with hdb_res.dataframe
    hdb_lf = hdb_res.dataframe.lazy().select(
        pl.col("id").alias("building_id"),
        "block_norm",
        "street_norm",
        "year_completed",
        "max_floor_lvl",
        "postal_code",
        "latitude",
        "longitude",
        "geocode_source",
    )
    resale_lf = resale_lf.join(hdb_lf, on=["block_norm", "street_norm"], how="left")

    save_dataframe_as_parquet(IngestSources.HDB_RESALE_CLEAN, resale_lf)

    return IngestLazyReturn(IngestSources.HDB_RESALE_CLEAN)
