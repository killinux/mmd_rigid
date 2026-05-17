"""Operator: Detect physics-eligible bone chains."""

import json
import bpy

from ..core.chain_detector import detect_chains
from ..core.chain_classifier import assign_default_preset
from ..utils.mmd_compat import find_mmd_root, get_armature


class MMD_OT_DetectChains(bpy.types.Operator):
    bl_idname = "mmd_rigid.detect_chains"
    bl_label = "Detect Bone Chains"
    bl_description = "Scan the armature for physics-eligible bone chains"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = context.scene.mmd_rigid_gen
        if settings.target_root:
            return True
        obj = context.active_object
        if obj and obj.type == 'ARMATURE':
            return True
        return False

    def execute(self, context):
        settings = context.scene.mmd_rigid_gen

        armature = self._get_armature(context, settings)
        if armature is None:
            self.report({'ERROR'}, "No armature found. Select an MMD model or armature.")
            return {'CANCELLED'}

        chains = detect_chains(armature)
        if not chains:
            self.report({'WARNING'}, "No physics-eligible bone chains detected.")
            return {'FINISHED'}

        settings.detected_chains.clear()
        for chain in chains:
            item = settings.detected_chains.add()
            item.name = chain.name
            item.chain_type = chain.chain_type
            item.bone_count = len(chain.bones)
            item.anchor_bone = chain.anchor_bone
            item.side = chain.side
            item.enabled = True
            item.preset = assign_default_preset(chain)
            item.bones_json = json.dumps(chain.bones, ensure_ascii=False)

        settings.active_chain_index = 0
        self.report({'INFO'}, f"Detected {len(chains)} bone chains.")
        return {'FINISHED'}

    def _get_armature(self, context, settings):
        if settings.target_root:
            root = settings.target_root
            return get_armature(root)

        obj = context.active_object
        if obj and obj.type == 'ARMATURE':
            return obj

        if obj:
            root = find_mmd_root(obj)
            if root:
                settings.target_root = root
                return get_armature(root)

        return None


classes = [MMD_OT_DetectChains]
