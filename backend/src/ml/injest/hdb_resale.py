from asyncio import sleep
from datetime import date
from decimal import Decimal

import polars as pl
from polars._typing import PolarsDataType
from sqlmodel import Field

from application.core.datafetcher import RESALE_2015_2016_ID, RESALE_2017_ONWARDS_ID
from application.core.pathings import DATA_RAW_DIR
from ml.injest.core import IngestParameters, IngestReturn, RawRecordMixin
from ml.injest.plexp import norm_block_expr, norm_street_expr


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


async def ingest_hdb_resale(param: IngestParameters) -> IngestReturn:
    data_gov_client = param.data_gov_client
    resale_2015_2016_data = await data_gov_client.download_dataset(RESALE_2015_2016_ID)
    resale_0_data_path = DATA_RAW_DIR / "resale_prices_2015_2016.csv"
    resale_0_data_path.write_bytes(resale_2015_2016_data)
    await sleep(0.3)
    resale_2017_onwards_data = await data_gov_client.download_dataset(
        RESALE_2017_ONWARDS_ID
    )
    resale_1_data_path = DATA_RAW_DIR / "resale_prices_2017_onwards.csv"
    resale_1_data_path.write_bytes(resale_2017_onwards_data)

    r_2015 = pl.read_csv(
        resale_0_data_path, schema_overrides=_schema_overrides
    ).with_columns(pl.lit("resale_2015_2016").alias("source_dataset"))
    r_2017 = pl.read_csv(
        resale_2017_onwards_data, schema_overrides=_schema_overrides
    ).with_columns(pl.lit("resale_2017_onwards").alias("source_dataset"))

    resale_df = pl.concat([r_2015, r_2017], how="vertical").with_columns(
        norm_block_expr("block").alias("block_norm"),
        norm_street_expr("street_name").alias("street_norm"),
    )

    # TODO: Stream these resale transaction to Main app server
    # TODO: Save data as paraquet

    return IngestReturn(
        source="hdb_resale",
        is_success=True,
        dataframe=resale_df,
    )
