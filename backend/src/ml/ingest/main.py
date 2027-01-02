import logging
from asyncio import Task, TaskGroup, sleep, timeout
from typing import Any
from uuid import UUID

import pyarrow.parquet as pq
from httpx2 import HTTPStatusError, TransportError
from obstore.store import ObjectStore

from application.core.datafetcher import DataGovClient, OneMapClient
from application.features.ml_data.slim_models import (
    IngestStatus,
    RegisterMlDataPayload,
)
from application.features.ml_worker.slim_models import (
    ClaimJobResponse,
    IngestingConfiguration,
)
from ml.artifects import upload_artifect
from ml.client import AppServerCallbackClient
from ml.ingest.amenity import ingest_amenity
from ml.ingest.core import (
    IngestLazyReturn,
    IngestParameters,
    IngestSources,
    get_path_by_source,
)
from ml.ingest.hawker_centre import ingest_hawker_centre
from ml.ingest.hdb import ingest_hdb
from ml.ingest.hdb_existing_bldg import ingest_hdb_existing_building
from ml.ingest.hdb_info import ingest_hdb_info
from ml.ingest.hdb_price_index import ingest_hdb_price_index
from ml.ingest.hdb_resale import clean_hdb_resale, ingest_hdb_resale
from ml.ingest.mrt import ingest_mrt
from ml.ingest.mrt_exits import ingest_mrt_exits
from ml.ingest.mrt_stage import ingest_mrt_stages
from ml.ingest.park import ingest_park
from ml.ingest.poi import ingest_poi
from ml.ingest.school import ingest_school
from ml.ingest.student_care import ingest_student_care

logger = logging.getLogger(__name__)

IMPORT_POLL_INTERVAL_SECONDS = 30
IMPORT_TIMEOUT_SECONDS = 30 * 60


async def wait_for_imports(client: AppServerCallbackClient, job_id: UUID):
    """The app server imports the registered files in the background, one at a time."""
    async with timeout(IMPORT_TIMEOUT_SECONDS):
        while True:
            try:
                ingests = await client.get_ml_data_statuses(job_id)
            except TransportError:
                ingests = None  # The app server may be restarting
            except HTTPStatusError as error:
                if error.response.status_code < 500:
                    raise
                ingests = None

            if ingests is not None and all(
                i.status in (IngestStatus.SUCCEEDED, IngestStatus.FAILED)
                for i in ingests
            ):
                break
            await sleep(IMPORT_POLL_INTERVAL_SECONDS)

    failed = [
        f"{i.source}: {i.error_msg}" for i in ingests if i.status == IngestStatus.FAILED
    ]
    if failed:
        raise RuntimeError("Import failed for " + "; ".join(failed))


async def register_when_ready(
    param: IngestParameters,
    store: ObjectStore,
    job: ClaimJobResponse,
    ingest_task: Task[IngestLazyReturn[Any]],
):
    source: IngestSources = (await ingest_task).source
    if not param.should_register(source):
        return

    path = get_path_by_source(source)
    row_count = pq.read_metadata(path).num_rows
    artifect = await upload_artifect(store, job, path)
    res = await param.callback_client.register_ml_data(
        job.id,
        RegisterMlDataPayload(
            source=source,
            artifect=artifect,
            row_count=row_count,
        ),
    )
    logger.info("%s: registered %d rows, import %s", source, row_count, res.status)


async def run_ingest(
    callback_client: AppServerCallbackClient,
    store: ObjectStore,
    job: ClaimJobResponse,
):
    config = IngestingConfiguration.model_validate(job.configuration)
    async with DataGovClient() as data_gov_client, OneMapClient() as one_map_client:
        param = IngestParameters(
            callback_client,
            data_gov_client,
            one_map_client,
            need_download=config.need_download,
            need_register=config.need_register,
        )

        async with TaskGroup() as tg:
            resale_task = tg.create_task(ingest_hdb_resale(param))
            info_task = tg.create_task(ingest_hdb_info(param))
            building_task = tg.create_task(ingest_hdb_existing_building(param))
            mrt_exit_task = tg.create_task(ingest_mrt_exits(param))
            mrt_stage_task = tg.create_task(ingest_mrt_stages(param))
            poi_task = tg.create_task(ingest_poi(param))
            student_care_task = tg.create_task(ingest_student_care(param))
            hawker_centre_task = tg.create_task(ingest_hawker_centre(param))
            park_task = tg.create_task(ingest_park(param))
            price_index_task = tg.create_task(ingest_hdb_price_index(param))

            async def ingest_hdb_when_ready():
                return await ingest_hdb(
                    param, await resale_task, await info_task, await building_task
                )

            async def ingest_mrt_when_ready():
                return await ingest_mrt(
                    param, await mrt_exit_task, await mrt_stage_task
                )

            async def clean_hdb_resale_when_ready():
                return await clean_hdb_resale(param, await resale_task)

            async def ingest_school_when_ready():
                return await ingest_school(param, await student_care_task)

            async def ingest_amenity_when_ready():
                return await ingest_amenity(
                    param,
                    await hawker_centre_task,
                    await student_care_task,
                    await school_task,
                )

            hdb_task = tg.create_task(ingest_hdb_when_ready())
            mrt_task = tg.create_task(ingest_mrt_when_ready())
            resale_clean_task = tg.create_task(clean_hdb_resale_when_ready())
            school_task = tg.create_task(ingest_school_when_ready())
            amenity_task = tg.create_task(ingest_amenity_when_ready())

            # The app server decides which of these are loaded into the ML database
            for ingest_task in (
                resale_task,
                info_task,
                building_task,
                mrt_exit_task,
                mrt_stage_task,
                poi_task,
                student_care_task,
                hawker_centre_task,
                park_task,
                price_index_task,
                hdb_task,
                mrt_task,
                resale_clean_task,
                school_task,
                amenity_task,
            ):
                tg.create_task(register_when_ready(param, store, job, ingest_task))

        await wait_for_imports(callback_client, job.id)
