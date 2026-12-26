# Add each individual seed here, synced at the end of `alembic upgrade head`

import logging

from sqlmodel import Session

from application.core.database import Seed, sync_seed
from application.features.lookup.seed import LOOKUP_VALUE_SEED

logger = logging.getLogger("alembic.seeds")

SEEDS: list[Seed] = [
    LOOKUP_VALUE_SEED,
]


def sync_all_seeds(db: Session) -> None:
    for seed in SEEDS:
        logger.info("Seeded %s: %s", seed.model.__name__, sync_seed(db, seed))
