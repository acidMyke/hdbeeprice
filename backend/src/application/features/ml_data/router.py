from fastapi import APIRouter

from application.core.database import DatabaseSession, MLDatabaseSession
from application.core.pathings import TMP_DIR
from application.core.storage import ObjectStoreDep, stream_store_to_local
from application.features.ml_data.models import MlDataIngest
from application.features.ml_data.paths import (
    WORKER_GET_DATA_PATH,
    WORKER_REGISTER_DATA_PATH,
)
from application.features.ml_data.service import get_internal_ml_data
from application.features.ml_data.slim_models import (
    RegisterMlDataPayload,
    RegisterMlDataResponse,
)
from application.features.ml_worker.deps import WorkerJobDep, WorkerMachineDep
from application.features.ml_worker.services import register_artifect

router = APIRouter()


@router.get(WORKER_GET_DATA_PATH)
def get_data(session: DatabaseSession, machine: WorkerMachineDep, dataset_id: str):
    return get_internal_ml_data(session, machine, dataset_id)


@router.post(WORKER_REGISTER_DATA_PATH)
async def worker_register_ml_data(
    session: DatabaseSession,
    ml_session: MLDatabaseSession,
    store: ObjectStoreDep,
    job: WorkerJobDep,
    payload: RegisterMlDataPayload,
) -> RegisterMlDataResponse:

    artifect_id = register_artifect(session, job.id, payload.artifect, commit=False)

    ingest = MlDataIngest(
        source=payload.source.value,
        row_count=payload.row_count,
        artifect_id=artifect_id,
        job_id=job.id,
    )
    session.add(ingest)
    local_parquet_path = TMP_DIR / payload.artifect.key.replace("/", "-")
    if not local_parquet_path.is_file():
        get_result = await store.get_async(payload.artifect.key)
        await stream_store_to_local(get_result, local_parquet_path)

    # TODO dump the data via ADBC, to postgres

    return RegisterMlDataResponse(
        id=ingest.id,
        source=payload.source,
        artifect_id=artifect_id,
    )
