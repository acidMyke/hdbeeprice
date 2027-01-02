import logging
from asyncio import Task, create_task, gather, sleep, timeout, wait
from collections.abc import Awaitable, Callable
from itertools import chain
from typing import Any, overload
from uuid import UUID

import pyarrow.parquet as pq
from httpx2 import HTTPStatusError, TransportError
from obstore.store import ObjectStore

from application.core.datafetcher import DataGovClient, OneMapClient
from application.features.ml_data.slim_models import (
    IngestStatus,
    RegisterMlDataPayload,
    RegisterMlDataResponse,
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
IMPORT_TIMEOUT_SECONDS = 10 * 60


async def wait_for_imports(client: AppServerCallbackClient, job_id: UUID):
    async with timeout(IMPORT_TIMEOUT_SECONDS):
        while True:
            try:
                ingests = await client.get_ml_data_statuses(job_id)
                if all(
                    i.status in (IngestStatus.SUCCEEDED, IngestStatus.FAILED)
                    for i in ingests
                ):
                    break
            except TransportError:
                logger.warning("App server is unreachable, asking again")
            except HTTPStatusError as error:
                if error.response.status_code < 500:
                    raise
                logger.warning("App server is failing, asking again")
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
) -> RegisterMlDataResponse | None:
    await wait([ingest_task])
    if ingest_task.exception():
        return None

    source: IngestSources = ingest_task.result().source
    if not param.should_register(source):
        return None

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
    return res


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

        tasks: list[Task[Any]] = []

        @overload
        def start[Ingested: IngestLazyReturn[Any]](
            ingest: Callable[[IngestParameters], Awaitable[Ingested]],
        ) -> Task[Ingested]: ...

        @overload
        def start[*Deps, Ingested: IngestLazyReturn[Any]](
            ingest: Callable[[IngestParameters, *Deps], Awaitable[Ingested]],
            *,
            after: Awaitable[tuple[*Deps]],
        ) -> Task[Ingested]: ...

        def start[Ingested: IngestLazyReturn[Any]](
            ingest: Callable[..., Awaitable[Ingested]],
            *,
            after: Awaitable[tuple[Any, ...]] | None = None,
        ) -> Task[Ingested]:
            async def ingest_after_deps() -> Ingested:
                return await ingest(param, *(await after if after else ()))

            ingest_task = create_task(ingest_after_deps(), name=ingest.__name__)
            register_task = create_task(
                register_when_ready(param, store, job, ingest_task),
                name=f"register after {ingest.__name__}",
            )
            tasks.extend([ingest_task, register_task])
            return ingest_task

        resale = start(ingest_hdb_resale)
        info = start(ingest_hdb_info)
        building = start(ingest_hdb_existing_building)
        mrt_exit = start(ingest_mrt_exits)
        mrt_stage = start(ingest_mrt_stages)
        student_care = start(ingest_student_care)
        hawker_centre = start(ingest_hawker_centre)
        start(ingest_poi)
        start(ingest_park)
        start(ingest_hdb_price_index)

        school = start(ingest_school, after=gather(student_care))
        start(ingest_hdb, after=gather(resale, info, building))
        start(ingest_mrt, after=gather(mrt_exit, mrt_stage))
        start(clean_hdb_resale, after=gather(resale))
        start(ingest_amenity, after=gather(hawker_centre, student_care, school))

        outcomes = await gather(*tasks, return_exceptions=True)

        failed_tasks: dict[Exception, list[str]] = {}
        for task, outcome in zip(tasks, outcomes, strict=True):
            if isinstance(outcome, Exception):
                failed_tasks.setdefault(outcome, []).append(task.get_name())

        for error, (failed, *stopped_by_it) in failed_tasks.items():
            logger.error(
                "%s failed, which also stopped: %s",
                failed,
                ", ".join(stopped_by_it) or "nothing",
                exc_info=error,
            )

        if any(isinstance(outcome, RegisterMlDataResponse) for outcome in outcomes):
            try:
                await wait_for_imports(callback_client, job.id)
            except (TimeoutError, HTTPStatusError, RuntimeError) as error:
                failed_tasks[error] = [wait_for_imports.__name__]

    if failed_tasks:
        raise ExceptionGroup(
            "Ingest failed: " + ", ".join(chain.from_iterable(failed_tasks.values())),
            list(failed_tasks),
        )
