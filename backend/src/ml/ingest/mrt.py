import asyncio
import re
from typing import cast

import polars as pl

from application.core.datafetcher import OneMapClient
from ml.ingest.core import (
    IngestParameters,
    IngestReturn,
    save_dataframe_as_parquet,
)

# MARINE PARADE MRT STATION (TE26) extract TE26
STATION_CODE_PATTERN = re.compile(
    r"\(([A-Z]{2}\d*[A-Z]?(?:\s*/\s*[A-Z]{2}\d*[A-Z]?)*)\)"
)


async def fetch_station_det(one_map_client: OneMapClient, station_name: str):
    base_clean = (
        station_name.replace(" MRT STATION", "")
        .replace(" LRT STATION", "")
        .strip()
        .upper()
    )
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

            if base_clean in search_val and (contains_mrt or contains_lrt):
                matches = STATION_CODE_PATTERN.findall(search_val)
                if len(matches) > 0 and item.LATITUDE and item.LONGITUDE:
                    lats.append(float(item.LATITUDE))
                    longs.append(float(item.LONGITUDE))
                for match in matches:
                    for code in match.split("/"):
                        c = code.strip()
                        if c and c not in codes:
                            codes.append(c)

        return {
            "station": station_name,
            "station_codes": codes,
            "station_lats": lats,
            "station_longs": longs,
        }
    except Exception:
        return {
            "station": station_name,
            "station_codes": [],
            "station_lats": [],
            "station_longs": [],
        }


async def ingest_mrt(
    param: IngestParameters, mrt_exit_res: IngestReturn
) -> IngestReturn:
    one_map_client = param.one_map_client

    unique_stations = (
        mrt_exit_res.dataframe.get_column("station").drop_nulls().unique().to_list()
    )

    mrt_df = pl.DataFrame(
        await asyncio.gather(
            *[
                fetch_station_det(one_map_client, cast(str, name))
                for name in unique_stations
            ]
        )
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
    mrt_df = mrt_df.unique(subset=["station_code"], keep="first", maintain_order=True)
    mrt_df = mrt_df.filter(pl.col("station_code").is_not_null())
    mrt_df = mrt_df.with_columns(pl.col("station_code").cast(pl.String))
    mrt_df = mrt_df.with_columns(
        pl.col("station_code").str.slice(0, 2).alias("line_code")
    )

    # TODO: Stream these mrt to Main app server
    save_dataframe_as_parquet("mrt", mrt_df)

    return IngestReturn(source="mrt", dataframe=mrt_df, is_success=True)
