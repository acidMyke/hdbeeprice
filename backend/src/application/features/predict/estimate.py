import logging
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import NamedTuple
from zoneinfo import ZoneInfo

import polars as pl
import xgboost as xgb
from fastapi import status
from sqlmodel import Session

from application.core.api_error import ApiError, ApiErrorCode
from application.features.ml_data.models import IngestedHdbBlock
from application.features.ml_data.service import (
    get_common_flat_model_in_block,
    get_common_flat_model_in_town,
    get_flat_types_sold_in_block,
    get_hdb_block_by_postal_code,
    get_resale_limits,
)
from application.features.ml_model.loader import ModelUnavailableError
from application.features.ml_model.singleton import (
    LoadedModel,
    ModelInfo,
    ModelRegistry,
)
from application.features.predict.models import (
    EstimateOptions,
    EstimateRequest,
    EstimateWarning,
    EstimateWarningCode,
    FlatModelSource,
    FloorAreaLimits,
    LeaseCommenceYearLimits,
    LeaseCommenceYearSource,
    ModelSummary,
    ResolvedInputs,
)

logger = logging.getLogger(__name__)

SINGAPORE = ZoneInfo("Asia/Singapore")
LEASE_YEARS = 99
# Only the start year is known. HDB counts from the start month, which is June on average
LEASE_START_MONTH_OFFSET = 6
PRICE_STEP = 1000
# Same as flat_type_to_room_count_expr in ml.ingest.plexp, which cannot be imported here
DEFAULT_ROOM_COUNT = 4
ROOM_COUNTS = {
    "1 ROOM": 1,
    "2 ROOM": 2,
    "3 ROOM": 3,
    "4 ROOM": 4,
    "5 ROOM": 5,
    "EXECUTIVE": 5,
    "MULTI-GENERATION": 6,
}

_STOREY_RANGE_PATTERN = re.compile(r"(\d+)\s+TO\s+(\d+)")


class StoreyRange(NamedTuple):
    lowest: int
    highest: int
    middle: float


def parse_storey_range(storey_range: str) -> StoreyRange:
    match = _STOREY_RANGE_PATTERN.fullmatch(storey_range.strip())
    if match is None:
        raise ValueError(f"Not a storey range: {storey_range!r}")

    lowest, highest = int(match[1]), int(match[2])
    return StoreyRange(lowest, highest, (lowest + highest) / 2.0)


def calculate_remaining_lease_years(
    lease_commence_year: int, valuation_month: date
) -> float:
    lease_end_year = lease_commence_year + LEASE_YEARS
    total_months = (
        (lease_end_year - valuation_month.year) * 12
        - (valuation_month.month - 1)
        + LEASE_START_MONTH_OFFSET
    )
    years, months = divmod(min(total_months, LEASE_YEARS * 12), 12)
    return years + months / 12.0


def round_price(price: float) -> int:
    return round(price / PRICE_STEP) * PRICE_STEP


def calculate_price_per_sqm(price: float, floor_area_sqm: float) -> int:
    return round(price / floor_area_sqm)


@dataclass(frozen=True)
class ResolvedEstimate:
    block: IngestedHdbBlock
    inputs: ResolvedInputs
    warnings: list[EstimateWarning]


