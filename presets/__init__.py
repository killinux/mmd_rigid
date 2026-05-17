"""Physics preset registry."""

from .hair import LONG_HAIR, SHORT_HAIR, AHOGE
from .cloth import COTTON, SILK, DENIM, LEATHER
from .bust import BUST_SMALL, BUST_LARGE
from .accessory import ACCESSORY

PRESET_REGISTRY = {
    'LONG_HAIR': LONG_HAIR,
    'SHORT_HAIR': SHORT_HAIR,
    'AHOGE': AHOGE,
    'COTTON': COTTON,
    'SILK': SILK,
    'DENIM': DENIM,
    'LEATHER': LEATHER,
    'BUST_SMALL': BUST_SMALL,
    'BUST_LARGE': BUST_LARGE,
    'ACCESSORY': ACCESSORY,
}


def get_preset(name):
    return PRESET_REGISTRY.get(name)
