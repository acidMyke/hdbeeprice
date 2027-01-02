from dataclasses import dataclass
from enum import StrEnum
from typing import Final, Literal

# DATA.GOV.SG Dataset ids
RESALE_2015_2016_ID = "d_ea9ed51da2787afaf8e51f827c304208"
RESALE_2017_ONWARDS_ID = "d_8b84c4ee58e3cfc0ece0d773c8ca6abc"
HDB_PROPERTY_INFO_ID = "d_17f5382f26140b1fdae0ba2ef6239d2f"
HDB_EXISTING_BUILDING_ID = "d_16b157c52ed637edd6ba1232e026258d"
LTA_MRT_EXIT_ID = "d_b39d3a0871985372d7e1637193335da5"
NEA_HAWKER_CENTRE_ID = "d_4a086da0a5553be1d89383cd90d07ecd"
NEA_SUPERMARKET_LICENCES_ID = "d_11edd0117280c5776651d7891114c88c"
MOE_SCHOOL_DIRECTORY_ID = "d_688b934f82c1059ed0a6993d2a829089"
ECDA_ACTIVE_CENTRES_ID = "d_696c994c50745b079b3684f0e90ffc53"
ECDA_CENTRE_SERVICES_ID = "d_44cfe12f2858ae503a093dfc075a28be"
PRIVATE_EDUCATION_INSTITUTIONS_ID = "d_563451336616abdf5b2c36472c2afd8b"
MSF_STUDENT_CARE_ID = "d_77e6e0d58ce4743dab1f26dfcbbeb6f4"
NPARKS_PARKS_ID = "d_77d7ec97be83d44f61b85454f844382f"
HDB_RESALE_PRICE_INDEX_ID = "d_14f63e595975691e7c24a27ae4c07c79"

# internal dataset id
MRT_STAGE_DATASET_ID = "mrt_stages"
POI_DATASET_ID = "poi"


class IngestSources(StrEnum):
    HDB_BUILDING = "hdb_building"
    HDB_INFO = "hdb_info"
    HDB_RESALE = "hdb_resale"
    HDB = "hdb"
    MRT_EXIT = "mrt_exit"
    MRT = "mrt"
    HDB_RESALE_CLEAN = "hdb_resale_clean"
    MRT_STAGE = "mrt_stage"
    POI = "poi"
    STUDENT_CARE = "student_care"
    SCHOOL = "school"
    HAWKER_CENTRE = "hawker_centre"
    PARK = "park"
    HDB_PRICE_INDEX = "hdb_price_index"
    AMENITY = "amenity"


@dataclass(frozen=True, slots=True)
class DatasetSpec:
    id: str
    filename: str | None = None


@dataclass(frozen=True, slots=True)
class SourceSpec:
    id: IngestSources
    kind: Literal["primary", "derived"]
    provider: Literal["data.gov.sg", "onemap", "derived", "internal"]
    format: Literal["csv", "geojson", "parquet", "json"]
    description: str = ""
    datasets: tuple[DatasetSpec, ...] = ()
    depends_on: tuple[IngestSources, ...] = ()


HDB_RESALE_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.HDB_RESALE,
    kind="primary",
    provider="data.gov.sg",
    format="csv",
    datasets=(
        DatasetSpec(RESALE_2015_2016_ID, "resale_prices_2015_2016.csv"),
        DatasetSpec(RESALE_2017_ONWARDS_ID, "resale_prices_2017_onwards.csv"),
    ),
)

HDB_PROPERTY_INFO_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.HDB_INFO,
    kind="primary",
    provider="data.gov.sg",
    format="csv",
    datasets=(DatasetSpec(HDB_PROPERTY_INFO_ID, "hdb_property_information.csv"),),
)

HDB_EXISTING_BUILDING_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.HDB_BUILDING,
    kind="primary",
    provider="data.gov.sg",
    format="geojson",
    datasets=(DatasetSpec(HDB_EXISTING_BUILDING_ID, "hdb_existing_building.geojson"),),
)


