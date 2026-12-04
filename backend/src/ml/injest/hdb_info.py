from sqlmodel import Field

from application.core.datafetcher import HDB_PROPERTY_INFO_ID
from application.core.pathings import DATA_RAW_DIR
from ml.injest.core import IngestParameters, IngestReturn, RawRecordMixin


# hdb_property_information.csv
# blk_no,street,max_floor_lvl,year_completed,residential,commercial,market_hawker,miscellaneous,multistorey_carpark,precinct_pavilion,bldg_contract_town,total_dwelling_units,1room_sold,2room_sold,3room_sold,4room_sold,5room_sold,exec_sold,multigen_sold,studio_apartment_sold,1room_rental,2room_rental,3room_rental,other_room_rental
class RawHDBPropertyInformation(RawRecordMixin, table=True):
    blk_no: str = Field(index=True)
    street: str = Field(index=True)
    max_floor_lvl: int | None = Field(default=None)
    year_completed: int | None = Field(default=None)
    total_dwelling_units: int | None = Field(default=None)
    bldg_contract_town: str | None = Field(default=None)
    residential: bool | None = Field(default=None)
    commercial: bool | None = Field(default=None)


async def ingest_hdb_info(param: IngestParameters) -> IngestReturn:
    data_gov_client = param.data_gov_client
    hdb_property_information = await data_gov_client.download_dataset(
        HDB_PROPERTY_INFO_ID
    )
    hdb_property_information_path = DATA_RAW_DIR / "hdb_property_information.csv"
    hdb_property_information_path.write_bytes(hdb_property_information)
    return IngestReturn(source="hdb_info", is_success=True)
