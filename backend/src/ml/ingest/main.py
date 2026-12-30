import logging
from asyncio import Task, TaskGroup
from typing import Any

from obstore.store import ObjectStore

from application.core.datafetcher import DataGovClient, OneMapClient
from application.features.ml_data.slim_models import RegisterMlDataPayload
from application.features.ml_worker.slim_models import (
    ClaimJobResponse,
    IngestingConfiguration,
)
from ml.artifects import upload_artifect
from ml.client import AppServerCallbackClient
from ml.ingest.core import (
    IngestLazyReturn,
    IngestParameters,
    IngestSources,
    get_path_by_source,
)
from ml.ingest.hdb import ingest_hdb
from ml.ingest.hdb_existing_bldg import ingest_hdb_existing_building
from ml.ingest.hdb_info import ingest_hdb_info
from ml.ingest.hdb_resale import clean_hdb_resale, ingest_hdb_resale
from ml.ingest.mrt import ingest_mrt
from ml.ingest.mrt_exits import ingest_mrt_exits
from ml.ingest.mrt_stage import ingest_mrt_stages
from ml.ingest.poi import ingest_poi

logger = logging.getLogger(__name__)


async def register_when_ready(
    param: IngestParameters,
    store: ObjectStore,
    job: ClaimJobResponse,
    ingest_task: Task[IngestLazyReturn[Any]],
):
    source: IngestSources = (await ingest_task).source
    if not param.should_register(source):
        return

    artifect = await upload_artifect(store, job, get_path_by_source(source))
    res = await param.callback_client.register_ml_data(
        job.id,
        RegisterMlDataPayload(source=source, artifect=artifect),
    )
    logger.info(
        "%s: registered, %d rows imported to the database", source, res.num_row_imported
    )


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

            hdb_task = tg.create_task(ingest_hdb_when_ready())
            mrt_task = tg.create_task(ingest_mrt_when_ready())
            resale_clean_task = tg.create_task(clean_hdb_resale_when_ready())

            # The app server decides which of these are loaded into the ML database
            for ingest_task in (
                resale_task,
                info_task,
                building_task,
                mrt_exit_task,
                mrt_stage_task,
                poi_task,
                hdb_task,
                mrt_task,
                resale_clean_task,
            ):
                tg.create_task(register_when_ready(param, store, job, ingest_task))
