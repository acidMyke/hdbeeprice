from typing import Literal

import polars as pl

from application.features.ml_data.source import HDB_RESALE_PRICE_INDEX_SOURCE_SPEC
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    ensure_datasets_by_spec,
    save_dataframe_as_parquet,
)

BASE_QUARTER = "2009-Q1"
BASE_INDEX = 100.0


def check_price_index(df: pl.DataFrame) -> None:
    quarter = df.get_column("quarter")
    if quarter.is_duplicated().any():
        repeated = quarter.filter(quarter.is_duplicated()).unique().sort().to_list()
        raise ValueError(f"hdb_price_index: repeated quarters {repeated}")

    # A quarter without an index value counts as missing
    expected = df.select(
        pl.date_range(
            pl.col("quarter_start").min(), pl.col("quarter_start").max(), "3mo"
        )
    ).to_series()
    present = df.drop_nulls().get_column("quarter_start")
    missing = expected.filter(~expected.is_in(present.to_list()))
    if missing.len() > 0:
        names = [f"{d.year}-Q{(d.month + 2) // 3}" for d in missing]
        raise ValueError(f"hdb_price_index: missing quarters {names}")

    base = df.filter(pl.col("quarter") == BASE_QUARTER).get_column("price_index")
    if base.to_list() != [BASE_INDEX]:
        raise ValueError(
            f"hdb_price_index: {BASE_QUARTER} is {base.to_list()}, not {BASE_INDEX}"
        )


async def ingest_hdb_price_index(
    param: IngestParameters,
) -> IngestReturn[Literal[IngestSources.HDB_PRICE_INDEX]]:
    price_index_path = await ensure_datasets_by_spec(
        param, HDB_RESALE_PRICE_INDEX_SOURCE_SPEC
    )
    raw_df = pl.read_csv(
        price_index_path, schema_overrides={"quarter": pl.String, "index": pl.Float64}
    )

    # "1990-Q1"
    quarter_parts = pl.col("quarter").str.split_exact("-Q", 1).struct
    df = (
        raw_df.select(
            pl.col("quarter"),
            quarter_parts.field("field_0").cast(pl.Int32).alias("year"),
            quarter_parts.field("field_1").cast(pl.Int32).alias("quarter_no"),
            pl.col("index").alias("price_index"),
        )
        .select(
            "quarter",
            "year",
            "quarter_no",
            pl.date("year", pl.col("quarter_no") * 3 - 2, 1).alias("quarter_start"),
            "price_index",
        )
        .sort("quarter_start")
    )

    check_price_index(df)

    save_dataframe_as_parquet(IngestSources.HDB_PRICE_INDEX, df)
    return IngestReturn(IngestSources.HDB_PRICE_INDEX, df)