LTA_MRT_EXIT_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.MRT_EXIT,
    kind="primary",
    provider="data.gov.sg",
    format="geojson",
    datasets=(DatasetSpec(LTA_MRT_EXIT_ID, "mrt_exits.geojson"),),
)

MRT_STAGE_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.MRT_STAGE,
    kind="primary",
    provider="internal",
    format="json",
    datasets=(DatasetSpec(MRT_STAGE_DATASET_ID, "mrt_stages.json"),),
)

POI_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.POI,
    kind="primary",
    provider="internal",
    format="json",
    datasets=(DatasetSpec(POI_DATASET_ID, "poi.json"),),
)

MSF_STUDENT_CARE_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.STUDENT_CARE,
    kind="primary",
    provider="data.gov.sg",
    format="geojson",
    datasets=(DatasetSpec(MSF_STUDENT_CARE_ID, "student_care.geojson"),),
)

MOE_SCHOOL_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.SCHOOL,
    kind="primary",
    provider="data.gov.sg",
    format="csv",
    datasets=(DatasetSpec(MOE_SCHOOL_DIRECTORY_ID, "schools.csv"),),
    depends_on=(IngestSources.STUDENT_CARE,),
)

NEA_HAWKER_CENTRE_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.HAWKER_CENTRE,
    kind="primary",
    provider="data.gov.sg",
    format="geojson",
    datasets=(DatasetSpec(NEA_HAWKER_CENTRE_ID, "hawker_centres.geojson"),),
)

NPARKS_PARK_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.PARK,
    kind="primary",
    provider="data.gov.sg",
    format="geojson",
    datasets=(DatasetSpec(NPARKS_PARKS_ID, "parks.geojson"),),
)

HDB_RESALE_PRICE_INDEX_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.HDB_PRICE_INDEX,
    kind="primary",
    provider="data.gov.sg",
    format="csv",
    description="Quarterly HDB Resale Price Index (1Q2009 = 100)",
    datasets=(DatasetSpec(HDB_RESALE_PRICE_INDEX_ID, "hdb_resale_price_index.csv"),),
)

HDB_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.HDB,
    kind="derived",
    provider="derived",
    format="parquet",
    depends_on=(
        IngestSources.HDB_RESALE,
        IngestSources.HDB_INFO,
        IngestSources.HDB_BUILDING,
    ),
)

MRT_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.MRT,
    kind="derived",
    provider="onemap",
    format="parquet",
    depends_on=(IngestSources.MRT_EXIT,),
)

AMENITY_SOURCE_SPEC: Final[SourceSpec] = SourceSpec(
    id=IngestSources.AMENITY,
    kind="derived",
    provider="derived",
    format="parquet",
    description="Hawker centres, student care centres and schools. Parks are shapes",
    depends_on=(
        IngestSources.HAWKER_CENTRE,
        IngestSources.STUDENT_CARE,
        IngestSources.SCHOOL,
    ),
)

SOURCE_SPECS: Final[tuple[SourceSpec, ...]] = (
    HDB_RESALE_SOURCE_SPEC,
    HDB_PROPERTY_INFO_SOURCE_SPEC,
    HDB_EXISTING_BUILDING_SOURCE_SPEC,
    LTA_MRT_EXIT_SOURCE_SPEC,
    MRT_STAGE_SOURCE_SPEC,
    POI_SOURCE_SPEC,
    MSF_STUDENT_CARE_SOURCE_SPEC,
    MOE_SCHOOL_SOURCE_SPEC,
    NEA_HAWKER_CENTRE_SOURCE_SPEC,
    NPARKS_PARK_SOURCE_SPEC,
    HDB_RESALE_PRICE_INDEX_SOURCE_SPEC,
    HDB_SOURCE_SPEC,
    MRT_SOURCE_SPEC,
    AMENITY_SOURCE_SPEC,
)
