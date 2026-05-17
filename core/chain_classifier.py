"""Chain type classification and default preset assignment."""


DEFAULT_PRESETS = {
    'HAIR': 'LONG_HAIR',
    'SKIRT': 'COTTON',
    'BUST': 'BUST_SMALL',
    'ACCESSORY': 'ACCESSORY',
}


def assign_default_preset(chain):
    """Assign the best-matching default preset based on chain properties."""
    chain_type = chain.chain_type

    if chain_type == 'HAIR':
        if chain.length < 0.3 or len(chain.bones) <= 3:
            return 'SHORT_HAIR'
        if 'アホ' in chain.name or 'ahoge' in chain.name.lower():
            return 'AHOGE'
        return 'LONG_HAIR'

    if chain_type == 'SKIRT':
        return 'COTTON'

    if chain_type == 'BUST':
        return 'BUST_SMALL'

    if chain_type == 'ACCESSORY':
        return 'ACCESSORY'

    return DEFAULT_PRESETS.get(chain_type, 'ACCESSORY')
