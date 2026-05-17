"""Hair physics presets."""

from dataclasses import dataclass
from ..utils.math_helpers import deg_to_rad


@dataclass(frozen=True)
class PhysicsPreset:
    name: str
    mass_root: float
    mass_tip: float
    linear_damping_root: float
    linear_damping_tip: float
    angular_damping_root: float
    angular_damping_tip: float
    friction: float
    restitution: float
    angle_limit_root: float  # radians
    angle_limit_tip: float   # radians
    radius_factor: float
    spring_angular: float
    collision_group: int


LONG_HAIR = PhysicsPreset(
    name="Long Hair",
    mass_root=0.05,
    mass_tip=0.01,
    linear_damping_root=0.97,
    linear_damping_tip=0.95,
    angular_damping_root=0.97,
    angular_damping_tip=0.95,
    friction=0.2,
    restitution=0.0,
    angle_limit_root=deg_to_rad(5),
    angle_limit_tip=deg_to_rad(25),
    radius_factor=0.3,
    spring_angular=2.0,
    collision_group=1,
)

SHORT_HAIR = PhysicsPreset(
    name="Short Hair",
    mass_root=0.03,
    mass_tip=0.01,
    linear_damping_root=0.99,
    linear_damping_tip=0.97,
    angular_damping_root=0.99,
    angular_damping_tip=0.97,
    friction=0.3,
    restitution=0.0,
    angle_limit_root=deg_to_rad(3),
    angle_limit_tip=deg_to_rad(15),
    radius_factor=0.35,
    spring_angular=4.0,
    collision_group=1,
)

AHOGE = PhysicsPreset(
    name="Ahoge",
    mass_root=0.02,
    mass_tip=0.005,
    linear_damping_root=0.9,
    linear_damping_tip=0.85,
    angular_damping_root=0.9,
    angular_damping_tip=0.85,
    friction=0.1,
    restitution=0.1,
    angle_limit_root=deg_to_rad(10),
    angle_limit_tip=deg_to_rad(40),
    radius_factor=0.25,
    spring_angular=1.5,
    collision_group=1,
)