def _resolve_inputs(
    ml_db: Session, model: LoadedModel, payload: EstimateRequest
) -> ResolvedEstimate:
    categories = model.model_info.categories
    flat_type = payload.flat_type
    warnings: list[EstimateWarning] = []

    block = get_hdb_block_by_postal_code(ml_db, payload.postal_code)
    if block is None:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ApiErrorCode.POSTAL_CODE_NOT_FOUND,
            "There is no HDB block with this postal code",
            "postal_code",
        )

    is_known_to_model = block.town in categories["town"] and all(
        block.id in reference.frame["hdb_id"] for reference in model.references
    )
    if not block.residential or not is_known_to_model:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ApiErrorCode.BLOCK_NOT_SUPPORTED,
            "We cannot estimate prices for this block yet",
            "postal_code",
        )

    if flat_type not in categories["flat_type"]:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ApiErrorCode.VALUE_NOT_SUPPORTED,
            "This flat type is not available, please pick another one",
            "flat_type",
        )
    if flat_type not in get_flat_types_sold_in_block(ml_db, block):
        warnings.append(
            EstimateWarning(
                code=EstimateWarningCode.FLAT_TYPE_NOT_SOLD_IN_BLOCK,
                message=f"There are no past sales of {flat_type} flats in this block",
            )
        )

    limits = get_resale_limits(ml_db)
    area = limits.floor_area
    if not area.min <= payload.floor_area_sqm <= area.max:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ApiErrorCode.FLOOR_AREA_OUT_OF_RANGE,
            f"Floor area must be between {area.min:g} and {area.max:g} sqm",
            "floor_area_sqm",
        )
    usual = limits.floor_area_by_flat_type.get(flat_type)
    if usual and not usual.min <= payload.floor_area_sqm <= usual.max:
        warnings.append(
            EstimateWarning(
                code=EstimateWarningCode.FLOOR_AREA_UNUSUAL,
                message=f"Past sales of {flat_type} flats are between "
                f"{usual.min:g} and {usual.max:g} sqm",
            )
        )

    if payload.storey_range not in limits.storey_ranges:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ApiErrorCode.VALUE_NOT_SUPPORTED,
            "This storey range is not available, please pick another one",
            "storey_range",
        )
    # The top range often ends above the block, "10 TO 12" is valid with 11 floors
    if parse_storey_range(payload.storey_range).lowest > block.max_floor_lvl:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ApiErrorCode.STOREY_ABOVE_BLOCK,
            f"The highest floor of this block is {block.max_floor_lvl}",
            "storey_range",
        )

    flat_model, flat_model_source = payload.flat_model, FlatModelSource.INPUT
    if flat_model is None:
        flat_model = get_common_flat_model_in_block(ml_db, block, flat_type)
        flat_model_source = FlatModelSource.BLOCK_SALES
        if flat_model not in categories["flat_model"]:
            flat_model = get_common_flat_model_in_town(ml_db, block.town, flat_type)
            flat_model_source = FlatModelSource.TOWN_SALES
        if flat_model not in categories["flat_model"]:
            raise ApiError(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                ApiErrorCode.FLAT_MODEL_REQUIRED,
                "There are no similar past sales, please pick the flat model",
                "flat_model",
            )
        place = "block" if flat_model_source == FlatModelSource.BLOCK_SALES else "town"
        warnings.append(
            EstimateWarning(
                code=EstimateWarningCode.FLAT_MODEL_ASSUMED,
                message=f"We assumed the flat model {flat_model}, the most common one "
                f"for {flat_type} flats in this {place}",
            )
        )
    elif flat_model not in categories["flat_model"]:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ApiErrorCode.VALUE_NOT_SUPPORTED,
            "This flat model is not available, please pick another one",
            "flat_model",
        )

    year_min = limits.lease_commence_year_min
    year_max = limits.lease_commence_year_max
    lease_year, lease_year_source = (
        payload.lease_commence_year,
        LeaseCommenceYearSource.INPUT,
    )
    if lease_year is None:
        lease_year = block.lease_commence_year
        lease_year_source = LeaseCommenceYearSource.BLOCK
        if not year_min <= lease_year <= year_max:
            raise ApiError(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                ApiErrorCode.LEASE_COMMENCE_YEAR_REQUIRED,
                f"Please enter the lease commence year, between {year_min} and {year_max}",
                "lease_commence_year",
            )
    elif not year_min <= lease_year <= year_max:
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ApiErrorCode.LEASE_COMMENCE_YEAR_OUT_OF_RANGE,
            f"Lease commence year must be between {year_min} and {year_max}",
            "lease_commence_year",
        )

    inputs = ResolvedInputs(
        postal_code=payload.postal_code,
        flat_type=flat_type,
        flat_model=flat_model,
        flat_model_source=flat_model_source,
        floor_area_sqm=payload.floor_area_sqm,
        storey_range=payload.storey_range,
        lease_commence_year=lease_year,
        lease_commence_year_source=lease_year_source,
    )
    return ResolvedEstimate(block=block, inputs=inputs, warnings=warnings)


