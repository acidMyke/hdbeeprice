from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import ColumnElement
from sqlalchemy import select as sa_select
from sqlmodel import Session, col, func, or_, select

from application.features.ml_data.models import (
    FloorAreaRange,
    GetMrtStagesResponse,
    GetPoisResponse,
    IngestedHdbBlock,
    IngestedHdbResale,
    IngestedMrtStation,
    MlDataIngest,
    MrtStage,
    NearbyMrtStation,
    PointOfInterest,
    ResaleLimits,
    SourceState,
    TownPricePerSqm,
)
from application.features.ml_data.slim_models import MlDataIngestStatus
from application.features.ml_data.source import (
    MRT_STAGE_DATASET_ID,
    POI_DATASET_ID,
    IngestSources,
)
from application.features.ml_worker.models import WorkerMachine


def get_internal_ml_data(session: Session, machine: WorkerMachine, dataset_id: str):
    if dataset_id == MRT_STAGE_DATASET_ID:
        stages = session.exec(select(MrtStage)).all()
        return [
            GetMrtStagesResponse(
                line_prefix=s.line_prefix,
                station_numbers=s.station_numbers,
                announced_date=s.announced_date,
                operation_date=s.operation_date,
                station_locations=s.station_locations,
            )
            for s in stages
        ]
    elif dataset_id == POI_DATASET_ID:
        pois = session.exec(select(PointOfInterest)).all()
        return [
            GetPoisResponse(
                name=p.name,
                category=p.category,
                latitude=p.latitude,
                longitude=p.longitude,
            )
            for p in pois
        ]
    else:
        raise NotImplementedError()


def get_ingest_statuses(session: Session, job_id: UUID) -> list[MlDataIngestStatus]:
    stmt = select(MlDataIngest).where(MlDataIngest.job_id == job_id)
    return [
        MlDataIngestStatus(
            source=IngestSources(ingest.source),
            status=ingest.status,
            error_msg=ingest.error_msg,
        )
        for ingest in session.exec(stmt).all()
    ]


def update_source_state(session: Session, ingest: MlDataIngest):
    state = session.exec(
        select(SourceState).where(SourceState.source == ingest.source)
    ).first()
    if state is None:
        state = SourceState(source=ingest.source)

    state.last_ingested_at = datetime.now(UTC)
    state.row_count = ingest.row_count
    session.add(state)


def get_last_ingested_at(
    db: Session, source: IngestSources = IngestSources.HDB_RESALE_CLEAN
) -> datetime | None:
    stmt = select(SourceState.last_ingested_at).where(
        SourceState.source == source.value
    )
    return db.exec(stmt).first()


def get_recent_months(count: int) -> list[str]:
    now = datetime.now(UTC)
    current = now.year * 12 + now.month - 1
    return [
        f"{month // 12}-{month % 12 + 1:02d}"
        for month in range(current - count + 1, current + 1)
    ]


STREET_ABBREVIATIONS = {
    "AVENUE": "AVE",
    "BUKIT": "BT",
    "CENTRAL": "CTRL",
    "CLOSE": "CL",
    "COMMONWEALTH": "CWEALTH",
    "CRESCENT": "CRES",
    "DRIVE": "DR",
    "GARDEN": "GDN",
    "GARDENS": "GDNS",
    "HEIGHTS": "HTS",
    "JALAN": "JLN",
    "KAMPONG": "KG",
    "LORONG": "LOR",
    "MARKET": "MKT",
    "NORTH": "NTH",
    "PARK": "PK",
    "PLACE": "PL",
    "ROAD": "RD",
    "SAINT": "ST.",
    "SOUTH": "STH",
    "SQUARE": "SQ",
    "STREET": "ST",
    "TANJONG": "TG",
    "TERRACE": "TER",
    "UPPER": "UPP",
}
MIN_ABBREVIATED_LENGTH = 3


def _street_has_word(word: str) -> ColumnElement[bool]:
    street = func.concat(
        " ", func.replace(col(IngestedHdbBlock.street_norm), "'", ""), " "
    )
    short_forms = [
        short
        for full, short in STREET_ABBREVIATIONS.items()
        if len(word) >= MIN_ABBREVIATED_LENGTH and full.startswith(word)
    ]
    return or_(
        street.contains(f" {word}", autoescape=True),
        *(street.contains(f" {short} ") for short in short_forms),
    )


