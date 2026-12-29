from pathlib import Path
from typing import TYPE_CHECKING, Annotated

from fastapi import Depends
from obstore.store import ObjectStore

if TYPE_CHECKING:
    from obstore import GetResult

from application.core.settings.storage import storage_settings


async def stream_store_to_local(get_result: GetResult, local_path: Path):
    # TODO: acquire async lock

    tmp_path = local_path.with_suffix(f"{local_path.suffix}.tmp")
    try:
        with tmp_path.open("wb") as f:
            async for chunk in get_result:
                f.write(chunk)
        tmp_path.replace(local_path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


def stream_store_to_local_sync(get_result: GetResult, local_path: Path):
    tmp_path = local_path.with_suffix(f"{local_path.suffix}.tmp")
    try:
        with tmp_path.open("wb") as f:
            for chunk in get_result:
                f.write(chunk)
        tmp_path.replace(local_path)
    except Exception:
        tmp_path.unlink(missing_ok=True)
        raise


async def create_store():
    return storage_settings.create_store()


ObjectStoreDep = Annotated[ObjectStore, Depends(create_store)]