@dataclass(frozen=True)
class Estimate:
    price: int
    price_per_sqm: int
    remaining_lease_years: float
    valuation_month: date
    resolved: ResolvedEstimate
    model_info: ModelInfo


def estimate(
    session: Session,
    registry: ModelRegistry,
    inputs: EstimateRequest,
    as_of: date | None = None,
) -> Estimate:
    model = registry.current
    if model is None:
        raise ModelUnavailableError("No model is loaded")

    month = (as_of or datetime.now(SINGAPORE).date()).replace(day=1)
    resolved = _resolve_inputs(session, model, inputs)
    block, flat = resolved.block, resolved.inputs
    remaining_lease_years = calculate_remaining_lease_years(
        flat.lease_commence_year, month
    )

    row = pl.DataFrame(
        {
            "hdb_id": block.id,
            "transaction_month": month.month,
            "transaction_year": month.year,
            "transaction_quarter": (month.month - 1) // 3 + 1,
            "town": block.town,
            "flat_type": flat.flat_type,
            "flat_model": flat.flat_model,
            "storey_mid": parse_storey_range(flat.storey_range).middle,
            "floor_area_sqm": flat.floor_area_sqm,
            "floor_area_per_room": flat.floor_area_sqm
            / ROOM_COUNTS.get(flat.flat_type, DEFAULT_ROOM_COUNT),
            "lease_commence_year": flat.lease_commence_year,
            "remaining_lease_years": remaining_lease_years,
        }
    )
    empty_for_all_blocks: set[str] = set()
    for reference in model.references:
        frame, keys = reference.frame, reference.join_keys
        known = [name for name in row.columns if name not in keys]
        row = row.join(frame.drop(known, strict=False), on=keys, how="left")
        empty_for_all_blocks.update(
            name for name in frame.columns if frame[name].null_count() == frame.height
        )

    features = model.model_info.features
    row = row.select(features).with_columns(
        pl.col(name).cast(pl.Enum(values))
        for name, values in model.model_info.categories.items()
    )

    # The distance to a line that is not open yet is empty for all blocks, also in training
    empty = [
        name
        for name in features
        if row[name].null_count() and name not in empty_for_all_blocks
    ]
    if empty:
        logger.warning("Block %s has empty features: %s", block.id, ", ".join(empty))
        raise ApiError(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            ApiErrorCode.BLOCK_NOT_SUPPORTED,
            "We cannot estimate prices for this block yet",
            "postal_code",
        )

    matrix = xgb.DMatrix(row, feature_names=features, enable_categorical=True)
    price = round_price(float(model.actual_model.predict(matrix)[0]))
    return Estimate(
        price=price,
        price_per_sqm=calculate_price_per_sqm(price, flat.floor_area_sqm),
        remaining_lease_years=remaining_lease_years,
        valuation_month=month,
        resolved=resolved,
        model_info=model.model_info,
    )


def get_estimate_options(ml_db: Session, model: LoadedModel) -> EstimateOptions:
    info = model.model_info
    limits = get_resale_limits(ml_db)
    return EstimateOptions(
        flat_types=info.categories["flat_type"],
        flat_models=info.categories["flat_model"],
        storey_ranges=limits.storey_ranges,
        floor_area_sqm=FloorAreaLimits(
            min=limits.floor_area.min, max=limits.floor_area.max
        ),
        lease_commence_year=LeaseCommenceYearLimits(
            min=limits.lease_commence_year_min, max=limits.lease_commence_year_max
        ),
        model=ModelSummary(
            id=info.id, trained_to_month=info.trained_to_month, accuracy=info.accuracy
        ),
    )
