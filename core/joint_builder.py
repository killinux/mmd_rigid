"""Four-directional joint network builder."""

import math
import bpy
from mathutils import Vector, Euler

from .param_calculator import calc_angle_limit
from ..utils.mmd_compat import get_model_class


def build_joints(armature, chains, rigid_body_map, preset_map, settings):
    """Create the complete joint network for all chains.

    Args:
        armature: Blender armature object
        chains: list of BoneChain objects
        rigid_body_map: dict mapping chain.name -> list of rigid body objects
        preset_map: dict mapping chain.name -> PhysicsPreset
        settings: MMDRigidGenSettings
    """
    joints = []
    bones = armature.data.bones

    root_obj = _find_root_object(armature)

    for chain in chains:
        rb_list = rigid_body_map.get(chain.name, [])
        preset = preset_map.get(chain.name)
        if not preset or len(rb_list) < 2:
            continue

        if settings.use_vertical_joints:
            vjoints = _build_vertical_joints(
                armature, chain, rb_list, preset, settings, root_obj
            )
            joints.extend(vjoints)

        if settings.use_horizontal_joints:
            for adj_name in chain.adjacent_chains:
                if chain.name > adj_name:
                    continue
                adj_rb_list = rigid_body_map.get(adj_name, [])
                adj_preset = preset_map.get(adj_name, preset)
                if len(adj_rb_list) < 2:
                    continue
                hjoints = _build_horizontal_joints(
                    armature, chain, adj_name,
                    rb_list, adj_rb_list, preset, settings, root_obj
                )
                joints.extend(hjoints)

        if settings.use_diagonal_joints:
            for adj_name in chain.adjacent_chains:
                if chain.name > adj_name:
                    continue
                adj_rb_list = rigid_body_map.get(adj_name, [])
                if len(adj_rb_list) < 2:
                    continue
                djoints = _build_diagonal_joints(
                    armature, chain, adj_name,
                    rb_list, adj_rb_list, preset, settings, root_obj
                )
                joints.extend(djoints)

    return joints


def _build_vertical_joints(armature, chain, rb_list, preset, settings, root_obj):
    """Create vertical (↓) joints along the chain."""
    joints = []
    bones = armature.data.bones

    for i in range(len(rb_list) - 1):
        depth_ratio = i / max(len(rb_list) - 2, 1)
        parent_rb = rb_list[i]
        child_rb = rb_list[i + 1]

        child_bone_name = chain.bones[min(i + 1, len(chain.bones) - 1)]
        child_bone = bones.get(child_bone_name)
        if child_bone is None:
            continue

        joint_loc = child_bone.head_local

        bone_vec = (child_bone.tail_local - child_bone.head_local).normalized()
        joint_rot = _bone_vec_to_euler(bone_vec)

        ang_limit = calc_angle_limit(preset, depth_ratio, settings.stiffness_multiplier)

        joint_name = f"J_V_{chain.name}_{i}"
        joint = _create_joint(
            joint_name, parent_rb, child_rb,
            joint_loc, joint_rot,
            ang_limit, preset.spring_angular,
            root_obj,
        )
        if joint:
            joints.append(joint)

    return joints


def _build_horizontal_joints(armature, chain, adj_name,
                             rb_list, adj_rb_list, preset, settings, root_obj):
    """Create horizontal (→) joints between adjacent chains."""
    joints = []
    min_len = min(len(rb_list), len(adj_rb_list))

    for depth in range(1, min_len):
        depth_ratio = depth / max(min_len - 1, 1)
        rb_a = rb_list[depth]
        rb_b = adj_rb_list[depth]

        joint_loc = (Vector(rb_a.location) + Vector(rb_b.location)) / 2.0
        direction = (Vector(rb_b.location) - Vector(rb_a.location)).normalized()
        joint_rot = _bone_vec_to_euler(direction)

        ang_limit = calc_angle_limit(preset, depth_ratio, settings.stiffness_multiplier) * 1.5

        joint_name = f"J_H_{chain.name}_{adj_name}_{depth}"
        joint = _create_joint(
            joint_name, rb_a, rb_b,
            joint_loc, joint_rot,
            ang_limit, preset.spring_angular * 0.5,
            root_obj,
        )
        if joint:
            joints.append(joint)

    return joints


