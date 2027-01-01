import logging
import subprocess
from asyncio import to_thread
from contextlib import asynccontextmanager
from hashlib import sha256
from json import dumps
from threading import Thread

from fastapi import FastAPI

from application.core.pathings import (
    FRONTEND_CLIENT_PATH,
    FRONTEND_ROOT,
    OPENAPI_HASH_PATH,
    OPENAPI_SPEC_PATH,
)
from application.core.settings.storage import storage_settings
from application.features.ml_data.importer import fail_interrupted_imports
from application.features.ml_model.loader import load_published_model_in_background
from application.features.ml_model.singleton import add_singleton_model_registry

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    set_up_logging()
    openapi_gen_with_orval(app)
    registry = add_singleton_model_registry(app)
    await to_thread(clean_up_interrupted_imports)
    # In a thread, so that the server can answer requests while the model loads
    Thread(
        target=load_published_model_in_background,
        args=(registry, storage_settings.create_store()),
        daemon=True,
    ).start()
    yield


def set_up_logging():
    app_logger = logging.getLogger("application")
    app_logger.setLevel(logging.INFO)
    if not app_logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(
            logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        )
        app_logger.addHandler(handler)


def clean_up_interrupted_imports():
    try:
        fail_interrupted_imports()
    except Exception:
        logger.exception("Failed to clean up interrupted imports")


def openapi_gen_with_orval(app: FastAPI):
    spec_changed = write_openapi_spec_and_hash(app)
    client_api_empty = not FRONTEND_CLIENT_PATH.is_dir() or not any(
        FRONTEND_CLIENT_PATH.iterdir()
    )
    if spec_changed or client_api_empty:
        print("openapi spec changed: regenerating ovral client")
        generate_orval_client()


def write_openapi_spec_and_hash(app: FastAPI) -> bool:
    openapi_spec = app.openapi()
    serialized_spec = dumps(openapi_spec, indent=2, sort_keys=True) + "\n"
    current_hash = sha256(serialized_spec.encode("utf-8")).hexdigest()

    previous_hash = None
    if OPENAPI_HASH_PATH.exists():
        previous_hash = OPENAPI_HASH_PATH.read_text(encoding="utf-8").strip() or None

    OPENAPI_SPEC_PATH.parent.mkdir(parents=True, exist_ok=True)
    OPENAPI_SPEC_PATH.write_text(serialized_spec, encoding="utf-8")
    OPENAPI_HASH_PATH.write_text(f"{current_hash}\n", encoding="utf-8")

    return current_hash != previous_hash


def generate_orval_client():
    try:
        subprocess.run(
            ["pnpm", "orval"],
            check=True,
            cwd=FRONTEND_ROOT,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
        )
    except (
        FileNotFoundError,
        subprocess.CalledProcessError,
        subprocess.TimeoutExpired,
        PermissionError,
    ):
        print("failed to generate orval client")
