from datetime import date
from uuid import UUID

from geoalchemy2 import Geography, Geometry
from pydantic import AwareDatetime
from sqlalchemy import BigInteger, Column, Index, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Field, Relationship, SQLModel

from application.core.models import (
    ArbitraryTypesMixin,
    IdMixin,
    MLSQLModel,
    SpatialElement,
    TimestampMixin,
)
from application.features.ml_data.slim_models import IngestStatus
from application.features.ml_worker.models import WorkerJobArtifect


# The latest successful ingest of each source, MlDataIngest has every run
class SourceState(IdMixin, TimestampMixin, table=True):
    source: str = Field(max_length=64, nullable=False, unique=True, index=True)

    last_ingested_at: AwareDatetime | None = Field(default=None)
    source_updated_at: AwareDatetime | None = Field(default=None)
    row_count: int | None = Field(default=None)


# Internal Dataset, on Application DB
class MrtStage(IdMixin, TimestampMixin, table=True):
    line_prefix: str = Field(max_length=4, index=True)
    station_numbers: list[str] = Field(nullable=False, sa_type=JSONB)
    announced_date: date
    operation_date: date | None = Field(default=None, index=True)
    # by station number, for stations the LTA exits dataset does not list
    station_locations: dict[str, dict] = Field(
        default_factory=dict, nullable=False, sa_type=JSONB
    )


class GetMrtStagesResponse(SQLModel):
    line_prefix: str = Field(max_length=4, index=True)
    station_numbers: list[str] = Field()
    announced_date: date
    operation_date: date | None = Field(default=None, index=True)
    station_locations: dict[str, dict] = Field(default_factory=dict)


class PointOfInterest(IdMixin, TimestampMixin, table=True):
    name: str = Field(max_length=64)
    category: str | None = Field(default=None, max_length=32, index=True)
    latitude: float
    longitude: float


class GetPoisResponse(SQLModel):
    name: str = Field(max_length=64)
    category: str | None = Field(default=None, max_length=32)
    latitude: float
    longitude: float


class MlDataIngest(IdMixin, TimestampMixin, table=True):
    source: str = Field(max_length=64, nullable=False, index=True)

    status: IngestStatus = Field(
        default=IngestStatus.PENDING,
        sa_column=Column(String(20), nullable=False, index=True),
    )
    error_msg: str | None = Field(default=None)

    row_count: int = Field(nullable=False)
    # Null for sources that are not loaded into the ML database
    num_row_imported: int | None = Field(default=None)

    artifect_id: UUID = Field(foreign_key="workerjobartifect.id")
    job_id: UUID = Field(foreign_key="workerjob.id")

    artifect: WorkerJobArtifect = Relationship()


# External Data on ML Database on MLSQLModel


