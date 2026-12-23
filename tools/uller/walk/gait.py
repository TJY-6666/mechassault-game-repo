"""Ground-space gait curves. glTF units, +Y up, +Z forward, +X pilot left."""

import itertools
import sys
from math import acos, atan2, cos, pi, radians, sin, sqrt
from pathlib import Path

import numpy as np

sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "rig"))

from parts import OUT as RIG
from parts import SIDES, world
from source import open_glb

OUT = RIG.parent / "Walk"
CACHE = OUT.parents[2] / "tmp/uller-walk-data"
CACHE.mkdir(exist_ok=True, parents=True)
FPS = 30
PERIOD = 2
FRAMES = FPS * PERIOD
DIST = 0.348
GROUND = -0.501


def rx(a):
    c, s = cos(a), sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = cos(a), sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = cos(a), sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def ease(t, a, b):
    t = min(1, max(0, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def glide(t, a, b):
    t = min(1, max(0, (t - a) / (b - a)))
    return t**3 * (10 + t * (-15 + t * 6))


def wave(t, keys):
    # Periodic Hermite curve, slopes in model units/second.
    t = t % 1
    for (a, y, da), (b, z, db) in itertools.pairwise(keys):
        if t <= b:
            u = (t - a) / (b - a)
            return (
                y
                + (z - y) * u * u * (3 - 2 * u)
                + u * (1 - u) * (b - a) * ((1 - u) * da - u * db)
            )
    raise ValueError(t)


def sole_profile():
    # Use the true lower envelope, including the slightly beveled front and heel.
    doc, _, read = open_glb(RIG / "Uller-Rig-LOD0.glb")
    a = doc["meshes"][0]["primitives"][0]["attributes"]
    joints = read(a["JOINTS_0"])[:, 0]
    pos = read(a["POSITION"])
    angles = np.linspace(-0.20, 0.21, 2051)
    profiles = {}
    for s in SIDES:
        i = next(i for i, n in enumerate(doc["nodes"]) if n["name"] == "Foot" + s)
        v = pos[joints == i] - world("Ankle" + s)
        v = np.unique(v[v[:, 1] < v[:, 1].min() + 0.025, 1:], axis=0)
        h = np.max(
            np.outer(np.sin(angles), v[:, 1]) - np.outer(np.cos(angles), v[:, 0]),
            axis=1,
        )
        # Pure rolling requires dz/d(angle) = ankle height above contact.
        travel = np.r_[0, np.cumsum((h[1:] + h[:-1]) * (angles[1] - angles[0]) * 0.5)]
        travel -= np.interp(0, angles, travel)
        profiles[s] = angles, h, travel
    return profiles


PROFILE = sole_profile()


def body(t):
    w = t * pi
    y = wave(
        t,
        [
            (0, 0.000, -0.056),
            (0.127, -0.010, 0),
            (0.25, -0.005, 0.03),
            (0.42, -0.002, 0.04),
            (0.665, 0.008, 0),
            (0.81, 0.006, -0.024),
            (1, 0.000, -0.056),
        ],
    )
    z = wave(
        t,
        [
            (0, 0, -0.01),
            (0.17, -0.005, 0),
            (0.52, 0, 0.022),
            (0.79, 0.004, 0),
            (1, 0, -0.01),
        ],
    )
    x = 0.044 * sin(w - 0.25) - 0.0034 * sin(3 * w - 0.49)
    offset = np.array([x, y, z])
    orient = ry(radians(-9.8 * cos(w + 0.016))) @ rz(radians(-1.2 * sin(w + 0.28)))
    return offset, orient


def foot(t, s):
    p = (t + (s == ".R")) % 2
    sign = 1 if s == ".L" else -1
    swing = 0.68 * glide(p, 1.2, 1.996) + 0.32 * ease(p, 1.2, 1.98)
    deg = (
        -4.2 * (1 - ease(p, 0, 0.1))
        + 3.6 * ease(p, 0.9, 1.2)
        + 0.2 * ease(p, 1.2, 1.27)
        - 9.55 * glide(p, 1.23, 1.84)
        + 1.55 * ease(p, 1.84, 2)
    )
    angle = radians(deg)
    lift = 0.032 * glide(p, 1.2, 1.61) * (1 - ease(p, 1.61, 2))
    lateral = 0.007 * sign * ease(p, 1.2, 1.55) * (1 - ease(p, 1.64, 2))
    axis, h, roll = PROFILE[s]
    ankle = world("Ankle" + s)
    target = ankle.copy()
    target[0] += lateral
    target[1] = GROUND + np.interp(angle, axis, h) + lift
    target[2] += DIST * (0.333 - p * 0.5 + swing) + np.interp(angle, axis, roll)
    return target, rx(angle), lift


def leg(t, s):
    return solve_leg(s, *body(t), *foot(t, s))


def solve_leg(s, offset, body_rot, a, shoe, lift, heading=0):
    """Solve one 2-link leg, including hip roll and the planted foot's heading."""
    H, K, A = [world(k + s) for k in ["Thigh", "Shin", "Ankle"]]
    H[0] = K[0]
    root = world("Pelvis")
    h = root + offset + body_rot @ (H - root)
    # Align the rigid knee plane with both end points before solving sagittal angles.
    d = a - h
    local = ry(-heading) @ d
    tilt = atan2(local[0], -local[1])
    plane = ry(heading) @ rz(tilt)
    _, y, z = plane.T @ d
    r = sqrt(y * y + z * z)
    thigh_len = np.linalg.norm(K - H)
    shin_len = np.linalg.norm(A - K)
    assert abs(thigh_len - shin_len) < r < thigh_len + shin_len

    def direction(v):
        return atan2(-v[2], -v[1])

    u = (
        atan2(-z, -y)
        + acos((thigh_len**2 + r * r - shin_len**2) / (2 * thigh_len * r))
        - direction(K - H)
    )
    thigh = plane @ rx(u)
    k = h + thigh @ (K - H)
    v = direction(plane.T @ (a - k)) - direction(A - K)
    shin = plane @ rx(v)
    assert np.linalg.norm(k + shin @ (A - K) - a) < 1.0e-8
    angle = atan2(-shoe[1, 2], shoe[1, 1])
    return h, thigh, k, shin, a, shoe, lift, np.degrees([u, v - u, angle - v, tilt])


def upper(t, s):
    sign = 1 if s == ".L" else -1
    w = t * pi
    # Shoulder trails the counter-turn, weapon cradle damps the pitching motion.
    impact = wave(
        t,
        [
            (0, 0, 0),
            (0.13, 1.0, 0),
            (0.33, -0.34, 0),
            (0.53, 0.16, 0),
            (0.84, -0.08, 0),
            (1, 0, 0),
        ],
    )
    shoulder = -4.8 + 10.6 * sign * cos(w - 0.29) + 1.65 * impact
    cradle = 3.6 - 8.1 * sign * cos(w - 0.45) - 1.8 * impact
    stroke = 0.006 - 0.004 * impact + 0.002 * sign * sin(w - 0.54)
    return radians(shoulder), radians(cradle), stroke


def chest(t):
    w = t * pi
    pitch = wave(
        t,
        [
            (0, 0, 1.0),
            (0.18, 1.4, 0),
            (0.39, -0.53, 0),
            (0.60, -0.26, 0),
            (0.82, -0.54, 0),
            (1, 0, 1.0),
        ],
    )
    return (
        ry(radians(4.6 * cos(w - 0.285)))
        @ rz(radians(-1.65 * sin(w - 0.23)))
        @ rx(radians(1.3 + pitch))
    )
