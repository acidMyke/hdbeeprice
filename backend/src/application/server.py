from fastapi import APIRouter, FastAPI

from application.core.settings.base import common_settings
from application.core.spa import register_spa_routes
from application.features.admin_auth.router import router as admin_auth_router
from application.features.auth.router import router as auth_router
from application.features.health.router import router as health_router
from application.features.ml_data.router import router as mldata_router
from application.features.ml_train.router import router as mltrain_router
from application.features.ml_worker.router import router as mlworker_router
from application.lifespan import lifespan

app = FastAPI(lifespan=lifespan, title="HDBeePrice Service")

api_router = APIRouter(prefix="/api")

if not common_settings.IS_PROD:
    from application.features.dev.router import router as dev_router

    app.include_router(dev_router, include_in_schema=False)
    api_router.include_router(dev_router, include_in_schema=False)

api_router.include_router(health_router, prefix="/health", include_in_schema=False)
api_router.include_router(mlworker_router, prefix="/ml-worker", include_in_schema=False)
api_router.include_router(mltrain_router, prefix="/ml-worker", include_in_schema=False)
api_router.include_router(mldata_router, prefix="/ml-worker", include_in_schema=False)
api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])
api_router.include_router(admin_auth_router, prefix="/admin/auth", tags=["Admin Auth"])

app.include_router(api_router)
register_spa_routes(app)
