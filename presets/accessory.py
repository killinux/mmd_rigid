"""Accessory physics preset."""

from .hair import PhysicsPreset
from ..utils.math_helpers import deg_to_rad


ACCESSORY = PhysicsPreset(
    name="Accessory",
    mass_root=0.3,
    mass_tip=0.05,
    linear_damping_root=0.85,
    linear_damping_tip=0.7,
    angular_damping_root=0.85,
    angular_damping_tip=0.7,
    friction=0.3,
    restitution=0.0,
    angle_limit_root=deg_to_rad(10),
    angle_limit_tip=deg_to_rad(30),
    radius_factor=0.35,
    spring_angular=5.0,
    collision_group=6,
)
