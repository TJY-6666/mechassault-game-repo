"""Author Uller actions as constrained targets, in glTF coordinates relative to Root."""

import itertools
import json
import sys
from dataclasses import dataclass, field
from math import pi, radians, sin
from pathlib import Path

import numpy as np

sys.path.insert(1, str(Path(__file__).resolve().parents[1] / "walk"))

import gait as g
from gait import (
    DIST,
    FPS,
    GROUND,
    PROFILE,
    SIDES,
    ease,
    glide,
    rx,
    ry,
    rz,
    solve_leg,
    world,
)

OUT = g.OUT.parent / "Motion"
LIB = json.loads((OUT / "motion.json").read_text())
PIVOT = world("Pelvis")
STEP = DIST / 2
# Foot placements of the exact seam of the previously released gait.
FRONT = DIST * 0.333
REAR = FRONT - STEP


def curve(t, *keys):
    for (a, v), (b, w) in itertools.pairwise(keys):
        if t <= b:
            return v + (w - v) * ease(t, a, b)
    return keys[-1][1]


def vec(x=0, y=0, z=0):
    return np.array([x, y, z], float)


def angles(yaw=0, roll=0, pitch=0):
    return ry(radians(yaw)) @ rz(radians(roll)) @ rx(radians(pitch))


def mix(a, b, p):
    return (1 - p) * np.asarray(a) + p * np.asarray(b)


def orientation(a, b, p):
    # Project blended axes back onto SO(3).
    u, _, v = np.linalg.svd(mix(a, b, p))
    return u @ v


def target(s, x=0, z=0, lift=0, pitch=0, heading=0):
    angle = radians(pitch)
    axis, height, roll = PROFILE[s]
    a = world("Ankle" + s)
    a[0] += x
    a[1] = GROUND + np.interp(angle, axis, height) + lift
    a[2] += z + np.interp(angle, axis, roll)
    return PIVOT + ry(heading) @ (a - PIVOT), ry(heading) @ rx(angle), lift, heading


@dataclass
class Pose:
    delta: np.ndarray = field(default_factory=vec)
    yaw: float = 0.0
    shift: np.ndarray = field(default_factory=vec)
    pelvis: np.ndarray = field(default_factory=angles)
    chest: np.ndarray = field(default_factory=angles)
    feet: dict = field(default_factory=lambda: {s: target(s) for s in SIDES})
    arms: dict = field(
        default_factory=lambda: {s: (radians(-5), radians(4), 0.006) for s in SIDES}
    )
    recoil: dict = field(default_factory=dict)

    def arm(self, s, shoulder, cradle, stroke=0.006):
        self.arms[s] = (radians(shoulder), radians(cradle), stroke)

    def leg(self, s):
        return solve_leg(s, self.shift, self.pelvis, *self.feet[s])

    def blend_walk(self, t, w):
        off, pelvis = g.body(t)
        self.shift = mix(self.shift, off, w)
        self.pelvis = orientation(self.pelvis, pelvis, w)
        self.chest = orientation(self.chest, g.chest(t), w)
        self.arms = {s: mix(self.arms[s], g.upper(t, s), w) for s in SIDES}


def power(p, name, u):
    if name == "Idle":
        phase = 2 * pi * u
        weight = sin(pi * u) ** 2
        scan = sin(phase) * weight
        p.shift = vec(0.005 * scan, -0.003 * weight)
        p.chest = angles(6 * scan, -0.25 * scan, 0.6 * weight)
        for s, k in zip(SIDES, [1, -1]):
            p.arm(
                s,
                -5 + (1.2 + k * 1.6) * scan,
                4 - 0.9 * weight,
                0.006 + 0.001 * k * scan,
            )
        return
    # Leg pressure builds before the arm cradles unlock. Reverse the order
    # when parking, settling onto the mechanical stops in two stages.
    boot = name == "Startup"
    u = u if boot else 1 - u
    settle = curve(u, (0, 1), (0.10, 1), (0.47, -0.16), (0.60, 0.11), (0.74, 0))
    p.shift = vec(0, -0.017 * settle, 0.004 * settle)
    p.chest = angles(-4 * sin(pi * u) ** 2, 0, 2.8 * (1 - glide(u, 0.22, 0.72)))
    for s, lag in zip(SIDES, [0.045, 0]):
        q = curve(u - lag, (0, 1), (0.29, 1), (0.72, -0.07), (0.84, 0.046), (0.94, 0))
        p.arm(
            s,
            -5 + 13 * q,
            4 + 7.7 * (1 - glide(u - lag, 0.52, 0.93)),
            0.006 - 0.005 * q,
        )


