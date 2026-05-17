"""Bust physics presets."""

from .hair import PhysicsPreset
from ..utils.math_helpers import deg_to_rad


BUST_SMALL = PhysicsPreset(
    name="Bust (Small)",
    mass_root=0.8,
    mass_tip=0.3,
    linear_damping_root=0.95,
    linear_damping_tip=0.9,
    angular_damping_root=0.95,
    angular_damping_tip=0.9,
    friction=0.5,
    restitution=0.05,
    angle_limit_root=deg_to_rad(3),
    angle_limit_tip=deg_to_rad(10),
    radius_factor=0.6,
    spring_angular=10.0,
    collision_group=5,
)

BUST_LARGE = PhysicsPreset(
    name="Bust (Large)",
    mass_root=2.0,
    mass_tip=0.8,
    linear_damping_root=0.92,
    linear_damping_tip=0.85,
    angular_damping_root=0.92,
    angular_damping_tip=0.85,
    friction=0.5,
    restitution=0.05,
    angle_limit_root=deg_to_rad(5),
    angle_limit_tip=deg_to_rad(15),
    radius_factor=0.7,
    spring_angular=8.0,
    collision_group=5,
)
