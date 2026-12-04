from application.core.datafetcher import DataGovClient, OneMapClient
from application.features.ml_worker.models import ClaimJobResponse
from ml.client import AppServerCallbackClient
from ml.injest.core import IngestParameters
from ml.injest.hdb_info import ingest_hdb_info
from ml.injest.hdb_resale import ingest_hdb_resale


async def run_ingest(callback_client: AppServerCallbackClient, job: ClaimJobResponse):
    async with DataGovClient() as data_gov_client, OneMapClient() as one_map_client:
        param = IngestParameters(
            callback_client,
            data_gov_client,
            one_map_client,
            need_download=True,
        )

        await ingest_hdb_resale(param)
        await ingest_hdb_info(param)
