"""Operator: Generate rigid bodies and joints."""

import json
import bpy

from ..core.chain_detector import BoneChain
from ..core.rigid_body_builder import build_rigid_bodies
from ..core.joint_builder import build_joints
from ..core.body_collision import build_body_collisions
from ..presets import get_preset
from ..utils.mmd_compat import get_armature, find_mmd_root


class MMD_OT_GeneratePhysics(bpy.types.Operator):
    bl_idname = "mmd_rigid.generate_physics"
    bl_label = "Generate Physics"
    bl_description = "Generate rigid bodies and joints for detected chains"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        settings = context.scene.mmd_rigid_gen
        return len(settings.detected_chains) > 0

    def execute(self, context):
        settings = context.scene.mmd_rigid_gen

        armature = self._get_armature(context, settings)
        if armature is None:
            self.report({'ERROR'}, "No armature found.")
            return {'CANCELLED'}

        if bpy.context.scene.rigidbody_world is None:
            bpy.ops.rigidbody.world_add()

        root_obj = settings.target_root
        body_rbs = build_body_collisions(armature, root_obj)
        total_body = len(body_rbs)

        chains = []
        preset_map = {}
        for item in settings.detected_chains:
            if not item.enabled:
                continue
            bones_list = json.loads(item.bones_json)
            chain = BoneChain(
                name=item.name,
                chain_type=item.chain_type,
                bones=bones_list,
                root_bone=bones_list[0] if bones_list else "",
                anchor_bone=item.anchor_bone,
                side=item.side,
            )
            chains.append(chain)
            preset_map[chain.name] = get_preset(item.preset)

        rigid_body_map = {}
        total_rb = 0
        for i, chain in enumerate(chains):
            preset = preset_map[chain.name]
            if preset is None:
                continue
            rb_list = build_rigid_bodies(armature, chain, preset, settings, i)
            rigid_body_map[chain.name] = rb_list
            total_rb += len(rb_list)

        _rebuild_adjacent_chains(chains, settings)

        total_joints = 0
        if any([settings.use_vertical_joints,
                settings.use_horizontal_joints,
                settings.use_diagonal_joints]):
            joint_list = build_joints(
                armature, chains, rigid_body_map, preset_map, settings
            )
            total_joints = len(joint_list)

        self.report({'INFO'},
                    f"Created {total_body} body + {total_rb} physics rigid bodies, {total_joints} joints.")
        return {'FINISHED'}

    def _get_armature(self, context, settings):
        if settings.target_root:
            return get_armature(settings.target_root)
        obj = context.active_object
        if obj and obj.type == 'ARMATURE':
            return obj
        if obj:
            root = find_mmd_root(obj)
            if root:
                return get_armature(root)
        return None


def _rebuild_adjacent_chains(chains, settings):
    """Rebuild adjacency info from detected_chains collection."""
    from collections import defaultdict

    groups = defaultdict(list)
    for chain in chains:
        key = (chain.chain_type, chain.anchor_bone)
        groups[key].append(chain)

    for group in groups.values():
        if len(group) < 2:
            continue
        group.sort(key=lambda c: c.name)
        for i, chain in enumerate(group):
            chain.adjacent_chains = []
            if i > 0:
                chain.adjacent_chains.append(group[i - 1].name)
            if i < len(group) - 1:
                chain.adjacent_chains.append(group[i + 1].name)


classes = [MMD_OT_GeneratePhysics]