def forward(p, name, t):
    if name == "Walk Forward":
        p.delta[2] = STEP * t
        p.blend_walk(t, 1)
        p.feet = {s: (*g.foot(t, s), 0) for s in SIDES}
        return
    if name == "Accelerate":
        # Accelerate to the gait's constant velocity. The right foot stays
        # anchored at z=0 until the first left heel strike.
        b = t - 1.5
        ramp = -2 * REAR / STEP
        p.delta[2] = -REAR * max(0, 1 + b / ramp) ** 2
        p.shift = vec(
            -0.042 * glide(t, 0.1, 0.68),
            -0.012 * glide(t, 0, 0.43),
            0.006 * glide(t, 0, 0.55),
        )
        p.chest = angles(0, 1.4 * glide(t, 0.1, 0.7), 2.5 * glide(t, 0.08, 0.47))
        p.blend_walk(b, glide(t, 0.58, 1.40))
        p.shift[1] -= 0.005 * sin(pi * ease(t, 1.24, 1.5))
        heel = -4.2 * glide(t, 0.78, 1.36)
        lift = 0.022 * glide(t, 2 / 3, 1.07) * (1 - ease(t, 1.07, 1.5))
        lift += 0.007 * ease(t, 1.06, 1.2) * (1 - ease(t, 1.2, 1.5))
        p.feet[".L"] = target(
            ".L",
            0.005 * sin(pi * glide(t, 2 / 3, 1.5)),
            STEP * (0.56 * glide(t, 2 / 3, 1.5) + 0.44 * ease(t, 2 / 3, 1.5))
            - p.delta[2],
            lift,
            heel,
        )
        p.feet[".R"] = target(".R", z=-p.delta[2], pitch=3.6 * ease(t, 1.4, 1.7))
        return
    brake = name == "Heavy Stop"
    # The first foot is planted on the original stride. Only the catch step
    # changes length for a heavy stop, with a forward lurch on compression.
    stop = FRONT if brake else FRONT + 0.143
    if brake:
        # Match entry velocity and reach rest with zero velocity at the
        # exact end of the short braking window, with both soles planted.
        u = t / 1.3
        p.delta[2] = stop * ease(u, 0, 1) + 1.3 * STEP * u * (1 - u) ** 2
    else:
        ramp = 2 * (stop / STEP - 1)
        p.delta[2] = (
            STEP * t if t <= 1 else stop - 0.5 * STEP / ramp * max(0, ramp - t + 1) ** 2
        )
    if brake:
        load = curve(
            t,
            (0, 0),
            (0.21, 0.72),
            (0.45, -0.12),
            (0.73, 0.93),
            (0.92, -0.16),
            (1.11, 0.08),
            (1.3, 0),
        )
        p.shift = vec(
            0.036 * ease(t, 0, 0.31) * (1 - glide(t, 0.51, 1.18)),
            -0.016 * load,
            0.009 * load,
        )
        p.chest = angles(3 * load, -1.2 * load, 2.95 * load)
        for s in SIDES:
            p.arm(s, -5 + 10 * load, 4 - 6 * load, 0.006 - 0.005 * load)
        p.blend_walk(t, 1 - glide(t, 0.06, 0.49))
    else:
        load = curve(t, (0, 0), (1.1, 0.62), (1.4, 0), (1.78, 1), (2, 0))
        p.shift = vec(-0.042 * (1 - glide(t, 1.5, 2)), -0.008 * load, 0.005 * load)
        p.chest = angles(-1.6 * load, 1.1 * load, 1.45 * load)
        p.blend_walk(t, 1 - glide(t, 0.95, 1.7))
    q = ease(t, 0.2, 0.73 if brake else 1)
    a = 0.73 if brake else 1.0
    p.feet[".R"] = target(
        ".R",
        z=REAR + (stop - REAR) * (0.3 * q + 0.7 * glide(t, 0.2, a)) - p.delta[2],
        lift=(0.016 if brake else 0.03)
        * glide(t, 0.2, 0.1 + a / 2)
        * (1 - ease(t, 0.1 + a / 2, a)),
        pitch=3.6 * ease(t, -0.1, 0.2)
        - 7.8 * glide(t, 0.27 if brake else 0.21, a)
        + 4.2 * ease(t, a, a + 0.1),
    )
    last = 1.0 if brake else glide(t, 1.16, 1.74)
    p.feet[".L"] = target(
        ".L",
        z=FRONT + (stop - FRONT) * last - p.delta[2],
        lift=0.022 * sin(last * pi),
        pitch=-4.2 * (1 - ease(t, 0, 0.1))
        + (0 if brake else 4.0 * (ease(t, 0.88, 1.19) - glide(t, 1.29, 1.57))),
    )