# $ duckdb -c "summarize select * from 'hdb_resale_clean.parquet';"
# ┌───────────────────────┬─────────────┬───────────────┬───────────────────────┬──────────────────────┬────────────────────┬────────────────────┬────────────────────┬────────┬─────────────────┐
# │      column_name      │ column_type │ approx_unique │          avg          │         std          │        q25         │        q50         │        q75         │ count  │ null_percentage │
# │        varchar        │   varchar   │     int64     │        varchar        │       varchar        │      varchar       │      varchar       │      varchar       │ int64  │  decimal(9,2)   │
# ├───────────────────────┼─────────────┼───────────────┼───────────────────────┼──────────────────────┼────────────────────┼────────────────────┼────────────────────┼────────┼─────────────────┤
# │ month                 │ VARCHAR     │           145 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ town                  │ VARCHAR     │            26 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ flat_type             │ VARCHAR     │             7 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ block                 │ VARCHAR     │          2834 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ street_name           │ VARCHAR     │           605 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ storey_range          │ VARCHAR     │            17 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ floor_area_sqm        │ DOUBLE      │           201 │ 96.77317285036042     │ 24.048404998659663   │ 79.07662637846518  │ 93.19277533075297  │ 112.11218261093971 │ 284350 │            0.00 │
# │ flat_model            │ VARCHAR     │            21 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ lease_commence_date   │ INTEGER     │            59 │ 1995.9161526288026    │ 14.147028579069156   │ 1985               │ 1996               │ 2008               │ 284350 │            0.00 │
# │ remaining_lease       │ VARCHAR     │           742 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ resale_price          │ DOUBLE      │          5261 │ 525782.4707596271     │ 191793.02029764213   │ 383467.1641172699  │ 489055.5249236547  │ 630474.46006055    │ 284350 │            0.00 │
# │ source_dataset        │ VARCHAR     │             2 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ block_norm            │ VARCHAR     │          2834 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ street_norm           │ VARCHAR     │           605 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ transaction_year      │ INTEGER     │            12 │ 2020.8936029541057    │ 3.3364261930343293   │ 2018               │ 2021               │ 2024               │ 284350 │            0.00 │
# │ transaction_month     │ INTEGER     │            12 │ 6.6034429400386845    │ 3.3740912400729197   │ 4                  │ 7                  │ 9                  │ 284350 │            0.00 │
# │ lease_commence_year   │ INTEGER     │            59 │ 1995.9161526288026    │ 14.147028579069156   │ 1985               │ 1996               │ 2008               │ 284350 │            0.00 │
# │ remaining_lease_raw   │ VARCHAR     │           742 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ remaining_lease_years │ DOUBLE      │           715 │ 73.9892904870762      │ 13.967269120277559   │ 62.474559459093186 │ 73.56772842417018  │ 86.76810594928021  │ 284350 │            0.00 │
# │ room_count            │ INTEGER     │             6 │ 4.03529101459469      │ 0.7991148022759242   │ 3                  │ 4                  │ 5                  │ 284350 │            0.00 │
# │ storey_min            │ INTEGER     │            17 │ 7.712709688763847     │ 5.890694968131347    │ 4                  │ 7                  │ 10                 │ 284350 │            0.00 │
# │ storey_max            │ INTEGER     │            17 │ 9.712709688763848     │ 5.890694968131348    │ 6                  │ 9                  │ 12                 │ 284350 │            0.00 │
# │ storey_mid            │ DOUBLE      │            17 │ 8.712709688763848     │ 5.890694968131348    │ 5.0                │ 8.0                │ 11.0               │ 284350 │            0.00 │
# │ transaction_quarter   │ INTEGER     │             4 │ 2.537464392474064     │ 1.0966220403784939   │ 2                  │ 3                  │ 3                  │ 284350 │            0.00 │
# │ flat_age              │ INTEGER     │            60 │ 24.977450325303323    │ 13.935101354402395   │ 12                 │ 26                 │ 36                 │ 284350 │            0.00 │
# │ floor_area_per_room   │ DOUBLE      │           242 │ 23.83211324072363     │ 2.357504950100069    │ 22.37149215655002  │ 23.249999581115713 │ 25.01356846806335  │ 284350 │            0.00 │
# │ price_per_room        │ DOUBLE      │          7707 │ 130198.49096959103    │ 38809.050897964975   │ 102013.86528614337 │ 123189.70817720267 │ 149596.87144795904 │ 284350 │            0.00 │
# │ price_per_sqm         │ DOUBLE      │         37933 │ 5494.049692099297     │ 1677.0443622755668   │ 4292.138801103307  │ 5185.3210374141645 │ 6259.120445790374  │ 284350 │            0.00 │
# │ txn_occurrence_idx    │ INTEGER     │             3 │ 0.0015227712326358362 │ 0.039173013258560686 │ 0                  │ 0                  │ 0                  │ 284350 │            0.00 │
# │ id                    │ VARCHAR     │        278946 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# │ transaction_hash      │ VARCHAR     │        282218 │ NULL                  │ NULL                 │ NULL               │ NULL               │ NULL               │ 284350 │            0.00 │
# └───────────────────────┴─────────────┴───────────────┴───────────────────────┴──────────────────────┴────────────────────┴────────────────────┴────────────────────┴────────┴─────────────────┘


class IngestedHdbResale(MLSQLModel, table=True):
    __table_args__ = (
        Index("ix_ingestedhdbresale_street_block", "street_norm", "block_norm"),
    )

    month: str
    town: str = Field(index=True)
    flat_type: str
    block: str
    street_name: str
    storey_range: str
    floor_area_sqm: float
    flat_model: str
    lease_commence_date: int
    remaining_lease: str
    resale_price: float
    source_dataset: str

    block_norm: str
    street_norm: str
    transaction_year: int
    transaction_month: int
    lease_commence_year: int
    remaining_lease_raw: str
    remaining_lease_years: float
    room_count: int
    storey_min: int
    storey_max: int
    storey_mid: float
    transaction_quarter: int
    flat_age: int
    floor_area_per_room: float
    price_per_room: float
    price_per_sqm: float
    txn_occurrence_idx: int = Field(sa_type=BigInteger)  # int64 in the parquet
    id: str = Field(max_length=36, primary_key=True)
    transaction_hash: str = Field(max_length=64)


