from fastapi import APIRouter, FastAPI

from application.core.settings.base import common_settings
from application.core.spa import register_spa_routes
from application.features.admin_auth.router import router as admin_auth_router
from application.features.admin_console.router import router as admin_console_router
from application.features.auth.router import router as auth_router
from application.features.health.router import router as health_router
from application.features.landing.router import router as landing_router
from application.features.lookup.router import router as lookup_router
from application.features.market.router import router as market_router
from application.features.ml_data.router import router as mldata_router
from application.features.ml_model.router import router as mlmodel_router
from application.features.ml_train.router import router as mltrain_router
from application.features.ml_worker.router import router as mlworker_router
from application.features.predict.router import router as predict_router
from application.features.subscription.router import router as subscription_router
from application.features.subscription.router import stripe_router
from application.features.users.router import router as users_router
from application.lifespan import lifespan

app = FastAPI(lifespan=lifespan, title="HDBeePrice Service")

api_router = APIRouter(prefix="/api")

if not common_settings.IS_PROD:
    from application.features.dev.router import router as dev_router

    app.include_router(dev_router, include_in_schema=False)
    api_router.include_router(dev_router, include_in_schema=False)

# Internal routes, dont need to include in schema, not used by webapp
api_router.include_router(health_router, prefix="/health", include_in_schema=False)
api_router.include_router(mlworker_router, prefix="/ml-worker", include_in_schema=False)
api_router.include_router(mltrain_router, prefix="/ml-worker", include_in_schema=False)
api_router.include_router(mldata_router, prefix="/ml-worker", include_in_schema=False)
api_router.include_router(mlmodel_router, prefix="/ml-model", include_in_schema=False)
api_router.include_router(stripe_router, prefix="/stripecb", include_in_schema=False)

# Admin route
api_router.include_router(admin_auth_router, prefix="/admin/auth", tags=["Admin Auth"])
api_router.include_router(
    admin_console_router, prefix="/admin/console", tags=["Admin console"]
)

# Registered users routes
api_router.include_router(auth_router, prefix="/auth", tags=["Auth"])
api_router.include_router(predict_router, prefix="/predict", tags=["Predict"])
api_router.include_router(market_router, prefix="/market", tags=["Market"])
api_router.include_router(
    subscription_router, prefix="/subscription", tags=["Subscription"]
)
api_router.include_router(users_router, prefix="/user", tags=["User"])

# Public route
api_router.include_router(landing_router, prefix="/landing", tags=["Landing"])
api_router.include_router(lookup_router, prefix="/lookup", tags=["Lookup"])


app.include_router(api_router)
register_spa_routes(app)
