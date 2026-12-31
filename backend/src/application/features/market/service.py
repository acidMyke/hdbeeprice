from application.features.market.models import BlockSummary
from application.features.ml_data.models import IngestedHdbBlock


def summarize_block(block: IngestedHdbBlock, postal_code: str) -> BlockSummary:
    return BlockSummary(
        id=block.id,
        postal_code=postal_code,
        block=block.block_norm,
        street_name=block.street_norm,
        town=block.town,
        latitude=block.latitude,
        longitude=block.longitude,
        max_floor_lvl=block.max_floor_lvl,
    )
