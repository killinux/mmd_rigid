"""Collision group assignment and mask calculation."""


GROUP_BODY = 0
GROUP_HAIR_A = 1
GROUP_HAIR_B = 2
GROUP_SKIRT_A = 3
GROUP_SKIRT_B = 4
GROUP_BUST = 5
GROUP_ACCESSORY = 6


def get_collision_group(chain_type, chain_index=0):
    """Get collision group number for a chain type."""
    if chain_type == 'HAIR':
        return GROUP_HAIR_A if chain_index % 2 == 0 else GROUP_HAIR_B
    elif chain_type == 'SKIRT':
        return GROUP_SKIRT_A if chain_index % 2 == 0 else GROUP_SKIRT_B
    elif chain_type == 'BUST':
        return GROUP_BUST
    elif chain_type == 'ACCESSORY':
        return GROUP_ACCESSORY
    return GROUP_HAIR_A


def compute_collision_mask(collision_group):
    """Compute 16-bit non-collision mask.

    Returns a list of 16 booleans where True = NO collision with that group.
    The mask ensures:
    - Same group does NOT collide with itself (prevent self-collision)
    - Always collides with body group (group 0)
    """
    mask = [False] * 16
    mask[collision_group] = True
    mask[GROUP_BODY] = False
    return mask