def change_heading(p, name, u):
    # Two distinct swing windows. Keep the support foot in world space and
    # transform it back to the root as the hips translate and turn.
    back = name == "Walk Backward"
    side = name.startswith("Strafe")
    sign = 1 if name.endswith("Left") else -1
    distance = vec(0.084 * sign if side else 0, 0, -0.105 if back else 0)
    turn = 0 if side or back else radians(24 * sign)
    progression = 0.45 * glide(u, 0.08, 0.88) + 0.55 * glide(u, 0.17, 0.79)
    p.yaw = turn * progression
    p.delta = distance * progression
    shift = curve(u, (0, 0), (0.19, -1), (0.31, -0.93), (0.62, 1), (0.75, 0.96), (1, 0))
    impact = curve(
        u,
        (0, 0),
        (0.10, 0.59),
        (0.28, -0.18),
        (0.49, 1),
        (0.68, -0.24),
        (0.88, 0.84),
        (1, 0),
    )
    lean = sin(pi * u) ** 2
    p.shift = vec(sign * 0.038 * shift, -0.010 * impact, 0.004 * lean)
    if side:
        # During a wide stance keep the hip over the midpoint of both feet.
        # Redistribute toward the loaded side as the boot spacing narrows.
        lead = glide(u, 0.115, 0.46)
        trail = glide(u, 0.535, 0.86)
        half_span = 0.5 * (lead - trail)
        weight = 0.034 - 0.056 * half_span
        p.shift[0] = (
            distance[0] * (0.5 * (lead + trail) - progression) + sign * weight * shift
        )
    p.pelvis = angles(-9 * lean if back else sign * shift * 1.4, -sign * 1.1 * shift, 0)
    p.chest = angles(
        sign * ((-4 if side else 10) * lean + 3 * shift),
        -sign * 1.55 * shift,
        1.75 * impact,
    )
    for s, k in zip(SIDES, [1, -1]):
        start, end = (0.115, 0.46) if k == sign else (0.535, 0.86)
        f = glide(u, start, end)
        mid = 0.5 * (start + end)
        lift = (
            (0.024 if back or side else 0.029)
            * glide(u, start, mid)
            * (1 - ease(u, mid, end))
        )
        yaw = turn * f - p.yaw
        pitch = (1.5 if back else -1) * sin(pi * f)
        if turn and k != sign:
            pitch += 1.95 * (ease(u, 0.43, 0.55) - ease(u, 0.6, 0.74))
        a, shoe, _, _ = target(s, lift=lift, pitch=pitch, heading=yaw)
        a += ry(-p.yaw) @ (f * distance - p.delta)
        p.feet[s] = (a, shoe, lift, yaw)
        p.arm(
            s,
            -5 + 6 * k * sign * shift + 1.5 * impact,
            4 - 4 * k * sign * shift - 1.4 * impact,
        )


