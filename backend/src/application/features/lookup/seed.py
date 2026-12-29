from application.core.database import Seed
from application.features.lookup.models import LookupCategory, LookupValue

MAX_PREFERRED_TOWNS = "max_preferred_towns"
MIN_BUDGET = "min_budget"
MAX_BUDGET = "max_budget"

_LOOKUP_SEED: dict[LookupCategory, list[tuple[str, str]]] = {
    LookupCategory.TEST_DO_NOT_USE: [
        ("foo", "bar"),
        ("sample", "Sample"),
        ("opt1", "Option 1"),
    ],
    LookupCategory.HOUSEHOLD_TYPE: [
        ("single", "Single"),
        ("couple", "Couple"),
        ("family_with_children", "Family with children"),
        ("family_with_elderly", "Family with elderly"),
    ],
    LookupCategory.USER_GOAL: [
        ("buy", "Buy a flat"),
        ("sell", "Sell my flat"),
        ("explore", "Just exploring"),
    ],
    LookupCategory.PROFILE_LIMIT: [
        (MAX_PREFERRED_TOWNS, "3"),
        (MIN_BUDGET, "100000"),
        (MAX_BUDGET, "2000000"),
    ],
}

# To retire an option, add (category, code) here instead of removing it above:
# saved profiles may still refer to it
_RETIRED_LOOKUP: set[tuple[LookupCategory, str]] = set()

LOOKUP_VALUE_SEED = Seed(
    model=LookupValue,
    key=lambda value: (value.category, value.code),
    rows=[
        LookupValue(
            category=category.value,
            code=code,
            label=label,
            sort_order=sort_order,
            is_active=(category, code) not in _RETIRED_LOOKUP,
        )
        for category, options in _LOOKUP_SEED.items()
        for sort_order, (code, label) in enumerate(options, start=1)
    ],
)
