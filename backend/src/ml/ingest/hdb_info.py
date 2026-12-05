from typing import Literal

import polars as pl
from sqlmodel import Field

from application.core.datafetcher import HDB_PROPERTY_INFO_ID
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    RawRecordMixin,
    ensure_raw_dataset,
    save_dataframe_as_parquet,
)
from ml.ingest.plexp import norm_block_expr, norm_street_expr


# hdb_property_information.csv
# blk_no,street,max_floor_lvl,year_completed,residential,commercial,market_hawker,miscellaneous,multistorey_carpark,precinct_pavilion,bldg_contract_town,total_dwelling_units,1room_sold,2room_sold,3room_sold,4room_sold,5room_sold,exec_sold,multigen_sold,studio_apartment_sold,1room_rental,2room_rental,3room_rental,other_room_rental
class RawHDBPropertyInformation(RawRecordMixin, table=True):
    blk_no: str = Field(index=True)
    street: str = Field(index=True)
    max_floor_lvl: int | None = Field(default=None)
    year_completed: int | None = Field(default=None)
    total_dwelling_units: int | None = Field(default=None)
    bldg_contract_town: str | None = Field(default=None)
    residential: bool | None = Field(default=None)
    commercial: bool | None = Field(default=None)


yes_no_cols = ["residential", "commercial", "market_hawker", "multistorey_carpark"]
yes_no_plexp = [(pl.col(c).cast(pl.String) == "Y").alias(c) for c in yes_no_cols]


async def ingest_hdb_info(
    param: IngestParameters,
) -> IngestReturn[Literal[IngestSources.HDB_INFO]]:
    hdb_property_information_path = await ensure_raw_dataset(
        param,
        IngestSources.HDB_INFO,
        HDB_PROPERTY_INFO_ID,
        "hdb_property_information.csv",
    )

    info_df = pl.read_csv(hdb_property_information_path, infer_schema_length=10000)

    info_df = (
        info_df.with_columns(
            norm_block_expr("blk_no").alias("block_norm"),
            norm_street_expr("street").alias("street_norm"),
            pl.col("year_completed").cast(pl.Int32),
            pl.col("max_floor_lvl").cast(pl.Int32),
            pl.col("total_dwelling_units").cast(pl.Int32),
            *yes_no_plexp,
        )
        .select(
            "block_norm",
            "street_norm",
            "bldg_contract_town",
            "year_completed",
            "max_floor_lvl",
            "total_dwelling_units",
            *yes_no_cols,
        )
        .unique(subset=["block_norm", "street_norm"], keep="first")
    )

    # TODO: Stream these resale transaction to Main app server
    save_dataframe_as_parquet(IngestSources.HDB_INFO, info_df)

    return IngestReturn(
        source=IngestSources.HDB_INFO,
        is_success=True,
        dataframe=info_df,
    )
