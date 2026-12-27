from datetime import UTC, datetime

from sqlmodel import Session, select

from application.features.ml_data.models import (
    GetMrtStagesResponse,
    GetPoisResponse,
    MrtStage,
    PointOfInterest,
    SourceState,
)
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


def update_source_state(session: Session, source: IngestSources, row_count: int):
    state = session.exec(
        select(SourceState).where(SourceState.source == source.value)
    ).first()
    if state is None:
        state = SourceState(source=source.value)

    state.last_ingested_at = datetime.now(UTC)
    state.row_count = row_count
    session.add(state)
