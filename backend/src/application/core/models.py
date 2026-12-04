from datetime import UTC, datetime
from typing import Annotated, Any
from uuid import UUID, uuid4

from geoalchemy2 import Geography, Raster, RasterElement, WKBElement, WKTElement
from pydantic import AwareDatetime
from sqlalchemy import MetaData
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, SQLModel


class AppSQLModel(SQLModel):
    metadata = MetaData()


class MLSQLModel(SQLModel):
    metadata = MetaData()


class IdMixin(AppSQLModel):
    id: UUID = Field(default_factory=uuid4, nullable=False, primary_key=True)


class TimestampMixin(AppSQLModel):
    created_at: AwareDatetime = Field(
        nullable=False, default_factory=lambda: datetime.now(UTC)
    )
    updated_at: AwareDatetime = Field(
        nullable=False,
        default_factory=lambda: datetime.now(UTC),
        sa_column_kwargs={"onupdate": lambda: datetime.now(UTC)},
    )


class SoftDeleteMixin(AppSQLModel):
    deleted_at: AwareDatetime | None = Field(default=None, nullable=True, index=True)


class SystemFiles(IdMixin, TimestampMixin, table=True):
    # relative to "DATA_SYSTEM_FILES"
    path: str = Field()
    content_type: str | None = Field(default=None)
    kind: str | None = Field(default=None)
    source: str | None = Field(default=None)
    sourceId: UUID | None = Field(default=None)


class MlIdMixin(MLSQLModel):
    id: UUID = Field(default_factory=uuid4, nullable=False, primary_key=True)


class MlTimestampMixin(MLSQLModel):
    created_at: AwareDatetime = Field(
        nullable=False, default_factory=lambda: datetime.now(UTC)
    )
    updated_at: AwareDatetime = Field(
        nullable=False,
        default_factory=lambda: datetime.now(UTC),
        sa_column_kwargs={"onupdate": lambda: datetime.now(UTC)},
    )


class MlSoftDeleteMixin(MLSQLModel):
    deleted_at: AwareDatetime | None = Field(default=None, nullable=True, index=True)


type JsonDict = Annotated[dict[str, Any], Field(sa_type=JSONB, nullable=False)]
type NullableJsonAnyDict = Annotated[
    dict[str, Any] | None, Field(sa_type=JSONB, nullable=True)
]

type SpatialElement = WKBElement | WKTElement

type RasterType = Annotated[
    RasterElement | Any,
    Field(sa_type=Raster()),
]

type PointGeog = Annotated[
    SpatialElement,
    Field(sa_type=Geography(geometry_type="POINT", srid=4326)),
]
type PointGeogNoIndex = Annotated[
    SpatialElement,
    Field(sa_type=Geography(geometry_type="POINT", srid=4326, spatial_index=False)),
]
type LineStringGeog = Annotated[
    SpatialElement,
    Field(sa_type=Geography(geometry_type="LINESTRING", srid=4326)),
]
type LineStringGeogNoIndex = Annotated[
    SpatialElement,
    Field(
        sa_type=Geography(geometry_type="LINESTRING", srid=4326, spatial_index=False)
    ),
]
type PolygonGeog = Annotated[
    SpatialElement,
    Field(sa_type=Geography(geometry_type="POLYGON", srid=4326)),
]
type MultiPolygonGeog = Annotated[
    SpatialElement,
    Field(sa_type=Geography(geometry_type="MULTIPOLYGON", srid=4326)),
]
