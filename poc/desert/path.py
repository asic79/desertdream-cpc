"""The fly-by's camera path: (time s, x, z, height, yaw degrees, horizon line).
Modelled by eye on the original's 2:10-2:45 (recording time)."""
import math


def at(t, x, z, h, hor, tx, tz, off=0.0):
    """the camera at (x, z) looking at (tx, tz), turned off degrees"""
    return (t, x, z, h, math.degrees(math.atan2(tx - x, tz - z)) + off, hor)


HOLD = (4.6, 11.6)                               # the caption's seconds
KEYS = None  # ASSET REMOVED: the flight's path (Kefrens' Desert Dream; see MISSING.md)

FLY_KEYS = None  # ASSET REMOVED: the path behind the melon (Kefrens' Desert Dream; see MISSING.md)
