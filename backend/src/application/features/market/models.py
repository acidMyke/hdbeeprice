from typing import Annotated

from pydantic import StringConstraints
from sqlmodel import SQLModel

PostalCode = Annotated[str, StringConstraints(pattern=r"^[0-9]{6}$")]


class BlockSummary(SQLModel):
    id: str
    postal_code: str
    block: str
    street_name: str
    town: str
    latitude: float | None
    longitude: float | None
    max_floor_lvl: int | None


class BlockLookup(BlockSummary):
    lease_commence_year: int | None
    flat_types: list[str]
