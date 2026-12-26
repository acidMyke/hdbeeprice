# Add each individual seed here, synced at the end of `alembic upgrade head`

import logging

from sqlmodel import Session

from application.core.database import Seed, sync_seed
from application.features.lookup.seed import LOOKUP_VALUE_SEED
from application.features.ml_data.seed import MRT_STAGE_SEED, POI_SEED

logger = logging.getLogger("alembic.seeds")

SEEDS: list[Seed] = [
    LOOKUP_VALUE_SEED,
    MRT_STAGE_SEED,
    POI_SEED,
]


def sync_all_seeds(db: Session, *, prune: bool = False) -> None:
    for seed in SEEDS:
        result = sync_seed(db, seed, prune=prune)
        logger.info("Seeded %s: %s", seed.model.__name__, result)