def search_streets(
    ml_db: Session, street_words: list[str], limit: int
) -> list[tuple[str, str]]:
    street = col(IngestedHdbBlock.street_norm)
    stmt = (
        select(IngestedHdbBlock.street_norm, IngestedHdbBlock.town)
        .where(col(IngestedHdbBlock.residential), *map(_street_has_word, street_words))
        .group_by(street, col(IngestedHdbBlock.town))
        # Shorter names first, so that AVE 10 comes after AVE 9
        .order_by(func.length(street), street)
        .limit(limit)
    )
    return list(ml_db.exec(stmt).all())


def search_blocks_by_number(
    ml_db: Session, number: str, street_words: list[str], limit: int
) -> list[IngestedHdbBlock]:
    block = col(IngestedHdbBlock.block_norm)
    block_number = number.lstrip("0") or number
    matches = block.startswith(block_number)
    if not street_words:
        matches |= col(IngestedHdbBlock.postal_code).startswith(number)

    stmt = (
        select(IngestedHdbBlock)
        .where(
            col(IngestedHdbBlock.residential),
            matches,
            *map(_street_has_word, street_words),
        )
        .order_by(
            (block == block_number).desc(),
            func.length(block),
            block,
            col(IngestedHdbBlock.street_norm),
        )
        .limit(limit)
    )
    return list(ml_db.exec(stmt).all())


def get_hdb_block_by_postal_code(
    ml_db: Session, postal_code: str
) -> IngestedHdbBlock | None:
    stmt = select(IngestedHdbBlock).where(IngestedHdbBlock.postal_code == postal_code)
    return ml_db.exec(stmt).first()


def search_residential_blocks(
    ml_db: Session, postal_code_prefix: str, limit: int
) -> list[IngestedHdbBlock]:
    postal_code = col(IngestedHdbBlock.postal_code)
    stmt = (
        select(IngestedHdbBlock)
        .where(
            col(IngestedHdbBlock.residential),
            postal_code.startswith(postal_code_prefix),
        )
        .distinct(postal_code)
        .order_by(postal_code, col(IngestedHdbBlock.id))
        .limit(limit)
    )
    return list(ml_db.exec(stmt).all())


def get_flat_types_sold_in_block(ml_db: Session, block: IngestedHdbBlock) -> list[str]:
    stmt = (
        select(IngestedHdbResale.flat_type)
        .where(
            IngestedHdbResale.street_norm == block.street_norm,
            IngestedHdbResale.block_norm == block.block_norm,
        )
        .distinct()
        .order_by(IngestedHdbResale.flat_type)
    )
    return list(ml_db.exec(stmt).all())


def get_common_flat_model_in_block(
    ml_db: Session, block: IngestedHdbBlock, flat_type: str
) -> str | None:
    stmt = (
        select(IngestedHdbResale.flat_model)
        .where(
            IngestedHdbResale.street_norm == block.street_norm,
            IngestedHdbResale.block_norm == block.block_norm,
            IngestedHdbResale.flat_type == flat_type,
        )
        .group_by(IngestedHdbResale.flat_model)
        .order_by(func.count().desc(), IngestedHdbResale.flat_model)
    )
    return ml_db.exec(stmt).first()


def get_common_flat_model_in_town(
    ml_db: Session, town: str, flat_type: str
) -> str | None:
    stmt = (
        select(IngestedHdbResale.flat_model)
        .where(
            IngestedHdbResale.town == town,
            IngestedHdbResale.flat_type == flat_type,
        )
        .group_by(IngestedHdbResale.flat_model)
        .order_by(func.count().desc(), IngestedHdbResale.flat_model)
    )
    return ml_db.exec(stmt).first()


