import bpy
from bpy.props import (
    StringProperty, IntProperty, FloatProperty,
    BoolProperty, EnumProperty, CollectionProperty,
    PointerProperty,
)


CHAIN_TYPE_ITEMS = [
    ('HAIR', "Hair", "Hair physics"),
    ('SKIRT', "Skirt", "Skirt/cloth physics"),
    ('BUST', "Bust", "Bust physics"),
    ('ACCESSORY', "Accessory", "Accessory physics"),
]

PRESET_ITEMS = [
    ('LONG_HAIR', "Long Hair", "Long flowing hair"),
    ('SHORT_HAIR', "Short Hair", "Short stiff hair"),
    ('AHOGE', "Ahoge", "Bouncy antenna hair"),
    ('COTTON', "Cotton", "Soft cotton fabric"),
    ('SILK', "Silk", "Light silk fabric"),
    ('DENIM', "Denim", "Heavy denim fabric"),
    ('LEATHER', "Leather", "Stiff leather"),
    ('BUST_SMALL', "Bust (Small)", "Small bust physics"),
    ('BUST_LARGE', "Bust (Large)", "Large bust physics"),
    ('ACCESSORY', "Accessory", "Generic accessory"),
]


class MMDRigidChainItem(bpy.types.PropertyGroup):
    name: StringProperty(name="Name")
    chain_type: EnumProperty(name="Type", items=CHAIN_TYPE_ITEMS, default='HAIR')
    preset: EnumProperty(name="Preset", items=PRESET_ITEMS, default='LONG_HAIR')
    bone_count: IntProperty(name="Bones", default=0)
    anchor_bone: StringProperty(name="Anchor")
    enabled: BoolProperty(name="Enabled", default=True)
    side: StringProperty(name="Side", default="C")
    bones_json: StringProperty(name="Bones JSON", default="[]")


class MMDRigidGenSettings(bpy.types.PropertyGroup):
    target_root: PointerProperty(
        name="Target Model",
        type=bpy.types.Object,
        description="MMD model root object",
    )
    detected_chains: CollectionProperty(type=MMDRigidChainItem)
    active_chain_index: IntProperty(name="Active Chain", default=0)

    use_vertical_joints: BoolProperty(
        name="Vertical Joints (↓)",
        default=True,
        description="Create joints along bone chains",
    )
    use_horizontal_joints: BoolProperty(
        name="Horizontal Joints (→)",
        default=True,
        description="Create joints between adjacent chains",
    )
    use_diagonal_joints: BoolProperty(
        name="Diagonal Joints (╲╱)",
        default=True,
        description="Create cross-support joints",
    )
    stiffness_multiplier: FloatProperty(
        name="Stiffness",
        min=0.1, max=5.0, default=1.0,
        description="Global stiffness multiplier",
    )
    mass_multiplier: FloatProperty(
        name="Mass",
        min=0.1, max=5.0, default=1.0,
        description="Global mass multiplier",
    )


classes = [
    MMDRigidChainItem,
    MMDRigidGenSettings,
]


def register():
    for cls in classes:
        bpy.utils.register_class(cls)
    bpy.types.Scene.mmd_rigid_gen = PointerProperty(type=MMDRigidGenSettings)


def unregister():
    del bpy.types.Scene.mmd_rigid_gen
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)
