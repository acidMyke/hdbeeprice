from dataclasses import dataclass
from pathlib import Path

import polars as pl
import polars_st as st

from application.core.pathings import DATA_MODEL_DIR
from application.features.ml_data.source import IngestSources
from ml.ingest.core import get_dataframe_by_source, get_lazyframe_by_source


def prepare_hdb_resale_lazyframe():
    hdb_resale_lf = get_lazyframe_by_source(IngestSources.HDB_RESALE_CLEAN)

    return (
        hdb_resale_lf.select(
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
            pl.col("block_norm"),
            pl.col("street_norm"),
            pl.col("resale_price"),
        )
        .with_columns(
            pl.date(
                year=pl.col("transaction_year"),
                month=pl.col("transaction_month"),
                day=1,
            ).alias("_transaction_date")
        )
        .sort("_transaction_date")
    )


def prepare_hdb_block_dataframe():
    hdb_lf = get_lazyframe_by_source(IngestSources.HDB)

    hdb_wgs84_point_expr = pl.concat_arr(["longitude", "latitude"])
    hdb_svy21_point_expr = st.point(hdb_wgs84_point_expr, srid=4326).st.to_srid(3414)
    hdb_svy21_x_expr = hdb_svy21_point_expr.st.x()
    hdb_svy21_y_expr = hdb_svy21_point_expr.st.y()

    hdb_lf = hdb_lf.with_columns(
        pl.col("id").alias("hdb_id"),
    ).with_columns(
        # polar_st dropping my id here so NEED TO SEPARATE
        hdb_svy21_point_expr.alias("hdb_point"),
        hdb_svy21_x_expr.alias("hdb_svy21_x"),
        hdb_svy21_y_expr.alias("hdb_svy21_y"),
    )

    return hdb_lf.select(
        pl.col("hdb_id"),
        pl.col("block_norm"),
        pl.col("street_norm"),
        pl.col("max_floor_lvl"),
        pl.col("hdb_point"),
        pl.col("hdb_svy21_x"),
        pl.col("hdb_svy21_y"),
        pl.col("lease_commence_year"),
        pl.col("town"),
    ).collect()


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


def prepare_poi_dataframe():
    poi_df = get_dataframe_by_source(IngestSources.POI)

    poi_wgs84_point_expr = pl.concat_arr(["longitude", "latitude"])
    poi_svy21_point_expr = st.point(poi_wgs84_point_expr, srid=4326).st.to_srid(3414)
    poi_df = poi_df.with_columns(poi_svy21_point_expr.alias("poi_point"))

    return poi_df.select(pl.col("name"), pl.col("poi_point"))


