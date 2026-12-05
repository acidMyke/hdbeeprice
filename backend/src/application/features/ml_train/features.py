from dataclasses import dataclass
from typing import Final, Literal


@dataclass(frozen=True, slots=True)
class FeatureSpec:
    id: str

    # Data definition
    dtype: Literal["numerical", "categorical"]
    source: Literal["raw", "eng"]

    # For humans only
    unit: str | None = None
    label: str | None = None


# HDB Resale Features
HDB_RESALE_FEATURE_SPECS: Final[tuple[FeatureSpec, ...]] = (
    FeatureSpec(
        id="transaction_month",
        dtype="numerical",
        source="eng",
        unit="month",
    ),
    FeatureSpec(
        id="transaction_year",
        dtype="numerical",
        source="eng",
        unit="year",
    ),
    FeatureSpec(
        id="transaction_quarter",
        dtype="numerical",
        source="eng",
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
        source="eng",
        unit="storey",
    ),
    FeatureSpec(
        id="floor_area_sqm",
        dtype="numerical",
        source="raw",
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
        source="eng",
        unit="years",
    ),
)
