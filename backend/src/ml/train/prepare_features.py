import polars as pl
import polars_st as st

from application.features.ml_data.source import IngestSources
from ml.ingest.core import get_dataframe_by_source, get_lazyframe_by_source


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
        hdb_svy21_point_expr.alias("hdb_point"),
        hdb_svy21_x_expr.alias("hdb_svy21_x"),
        hdb_svy21_y_expr.alias("hdb_svy21_y"),
    )
    return hdb_lf.select(
        pl.col("block_norm"),
        pl.col("street_norm"),
        pl.col("max_floor_lvl"),
        pl.col("hdb_point"),
        pl.col("hdb_svy21_x"),
        pl.col("hdb_svy21_y"),
    )


def prepare_mrt_station_dataframe():
    mrt_df = get_dataframe_by_source(IngestSources.MRT)

    mrt_wgs84_point_expr = pl.concat_arr(["longitude", "latitude"])
    mrt_svy21_point_expr = st.point(mrt_wgs84_point_expr, srid=4326).st.to_srid(3414)
    mrt_df = mrt_df.with_columns(mrt_svy21_point_expr.alias("mrt_point"))

    return mrt_df.select(
        pl.col("station_name"),
        pl.col("station_code"),
        pl.col("type"),
        pl.col("line_code"),
        pl.col("mrt_point"),
        pl.col("announced_date"),
        pl.col("operation_date"),
    )


def hdb_mrt_dists_lazyframe(hdb_lf: pl.LazyFrame, mrt_df: pl.DataFrame):

    hdb_x_stn_lf = hdb_lf.join(mrt_df.lazy(), how="cross").with_columns(
        st.geom("hdb_point").st.distance(st.geom("mrt_point")).alias("hdb_stn_distance")
    )

    is_mrt_expr = pl.col("type") == "MRT"
    mrt_lines: list[str] = (
        mrt_df.filter(is_mrt_expr).select("line_code").unique().to_series().to_list()
    )

    is_lrt_expr = pl.col("type") == "LRT"
    within_1km = pl.col("hdb_stn_distance") <= 1000

    hdb_x_stn_features = hdb_x_stn_lf.group_by(["block_norm", "street_norm"]).agg(
        (
            pl.col("hdb_stn_distance")
            .filter(is_mrt_expr)
            .min()
            .alias("distance_to_nearest_mrt")
        ),
        (
            pl.col("hdb_stn_distance")
            .filter(is_lrt_expr)
            .min()
            .alias("distance_to_nearest_lrt")
        ),
        *[
            (
                pl.col("hdb_stn_distance")
                .filter(pl.col("line_code") == line)
                .min()
                .alias(f"distance_to_nearest_mrt_{line.lower()}")
            )
            for line in mrt_lines
        ],
        (
            pl.col("station_name")
            .filter(within_1km, is_mrt_expr)
            .n_unique()
            .alias("mrt_station_count_1km")
        ),
        (
            pl.col("line_code")
            .filter(within_1km, is_mrt_expr)
            .n_unique()
            .alias("mrt_line_count_1km"),
        ),
    )


def add_mrt_distances(hdb_lf: pl.LazyFrame, mrt_df: pl.DataFrame):

    return hdb_lf


def prepare_feature_frame():
    hdb_lf = prepare_hdb_block_lazyframe()
    mrt_df = prepare_mrt_station_dataframe()

    hdb_mrt_dist = hdb_lf.pipe(add_mrt_distances, mrt_df)

    # TODO: prevent data leakage by accounting for station announcement & opening date

    resale_lf = prepare_hdb_resale_lazyframe()
    feature_lf = resale_lf.join(hdb_lf, on=["block_norm", "street_norm"], how="left")
