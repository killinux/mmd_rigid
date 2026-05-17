"""Rigid body creation using mmd_tools API or direct Blender approach."""

import math
import bpy
from mathutils import Vector, Matrix, Euler

from .param_calculator import (
    calc_mass, calc_linear_damping, calc_angular_damping,
    calc_capsule_radius, calc_capsule_height,
)
from .collision_setup import get_collision_group, compute_collision_mask
from ..utils.mmd_compat import get_model_class


MODE_STATIC = 0
MODE_DYNAMIC = 1
MODE_DYNAMIC_BONE = 2

SHAPE_SPHERE = 0
SHAPE_BOX = 1
SHAPE_CAPSULE = 2


def build_rigid_bodies(armature, chain, preset, settings, chain_index=0):
    """Create rigid bodies for all bones in a chain.

    Returns list of created rigid body objects.
    """
    bones = armature.data.bones
    bone_count = len(chain.bones)
    rigid_bodies = []

    collision_group = get_collision_group(chain.chain_type, chain_index)
    collision_mask = compute_collision_mask(collision_group)

    root_obj = _find_root_object(armature)
    use_mmd_api = root_obj is not None and get_model_class() is not None

    for i, bone_name in enumerate(chain.bones):
        bone = bones.get(bone_name)
        if bone is None:
            continue

        depth_ratio = i / max(bone_count - 1, 1)

        mode = MODE_STATIC if i == 0 else MODE_DYNAMIC

        loc = (bone.head_local + bone.tail_local) / 2.0

        bone_vec = (bone.tail_local - bone.head_local).normalized()
        rot_matrix = _bone_vec_to_euler(bone_vec)

        bone_length = bone.length
        radius = calc_capsule_radius(bone_length, preset, depth_ratio)
        height = calc_capsule_height(bone_length)

        mass = calc_mass(preset, depth_ratio, settings.mass_multiplier)
        linear_damping = calc_linear_damping(preset, depth_ratio)
        angular_damping = calc_angular_damping(preset, depth_ratio)

        rb_name = f"RB_{chain.name}_{i}"

        if use_mmd_api:
            rb_obj = _create_via_mmd_tools(
                root_obj, rb_name, bone_name, loc, rot_matrix,
                radius, height, mode, mass,
                linear_damping, angular_damping,
                preset.friction, preset.restitution,
                collision_group, collision_mask,
            )
        else:
            rb_obj = _create_direct(
                armature, rb_name, bone_name, loc, rot_matrix,
                radius, height, mode, mass,
                linear_damping, angular_damping,
                preset.friction, preset.restitution,
                collision_group, collision_mask,
            )

        if rb_obj:
            rigid_bodies.append(rb_obj)

    return rigid_bodies


def _find_root_object(armature):
    """Find the MMD root object for this armature."""
    current = armature
    while current:
        if getattr(current, 'mmd_type', None) == 'ROOT':
            return current
        current = current.parent
    return None


def _create_via_mmd_tools(root_obj, name, bone_name, location, rotation,
                           radius, height, mode, mass,
                           linear_damping, angular_damping,
                           friction, restitution,
                           collision_group, collision_mask):
    """Create rigid body using mmd_tools Model API."""
    Model = get_model_class()
    if Model is None:
        return None

    model = Model(root_obj)

    try:
        rb_obj = model.createRigidBody(
            name=name,
            name_e=name,
            bone=bone_name,
            shape_type=SHAPE_CAPSULE,
            location=location,
            rotation=rotation,
            size=[radius, height, 0],
            dynamics_type=mode,
            collision_group_number=collision_group,
            collision_group_mask=collision_mask,
            mass=mass,
            friction=friction,
            bounce=restitution,
            linear_damping=linear_damping,
            angular_damping=angular_damping,
        )
        return rb_obj
    except Exception:
        return _create_direct_fallback(
            model, root_obj, name, bone_name, location, rotation,
            radius, height, mode, mass,
            linear_damping, angular_damping,
            friction, restitution,
            collision_group, collision_mask,
        )


def _create_direct_fallback(model, root_obj, name, bone_name, location, rotation,
                            radius, height, mode, mass,
                            linear_damping, angular_damping,
                            friction, restitution,
                            collision_group, collision_mask):
    """Fallback: create rigid body directly if mmd_tools API signature differs."""
    return _create_direct(
        _get_armature_from_root(root_obj),
        name, bone_name, location, rotation,
        radius, height, mode, mass,
        linear_damping, angular_damping,
        friction, restitution,
        collision_group, collision_mask,
    )


def _get_armature_from_root(root_obj):
    for child in root_obj.children:
        if child.type == 'ARMATURE':
            return child
    return None


def _create_direct(armature, name, bone_name, location, rotation,
                   radius, height, mode, mass,
                   linear_damping, angular_damping,
                   friction, restitution,
                   collision_group, collision_mask):
    """Create rigid body directly using Blender API (without mmd_tools)."""
    mesh = bpy.data.meshes.new(name)
    rb_obj = bpy.data.objects.new(name, mesh)

    collection = bpy.context.scene.collection
    collection.objects.link(rb_obj)

    rb_obj.location = location
    rb_obj.rotation_euler = rotation
    rb_obj.display_type = 'WIRE'
    rb_obj.show_in_front = True

    rb_obj.parent = armature
    rb_obj.parent_type = 'BONE'
    rb_obj.parent_bone = bone_name

    bpy.context.view_layer.objects.active = rb_obj
    rb_obj.select_set(True)
    bpy.ops.rigidbody.object_add(type='ACTIVE' if mode != MODE_STATIC else 'PASSIVE')

    rb = rb_obj.rigid_body
    rb.collision_shape = 'CAPSULE'
    rb.mass = mass
    rb.linear_damping = linear_damping
    rb.angular_damping = angular_damping
    rb.friction = friction
    rb.restitution = restitution
    rb.collision_collections[collision_group] = True

    scale_x = radius * 2
    scale_z = height
    rb_obj.scale = (scale_x, scale_x, scale_z)

    rb_obj.select_set(False)
    return rb_obj


def _bone_vec_to_euler(bone_vec):
    """Convert bone direction vector to Euler rotation aligning capsule Z axis with bone."""
    z = bone_vec.normalized()
    ref = Vector((0, 0, 1)) if abs(z.dot(Vector((0, 0, 1)))) < 0.9 else Vector((1, 0, 0))
    x = ref.cross(z).normalized()
    y = z.cross(x).normalized()
    rot_mat = Matrix((x, y, z)).transposed().to_3x3()
    return rot_mat.to_euler('YXZ')
