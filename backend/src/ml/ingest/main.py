from obstore.store import ObjectStore

from application.core.datafetcher import DataGovClient, OneMapClient
from application.features.ml_data.slim_models import RegisterMlDataPayload
from application.features.ml_worker.slim_models import (
    ClaimJobResponse,
    IngestingConfiguration,
)
from ml.artifects import upload_artifect
from ml.client import AppServerCallbackClient
from ml.ingest.core import IngestParameters, IngestSources, get_path_by_source
from ml.ingest.hdb import ingest_hdb
from ml.ingest.hdb_existing_bldg import ingest_hdb_existing_building
from ml.ingest.hdb_info import ingest_hdb_info
from ml.ingest.hdb_resale import clean_hdb_resale, ingest_hdb_resale
from ml.ingest.mrt import ingest_mrt
from ml.ingest.mrt_exits import ingest_mrt_exits
from ml.ingest.mrt_stage import ingest_mrt_stages
from ml.ingest.poi import ingest_poi


async def register_ingested_data(
    callback_client: AppServerCallbackClient,
    store: ObjectStore,
    job: ClaimJobResponse,
    source: IngestSources,
):
    path = get_path_by_source(source)
    artifect = await upload_artifect(store, job, path)
    await callback_client.register_ml_data(
        job.id,
        RegisterMlDataPayload(source=source, artifect=artifect),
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

        resale_res = await ingest_hdb_resale(param)
        info_res = await ingest_hdb_info(param)
        building_res = await ingest_hdb_existing_building(param)

        hdb_res = await ingest_hdb(param, resale_res, info_res, building_res)
        mrt_exit_res = await ingest_mrt_exits(param)
        mrt_stage_res = await ingest_mrt_stages(param)
        mrt_res = await ingest_mrt(param, mrt_exit_res, mrt_stage_res)

        await ingest_poi(param)

        resale_clean_res = await clean_hdb_resale(param, resale_res)

        for source in (hdb_res.source, mrt_res.source, resale_clean_res.source):
            if param.should_register(source):
                await register_ingested_data(callback_client, store, job, source)
