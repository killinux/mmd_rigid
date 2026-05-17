"""Main UI panel in the 3D viewport sidebar."""

import bpy
from ..utils.mmd_compat import is_mmd_tools_available


class MMD_PT_RigidBodyGenerator(bpy.types.Panel):
    bl_label = "MMD Rigid Body Generator"
    bl_idname = "MMD_PT_RigidBodyGenerator"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'MMD Physics'

    def draw(self, context):
        layout = self.layout
        settings = context.scene.mmd_rigid_gen

        if not is_mmd_tools_available():
            layout.label(text="mmd_tools not found", icon='ERROR')
            layout.label(text="Direct mode will be used")
            layout.separator()

        layout.prop(settings, "target_root", text="Target")

        layout.separator()
        layout.operator("mmd_rigid.detect_chains", icon='VIEWZOOM')

        if len(settings.detected_chains) > 0:
            layout.label(text=f"Chains: {len(settings.detected_chains)}")
            layout.template_list(
                "MMD_UL_ChainList", "",
                settings, "detected_chains",
                settings, "active_chain_index",
                rows=5,
            )

            if settings.active_chain_index < len(settings.detected_chains):
                active = settings.detected_chains[settings.active_chain_index]
                box = layout.box()
                box.label(text="Chain Detail", icon='INFO')
                col = box.column(align=True)
                col.label(text=f"Bones: {active.bone_count}")
                col.label(text=f"Anchor: {active.anchor_bone}")
                col.label(text=f"Side: {active.side}")
                col.label(text=f"Type: {active.chain_type}")


class MMD_PT_JointSettings(bpy.types.Panel):
    bl_label = "Joint Settings"
    bl_idname = "MMD_PT_JointSettings"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'MMD Physics'
    bl_parent_id = "MMD_PT_RigidBodyGenerator"
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        layout = self.layout
        settings = context.scene.mmd_rigid_gen

        col = layout.column(align=True)
        col.prop(settings, "use_vertical_joints")
        col.prop(settings, "use_horizontal_joints")
        col.prop(settings, "use_diagonal_joints")

        layout.separator()
        layout.prop(settings, "stiffness_multiplier", slider=True)
        layout.prop(settings, "mass_multiplier", slider=True)


class MMD_PT_Generate(bpy.types.Panel):
    bl_label = "Generate"
    bl_idname = "MMD_PT_Generate"
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'MMD Physics'
    bl_parent_id = "MMD_PT_RigidBodyGenerator"

    def draw(self, context):
        layout = self.layout
        settings = context.scene.mmd_rigid_gen

        enabled_count = sum(1 for c in settings.detected_chains if c.enabled)
        if enabled_count > 0:
            layout.label(text=f"{enabled_count} chains selected")

        row = layout.row(align=True)
        row.scale_y = 1.5
        row.operator("mmd_rigid.generate_physics", icon='PHYSICS')

        layout.separator()
        layout.operator("mmd_rigid.clear_physics", icon='TRASH')


classes = [
    MMD_PT_RigidBodyGenerator,
    MMD_PT_JointSettings,
    MMD_PT_Generate,
]
