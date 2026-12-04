import polars as pl

from ml.injest.core import IngestParameters, IngestReturn
from ml.injest.hdb_info import ingest_hdb_info
from ml.injest.hdb_resale import ingest_hdb_resale


async def ingest_hdb(
    param: IngestParameters,
) -> list[IngestReturn]:

    resale_res = await ingest_hdb_resale(param)
    info_res = await ingest_hdb_info(param)

    normed_steet_blocks = pl.concat(
        [
            info_res.dataframe.select("street_norm", "block_norm"),
            resale_res.dataframe.select("street_norm", "block_norm"),
        ]
    ).unique()

    # TODO get hdb existing data
    # TODO map "steet_blocks" to st_code in hdb existing data
    # FUCK MY LIFE

    return [resale_res, info_res]
