from dataclasses import dataclass
from typing import Final, Literal


@dataclass(frozen=True, slots=True)
class FeatureSpec:
    id: str

    # Data definition
    dtype: Literal["numerical", "categorical"]
    source: Literal["raw", "eng"] = "eng"

    # For humans only
    unit: str | None = None
    label: str | None = None


# HDB Resale Features
HDB_RESALE_FEATURE_SPECS: Final[tuple[FeatureSpec, ...]] = (
    FeatureSpec(
        id="transaction_month",
        dtype="numerical",
        unit="month",
    ),
    FeatureSpec(
        id="transaction_year",
        dtype="numerical",
        unit="year",
    ),
    FeatureSpec(
        id="transaction_quarter",
        dtype="numerical",
        unit="quarter",
    ),
    FeatureSpec(
        id="town",
        dtype="categorical",
        source="raw",
    ),
    FeatureSpec(
        id="flat_type",
        dtype="categorical",
        source="raw",
    ),
    FeatureSpec(
        id="storey_mid",
        dtype="numerical",
        unit="storey",
    ),
    FeatureSpec(
        id="floor_area_sqm",
        dtype="numerical",
        source="raw",
        unit="sqm",
    ),
    FeatureSpec(
        id="floor_area_per_room",
        dtype="numerical",
        unit="sqm",
    ),
    FeatureSpec(
        id="flat_model",
        dtype="categorical",
        source="raw",
    ),
    FeatureSpec(
        id="lease_commence_year",
        dtype="numerical",
        source="raw",
        unit="year",
    ),
    FeatureSpec(
        id="remaining_lease_years",
        dtype="numerical",
        unit="years",
    ),
    FeatureSpec(
        id="max_floor_lvl",
        dtype="numerical",
        unit="storey",
    ),
    FeatureSpec(
        id="hdb_svy21_x",
        dtype="numerical",
        unit="m",
    ),
    FeatureSpec(
        id="hdb_svy21_y",
        dtype="numerical",
        unit="m",
    ),
)

MRT__FEATURE_SPECS = (
    FeatureSpec(
        id="distance_to_nearest_mrt",
        dtype="numerical",
        unit="m",
    ),
    FeatureSpec(
        id="distance_to_nearest_lrt",
        dtype="numerical",
        unit="m",
    ),
    FeatureSpec(
        id="distance_to_nearest_mrt_interchange", # NOT IMPLEMENTED YET
        dtype="numerical",
        unit="m",
    ),
    FeatureSpec(
        id="mrt_station_count_1km",
        dtype="numerical",
        unit="count",
    ),
    FeatureSpec(
        id="mrt_line_count_1km",
        dtype="numerical",
        unit="count",
    ), # implemented until here
    FeatureSpec(
        id="distance_to_nearest_mrt_nsl",
        dtype="numerical",
        unit="m",
    ),
    FeatureSpec(
        id="distance_to_nearest_mrt_ewl",
        dtype="numerical",
        unit="m",
    ),
    FeatureSpec(
        id="distance_to_nearest_mrt_nel",
        dtype="numerical",
        unit="m",
    ),
    FeatureSpec(
        id="distance_to_nearest_mrt_ccl",
        dtype="numerical",
        unit="m",
    ),
    FeatureSpec(
        id="distance_to_nearest_mrt_dtl",
        dtype="numerical",
        unit="m",
    ),
    FeatureSpec(
        id="distance_to_nearest_mrt_tel",
        dtype="numerical",
        unit="m",
    ),
    FeatureSpec(
        id="distance_to_nearest_mrt_jrl",
        dtype="numerical",
        unit="m",
    ),
    FeatureSpec(
        id="distance_to_nearest_mrt_crl",
        dtype="numerical",
        unit="m",
    ),
)

FULL_FEATURE_SPECS: Final[tuple[FeatureSpec, ...]] = (
    *HDB_RESALE_FEATURE_SPECS,
    *MRT__FEATURE_SPECS,
)
