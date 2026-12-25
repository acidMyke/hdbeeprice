import logging

from application.core.ml_database import ensure_ml_database, sync_ml_tables
from application.model_metadata import ml_target_metadata


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    )

    ensure_ml_database()
    sync_ml_tables(ml_target_metadata)


if __name__ == "__main__":
    main()