def calculate_hdb_mrt_dist_frame(hdb_df: pl.DataFrame, mrt_df: pl.DataFrame):
    hdb_stn_distance_expr = st.geom("hdb_point").st.distance(st.geom("mrt_point"))
    hdb_stn_dist_df = (
        hdb_df.select("hdb_id", "hdb_point")
        .join(mrt_df.select("station_code", "mrt_point"), how="cross")
        .with_columns(hdb_stn_distance_expr.alias("hdb_stn_distance"))
        .drop("hdb_point", "mrt_point")
    )
    is_mrt_expr = pl.col("type") == "MRT"
    is_lrt_expr = pl.col("type") == "LRT"

    within_0400m = pl.col("hdb_stn_distance") <= 400
    within_0800m = pl.col("hdb_stn_distance") <= 800
    within_1200m = pl.col("hdb_stn_distance") <= 1200

    mrt_line_codes: list[str] = (
        mrt_df.select("line_code").unique().to_series().to_list()
    )
    # Announced date secition
    anmds_df = (
        mrt_df.select(pl.col("announced_date").dt.month_end().alias("_anmds"))
        .unique()
        .sort("_anmds")
    )
    annd_stn_df = anmds_df.join(mrt_df, how="cross").filter(
        pl.col("announced_date") < pl.col("_anmds")
    )

    hdb_dist_annd_stn_agg_lf = (
        hdb_stn_dist_df.lazy()
        .join(annd_stn_df.lazy(), on="station_code", how="inner")
        .group_by(["hdb_id", "_anmds"])
        .agg(
            (
                pl.col("hdb_stn_distance")
                .filter(is_mrt_expr)
                .min()
                .alias("distance_to_nearest_ann_mrt")
            ),
            (
                pl.col("hdb_stn_distance")
                .filter(is_lrt_expr)
                .min()
                .alias("distance_to_nearest_ann_lrt")
            ),
            *[
                (
                    pl.col("hdb_stn_distance")
                    .filter(pl.col("line_code") == line)
                    .min()
                    .alias(f"distance_to_nearest_ann_{line.lower()}")
                )
                for line in mrt_line_codes
            ],
            (
                pl.col("station_code")
                .filter(within_0400m, is_mrt_expr)
                .n_unique()
                .alias("ann_mrt_station_count_0400m")
            ),
            (
                pl.col("line_code")
                .filter(within_0400m, is_mrt_expr)
                .n_unique()
                .alias("ann_mrt_line_count_0400m")
            ),
            (
                pl.col("station_code")
                .filter(~within_0400m, within_0800m, is_mrt_expr)
                .n_unique()
                .alias("ann_mrt_station_count_0800m")
            ),
            (
                pl.col("line_code")
                .filter(~within_0400m, within_0800m, is_mrt_expr)
                .n_unique()
                .alias("ann_mrt_line_count_0800m")
            ),
            (
                pl.col("station_code")
                .filter(~within_0800m, within_1200m, is_mrt_expr)
                .n_unique()
                .alias("ann_mrt_station_count_1200m")
            ),
            (
                pl.col("line_code")
                .filter(~within_0800m, within_1200m, is_mrt_expr)
                .n_unique()
                .alias("ann_mrt_line_count_1200m")
            ),
        )
        .sort(["hdb_id", "_anmds"])
    )

    # Operation date section
    opnds_df = (
        mrt_df.select(pl.col("operation_date").dt.month_end().alias("_opnds"))
        .unique()
        .sort("_opnds")
    )
    opn_stn_df = opnds_df.join(mrt_df, how="cross").filter(
        pl.col("operation_date") < pl.col("_opnds")
    )

    hdb_dist_opnd_stn_agg_lf = (
        hdb_stn_dist_df.lazy()
        .join(opn_stn_df.lazy(), on="station_code", how="inner")
        .group_by(["hdb_id", "_opnds"])
        .agg(
            (
                pl.col("hdb_stn_distance")
                .filter(is_mrt_expr)
                .min()
                .alias("distance_to_nearest_opn_mrt")
            ),
            (
                pl.col("hdb_stn_distance")
                .filter(is_lrt_expr)
                .min()
                .alias("distance_to_nearest_opn_lrt")
            ),
            *[
                (
                    pl.col("hdb_stn_distance")
                    .filter(pl.col("line_code") == line)
                    .min()
                    .alias(f"distance_to_nearest_opn_{line.lower()}")
                )
                for line in mrt_line_codes
            ],
            (
                pl.col("station_code")
                .filter(within_0400m, is_mrt_expr)
                .n_unique()
                .alias("opn_mrt_station_count_0400m")
            ),
            (
                pl.col("line_code")
                .filter(within_0400m, is_mrt_expr)
                .n_unique()
                .alias("opn_mrt_line_count_0400m")
            ),
            (
                pl.col("station_code")
                .filter(~within_0400m, within_0800m, is_mrt_expr)
                .n_unique()
                .alias("opn_mrt_station_count_0800m")
            ),
            (
                pl.col("line_code")
                .filter(~within_0400m, within_0800m, is_mrt_expr)
                .n_unique()
                .alias("opn_mrt_line_count_0800m")
            ),
            (
                pl.col("station_code")
                .filter(~within_0800m, within_1200m, is_mrt_expr)
                .n_unique()
                .alias("opn_mrt_station_count_1200m")
            ),
            (
                pl.col("line_code")
                .filter(~within_0800m, within_1200m, is_mrt_expr)
                .n_unique()
                .alias("opn_mrt_line_count_1200m")
            ),
        )
        .sort(["hdb_id", "_opnds"])
    )

    hdb_dist_annd_stn_agg_latest_lf = hdb_dist_annd_stn_agg_lf.filter(
        pl.col("_anmds") == pl.col("_anmds").max()
    ).drop("_anmds")

    hdb_dist_opnd_stn_agg_latest_lf = hdb_dist_opnd_stn_agg_lf.filter(
        pl.col("_opnds") == pl.col("_opnds").max()
    ).drop("_opnds")

    hdb_stn_dist_agg_lf = hdb_dist_annd_stn_agg_latest_lf.join(
        hdb_dist_opnd_stn_agg_latest_lf, on="hdb_id", how="left"
    )

    return hdb_dist_annd_stn_agg_lf, hdb_dist_opnd_stn_agg_lf, hdb_stn_dist_agg_lf


