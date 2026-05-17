"""Bone chain detection algorithm for MMD models."""

import re
import json
from dataclasses import dataclass, field


@dataclass
class BoneChain:
    name: str
    chain_type: str  # 'HAIR', 'SKIRT', 'BUST', 'ACCESSORY'
    bones: list = field(default_factory=list)
    root_bone: str = ""
    anchor_bone: str = ""
    side: str = "C"  # 'L', 'R', 'C'
    position: tuple = (0.0, 0.0, 0.0)
    length: float = 0.0
    adjacent_chains: list = field(default_factory=list)


PHYSICS_PATTERNS = {
    'HAIR': [
        r'髪', r'毛', r'前髪', r'横髪', r'後髪', r'後ろ髪',
        r'hair', r'front_?hair', r'side_?hair', r'back_?hair',
        r'Hair', r'FrontHair', r'SideHair', r'BackHair',
        r'ahoge', r'アホ毛', r'もみあげ',
    ],
    'SKIRT': [
        r'スカート', r'SK_', r'skirt', r'Skirt',
        r'裾', r'ひらひら',
    ],
    'BUST': [
        r'胸', r'乳', r'bust', r'breast', r'Bust', r'Breast',
        r'おっぱい', r'boob', r'Boob',
    ],
    'ACCESSORY': [
        r'リボン', r'ネクタイ', r'マフラー', r'ベルト',
        r'ribbon', r'tie', r'scarf', r'belt',
        r'Ribbon', r'Tie', r'Scarf',
        r'紐', r'飾り', r'ヒモ', r'チェーン',
        r'袖', r'sleeve', r'Sleeve',
    ],
}

ANCHOR_BONES = {
    '頭', '頭部', 'head', 'Head',
    '上半身', '上半身2', 'upper_body', 'upper_body_2', 'UpperBody', 'UpperBody2',
    '下半身', 'lower_body', 'LowerBody',
    '首', 'neck', 'Neck',
    '左腕', '右腕', '左肩', '右肩',
    'arm_L', 'arm_R', 'shoulder_L', 'shoulder_R',
}

SKIP_BONES = {
    'センター', 'center', 'Center',
    '全ての親', 'master', 'Root',
    'グルーブ', 'groove', 'Groove',
    '両目', '左目', '右目',
    '左足', '右足', '左ひざ', '右ひざ',
    '左足首', '右足首', '左つま先', '右つま先',
}


def detect_chains(armature) -> list:
    """Scan armature and detect physics-eligible bone chains."""
    if armature is None or armature.type != 'ARMATURE':
        return []

    bones = armature.data.bones
    visited = set()
    chains = []

    for bone in bones:
        if bone.name in visited:
            continue
        if bone.name in SKIP_BONES:
            continue

        chain_type = _classify_bone_name(bone.name)
        if chain_type is None:
            continue

        if _is_already_in_chain(bone, visited):
            continue

        chain_bones = _trace_chain_from_root(bone, bones, visited, chain_type)
        if len(chain_bones) < 2:
            continue

        for b_name in chain_bones:
            visited.add(b_name)

        anchor = _find_anchor(bone, bones)
        side = _detect_side(bone.name)
        chain_name = _derive_chain_name(bone.name, side)

        head_pos = bone.head_local
        chain = BoneChain(
            name=chain_name,
            chain_type=chain_type,
            bones=chain_bones,
            root_bone=chain_bones[0],
            anchor_bone=anchor,
            side=side,
            position=(head_pos.x, head_pos.y, head_pos.z),
        )

        total_len = 0.0
        for b_name in chain_bones:
            b = bones.get(b_name)
            if b:
                total_len += b.length
        chain.length = total_len

        chains.append(chain)

    _find_adjacent_chains(chains)
    return chains


def _classify_bone_name(name):
    """Check if bone name matches any physics pattern."""
    for chain_type, patterns in PHYSICS_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, name, re.IGNORECASE):
                if not _is_ik_or_helper(name):
                    return chain_type
    return None


def _is_ik_or_helper(name):
    """Filter out IK bones, helper bones, and facial bones."""
    skip_patterns = [
        r'IK', r'ik', r'先$', r'目$', r'親$', r'操作',
        r'eyelid', r'eyeball', r'eyebrow', r'tongue', r'lip',
        r'jaw', r'cheek', r'nose', r'mouth', r'nostril',
        r'_shadow_', r'_dummy_', r'unused',
    ]
    for p in skip_patterns:
        if re.search(p, name, re.IGNORECASE):
            return True
    return False


