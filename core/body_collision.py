"""Generate static collision rigid bodies for the main body skeleton.

Uses raycasting from bone axis to mesh surface to automatically fit
collision shapes to the actual body geometry.
"""

import math
import bpy
from mathutils import Vector, Matrix

from .collision_setup import GROUP_BODY
from ..utils.mmd_compat import get_model_class


MODE_STATIC = 0
SHAPE_SPHERE = 0
SHAPE_CAPSULE = 2

RAY_SAMPLES = 24
RAY_SLICES = 8
RAY_MAX_DIST = 50.0

BODY_COLLISION_DEFS = [
    # --- Head ---
    {
        'bone': '頭',
        'bone_en': ['head', 'Head', '頭'],
        'shape': SHAPE_SPHERE,
        'name': 'Body_Head',
    },
    # --- Neck ---
    {
        'bone': '首',
        'bone_en': ['neck', 'Neck', '首'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Neck',
    },
    {
        'bone': '首1',
        'bone_en': ['neck1', 'Neck1', '首1'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Neck1',
        'optional': True,
    },
    # --- Torso (horizontal for wide parts, vertical for narrow) ---
    {
        'bone': '上半身3',
        'bone_en': ['upper_body_3', 'UpperBody3', '上半身3'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_UpperBody3',
        'optional': True,
    },
    {
        'bone': '上半身2',
        'bone_en': ['upper_body_2', 'UpperBody2', '上半身2'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_UpperBody2',
        'capsule_axis': 'X',
    },
    {
        'bone': '上半身1',
        'bone_en': ['upper_body_1', 'UpperBody1', '上半身1'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_UpperBody1',
        'optional': True,
    },
    {
        'bone': '上半身',
        'bone_en': ['upper_body', 'UpperBody', '上半身'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Chest',
    },
    {
        'bone': '下半身',
        'bone_en': ['lower_body', 'LowerBody', '下半身'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_LowerBody',
        'capsule_axis': 'X',
        'loc_bias': 0.3,
    },
    # --- Legs ---
    {
        'bone': '足.L',
        'bone_en': ['leg_L', 'Leg_L', '足.L', '左足'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Leg_L',
    },
    {
        'bone': '足.R',
        'bone_en': ['leg_R', 'Leg_R', '足.R', '右足'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Leg_R',
    },
    {
        'bone': 'ひざ.L',
        'bone_en': ['knee_L', 'Knee_L', 'ひざ.L', '左ひざ'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Knee_L',
    },
    {
        'bone': 'ひざ.R',
        'bone_en': ['knee_R', 'Knee_R', 'ひざ.R', '右ひざ'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Knee_R',
    },
    # --- Shoulders ---
    {
        'bone': '肩.L',
        'bone_en': ['shoulder_L', 'Shoulder_L', '肩.L', '左肩'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Shoulder_L',
    },
    {
        'bone': '肩.R',
        'bone_en': ['shoulder_R', 'Shoulder_R', '肩.R', '右肩'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Shoulder_R',
    },
    # --- Arms ---
    {
        'bone': '腕.L',
        'bone_en': ['arm_L', 'Arm_L', '腕.L', '左腕'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Arm_L',
    },
    {
        'bone': '腕.R',
        'bone_en': ['arm_R', 'Arm_R', '腕.R', '右腕'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Arm_R',
    },
    {
        'bone': 'ひじ.L',
        'bone_en': ['elbow_L', 'Elbow_L', 'ひじ.L', '左ひじ'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Elbow_L',
    },
    {
        'bone': 'ひじ.R',
        'bone_en': ['elbow_R', 'Elbow_R', 'ひじ.R', '右ひじ'],
        'shape': SHAPE_CAPSULE,
        'name': 'Body_Elbow_R',
    },
]

BODY_MASS = 0.0
BODY_FRICTION = 0.5
BODY_RESTITUTION = 0.0
BODY_LINEAR_DAMPING = 0.999
BODY_ANGULAR_DAMPING = 0.999


def build_body_collisions(armature, root_obj=None):
    """Create static collision rigid bodies for the main body skeleton.

    Returns list of created rigid body objects.
    """
    bones = armature.data.bones
    created = []

    use_mmd = root_obj is not None and get_model_class() is not None

    collision_mask = [False] * 16
    collision_mask[GROUP_BODY] = True

    mesh_obj = _find_primary_mesh(armature)

    for bdef in BODY_COLLISION_DEFS:
        bone = _find_bone(bones, bdef)
        if bone is None:
            if not bdef.get('optional', False):
                continue
            continue

        bone_vec = bone.tail_local - bone.head_local
        bone_length = bone_vec.length
        if bone_length < 0.001:
            continue

        loc_bias = bdef.get('loc_bias', 0.5)
        loc = bone.head_local + bone_vec * loc_bias

        capsule_axis = bdef.get('capsule_axis', None)

        if bdef['shape'] == SHAPE_SPHERE:
            rot_euler = _bone_vec_to_euler(bone_vec.normalized())
            radius = _raycast_sphere_radius(mesh_obj, armature, loc)
            if radius is None:
                radius = bone_length * 0.8
            size = [radius, 0, 0]
        elif capsule_axis == 'X':
            rot_euler = _bone_vec_to_euler(Vector((1, 0, 0)))
            radius, half_width = _raycast_horizontal_capsule(
                mesh_obj, armature, loc,
            )
            if radius is None:
                radius = bone_length * 0.2
                half_width = bone_length * 0.5
            height = max(half_width * 2 - radius * 2, 0.1)
            size = [radius, height, 0]
        else:
            rot_euler = _bone_vec_to_euler(bone_vec.normalized())
            radius = _raycast_capsule_radius(mesh_obj, armature, bone)
            if radius is None:
                radius = bone_length * 0.2
            height = bone_length * 0.85
            size = [radius, height, 0]

        rb_name = bdef['name']

        if use_mmd:
            rb = _create_body_rb_mmd(
                root_obj, rb_name, bone.name, loc, rot_euler,
                bdef['shape'], size, collision_mask,
            )
        else:
            rb = _create_body_rb_direct(
                armature, rb_name, bone.name, loc, rot_euler,
                bdef['shape'], size, collision_mask,
            )

        if rb:
            created.append(rb)

    return created


def _find_primary_mesh(armature):
    """Find the main body mesh for raycasting."""
    skip_prefixes = ('RB_', 'Body_', 'J.')
    search_root = armature.parent if armature.parent else armature
    best = None
    best_verts = 0
    for obj in bpy.context.scene.objects:
        if obj.type != 'MESH':
            continue
        if obj.name.startswith(skip_prefixes):
            continue
        parent = obj.parent
        while parent:
            if parent == armature or parent == search_root:
                vc = len(obj.data.vertices)
                if vc > best_verts:
                    best = obj
                    best_verts = vc
                break
            parent = parent.parent
    return best


def _raycast_capsule_radius(mesh_obj, armature, bone):
    """Cast rays perpendicular to bone axis to measure mesh radius.

    Samples multiple slices along the bone, casting rays radially outward
    at each slice. Returns the 75th percentile of hit distances.
    """
    if mesh_obj is None:
        return None

    bone_head = bone.head_local
    bone_tail = bone.tail_local
    bone_vec = bone_tail - bone_head
    bone_len = bone_vec.length
    if bone_len < 0.001:
        return None

    bone_dir = bone_vec.normalized()

    ref = Vector((0, 0, 1)) if abs(bone_dir.dot(Vector((0, 0, 1)))) < 0.9 else Vector((1, 0, 0))
    perp_x = ref.cross(bone_dir).normalized()
    perp_y = bone_dir.cross(perp_x).normalized()

    mat_inv = mesh_obj.matrix_world.inverted()
    arm_mat = armature.matrix_world

    distances = []

    for s in range(RAY_SLICES):
        t = (s + 0.5) / RAY_SLICES
        origin_arm = bone_head + bone_vec * t

        for i in range(RAY_SAMPLES):
            angle = 2 * math.pi * i / RAY_SAMPLES
            direction_arm = perp_x * math.cos(angle) + perp_y * math.sin(angle)

            origin_local = mat_inv @ (arm_mat @ origin_arm)
            dir_local = (mat_inv.to_3x3() @ (arm_mat.to_3x3() @ direction_arm)).normalized()

            result, loc, normal, face_idx = mesh_obj.ray_cast(
                origin_local, dir_local, distance=RAY_MAX_DIST,
            )
            if result:
                distances.append((loc - origin_local).length)

    if len(distances) < 3:
        return None

    distances.sort()
    idx = min(int(len(distances) * 0.75), len(distances) - 1)
    return distances[idx]


def _raycast_sphere_radius(mesh_obj, armature, center_arm):
    """Cast rays outward from a center point in all directions to fit a sphere.

    Returns the 75th percentile distance to mesh surface.
    """
    if mesh_obj is None:
        return None

    mat_inv = mesh_obj.matrix_world.inverted()
    arm_mat = armature.matrix_world

    origin_local = mat_inv @ (arm_mat @ center_arm)

    distances = []
    n_phi = 12
    n_theta = 8
    for i in range(n_phi):
        phi = 2 * math.pi * i / n_phi
        for j in range(n_theta):
            theta = math.pi * (j + 0.5) / n_theta
            direction = Vector((
                math.sin(theta) * math.cos(phi),
                math.sin(theta) * math.sin(phi),
                math.cos(theta),
            ))
            dir_local = (mat_inv.to_3x3() @ (arm_mat.to_3x3() @ direction)).normalized()

            result, loc, normal, face_idx = mesh_obj.ray_cast(
                origin_local, dir_local, distance=RAY_MAX_DIST,
            )
            if result:
                distances.append((loc - origin_local).length)

    if len(distances) < 3:
        return None

    distances.sort()
    # Use 90th percentile for spheres to skip inner geometry hits (mouth, eyes)
    idx = min(int(len(distances) * 0.90), len(distances) - 1)
    return distances[idx]


def _raycast_horizontal_capsule(mesh_obj, armature, center_arm):
    """Fit a horizontal capsule (axis=X) at the given center point.

    Casts rays sideways to measure half-width, and radially in the YZ plane
    to measure cross-section radius.

    Returns (radius, half_width) or (None, None).
    """
    if mesh_obj is None:
        return None, None

    mat_inv = mesh_obj.matrix_world.inverted()
    arm_mat = armature.matrix_world
    origin_local = mat_inv @ (arm_mat @ center_arm)

    left_dir = (mat_inv.to_3x3() @ (arm_mat.to_3x3() @ Vector((1, 0, 0)))).normalized()
    right_dir = (mat_inv.to_3x3() @ (arm_mat.to_3x3() @ Vector((-1, 0, 0)))).normalized()

    r1, l1, _, _ = mesh_obj.ray_cast(origin_local, left_dir, distance=RAY_MAX_DIST)
    r2, l2, _, _ = mesh_obj.ray_cast(origin_local, right_dir, distance=RAY_MAX_DIST)

    if not (r1 and r2):
        return None, None

    half_width = max((l1 - origin_local).length, (l2 - origin_local).length)

    perp_y = Vector((0, 1, 0))
    perp_z = Vector((0, 0, 1))

    distances = []
    for i in range(RAY_SAMPLES):
        angle = 2 * math.pi * i / RAY_SAMPLES
        d = perp_y * math.cos(angle) + perp_z * math.sin(angle)
        dir_local = (mat_inv.to_3x3() @ (arm_mat.to_3x3() @ d)).normalized()
        result, loc, normal, face_idx = mesh_obj.ray_cast(
            origin_local, dir_local, distance=RAY_MAX_DIST,
        )
        if result:
            distances.append((loc - origin_local).length)

    if len(distances) < 3:
        return None, None

    distances.sort()
    idx = min(int(len(distances) * 0.75), len(distances) - 1)
    radius = distances[idx]

    return radius, half_width


def _find_bone(bones, bdef):
    """Find bone by trying primary name and all alternatives."""
    if bdef['bone'] in bones:
        return bones[bdef['bone']]
    for alt in bdef['bone_en']:
        if alt in bones:
            return bones[alt]
    return None


def _create_body_rb_mmd(root_obj, name, bone_name, location, rotation,
                         shape_type, size, collision_mask):
    """Create static body rigid body via mmd_tools."""
    Model = get_model_class()
    model = Model(root_obj)
    try:
        rb = model.createRigidBody(
            name=name,
            name_e=name,
            bone=bone_name,
            shape_type=shape_type,
            location=location,
            rotation=rotation,
            size=size,
            dynamics_type=MODE_STATIC,
            collision_group_number=GROUP_BODY,
            collision_group_mask=collision_mask,
            mass=BODY_MASS,
            friction=BODY_FRICTION,
            bounce=BODY_RESTITUTION,
            linear_damping=BODY_LINEAR_DAMPING,
            angular_damping=BODY_ANGULAR_DAMPING,
        )
        return rb
    except Exception:
        return None


def _create_body_rb_direct(armature, name, bone_name, location, rotation,
                            shape_type, size, collision_mask):
    """Fallback: create via direct Blender API."""
    mesh = bpy.data.meshes.new(name)
    rb_obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(rb_obj)

    rb_obj.location = location
    rb_obj.rotation_euler = rotation
    rb_obj.display_type = 'WIRE'
    rb_obj.show_in_front = True
    rb_obj.parent = armature
    rb_obj.parent_type = 'BONE'
    rb_obj.parent_bone = bone_name

    bpy.context.view_layer.objects.active = rb_obj
    rb_obj.select_set(True)
    bpy.ops.rigidbody.object_add(type='PASSIVE')

    rb = rb_obj.rigid_body
    shape_map = {SHAPE_SPHERE: 'SPHERE', SHAPE_CAPSULE: 'CAPSULE'}
    rb.collision_shape = shape_map.get(shape_type, 'CAPSULE')
    rb.mass = BODY_MASS
    rb.friction = BODY_FRICTION
    rb.restitution = BODY_RESTITUTION
    rb.linear_damping = BODY_LINEAR_DAMPING
    rb.angular_damping = BODY_ANGULAR_DAMPING
    rb.kinematic = True
    rb.collision_collections[GROUP_BODY] = True

    rb_obj.select_set(False)
    return rb_obj


def _bone_vec_to_euler(bone_vec):
    z = bone_vec.normalized()
    ref = Vector((0, 0, 1)) if abs(z.dot(Vector((0, 0, 1)))) < 0.9 else Vector((1, 0, 0))
    x = ref.cross(z).normalized()
    y = z.cross(x).normalized()
    rot_mat = Matrix((x, y, z)).transposed().to_3x3()
    return rot_mat.to_euler('YXZ')
