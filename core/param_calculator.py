"""Parameter calculation engine using Bezier interpolation."""

from ..utils.math_helpers import bezier_interp


def calc_mass(preset, depth_ratio, multiplier=1.0):
    value = bezier_interp(preset.mass_root, preset.mass_tip, depth_ratio)
    return max(0.001, value * multiplier)


def calc_linear_damping(preset, depth_ratio):
    return bezier_interp(preset.linear_damping_root, preset.linear_damping_tip, depth_ratio)


def calc_angular_damping(preset, depth_ratio):
    return bezier_interp(preset.angular_damping_root, preset.angular_damping_tip, depth_ratio)


def calc_angle_limit(preset, depth_ratio, multiplier=1.0):
    value = bezier_interp(preset.angle_limit_root, preset.angle_limit_tip, depth_ratio)
    return value * multiplier


def calc_capsule_radius(bone_length, preset, depth_ratio):
    root_radius = bone_length * preset.radius_factor
    tip_radius = bone_length * preset.radius_factor * 0.5
    return bezier_interp(root_radius, tip_radius, depth_ratio)


def calc_capsule_height(bone_length):
    return bone_length * 0.8
