import json
from typing import Literal

import polars as pl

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


async def ingest_mrt_stages(
    param: IngestParameters,
) -> IngestReturn[Literal[IngestSources.MRT_STAGE]]:
    mrt_stages_path = await ensure_datasets_by_spec(param, MRT_STAGE_SOURCE_SPEC)

    rows = []
    for stage in json.loads(mrt_stages_path.read_bytes()):
        locations = stage.get("station_locations", {})
        for number in stage["station_numbers"]:
            location = locations.get(number, {})
            rows.append(
                {
                    "announced_date": stage["announced_date"],
                    "operation_date": stage["operation_date"],
                    "station_code": stage["line_prefix"] + number,
                    "seed_station_name": location.get("name"),
                    "seed_latitude": location.get("latitude"),
                    "seed_longitude": location.get("longitude"),
                }
            )

    stage_df = pl.DataFrame(
        rows,
        schema={
            "announced_date": pl.String,
            "operation_date": pl.String,
            "station_code": pl.String,
            "seed_station_name": pl.String,
            "seed_latitude": pl.Float64,
            "seed_longitude": pl.Float64,
        },
    ).with_columns(pl.col("announced_date", "operation_date").str.to_date())

    # TODO: Stream these mrt exits to Main app server
    save_dataframe_as_parquet(IngestSources.MRT_STAGE, stage_df)
    return IngestReturn(IngestSources.MRT_STAGE, stage_df)
