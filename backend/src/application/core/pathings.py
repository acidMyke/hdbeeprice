from pathlib import Path

BACKEND_ROOT, REPO_ROOT = Path(__file__).resolve().parents[3:5]

OPENAPI_SPEC_PATH = BACKEND_ROOT / "openapi" / "spec.json"
OPENAPI_HASH_PATH = OPENAPI_SPEC_PATH.with_suffix(".json.sha256")

FRONTEND_ROOT = REPO_ROOT / "web_app"
FRONTEND_CLIENT_PATH = FRONTEND_ROOT / "src" / "api"
FRONTEND_BUILD_DIR = FRONTEND_ROOT / "dist"
FRONTEND_BUILD_ASSET_DIR = FRONTEND_BUILD_DIR / "assets"

DATA_DIR = REPO_ROOT / "data"
DATA_SYSTEM_FILES = DATA_DIR / "system_files"
DATA_RAW_DIR = DATA_DIR / "raw"
DATA_PROCESSED_DIR = DATA_DIR / "processed"
DATA_MODEL_DIR = DATA_DIR / "model"