def _build_diagonal_joints(armature, chain, adj_name,
                           rb_list, adj_rb_list, preset, settings, root_obj):
    """Create diagonal (╲╱) cross-support joints."""
    joints = []
    min_len = min(len(rb_list), len(adj_rb_list))

    for depth in range(min_len - 1):
        depth_ratio = depth / max(min_len - 2, 1)
        ang_limit = calc_angle_limit(preset, depth_ratio, settings.stiffness_multiplier) * 0.5

        if depth + 1 < len(adj_rb_list):
            rb_a = rb_list[depth]
            rb_b = adj_rb_list[depth + 1]
            joint_loc = (Vector(rb_a.location) + Vector(rb_b.location)) / 2.0
            joint_rot = Euler((0, 0, 0), 'YXZ')

            joint_name = f"J_D_{chain.name}_{adj_name}_{depth}_a"
            joint = _create_joint(
                joint_name, rb_a, rb_b,
                joint_loc, joint_rot,
                ang_limit, preset.spring_angular * 0.3,
                root_obj,
            )
            if joint:
                joints.append(joint)

        if depth + 1 < len(rb_list) and depth < len(adj_rb_list):
            rb_a = adj_rb_list[depth]
            rb_b = rb_list[depth + 1]
            joint_loc = (Vector(rb_a.location) + Vector(rb_b.location)) / 2.0
            joint_rot = Euler((0, 0, 0), 'YXZ')

            joint_name = f"J_D_{chain.name}_{adj_name}_{depth}_b"
            joint = _create_joint(
                joint_name, rb_a, rb_b,
                joint_loc, joint_rot,
                ang_limit, preset.spring_angular * 0.3,
                root_obj,
            )
            if joint:
                joints.append(joint)

    return joints


def _create_joint(name, rb_a, rb_b, location, rotation,
                  ang_limit, spring_angular, root_obj):
    """Create a single joint (GENERIC_SPRING constraint)."""
    Model = get_model_class()

    if root_obj and Model:
        return _create_joint_mmd(
            name, rb_a, rb_b, location, rotation,
            ang_limit, spring_angular, root_obj, Model
        )
    else:
        return _create_joint_direct(
            name, rb_a, rb_b, location, rotation,
            ang_limit, spring_angular
        )


def _create_joint_mmd(name, rb_a, rb_b, location, rotation,
                      ang_limit, spring_angular, root_obj, Model):
    """Create joint via mmd_tools API."""
    model = Model(root_obj)
    try:
        joint_obj = model.createJoint(
            name=name,
            name_e=name,
            location=location,
            rotation=rotation,
            rigid_a=rb_a,
            rigid_b=rb_b,
            maximum_location=(0, 0, 0),
            minimum_location=(0, 0, 0),
            maximum_rotation=(ang_limit, ang_limit, ang_limit),
            minimum_rotation=(-ang_limit, -ang_limit, -ang_limit),
            spring_linear=(0, 0, 0),
            spring_angular=(spring_angular, spring_angular, spring_angular),
        )
        return joint_obj
    except Exception:
        return _create_joint_direct(
            name, rb_a, rb_b, location, rotation,
            ang_limit, spring_angular
        )


def _create_joint_direct(name, rb_a, rb_b, location, rotation,
                         ang_limit, spring_angular):
    """Create joint directly via Blender rigid body constraint."""
    empty = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(empty)

    empty.location = location
    empty.rotation_euler = rotation
    empty.empty_display_type = 'ARROWS'
    empty.empty_display_size = 0.1

    bpy.context.view_layer.objects.active = empty
    empty.select_set(True)
    bpy.ops.rigidbody.constraint_add(type='GENERIC_SPRING')

    rbc = empty.rigid_body_constraint
    rbc.object1 = rb_a
    rbc.object2 = rb_b

    rbc.use_limit_lin_x = True
    rbc.use_limit_lin_y = True
    rbc.use_limit_lin_z = True
    rbc.limit_lin_x_lower = 0
    rbc.limit_lin_x_upper = 0
    rbc.limit_lin_y_lower = 0
    rbc.limit_lin_y_upper = 0
    rbc.limit_lin_z_lower = 0
    rbc.limit_lin_z_upper = 0

    rbc.use_limit_ang_x = True
    rbc.use_limit_ang_y = True
    rbc.use_limit_ang_z = True
    rbc.limit_ang_x_lower = -ang_limit
    rbc.limit_ang_x_upper = ang_limit
    rbc.limit_ang_y_lower = -ang_limit
    rbc.limit_ang_y_upper = ang_limit
    rbc.limit_ang_z_lower = -ang_limit
    rbc.limit_ang_z_upper = ang_limit

    rbc.use_spring_ang_x = True
    rbc.use_spring_ang_y = True
    rbc.use_spring_ang_z = True
    rbc.spring_stiffness_ang_x = spring_angular
    rbc.spring_stiffness_ang_y = spring_angular
    rbc.spring_stiffness_ang_z = spring_angular

    empty.select_set(False)
    return empty


def _find_root_object(armature):
    """Find the MMD root object for this armature."""
    current = armature
    while current:
        if getattr(current, 'mmd_type', None) == 'ROOT':
            return current
        current = current.parent
    return None


def _bone_vec_to_euler(bone_vec):
    """Convert direction vector to Euler rotation aligning Z axis with the vector."""
    from mathutils import Matrix
    z = bone_vec.normalized()
    ref = Vector((0, 0, 1)) if abs(z.dot(Vector((0, 0, 1)))) < 0.9 else Vector((1, 0, 0))
    x = ref.cross(z).normalized()
    y = z.cross(x).normalized()
    rot_mat = Matrix((x, y, z)).transposed().to_3x3()
    return rot_mat.to_euler('YXZ')
