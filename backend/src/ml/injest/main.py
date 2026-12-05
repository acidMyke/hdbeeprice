from application.core.datafetcher import DataGovClient, OneMapClient
from application.features.ml_worker.models import ClaimJobResponse
from ml.client import AppServerCallbackClient
from ml.injest.core import IngestParameters
from ml.injest.hdb import ingest_hdb
from ml.injest.mrt import ingest_mrt
from ml.injest.mrt_exits import ingest_mrt_exits


async def run_ingest(callback_client: AppServerCallbackClient, job: ClaimJobResponse):
    async with DataGovClient() as data_gov_client, OneMapClient() as one_map_client:
        param = IngestParameters(
            callback_client,
            data_gov_client,
            one_map_client,
            need_download=True,
        )

        results = await ingest_hdb(param)
        mrt_exit_res = await ingest_mrt_exits(param)
        mrt = await ingest_mrt(param, mrt_exit_res)
