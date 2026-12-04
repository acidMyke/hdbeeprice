from asyncio import sleep
from datetime import date
from decimal import Decimal

from sqlmodel import Field

from application.core.datafetcher import RESALE_2015_2016_ID, RESALE_2017_ONWARDS_ID
from application.core.pathings import DATA_RAW_DIR
from ml.injest.core import IngestParameters, IngestReturn, RawRecordMixin


# resale_prices_2015_2016.csv & resale_prices_2017_onwards.csv
# motnh,town,flat_type,block,street_name,storey_range,floor_area_sqm,flat_model,lease_commence_date,remaining_lease,resale_price
class RawHDBResaleTransaction(RawRecordMixin, table=True):
    transaction_month: date = Field(index=True)
    town: str = Field(index=True)
    flat_type: str
    block: str = Field(index=True)
    street_name: str
    storey_range: str
    floor_area_sqm: Decimal = Field(max_digits=8, decimal_places=2, nullable=False)
    flat_model: str
    lease_commence_date: int
    remaining_lease: str | None = Field(default=None)
    resale_price: Decimal = Field(max_digits=14, decimal_places=2, nullable=False)


async def ingest_hdb_resale(param: IngestParameters) -> IngestReturn:
    data_gov_client = param.data_gov_client
    resale_2015_2016_data = await data_gov_client.download_dataset(RESALE_2015_2016_ID)
    resale_0_data_path = DATA_RAW_DIR / "resale_prices_2015_2016.csv"
    resale_0_data_path.write_bytes(resale_2015_2016_data)
    await sleep(0.3)
    resale_2017_onwards_data = await data_gov_client.download_dataset(
        RESALE_2017_ONWARDS_ID
    )
    resale_1_data_path = DATA_RAW_DIR / "resale_prices_2017_onwards.csv"
    resale_1_data_path.write_bytes(resale_2017_onwards_data)

    return IngestReturn(source="hdb_resale", is_success=True)