def calculate_hdb_poi_dist_dataframe(hdb_lf: pl.DataFrame, poi_df: pl.DataFrame):
    hdb_poi_distance_expr = st.geom("hdb_point").st.distance(st.geom("poi_point"))
    hdb_poi_dist_lf = (
        hdb_lf.select("hdb_id", "hdb_point")
        .lazy()
        .join(poi_df.select("name", "poi_point").lazy(), how="cross")
        .with_columns(hdb_poi_distance_expr.alias("hdb_poi_distance"))
        .drop("hdb_point", "poi_point")
    )

    poi_names: list[str] = (
        poi_df.select("name").unique().sort("name").to_series().to_list()
    )

    return (
        hdb_poi_dist_lf.group_by("hdb_id")
        .agg(
            pl.col("hdb_poi_distance").min().alias("distance_to_nearest_poi"),
            *[
                pl.col("hdb_poi_distance")
                .filter(pl.col("name") == name)
                .first()
                .alias(f"distance_to_poi_{name.lower().replace(' ', '_')}")
                for name in poi_names
            ],
        )
        .sort("hdb_id")
        .collect()
    )


@dataclass()
class RefDataFiles:
    kind: str
    columns: list[str]
    primary_keys: list[str]
    join_keys: list[str]
    path: Path


@dataclass()
class FeaturePrepReturn:
    ref_files: list[RefDataFiles]
    feature_lazyframe: pl.LazyFrame


async def prepare_feature_frame():
    hdb_df = prepare_hdb_block_dataframe()
    mrt_df = prepare_mrt_station_dataframe()
    poi_df = prepare_poi_dataframe()

    (
        hdb_dist_annd_stn_agg_lf,
        hdb_dist_opnd_stn_agg_lf,
        hdb_stn_dist_agg_lf,
    ) = calculate_hdb_mrt_dist_frame(hdb_df, mrt_df)

    hdb_poi_dist_agg_df = calculate_hdb_poi_dist_dataframe(hdb_df, poi_df)

    resale_lf = prepare_hdb_resale_lazyframe()
    feature_lf = (
        resale_lf.join(hdb_df.lazy(), on=["block_norm", "street_norm"], how="left")
        .with_columns(
            pl.coalesce("town", "town_right").alias("town"),
            pl.coalesce("lease_commence_year", "lease_commence_year_right").alias(
                "lease_commence_year"
            ),
        )
        .drop("town_right", "lease_commence_year_right")
        .sort(["hdb_id", "_transaction_date"])
        .join_asof(
            hdb_dist_annd_stn_agg_lf,
            left_on="_transaction_date",
            right_on="_anmds",
            by="hdb_id",
            strategy="backward",
        )
        .sort(["hdb_id", "_transaction_date"])
        .join_asof(
            hdb_dist_opnd_stn_agg_lf,
            left_on="_transaction_date",
            right_on="_opnds",
            by="hdb_id",
            strategy="backward",
        )
        .join(hdb_poi_dist_agg_df.lazy(), on="hdb_id", how="left")
    )

    ref_files: list[RefDataFiles] = []

    hdb_ref_parquet_path = DATA_MODEL_DIR / "hdb_ref.parquet"
    hdb_ref_df = hdb_df.select(
        "hdb_id",
        "block_norm",
        "street_norm",
        "town",
        "lease_commence_year",
        "max_floor_lvl",
        "hdb_svy21_x",
        "hdb_svy21_y",
    )
    hdb_ref_df.write_parquet(hdb_ref_parquet_path)
    ref_files.append(
        RefDataFiles(
            kind="hdb",
            columns=hdb_ref_df.columns,
            primary_keys=["hdb_id"],
            join_keys=["hdb_id"],
            path=hdb_ref_parquet_path,
        )
    )

    hdb_stn_ref_parquet_path = DATA_MODEL_DIR / "hdb_stn_ref.parquet"
    hdb_stn_dist_agg_lf.sink_parquet(hdb_stn_ref_parquet_path)

    ref_files.append(
        RefDataFiles(
            kind="hdb_stn",
            columns=hdb_stn_dist_agg_lf.collect_schema().names(),
            primary_keys=["hdb_id"],
            join_keys=["hdb_id"],
            path=hdb_stn_ref_parquet_path,
        )
    )

    hdb_poi_ref_parquet_path = DATA_MODEL_DIR / "hdb_poi_ref.parquet"
    hdb_poi_dist_agg_df.write_parquet(hdb_poi_ref_parquet_path)
    ref_files.append(
        RefDataFiles(
            kind="hdb_poi",
            columns=hdb_poi_dist_agg_df.columns,
            primary_keys=["hdb_id"],
            join_keys=["hdb_id"],
            path=hdb_poi_ref_parquet_path,
        )
    )

    feature_lf = feature_lf.drop(
        "hdb_id",
        "hdb_point",
        "block_norm",
        "street_norm",
        "_anmds",
        "_opnds",
        "_transaction_date",
    )

    return FeaturePrepReturn(
        ref_files=ref_files,
        feature_lazyframe=feature_lf,
    )
