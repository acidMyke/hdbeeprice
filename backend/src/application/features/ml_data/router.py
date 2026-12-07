from fastapi import APIRouter, Depends
from sqlmodel import select

from application.core.database import DatabaseSession
from application.features.ml_data.models import GetMrtStagesResponse, MrtStage
from application.features.ml_data.source import MRT_STAGE_DATASET_ID
from application.features.ml_worker.deps import get_worker_machine
from application.features.ml_worker.paths import WORKER_GET_DATA_PATH

router = APIRouter()


@router.get(WORKER_GET_DATA_PATH, dependencies=[Depends(get_worker_machine)])
def get_data(session: DatabaseSession, dataset_id: str):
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
