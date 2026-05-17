"""Cloth physics presets."""

from .hair import PhysicsPreset
from ..utils.math_helpers import deg_to_rad


COTTON = PhysicsPreset(
    name="Cotton",
    mass_root=1.0,
    mass_tip=0.3,
    linear_damping_root=0.8,
    linear_damping_tip=0.6,
    angular_damping_root=0.8,
    angular_damping_tip=0.6,
    friction=0.5,
    restitution=0.0,
    angle_limit_root=deg_to_rad(5),
    angle_limit_tip=deg_to_rad(35),
    radius_factor=0.4,
    spring_angular=8.0,
    collision_group=3,
)

SILK = PhysicsPreset(
    name="Silk",
    mass_root=0.5,
    mass_tip=0.1,
    linear_damping_root=0.7,
    linear_damping_tip=0.5,
    angular_damping_root=0.7,
    angular_damping_tip=0.5,
    friction=0.2,
    restitution=0.0,
    angle_limit_root=deg_to_rad(8),
    angle_limit_tip=deg_to_rad(40),
    radius_factor=0.35,
    spring_angular=5.0,
    collision_group=3,
)

DENIM = PhysicsPreset(
    name="Denim",
    mass_root=2.0,
    mass_tip=0.8,
    linear_damping_root=0.9,
    linear_damping_tip=0.8,
    angular_damping_root=0.9,
    angular_damping_tip=0.8,
    friction=0.7,
    restitution=0.0,
    angle_limit_root=deg_to_rad(3),
    angle_limit_tip=deg_to_rad(20),
    radius_factor=0.45,
    spring_angular=12.0,
    collision_group=3,
)

LEATHER = PhysicsPreset(
    name="Leather",
    mass_root=2.5,
    mass_tip=1.0,
    linear_damping_root=0.92,
    linear_damping_tip=0.85,
    angular_damping_root=0.92,
    angular_damping_tip=0.85,
    friction=0.8,
    restitution=0.05,
    angle_limit_root=deg_to_rad(2),
    angle_limit_tip=deg_to_rad(15),
    radius_factor=0.5,
    spring_angular=15.0,
    collision_group=3,
)
