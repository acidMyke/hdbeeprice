from fastapi import APIRouter, BackgroundTasks, status

from application.core.database import DatabaseSession
from application.core.storage import ObjectStoreDep
from application.features.ml_data.importer import ML_DATASET_MODELS, import_ml_data
from application.features.ml_data.models import MlDataIngest
from application.features.ml_data.paths import (
    WORKER_GET_DATA_PATH,
    WORKER_REGISTER_DATA_PATH,
)
from application.features.ml_data.service import (
    get_ingest_statuses,
    get_internal_ml_data,
    update_source_state,
)
from application.features.ml_data.slim_models import (
    IngestStatus,
    MlDataIngestStatus,
    RegisterMlDataPayload,
    RegisterMlDataResponse,
)
from application.features.ml_worker.deps import WorkerJobDep, WorkerMachineDep
from application.features.ml_worker.services import register_artifect

router = APIRouter()


@router.get(WORKER_GET_DATA_PATH)
def get_data(session: DatabaseSession, machine: WorkerMachineDep, dataset_id: str):
    return get_internal_ml_data(session, machine, dataset_id)


@router.post(WORKER_REGISTER_DATA_PATH, status_code=status.HTTP_202_ACCEPTED)
def worker_register_ml_data(
    session: DatabaseSession,
    store: ObjectStoreDep,
    job: WorkerJobDep,
    payload: RegisterMlDataPayload,
    background_tasks: BackgroundTasks,
) -> RegisterMlDataResponse:
    artifect_id = register_artifect(session, job.id, payload.artifect, commit=False)
    ingest = MlDataIngest(
        source=payload.source.value,
        row_count=payload.row_count,
        artifect_id=artifect_id,
        job_id=job.id,
    )
    session.add(ingest)

    # The other sources are only recorded, their files stay in the storage
    needs_import = payload.source in ML_DATASET_MODELS
    if not needs_import:
        ingest.status = IngestStatus.SUCCEEDED
        update_source_state(session, ingest)

    # The session stays open until the background task ends. Reading a model after the
    # commit would take a connection again and keep it for the whole import
    response = RegisterMlDataResponse(
        id=ingest.id,
        source=payload.source,
        artifect_id=artifect_id,
        status=ingest.status,
    )
    session.commit()

    if needs_import:
        background_tasks.add_task(import_ml_data, response.id, store)
    return response


@router.get(WORKER_REGISTER_DATA_PATH)
def worker_get_ml_data_statuses(
    session: DatabaseSession, job: WorkerJobDep
) -> list[MlDataIngestStatus]:
    return get_ingest_statuses(session, job.id)
