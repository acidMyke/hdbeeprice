from datetime import UTC, datetime
from uuid import UUID

from sqlmodel import Session, col, func, select

from application.features.ml_data.models import (
    GetMrtStagesResponse,
    GetPoisResponse,
    IngestedHdbBlock,
    IngestedHdbResale,
    IngestedMrtStation,
    MlDataIngest,
    MrtStage,
    NearbyMrtStation,
    PointOfInterest,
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


def _first_month(months: int) -> str:
    now = datetime.now(UTC)
    year, month_idx = divmod(now.year * 12 + now.month - months, 12)
    return f"{year}-{month_idx + 1:02d}"


def get_hdb_block_by_postal_code(
    ml_db: Session, postal_code: str
) -> IngestedHdbBlock | None:
    stmt = select(IngestedHdbBlock).where(IngestedHdbBlock.postal_code == postal_code)
    return ml_db.exec(stmt).first()


def get_recent_sales(
    ml_db: Session, town: str, flat_type: str, months: int = 12
) -> list[IngestedHdbResale]:
    stmt = (
        select(IngestedHdbResale)
        .where(
            IngestedHdbResale.town == town,
            IngestedHdbResale.flat_type == flat_type,
            IngestedHdbResale.month >= _first_month(months),
        )
        .order_by(col(IngestedHdbResale.month).desc(), col(IngestedHdbResale.id))
    )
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
        .where(IngestedHdbResale.month >= _first_month(months))
        .group_by(col(IngestedHdbResale.town))
        .order_by(col(IngestedHdbResale.town))
    )
    if flat_type is not None:
        stmt = stmt.where(IngestedHdbResale.flat_type == flat_type)

    return [
        TownPricePerSqm(town=town, median_price_per_sqm=price, sale_count=count)
        for town, price, count in ml_db.exec(stmt).all()
    ]