#  $ duckdb -c "summarize select * from 'hdb.parquet';"
# ┌──────────────────────┬─────────────┬───────────────────────────┬──────────────────────┬───────────────┬───┬────────────────────┬────────────────────┬───────┬─────────────────┐
# │     column_name      │ column_type │            min            │         max          │ approx_unique │ … │        q50         │        q75         │ count │ null_percentage │
# │       varchar        │   varchar   │          varchar          │       varchar        │     int64     │ … │      varchar       │      varchar       │ int64 │  decimal(9,2)   │
# ├──────────────────────┼─────────────┼───────────────────────────┼──────────────────────┼───────────────┼───┼────────────────────┼────────────────────┼───────┼─────────────────┤
# │ street_norm          │ VARCHAR     │ ADMIRALTY DR              │ ZION RD              │           671 │ … │ NULL               │ NULL               │ 13201 │            0.00 │
# │ block_norm           │ VARCHAR     │ 1                         │ 9C                   │          3489 │ … │ NULL               │ NULL               │ 13201 │            0.00 │
# │ bldg_contract_town   │ VARCHAR     │ AMK                       │ YS                   │            25 │ … │ NULL               │ NULL               │ 13201 │            0.00 │
# │ year_completed       │ INTEGER     │ 1937                      │ 2026                 │            71 │ … │ 1994               │ 2006               │ 13201 │            0.00 │
# │ max_floor_lvl        │ INTEGER     │ 1                         │ 50                   │            47 │ … │ 12                 │ 16                 │ 13201 │            0.00 │
# │ total_dwelling_units │ INTEGER     │ 0                         │ 584                  │           372 │ … │ 91                 │ 121                │ 13201 │            0.00 │
# │ residential          │ BOOLEAN     │ false                     │ true                 │             2 │ … │ NULL               │ NULL               │ 13201 │            0.00 │
# │ commercial           │ BOOLEAN     │ false                     │ true                 │             2 │ … │ NULL               │ NULL               │ 13201 │            0.00 │
# │ market_hawker        │ BOOLEAN     │ false                     │ true                 │             2 │ … │ NULL               │ NULL               │ 13201 │            0.00 │
# │ multistorey_carpark  │ BOOLEAN     │ false                     │ true                 │             2 │ … │ NULL               │ NULL               │ 13201 │            0.00 │
# │ town                 │ VARCHAR     │ ANG MO KIO                │ YISHUN               │            26 │ … │ NULL               │ NULL               │ 13201 │            0.00 │
# │ lease_commence_year  │ INTEGER     │ 1938                      │ 2027                 │            68 │ … │ 1996               │ 2008               │ 13201 │            0.00 │
# │ st_cod               │ VARCHAR     │ ADD01P                    │ ZIO00W               │           652 │ … │ NULL               │ NULL               │ 13201 │            0.03 │
# │ postal_code          │ VARCHAR     │ 050004                    │ 828726               │         12839 │ … │ NULL               │ NULL               │ 13201 │            0.05 │
# │ entity_id            │ BIGINT      │ 0                         │ 11057660             │         12609 │ … │ 7679               │ 11609              │ 13201 │            0.05 │
# │ latitude             │ DOUBLE      │ 1.2703795116681427        │ 1.4570492261697632   │         12940 │ … │ 1.3635708317049375 │ 1.393184067741431  │ 13201 │            0.05 │
# │ longitude            │ DOUBLE      │ 103.68522560629975        │ 103.988705804569     │         13956 │ … │ 103.84811491168199 │ 103.89999437973393 │ 13201 │            0.05 │
# │ geocode_source       │ VARCHAR     │ hdb_existing_building     │ hdb_existing_buildi… │             1 │ … │ NULL               │ NULL               │ 13201 │            0.00 │
# │ id                   │ VARCHAR     │ 00024eaf-0a45-5eeb-865e-… │ ffff8bbe-f601-5456-… │         12980 │ … │ NULL               │ NULL               │ 13201 │            0.00 │
# │ wgs84_point          │ BLOB        │ \x01\x01\x00\x00 \xE6\x1… │ \x01\x01\x00\x00 \x… │         13053 │ … │ NULL               │ NULL               │ 13201 │            0.05 │
# │ svy21_point          │ BLOB        │ \x01\x01\x00\x00 V\x0D\x… │ \x01\x01\x00\x00 V\… │         12340 │ … │ NULL               │ NULL               │ 13201 │            0.05 │
# └──────────────────────┴─────────────┴───────────────────────────┴──────────────────────┴───────────────┴───┴────────────────────┴────────────────────┴───────┴─────────────────┘


