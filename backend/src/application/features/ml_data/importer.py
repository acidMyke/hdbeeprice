import logging
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID

import pyarrow as pa
import pyarrow.parquet as pq
from obstore.store import ObjectStore
from sqlmodel import Session, SQLModel, col, select

from application.core.database import database_engine, get_adbc_ml_connection
from application.core.heavy_work import heavy_work_lock
from application.core.pathings import TMP_DIR
from application.core.storage import stream_store_to_local_sync
from application.features.ml_data.models import (
    IngestedAmenity,
    IngestedHdbBlock,
    IngestedHdbResale,
    IngestedMrtStation,
    MlDataIngest,
)
from application.features.ml_data.service import update_source_state
from application.features.ml_data.slim_models import IngestStatus
from application.features.ml_data.source import IngestSources

logger = logging.getLogger(__name__)

ML_DATASET_MODELS: dict[IngestSources, type[SQLModel]] = {
    IngestSources.HDB: IngestedHdbBlock,
    IngestSources.MRT: IngestedMrtStation,
    IngestSources.HDB_RESALE_CLEAN: IngestedHdbResale,
    IngestSources.AMENITY: IngestedAmenity,
}

# Rows in memory at a time. Reading the whole resale file at once takes over 400 MB
IMPORT_BATCH_SIZE = 5000


def import_ml_data(ingest_id: UUID, store: ObjectStore) -> None:
    local_path = TMP_DIR / f"{ingest_id}.parquet"

    with heavy_work_lock, Session(database_engine) as session:
        ingest = session.get_one(MlDataIngest, ingest_id)
        source, row_count = IngestSources(ingest.source), ingest.row_count
        key = ingest.artifect.key
        ingest.status = IngestStatus.IMPORTING
        session.commit()

        try:
            stream_store_to_local_sync(store.get(key), local_path)
            _replace_table_rows(source, local_path, row_count)

            ingest.status = IngestStatus.SUCCEEDED
            ingest.num_row_imported = row_count
            update_source_state(session, ingest)
            session.commit()
        except Exception as error:
            logger.exception("Import of ingest %s failed", ingest_id)
            session.rollback()
            ingest.status = IngestStatus.FAILED
            ingest.error_msg = str(error) or type(error).__name__
            session.commit()
        finally:
            local_path.unlink(missing_ok=True)


def _replace_table_rows(source: IngestSources, path: Path, row_count: int) -> None:
    table_name = str(ML_DATASET_MODELS[source].__tablename__)
    with (
        pq.ParquetFile(path, pre_buffer=False) as file,
        contextmanager(get_adbc_ml_connection)() as connection,
        connection.cursor() as cursor,
    ):
        batches = file.iter_batches(batch_size=IMPORT_BATCH_SIZE, use_threads=False)
        cursor.execute(f"DELETE FROM {table_name}")
        num_rows = cursor.adbc_ingest(
            table_name=table_name,
            data=pa.RecordBatchReader.from_batches(file.schema_arrow, batches),
            mode="append",
        )
        if num_rows != row_count:
            raise ValueError(
                f"Imported {num_rows} rows, the worker counted {row_count}"
            )


def fail_interrupted_imports() -> None:
    unfinished = (IngestStatus.PENDING, IngestStatus.IMPORTING)
    with Session(database_engine) as session:
        stmt = select(MlDataIngest).where(col(MlDataIngest.status).in_(unfinished))
        for ingest in session.exec(stmt).all():
            ingest.status = IngestStatus.FAILED
            ingest.error_msg = "The server restarted during the import"
            (TMP_DIR / f"{ingest.id}.parquet").unlink(missing_ok=True)
        session.commit()
