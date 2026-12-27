from application.core.database import Seed
from application.features.lookup.models import LookupCategory, LookupValue

_LOOKUP_SEED: dict[LookupCategory, list[tuple[str, str]]] = {
    LookupCategory.TEST_DO_NOT_USE: [
        ("foo", "bar"),
        ("sample", "Sample"),
        ("opt1", "Option 1"),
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
