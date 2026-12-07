from sqlmodel import Session, select

from application.features.ml_data.models import GetMrtStagesResponse, MrtStage
from application.features.ml_data.source import MRT_STAGE_DATASET_ID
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
            )
            for s in stages
        ]
    else:
        raise NotImplementedError()
