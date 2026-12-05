import geopandas as gpd
import polars as pl

from application.core.datafetcher import LTA_MRT_EXIT_ID
from application.core.pathings import DATA_RAW_DIR
from ml.ingest.core import IngestParameters, IngestReturn


async def ingest_mrt_exits(param: IngestParameters) -> IngestReturn:
    data_gov_client = param.data_gov_client
    mrt_exits = await data_gov_client.download_dataset(LTA_MRT_EXIT_ID)
    mrt_exits_path = DATA_RAW_DIR / "mrt_exits.geojson"
    mrt_exits_path.write_bytes(mrt_exits)

    gdf = gpd.read_file(mrt_exits_path)
    gdf = gdf[gdf.geometry.notna() & ~gdf.geometry.is_empty]
    df = pl.DataFrame(
        {
            "source_key": gdf["OBJECTID"].fillna("").astype(str).tolist(),
            "station": gdf["STATION_NA"].fillna("").astype(str).tolist(),
            "exit_code": gdf["EXIT_CODE"].fillna("").astype(str).tolist(),
            "longitude": gdf.geometry.x.tolist(),
            "latitude": gdf.geometry.y.tolist(),
        }
    )

    # TODO: Stream these mrt exits to Main app server
    # TODO: Save data as paraquet

    return IngestReturn(source="mrt_exits", is_success=True, dataframe=df)
