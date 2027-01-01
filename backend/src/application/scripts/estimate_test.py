from sqlmodel import Session

from application.core.database import database_engine, ml_database_engine
from application.core.settings.storage import storage_settings
from application.features.ml_model.loader import ensure_published_model
from application.features.ml_model.singleton import ModelRegistry
from application.features.predict.estimate import estimate
from application.features.predict.models import EstimateRequest

# 207 Ang Mo Kio Ave 1, sold for $515,000 in December 2026
FLAT = EstimateRequest(
    postal_code="560207",
    flat_type="4 ROOM",
    floor_area_sqm=97,
    storey_range="04 TO 06",
)


def main():
    database_engine.echo = ml_database_engine.echo = False
    registry = ModelRegistry()

    with Session(database_engine) as session:
        ensure_published_model(session, storage_settings.create_store(), registry)
    with Session(ml_database_engine) as ml_session:
        result = estimate(ml_session, registry, FLAT)

    print(f"Model: {result.model_info.id}")
    print(f"Valuation month: {result.valuation_month:%Y-%m}")
    print(f"Price: ${result.price:,} (${result.price_per_sqm:,} per sqm)")
    print(f"Remaining lease: {result.remaining_lease_years:.2f} years")
    print(f"Inputs: {result.resolved.inputs.model_dump(mode='json')}")
    for warning in result.resolved.warnings:
        print(f"Warning:         {warning.message}")


if __name__ == "__main__":
    main()
