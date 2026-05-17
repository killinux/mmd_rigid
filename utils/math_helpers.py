"""Math utilities - Bezier interpolation and vector helpers."""

import math


def bezier_interp(start, end, t, control_bias=0.5):
    """Cubic bezier interpolation from start to end.

    control_bias < 0.5: faster transition near start (stiff root)
    control_bias > 0.5: faster transition near end (loose tip)
    control_bias = 0.5: symmetric (similar to linear but smoother)
    """
    t = max(0.0, min(1.0, t))
    p0 = start
    p3 = end
    p1 = start + (end - start) * control_bias * 0.5
    p2 = start + (end - start) * (1.0 - (1.0 - control_bias) * 0.5)

    inv_t = 1.0 - t
    return (inv_t ** 3 * p0 +
            3 * inv_t ** 2 * t * p1 +
            3 * inv_t * t ** 2 * p2 +
            t ** 3 * p3)


def lerp(start, end, t):
    """Simple linear interpolation."""
    return start + (end - start) * max(0.0, min(1.0, t))


def deg_to_rad(degrees):
    return degrees * math.pi / 180.0


def rad_to_deg(radians):
    return radians * 180.0 / math.pi
