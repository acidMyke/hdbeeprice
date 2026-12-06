import polars as pl
import polars_st as st

from application.features.ml_data.source import IngestSources
from ml.ingest.core import get_lazyframe_by_source


async def prepare_feature_frame():
    hdb_lf = get_lazyframe_by_source(IngestSources.HDB)

    hdb_wgs84_point_expr = pl.concat_arr(["longitude", "latitude"])
    hdb_svy21_point_expr = st.point(hdb_wgs84_point_expr, srid=4326).st.to_srid(3414)
    hdb_svy21_x_expr = hdb_svy21_point_expr.st.x()
    hdb_svy21_y_expr = hdb_svy21_point_expr.st.y()

    hdb_lf = hdb_lf.with_columns(
        hdb_svy21_x_expr.alias("svy21_x"), hdb_svy21_y_expr.alias("svy21_y")
    )
    hdb_lf = hdb_lf.select(
        pl.col("block_norm"),
        pl.col("street_norm"),
        pl.col("max_floor_lvl"),
        pl.col("svy21_x").alias("hdb_svy21_x"),
        pl.col("svy21_y").alias("hdb_svy21_y"),
    )

    resale_clean_lf = get_lazyframe_by_source(IngestSources.HDB_RESALE_CLEAN)

    resale_clean_lf = resale_clean_lf.join(
        hdb_lf, on=["block_norm", "street_norm"], how="left"
    )