def _is_already_in_chain(bone, visited):
    """Check if this bone is part of an already-detected chain."""
    return bone.name in visited


def _trace_chain_from_root(start_bone, all_bones, visited, expected_type):
    """Trace a chain from the given bone downward through children."""
    root = _find_chain_root(start_bone, all_bones, expected_type)
    if root is None:
        root = start_bone

    chain = [root.name]
    current = root

    while True:
        children = [c for c in current.children
                    if c.name not in visited
                    and _is_chain_continuation(current, c, expected_type)]

        if len(children) == 0:
            break
        elif len(children) == 1:
            chain.append(children[0].name)
            visited.add(children[0].name)
            current = children[0]
        else:
            break

    return chain


def _find_chain_root(bone, all_bones, expected_type):
    """Walk up from bone to find the topmost bone of the same chain."""
    current = bone
    while current.parent:
        parent_type = _classify_bone_name(current.parent.name)
        if parent_type == expected_type and _is_chain_continuation(current.parent, current, expected_type):
            current = current.parent
        else:
            break
    return current


def _is_chain_continuation(parent, child, expected_type):
    """Check if child continues the same chain as parent."""
    child_type = _classify_bone_name(child.name)
    if child_type != expected_type:
        return False

    parent_base = _extract_base_name(parent.name)
    child_base = _extract_base_name(child.name)

    if parent_base == child_base:
        return True

    parent_num = _extract_number(parent.name)
    child_num = _extract_number(child.name)
    if parent_num is not None and child_num is not None:
        if child_num == parent_num + 1:
            return True

    if child.parent == parent:
        return True

    return False


def _extract_base_name(name):
    """Extract base name without trailing numbers or L/R suffix."""
    name = re.sub(r'[._]?[LRlr]$', '', name)
    name = re.sub(r'[._]?\d+$', '', name)
    return name


def _extract_number(name):
    """Extract trailing number from bone name."""
    match = re.search(r'(\d+)$', name)
    if match:
        return int(match.group(1))
    return None


def _find_anchor(bone, all_bones):
    """Walk up hierarchy to find the anchor bone (non-physics parent)."""
    current = bone
    while current.parent:
        if current.parent.name in ANCHOR_BONES:
            return current.parent.name
        if _classify_bone_name(current.parent.name) is None:
            return current.parent.name
        current = current.parent
    return current.name


def _detect_side(name):
    """Detect L/R/C side from bone name."""
    if re.search(r'[._]?[Ll]$|左|_L_|\.L\.|Left|left', name):
        return 'L'
    if re.search(r'[._]?[Rr]$|右|_R_|\.R\.|Right|right', name):
        return 'R'
    return 'C'


def _derive_chain_name(bone_name, side):
    """Derive a human-readable chain name from the root bone."""
    base = _extract_base_name(bone_name)
    if side != 'C':
        return f"{base}_{side}"
    return base


def _find_adjacent_chains(chains):
    """Detect horizontal adjacency between chains of the same type and anchor."""
    from collections import defaultdict

    groups = defaultdict(list)
    for chain in chains:
        key = (chain.chain_type, chain.anchor_bone)
        groups[key].append(chain)

    for group in groups.values():
        if len(group) < 2:
            continue
        group.sort(key=lambda c: c.position[0])
        for i, chain in enumerate(group):
            if i > 0:
                chain.adjacent_chains.append(group[i - 1].name)
            if i < len(group) - 1:
                chain.adjacent_chains.append(group[i + 1].name)


def chains_to_json(chains):
    """Serialize chains for storage in PropertyGroup."""
    result = []
    for c in chains:
        result.append({
            'name': c.name,
            'chain_type': c.chain_type,
            'bones': c.bones,
            'root_bone': c.root_bone,
            'anchor_bone': c.anchor_bone,
            'side': c.side,
            'position': list(c.position),
            'length': c.length,
            'adjacent_chains': c.adjacent_chains,
        })
    return json.dumps(result, ensure_ascii=False)


def chains_from_json(data_str):
    """Deserialize chains from JSON string."""
    data = json.loads(data_str)
    chains = []
    for d in data:
        chains.append(BoneChain(**d))
    return chains
