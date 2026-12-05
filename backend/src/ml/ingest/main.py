from application.core.datafetcher import DataGovClient, OneMapClient
from application.features.ml_worker.models import ClaimJobResponse
from ml.client import AppServerCallbackClient
from ml.ingest.core import IngestParameters
from ml.ingest.hdb import ingest_hdb
from ml.ingest.mrt import ingest_mrt
from ml.ingest.mrt_exits import ingest_mrt_exits


async def run_ingest(callback_client: AppServerCallbackClient, job: ClaimJobResponse):
    async with DataGovClient() as data_gov_client, OneMapClient() as one_map_client:
        need_download = job.configuration.get("need_download", True)

        param = IngestParameters(
            callback_client,
            data_gov_client,
            one_map_client,
            need_download=need_download,
        )

        results = await ingest_hdb(param)
        mrt_exit_res = await ingest_mrt_exits(param)
        mrt = await ingest_mrt(param, mrt_exit_res)