def get_resale_limits(ml_db: Session) -> ResaleLimits:
    group_cols = (
        col(IngestedHdbResale.flat_type),
        col(IngestedHdbResale.storey_min),
        col(IngestedHdbResale.storey_range),
    )
    stmt = sa_select(
        *group_cols,
        func.min(IngestedHdbResale.floor_area_sqm),
        func.max(IngestedHdbResale.floor_area_sqm),
        func.min(IngestedHdbResale.lease_commence_year),
        func.max(IngestedHdbResale.lease_commence_year),
    ).group_by(*group_cols)
    # Ignore deprecation strikethrough here, im using sqlalchemy select instead of sqlmodel select
    rows = ml_db.execute(stmt).all()

    areas: dict[str, FloorAreaRange] = {}
    for flat_type, _, _, area_min, area_max, _, _ in rows:
        area = areas.setdefault(flat_type, FloorAreaRange(min=area_min, max=area_max))
        area.min = min(area.min, area_min)
        area.max = max(area.max, area_max)

    storeys = sorted(
        {(storey_min, storey_range) for _, storey_min, storey_range, *_ in rows}
    )
    return ResaleLimits(
        floor_area=FloorAreaRange(
            min=min(area.min for area in areas.values()),
            max=max(area.max for area in areas.values()),
        ),
        floor_area_by_flat_type=areas,
        storey_ranges=[storey_range for _, storey_range in storeys],
        lease_commence_year_min=min(row[5] for row in rows),
        lease_commence_year_max=max(row[6] for row in rows),
    )


def get_recent_sales(
    ml_db: Session, town: str, flat_type: str, from_month: str
) -> list[IngestedHdbResale]:
    stmt = (
        select(IngestedHdbResale)
        .where(
            IngestedHdbResale.town == town,
            IngestedHdbResale.flat_type == flat_type,
            IngestedHdbResale.month >= from_month,
        )
        .order_by(col(IngestedHdbResale.month).desc(), col(IngestedHdbResale.id))
    )
    return list(ml_db.exec(stmt).all())


def get_sales_at(
    ml_db: Session, street: str, block: str | None, from_month: str
) -> list[IngestedHdbResale]:
    stmt = (
        select(IngestedHdbResale)
        .where(
            IngestedHdbResale.street_norm == street,
            IngestedHdbResale.month >= from_month,
        )
        .order_by(col(IngestedHdbResale.month).desc(), col(IngestedHdbResale.id))
    )
    if block is not None:
        stmt = stmt.where(IngestedHdbResale.block_norm == block)
    return list(ml_db.exec(stmt).all())


def get_nearby_mrt_stations(
    ml_db: Session, block: IngestedHdbBlock, radius_m: float = 1000
) -> list[NearbyMrtStation]:
    if block.svy21_point is None:
        return []

    station_point = col(IngestedMrtStation.svy21_point)
    distance = func.ST_Distance(station_point, block.svy21_point)
    stmt = (
        select(IngestedMrtStation, distance)
        .where(func.ST_DWithin(station_point, block.svy21_point, radius_m))
        .order_by(distance, col(IngestedMrtStation.station_code))
    )
    return [
        NearbyMrtStation(
            station_name=station.station_name,
            station_code=station.station_code,
            line_code=station.line_code,
            type=station.type,
            latitude=station.latitude,
            longitude=station.longitude,
            announced_date=station.announced_date,
            operation_date=station.operation_date,
            distance_m=distance_m,
        )
        for station, distance_m in ml_db.exec(stmt).all()
    ]


def get_price_per_sqm_by_town(
    ml_db: Session, flat_type: str | None = None, months: int = 12
) -> list[TownPricePerSqm]:
    median = func.percentile_cont(0.5).within_group(
        col(IngestedHdbResale.price_per_sqm)
    )
    stmt = (
        select(IngestedHdbResale.town, median, func.count())
        .where(IngestedHdbResale.month >= get_recent_months(months)[0])
        .group_by(col(IngestedHdbResale.town))
        .order_by(col(IngestedHdbResale.town))
    )
    if flat_type is not None:
        stmt = stmt.where(IngestedHdbResale.flat_type == flat_type)

    return [
        TownPricePerSqm(town=town, median_price_per_sqm=price, sale_count=count)
        for town, price, count in ml_db.exec(stmt).all()
    ]