class IngestedHdbBlock(ArbitraryTypesMixin, table=True):
    street_norm: str = Field(index=True)
    block_norm: str = Field(index=True)
    bldg_contract_town: str
    year_completed: int
    max_floor_lvl: int
    total_dwelling_units: int
    residential: bool
    commercial: bool
    market_hawker: bool
    multistorey_carpark: bool
    town: str = Field(index=True)
    lease_commence_year: int

    # Null when the block could not be matched or geocoded
    st_cod: str | None = Field(default=None)
    postal_code: str | None = Field(default=None, index=True)
    entity_id: int | None = Field(default=None, sa_type=BigInteger)  # int64
    latitude: float | None = Field(default=None)
    longitude: float | None = Field(default=None)

    geocode_source: str
    id: str = Field(max_length=36, primary_key=True)

    wgs84_point: SpatialElement | None = Field(
        default=None, sa_type=Geography(geometry_type="POINT", srid=4326)
    )
    svy21_point: SpatialElement | None = Field(
        default=None, sa_type=Geometry(geometry_type="POINT", srid=3414)
    )


# $ duckdb -c "summarize select * from 'mrt.parquet';"
# ┌────────────────┬─────────────┬─────────────────────────────────┬──────────────────────┬───────────────┬───┬────────────────────┬────────────────────┬───────┬─────────────────┐
# │  column_name   │ column_type │               min               │         max          │ approx_unique │ … │        q50         │        q75         │ count │ null_percentage │
# │    varchar     │   varchar   │             varchar             │       varchar        │     int64     │ … │      varchar       │      varchar       │ int64 │  decimal(9,2)   │
# ├────────────────┼─────────────┼─────────────────────────────────┼──────────────────────┼───────────────┼───┼────────────────────┼────────────────────┼───────┼─────────────────┤
# │ station_name   │ VARCHAR     │ ADMIRALTY MRT STATION           │ YISHUN MRT STATION   │           182 │ … │ NULL               │ NULL               │   217 │            0.00 │
# │ station_code   │ VARCHAR     │ BP1                             │ TE9                  │           215 │ … │ NULL               │ NULL               │   217 │            0.00 │
# │ latitude       │ DOUBLE      │ 1.265389383749022               │ 1.449050821585015    │           210 │ … │ 1.3337765303893487 │ 1.3809404134144971 │   217 │            0.00 │
# │ longitude      │ DOUBLE      │ 103.6369914251273               │ 103.9878835695896    │           216 │ … │ 103.84944847245893 │ 103.88975343676668 │   217 │            0.00 │
# │ source         │ VARCHAR     │ mrt_exits                       │ mrt_exits            │             1 │ … │ NULL               │ NULL               │   217 │            0.00 │
# │ announced_date │ DATE        │ 2015-01-01                      │ 2024-07-31           │             7 │ … │ 2015-01-01         │ 2015-01-01         │   217 │            0.00 │
# │ operation_date │ DATE        │ 2015-01-01                      │ 2024-12-10           │            13 │ … │ 2015-01-01         │ 2015-10-10         │   217 │            2.76 │
# │ type           │ VARCHAR     │ LRT                             │ MRT                  │             2 │ … │ NULL               │ NULL               │   217 │            0.00 │
# │ line_code      │ VARCHAR     │ BPL                             │ TEL                  │            15 │ … │ NULL               │ NULL               │   217 │            0.00 │
# │ wgs84_point    │ BLOB        │ \x01\x01\x00\x00 \xE6\x10\x00\… │ \x01\x01\x00\x00 \x… │           213 │ … │ NULL               │ NULL               │   217 │            0.00 │
# │ svy21_point    │ BLOB        │ \x01\x01\x00\x00 V\x0D\x00\x00… │ \x01\x01\x00\x00 V\… │           212 │ … │ NULL               │ NULL               │   217 │            0.00 │
# └────────────────┴─────────────┴─────────────────────────────────┴──────────────────────┴───────────────┴───┴────────────────────┴────────────────────┴───────┴─────────────────┘


class IngestedMrtStation(ArbitraryTypesMixin, table=True):
    station_name: str
    station_code: str = Field(max_length=8, primary_key=True)
    latitude: float
    longitude: float
    name_source: str
    stationcode_source: str
    geocode_source: str
    announced_date: date
    operation_date: date | None = Field(default=None)  # null when not yet open
    type: str
    line_code: str

    wgs84_point: SpatialElement = Field(
        sa_type=Geography(geometry_type="POINT", srid=4326)
    )
    svy21_point: SpatialElement = Field(
        sa_type=Geometry(geometry_type="POINT", srid=3414)
    )


