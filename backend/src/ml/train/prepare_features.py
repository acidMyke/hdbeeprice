import polars as pl
import polars_st as st

from application.features.ml_data.source import IngestSources
from ml.ingest.core import get_lazyframe_by_source


def prepare_hdb_resale_lazyframe():
    hdb_resale_lf = get_lazyframe_by_source(IngestSources.HDB_RESALE_CLEAN)

    return hdb_resale_lf.select(
        pl.col("transaction_month"),
        pl.col("transaction_year"),
        pl.col("transaction_quarter"),
        pl.col("town"),
        pl.col("flat_type"),
        pl.col("storey_mid"),
        pl.col("floor_area_sqm"),
        pl.col("floor_area_per_room"),
        pl.col("flat_model"),
        pl.col("lease_commence_year"),
        pl.col("remaining_lease_years"),
    )


def prepare_hdb_block_lazyframe():
    hdb_lf = get_lazyframe_by_source(IngestSources.HDB)

    hdb_wgs84_point_expr = pl.concat_arr(["longitude", "latitude"])
    hdb_svy21_point_expr = st.point(hdb_wgs84_point_expr, srid=4326).st.to_srid(3414)
    hdb_svy21_x_expr = hdb_svy21_point_expr.st.x()
    hdb_svy21_y_expr = hdb_svy21_point_expr.st.y()

    hdb_lf = hdb_lf.with_columns(
        hdb_svy21_x_expr.alias("svy21_x"), hdb_svy21_y_expr.alias("svy21_y")
    )
    return hdb_lf.select(
        pl.col("block_norm"),
        pl.col("street_norm"),
        pl.col("max_floor_lvl"),
        pl.col("svy21_x").alias("hdb_svy21_x"),
        pl.col("svy21_y").alias("hdb_svy21_y"),
    )


async def prepare_feature_frame():
    resale_lf = prepare_hdb_resale_lazyframe()
    hdb_lf = prepare_hdb_block_lazyframe()

    feature_lf = resale_lf.join(hdb_lf, on=["block_norm", "street_norm"], how="left")
    
