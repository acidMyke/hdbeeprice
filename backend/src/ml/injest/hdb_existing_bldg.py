import geopandas as gpd
import polars as pl
from geoalchemy2 import Geography
from pydantic import ConfigDict
from sqlmodel import Field

from application.core.datafetcher import HDB_EXISTING_BUILDING_ID
from application.core.models import SpatialElement
from application.core.pathings import DATA_RAW_DIR
from ml.injest.core import IngestParameters, IngestReturn, RawRecordMixin
from ml.injest.plexp import norm_block_expr, norm_postal_expr


class RawHDBExistingBuilding(RawRecordMixin, table=True):
    model_config = ConfigDict(arbitrary_types_allowed=True)  # type: ignore[assignment]

    blk_no: str = Field(index=True)
    st_cod: str = Field(index=True)
    postal_code: str | None = Field(default=None, index=True)
    latitude: float
    longitude: float
    location: SpatialElement = Field(
        sa_type=Geography(
            geometry_type="POINT",
            srid=4326,
            spatial_index=False,
        )
    )
    object_id: int | None = Field(default=None)
    entity_id: int | None = Field(default=None)


async def ingest_hdb_existing_building(param: IngestParameters) -> IngestReturn:
    data_gov_client = param.data_gov_client
    hdb_existing_building = await data_gov_client.download_dataset(
        HDB_EXISTING_BUILDING_ID
    )
    hdb_existing_building_path = DATA_RAW_DIR / "hdb_existing_building.geojson"
    hdb_existing_building_path.write_bytes(hdb_existing_building)

    gdf = gpd.read_file(hdb_existing_building_path)
    gdf_svy21 = gdf.to_crs(epsg=3414)
    centroids_wgs84 = gdf_svy21.geometry.centroid.to_crs(epsg=4326)
    bldg_df = pl.DataFrame(
        {
            "BLK_NO": gdf["BLK_NO"].astype(str).tolist(),
            "ST_COD": gdf["ST_COD"].astype(str).tolist(),
            "POSTAL_COD": gdf["POSTAL_COD"].astype(str).tolist(),
            "ENTITYID": gdf["ENTITYID"].tolist(),
            "latitude": centroids_wgs84.y.tolist(),
            "longitude": centroids_wgs84.x.tolist(),
        }
    )
    bldg_df = (
        bldg_df.with_columns(
            norm_block_expr("BLK_NO").alias("block_norm"),
            pl.col("ST_COD").str.strip_chars().str.to_uppercase().alias("st_cod"),
            norm_postal_expr("POSTAL_COD").alias("postal_code"),
            pl.col("ENTITYID").cast(pl.Int64).alias("entity_id"),
            pl.col("latitude").cast(pl.Float64),
            pl.col("longitude").cast(pl.Float64),
        )
        .select(
            "block_norm",
            "st_cod",
            "postal_code",
            "entity_id",
            "latitude",
            "longitude",
        )
        .unique(subset=["block_norm", "st_cod"], keep="first")
    )

    # TODO: Stream these building data to Main app server
    # TODO: Save data as paraquet

    return IngestReturn(
        source="hdb_building",
        is_success=True,
        dataframe=bldg_df,
    )