# $ duckdb -c "summarize select * from 'amenity.parquet';"
# ┌───────────────────┬─────────────┬──────────────────────────────┬──────────────────────┬───────────────┬───┬────────────────────┬────────────────────┬───────┬─────────────────┐
# │    column_name    │ column_type │             min              │         max          │ approx_unique │ … │        q50         │        q75         │ count │ null_percentage │
# │      varchar      │   varchar   │           varchar            │       varchar        │     int64     │ … │      varchar       │      varchar       │ int64 │  decimal(9,2)   │
# ├───────────────────┼─────────────┼──────────────────────────────┼──────────────────────┼───────────────┼───┼────────────────────┼────────────────────┼───────┼─────────────────┤
# │ id                │ VARCHAR     │ 005d0c2a-14ee-5cc8-803a-4a6… │ ff8ee530-3977-53f8-… │           777 │ … │ NULL               │ NULL               │   802 │            0.00 │
# │ type              │ VARCHAR     │ hawker_centre                │ student_care         │             3 │ … │ NULL               │ NULL               │   802 │            0.00 │
# │ subtype           │ VARCHAR     │ community_based              │ secondary_jc         │             7 │ … │ NULL               │ NULL               │   802 │           16.08 │
# │ name              │ VARCHAR     │ 7oaks Student Care Centre B… │ Zion Riverside Food… │           806 │ … │ NULL               │ NULL               │   802 │            0.00 │
# │ status            │ VARCHAR     │ existing                     │ under_construction   │             2 │ … │ NULL               │ NULL               │   802 │            0.00 │
# │ opened_year       │ INTEGER     │ 1935                         │ 2030                 │            41 │ … │ 1978               │ 1998               │   802 │           84.16 │
# │ address           │ VARCHAR     │ 1 ANG MO KIO STREET 32       │ National Developmen… │           767 │ … │ NULL               │ NULL               │   802 │            2.12 │
# │ postal_code       │ VARCHAR     │ 048947                       │ 829911               │           620 │ … │ NULL               │ NULL               │   802 │            0.00 │
# │ latitude          │ DOUBLE      │ 1.2727612859808173           │ 1.456666870166924    │           635 │ … │ 1.3523894089530586 │ 1.3841850038221775 │   802 │            0.00 │
# │ longitude         │ DOUBLE      │ 103.6873102645743            │ 103.98824524769368   │           647 │ … │ 103.84164668625884 │ 103.89374530039149 │   802 │            0.00 │
# │ source_dataset_id │ VARCHAR     │ d_4a086da0a5553be1d89383cd9… │ d_77e6e0d58ce4743da… │             3 │ … │ NULL               │ NULL               │   802 │            0.00 │
# │ wgs84_point       │ BLOB        │ \x01\x01\x00\x00 \xE6\x10\x… │ \x01\x01\x00\x00 \x… │           615 │ … │ NULL               │ NULL               │   802 │            0.00 │
# │ svy21_point       │ BLOB        │ \x01\x01\x00\x00 V\x0D\x00\… │ \x01\x01\x00\x00 V\… │           612 │ … │ NULL               │ NULL               │   802 │            0.00 │
# └───────────────────┴─────────────┴──────────────────────────────┴──────────────────────┴───────────────┴───┴────────────────────┴────────────────────┴───────┴─────────────────┘
class IngestedAmenity(ArbitraryTypesMixin, table=True):
    id: str = Field(max_length=36, primary_key=True)
    type: str = Field(index=True)
    subtype: str | None = Field(default=None)
    name: str
    status: str
    opened_year: int | None = Field(default=None)
    address: str | None = Field(default=None)
    postal_code: str | None = Field(default=None)
    latitude: float
    longitude: float
    source_dataset_id: str
    wgs84_point: SpatialElement = Field(
        sa_type=Geography(geometry_type="POINT", srid=4326)
    )
    svy21_point: SpatialElement = Field(
        sa_type=Geometry(geometry_type="POINT", srid=3414)
    )


class NearbyMrtStation(SQLModel):
    station_name: str
    station_code: str
    line_code: str
    type: str
    latitude: float
    longitude: float
    announced_date: date
    operation_date: date | None  # null or in the future when not yet open
    distance_m: float


class TownPricePerSqm(SQLModel):
    town: str
    median_price_per_sqm: float
    sale_count: int


class FloorAreaRange(SQLModel):
    min: float
    max: float


class ResaleLimits(SQLModel):
    floor_area: FloorAreaRange
    floor_area_by_flat_type: dict[str, FloorAreaRange]
    storey_ranges: list[str]
    lease_commence_year_min: int
    lease_commence_year_max: int