def torso(p, name, t, u):
    if name == "Aim":
        yaw = curve(
            u,
            (0, 0),
            (0.23, 27),
            (0.33, 24),
            (0.39, 24),
            (0.68, -26),
            (0.76, -24),
            (1, 0),
        )
        rise = curve(u, (0, 0), (0.26, 1), (0.42, 0.82), (0.73, 0.48), (1, 0))
        p.chest = angles(yaw, 0, -2 * rise)
        p.shift = vec(-0.00043 * yaw, -0.008 * rise)
        for s, k in zip(SIDES, [1, -1]):
            p.arm(s, -5 - 11 * rise + 0.12 * k * yaw, 4 - 6 * rise - 0.065 * k * yaw)
    elif name == "Recoil":
        load = glide(u, 0, 0.145) * (1 - glide(u, 0.75, 1))
        shock = 0
        for s, start in [(".R", 0.33), (".L", 0.90)]:
            d = t - start
            pulse = curve(d, (0, 0), (0.066, 1), (0.18, 0.24), (0.36, 0))
            shock += curve(d, (0, 0), (0.12, 1), (0.27, -0.35), (0.48, 0))
            k = 1 if s == ".L" else -1
            p.arm(
                s,
                -5 - 8 * load - 5 * pulse,
                4 - 2 * load + 2 * pulse,
                0.006 - 0.005 * pulse,
            )
            p.recoil["Lower" + s] = (0.012 if k == -1 else 0.0046) * pulse
            p.recoil["Upper" + s] = 0.004 * curve(d, (0.09, 0), (0.155, 1), (0.34, 0))
        p.shift = vec(0, -0.005 * load - 0.004 * shock, -0.009 * shock)
        p.chest = angles(5 * load - 3 * shock, 0, -load - 1.8 * shock)
    else:
        shock = curve(
            t, (0.17, 0), (0.30, 1), (0.53, -0.36), (0.78, 0.19), (1, -0.06), (1.36, 0)
        )
        load = curve(t, (0.21, 0), (0.39, 1), (0.66, -0.14), (0.89, 0.29), (1.43, 0))
        p.shift = vec(-0.023 * shock, -0.016 * load, -0.010 * shock)
        p.chest = angles(-16 * shock, 3.4 * shock, -2.95 * shock)
        p.pelvis = angles(-4 * load, 1.8 * load, 0)
        for s, k in zip(SIDES, [1, -1]):
            p.arm(
                s,
                -5 - (7 + 6 * k) * shock,
                4 + (3 + 3 * k) * load,
                0.006 - 0.004 * load,
            )


def jump(p, name, u):
    if name == "Jump Takeoff":
        load = curve(u, (0, 0), (0.25, 0.26), (0.68, 1), (0.78, 0.94), (1, -0.36))
        brace = glide(u, 0, 0.8)
        tuck = 0
    elif name == "Airborne":
        p.delta[1] = 0.24 * 4 * u * (1 - u)
        tuck = glide(u, 0, 0.37) * (1 - glide(u, 0.58, 1))
        load = -0.36 + 0.28 * tuck
        brace = 1 + 0.32 * tuck
    else:
        load = curve(
            u,
            (0, -0.36),
            (0.106, 1.1),
            (0.265, -0.08),
            (0.423, 0.34),
            (0.63, -0.04),
            (0.80, 0.09),
            (1, 0),
        )
        brace = 1 - glide(u, 0.19, 0.83)
        tuck = 0
    p.shift = vec(0, -0.019 * load, 0.005 * load)
    p.chest = angles(0, -1.2 * tuck, 2.6 * load)
    for s, k in zip(SIDES, [1, -1]):
        p.arm(
            s,
            -5 - 8 * brace + 7 * load + 3 * k * tuck,
            4 + 4 * brace - 5 * load,
            0.006 - 0.004 * load,
        )
        p.feet[s] = target(
            s, z=k * 0.018 * tuck, lift=(0.018 + k * 0.001) * tuck, pitch=-1.5 * tuck
        )


def evaluate(clip, i):
    name = clip["name"]
    t = i / FPS
    u = i / clip["frames"]
    p = Pose()
    if name in ["Idle", "Startup", "Shutdown"]:
        power(p, name, u)
    elif name in ["Walk Forward", "Accelerate", "Decelerate", "Heavy Stop"]:
        forward(p, name, t)
    elif name in ["Aim", "Recoil", "Hit Reaction"]:
        torso(p, name, t, u)
    elif name in ["Jump Takeoff", "Airborne", "Heavy Landing"]:
        jump(p, name, u)
    elif name.startswith(("Turn ", "Strafe ", "Walk Back")):
        change_heading(p, name, u)
    else:
        raise KeyError(name)
    return p
