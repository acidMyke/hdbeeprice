from pathlib import Path
from typing import TYPE_CHECKING

import polars as pl
from fastapi import APIRouter
from sqlmodel import SQLModel

from application.core.database import DatabaseSession, MlAdbcConnectionDep
from application.core.pathings import TMP_DIR
from application.core.storage import ObjectStoreDep, stream_store_to_local
from application.features.ml_data.models import (
    IngestedHdbBlock,
    IngestedHdbResale,
    IngestedMrtStation,
    MlDataIngest,
)
from application.features.ml_data.paths import (
    WORKER_GET_DATA_PATH,
    WORKER_REGISTER_DATA_PATH,
)
from application.features.ml_data.service import (
    get_internal_ml_data,
    update_source_state,
)
from application.features.ml_data.slim_models import (
    RegisterMlDataPayload,
    RegisterMlDataResponse,
)
from application.features.ml_data.source import IngestSources
from application.features.ml_worker.deps import WorkerJobDep, WorkerMachineDep
from application.features.ml_worker.services import register_artifect

router = APIRouter()


@router.get(WORKER_GET_DATA_PATH)
def get_data(session: DatabaseSession, machine: WorkerMachineDep, dataset_id: str):
    return get_internal_ml_data(session, machine, dataset_id)


if TYPE_CHECKING:
    from adbc_driver_postgresql.dbapi import Connection

ML_DATASET_MODELS: dict[IngestSources, type[SQLModel]] = {
    IngestSources.HDB: IngestedHdbBlock,
    IngestSources.MRT: IngestedMrtStation,
    IngestSources.HDB_RESALE_CLEAN: IngestedHdbResale,
}


def _import_data_to_db(
    ml_connection: Connection, source: IngestSources, local_parquet_path: Path
):
    if source not in ML_DATASET_MODELS:
        return -1

    model = ML_DATASET_MODELS[source]
    table_name = str(model.__tablename__)

    # dump the data via ADBC, to postgres
    arrow_table = pl.read_parquet(local_parquet_path).to_arrow()
    with ml_connection.cursor() as cursor:
        cursor.execute(f"DELETE FROM {table_name}")
        num_rows = cursor.adbc_ingest(
            table_name=table_name,
            data=arrow_table,
            mode="append",
        )

    return num_rows


@router.post(WORKER_REGISTER_DATA_PATH)
async def worker_register_ml_data(
    session: DatabaseSession,
    ml_connection: MlAdbcConnectionDep,
    store: ObjectStoreDep,
    job: WorkerJobDep,
    payload: RegisterMlDataPayload,
) -> RegisterMlDataResponse:

    artifect_id = register_artifect(session, job.id, payload.artifect, commit=False)

    local_parquet_path = TMP_DIR / payload.artifect.key.replace("/", "-")
    if not local_parquet_path.is_file():
        get_result = await store.get_async(payload.artifect.key)
        await stream_store_to_local(get_result, local_parquet_path)

    row_count = pl.scan_parquet(local_parquet_path).select(pl.len()).collect().item()

    ingest = MlDataIngest(
        source=payload.source.value,
        row_count=row_count,
        artifect_id=artifect_id,
        job_id=job.id,
    )
    session.add(ingest)

    num_row_imported = _import_data_to_db(
        ml_connection,
        payload.source,
        local_parquet_path,
    )

    ml_connection.commit()
    if num_row_imported >= 0:
        update_source_state(session, payload.source, num_row_imported)
    session.commit()

    return RegisterMlDataResponse(
        id=ingest.id,
        source=payload.source,
        artifect_id=artifect_id,
        num_row_imported=num_row_imported,
    )
