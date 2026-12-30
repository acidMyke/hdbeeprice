import logging
from hashlib import file_digest
from pathlib import Path

from obstore.store import ObjectStore

from application.features.ml_worker.slim_models import (
    ClaimJobResponse,
    RegisterWorkerJobArtifect,
)

logger = logging.getLogger(__name__)


def get_file_checksum_n_size(file_path: Path) -> tuple[str, int]:
    size = file_path.stat().st_size
    with file_path.open("rb") as f:
        checksum = file_digest(f, "sha256").hexdigest()
    return checksum, size


async def upload_artifect(
    store: ObjectStore, job: ClaimJobResponse, file_path: Path
) -> RegisterWorkerJobArtifect:
    store_path = job.get_store_path(file_path.name)
    checksum, size = get_file_checksum_n_size(file_path)
    await store.put_async(store_path, file_path)
    logger.info("Uploaded %s (%d bytes)", store_path, size)

    return RegisterWorkerJobArtifect(key=store_path, checksum=checksum, file_size=size)
