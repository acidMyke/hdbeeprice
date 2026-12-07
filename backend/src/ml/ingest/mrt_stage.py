from typing import Literal

import polars as pl
from polars._typing import PolarsDataType

from application.features.ml_data.source import (
    MRT_STAGE_SOURCE_SPEC,
)
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    IngestSources,
    ensure_datasets_by_spec,
    save_dataframe_as_parquet,
)

# The internal dataset of mrt stages only have dates after 2015
MRT_STAGE_BASELINE_DATE = pl.date(2015, 1, 1)


_schema_overrides: dict[str, PolarsDataType] = (
    {
        "line_prefix": pl.String,
        "station_numbers": pl.List(pl.String),
        "announced_date": pl.Date,
        "operation_date": pl.Date,
    },
)


async def ingest_mrt_stages(
    param: IngestParameters,
) -> IngestReturn[Literal[IngestSources.MRT_STAGE]]:
    mrt_stages_path = await ensure_datasets_by_spec(param, MRT_STAGE_SOURCE_SPEC)

    stage_df = pl.read_json(
        mrt_stages_path,
        schema_overrides={
            "line_prefix": pl.String,
            "station_numbers": pl.List(pl.String),
            "announced_date": pl.Date,
            "operation_date": pl.Date,
        },
    )

    stage_df = stage_df.explode(["station_numbers"])

    station_code_expr = pl.col("line_prefix") + pl.col("station_numbers")
    announced_date_expr = pl.max_horizontal("announced_date", MRT_STAGE_BASELINE_DATE)
    operation_date_expr = (
        pl.when(pl.col("announced_date").is_null(), pl.col("operation_date").is_null())
        .then(MRT_STAGE_BASELINE_DATE)
        .otherwise(pl.max_horizontal("operation_date", MRT_STAGE_BASELINE_DATE))
    )
    stage_df = stage_df.with_columns(
        station_code_expr.alias("station_code"),
        announced_date_expr.alias("announced_date"),
        operation_date_expr.alias("operation_date"),
    )
    stage_df = stage_df.drop("line_prefix", "station_numbers")

    # TODO: Stream these mrt exits to Main app server
    save_dataframe_as_parquet(IngestSources.MRT_STAGE, stage_df)
    return IngestReturn(IngestSources.MRT_STAGE, stage_df)
