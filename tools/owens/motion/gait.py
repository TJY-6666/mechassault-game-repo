"""Ground-space gait curves. glTF units, +Y up, +Z forward, +X pilot left."""

import itertools
from math import acos, atan2, cos, pi, radians, sin, sqrt

import numpy as np
from profile_owens import DIST, GROUND, SIDES, mesh, world
from profile_owens import PROFILE as CHASSIS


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
    # Preserve narrow switches between heel and claw support on leveled feet.
    steps = (CHASSIS or {}).get("soleSteps", 2050)
    angles = np.linspace(-0.20, 0.21, steps + 1)
    profiles = {}
    for s in SIDES:
        v = mesh["Foot" + s] - world("Ankle" + s)
        v = np.unique(v[v[:, 1] < v[:, 1].min() + 0.025, 1:], axis=0)
        h = np.concatenate(
            [
                np.max(
                    np.outer(np.sin(a), v[:, 1]) - np.outer(np.cos(a), v[:, 0]), axis=1
                )
                for a in np.array_split(angles, max(1, steps // 512))
            ]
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
    x = 0.050 * sin(w - 0.25) - 0.0034 * sin(3 * w - 0.49)
    offset = np.array([x, y, z])
    orient = ry(radians(-7.5 * cos(w + 0.016))) @ rz(radians(-1.2 * sin(w + 0.28)))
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
    lift = 0.039 * glide(p, 1.2, 1.61) * (1 - ease(p, 1.61, 2))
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


def splayed(h, k0, a0, h0, a, heading, shoe, lift):
    """Keep actual, laterally offset hip, knee and ankle centres on wide stances.

    Transport the rest bend plane with the shaft between hip and ankle. The
    chain can roll with weight transfer without straightening out its side bend.
    """

    def frame(v):
        x, y, z = v
        tilt = atan2(x, -y)
        return rz(tilt) @ rx(atan2(-z, np.hypot(x, y))), tilt

    def unit(v):
        return v / np.linalg.norm(v)

    first, second = k0 - h0, a0 - k0
    upper, lower = np.linalg.norm(first), np.linalg.norm(second)
    r = np.linalg.norm(a - h)
    assert abs(upper - lower) < r < upper + lower
    rest, tilt0 = frame(a0 - h0)
    target, tilt = frame(ry(-heading) @ (a - h))
    d = unit(a0 - h0)
    n = unit(np.cross(d, first))
    axes = np.column_stack((d, np.cross(n, d), n))
    world_axes = ry(heading) @ target @ rest.T @ axes

    def initial(v):
        return atan2(v @ axes[:, 1], v @ d)

    u = acos((upper**2 + r * r - lower**2) / (2 * upper * r)) - initial(first)
    v = -acos((lower**2 + r * r - upper**2) / (2 * lower * r)) - initial(second)
    thigh = world_axes @ rz(u) @ axes.T
    shin = world_axes @ rz(v) @ axes.T
    k = h + thigh @ first
    assert np.linalg.norm(k + shin @ second - a) < 1e-8
    angle = atan2(-shoe[1, 2], shoe[1, 1])
    return (
        h,
        thigh,
        k,
        shin,
        a,
        shoe,
        lift,
        np.degrees([u, v - u, angle - v, tilt - tilt0]),
    )


def solve_leg(s, offset, body_rot, a, shoe, lift, heading=0):
    """Solve one 2-link leg, including hip roll and the planted foot's heading."""
    H, K, A = [world(k + s) for k in ["Thigh", "Shin", "Ankle"]]
    root = world("Pelvis")
    h = root + offset + body_rot @ (H - root)
    if (CHASSIS or {}).get("forwardKnee") or np.ptp([H[0], K[0], A[0]]) > 1e-7:
        return splayed(h, K, A, H, a, heading, shoe, lift)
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
        ry(radians(3.4 * cos(w - 0.285)))
        @ rz(radians(-1.65 * sin(w - 0.23)))
        @ rx(radians(1.3 + pitch))
    )
