"""Author Owens actions as constrained targets, in glTF coordinates relative to Root."""

import itertools
import json
from dataclasses import dataclass, field
from math import pi, radians, sin

import gait as g
import numpy as np
from gait import (
    DIST,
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
from profile_owens import FPS, GAUSS_FRAME, JUMP, MODEL, OUT

LIB = json.loads((OUT / "motion.json").read_text())
LENGTHS = {clip["name"]: clip["frames"] for clip in LIB["clips"]}
FRAME_COUNT = sum(LENGTHS[k] for k in LIB["playlist"])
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
    recoil: float = 0.0
    tower: float = 0.0
    shift: np.ndarray = field(default_factory=vec)
    pelvis: np.ndarray = field(default_factory=angles)
    chest: np.ndarray = field(default_factory=angles)
    feet: dict = field(default_factory=lambda: {s: target(s) for s in SIDES})
    arms: dict = field(
        default_factory=lambda: {s: (radians(-5), radians(4), 0.006) for s in SIDES}
    )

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
    if name in ("Walk Forward", "Walk In Place"):
        p.delta[2] = STEP * t if name == "Walk Forward" else 0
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
    # Keep the deceleration ramp inside the second half of this two-second clip.
    # The older 0.143 follow step overran the last frame on short-stride legs.
    stop = FRONT if brake else FRONT + min(0.143, 0.81 * STEP)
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
    distance = vec(0.116 * sign if side else 0, 0, -0.145 if back else 0)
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
        if MODEL in {"Catapult", "Bowman"}:
            # Full-length chin mounts sweep close to the inner thigh at full yaw.
            yaw *= 0.64
            # Share the traverse with the hips so the chin clears the front skirt.
            p.pelvis = angles(0.40 * yaw)
        rise = curve(u, (0, 0), (0.26, 1), (0.42, 0.82), (0.73, 0.48), (1, 0))
        p.chest = angles(yaw, 0, -2 * rise)
        p.shift = vec(-0.00043 * yaw, -0.008 * rise)
        for s, k in zip(SIDES, [1, -1]):
            p.arm(s, -5 - 11 * rise + 0.12 * k * yaw, 4 - 6 * rise - 0.065 * k * yaw)
    elif name == "Recoil" and MODEL in {"Thor", "Summoner", "Ragnarok", "Ymir"}:
        # Shoulder elevation is independent of the two forearm trunnions.
        frame = t * FPS
        brace = glide(frame, 0, 11) * (1 - glide(frame, 35, 53))
        p.tower = radians(
            -8.5 * curve(frame, (0, 0), (12, 0.58), (23, 1), (30, 0.87), (48, 0))
        )
        p.shift = vec(-0.003 * brace, -0.008 * brace, -0.003 * brace)
        p.pelvis = angles(0, 0.32 * brace, 0.6 * brace)
        p.chest = angles(-1.1 * brace, 0.49 * brace, -0.85 * brace)
        for side, peak in [(".R", 14), (".L", 32)]:
            track = curve(
                frame - peak, (-13, 0), (-6, 0.43), (0, 1), (5, 0.82), (18, 0)
            )
            p.arm(side, -5 - 5 * track, 4 - 7 * track)
    elif name == "Recoil" and MODEL in {"Catapult", "Bowman"}:
        # The large racks slew to elevation one at a time. The hull settles later.
        frame = t * FPS
        brace = glide(frame, 0, 9) * (1 - glide(frame, 37, 52))
        roll = load = 0.0
        for side, start, sign in [(".R", 10, -1), (".L", 27, 1)]:
            d = frame - start
            tip = curve(d, (-10, 0), (-2, 0.78), (2, 1), (8, 0.69), (19, 0))
            kick = curve(d, (0, 0), (4, 1), (11, -0.17), (20, 0))
            p.arm(side, -5 - 13 * tip - 2 * brace, 4 - 2 * tip)
            roll += sign * (tip - 0.35 * kick)
            load += kick
        p.shift = vec(0.0037 * roll, -0.009 * brace - 0.002 * load, -0.005 * load)
        p.pelvis = angles(0, -0.37 * roll, 0.42 * brace)
        p.chest = angles(-2.1 * roll, 0.58 * roll, -1.5 * load)
    elif name == "Recoil" and MODEL in {"Vulture", "Mad Dog", "Mad Cat", "Timber Wolf", "Atlas", "Prometheus"}:
        # The heavy shoulder boxes stay with the upper hull. The arm pods
        # acquire in succession, with the waist following the lateral load.
        frame = t * FPS
        brace = glide(frame, 0, 9) * (1 - glide(frame, 36, 52))
        sway = 0.0
        settle = 0.0
        # The lighter single barrels of Mad Dog traverse in quicker succession.
        second = 22 if MODEL == "Mad Dog" else 27
        for side, start, sign in [(".R", 10, -1), (".L", second, 1)]:
            d = frame - start
            elevate = curve(
                d, (-9, 0), (-1, 0.87), (2, 1), (6, 0.71), (11, 0.29), (16, 0)
            )
            reaction = curve(d, (0, 0), (4, 1), (10, -0.14), (17, 0))
            p.arm(
                side, -5 - 2.8 * brace - 5.4 * elevate, 4 - 1.2 * brace - 1.7 * elevate
            )
            sway += sign * elevate
            settle += reaction
        p.shift = vec(0.006 * sway, -0.007 * brace - 0.0025 * settle, -0.004 * settle)
        p.pelvis = angles(sway, -0.6 * sway, 0.55 * brace)
        p.chest = angles(-3.5 * sway, 0.4 * sway, -0.95 * settle)
    elif name == "Recoil" and MODEL == "Belial":
        # Brief settling into aim, then a simultaneous impulse with no PPC charge.
        # Damping at the waist is slower than the return of the two sliding barrels.
        aim = glide(t, 0, 0.37) * (1 - glide(t, 1.05, 1.71))
        d = t - 20 / FPS
        p.recoil = curve(d, (0, 0), (1 / FPS, 1), (0.09, 0.83), (0.17, 0.38), (0.28, 0))
        kick = curve(d, (0, 0), (2 / FPS, 1), (0.16, 0.43), (0.32, -0.13), (0.51, 0))
        rock = curve(d, (0, 0), (0.13, 1), (0.36, -0.23), (0.59, 0.075), (0.89, 0))
        p.shift = vec(0, -0.006 * aim - 0.009 * rock, 0.002 * aim - 0.017 * rock)
        p.pelvis = angles(0, 0, -1.2 * rock)
        p.chest = angles(0, 0, 0.85 * aim - 3.5 * rock)
        for side in SIDES:
            p.arm(side, -5 - 6.4 * aim - 6.5 * kick, 4 - 1.6 * aim + 1.7 * kick)
    elif name == "Recoil" and MODEL == "Uziel":
        # Both outrigger tips glow in the guide's mission four shots. Brace
        # before the single discharge and damp the chassis after the arm kick.
        charge = glide(t, 0, 0.58) * (1 - glide(t, 0.72, 1.47))
        d = t - 20 / FPS
        kick = curve(d, (0, 0), (0.067, 1), (0.2, 0.31), (0.37, -0.09), (0.56, 0))
        rock = curve(d, (0, 0), (0.15, 1), (0.4, -0.21), (0.71, 0.045), (0.94, 0))
        p.shift = vec(0, -0.008 * charge - 0.006 * rock, 0.003 * charge - 0.013 * rock)
        p.pelvis = angles(0, 0, -0.8 * rock)
        p.chest = angles(0, 0, 0.94 * charge - 2.8 * rock)
        for side in SIDES:
            p.arm(
                side,
                -5 - 8 * charge - 5.1 * kick,
                4 - 2.6 * charge + 1.72 * kick,
                0.006 - 0.003 * kick,
            )
    elif name == "Recoil" and MODEL == "Puma":
        # Mission two, 12:11.167 to 12:11.600. Charge on pilot right,
        # react with both hips. Never choose between the two obscured bores.
        charge = glide(t, 0, 0.59) * (1 - glide(t, 0.75, 1.55))
        d = t - 20 / FPS
        release = curve(d, (0, 0), (0.065, 1), (0.17, 0.37), (0.37, 0))
        rock = curve(d, (0, 0), (0.12, 1), (0.31, -0.19), (0.62, 0.055), (0.82, 0))
        p.shift = vec(0.006 * charge, -0.007 * charge - 0.005 * rock, -0.010 * rock)
        p.pelvis = angles(-0.85 * rock, 0.58 * charge, -0.9 * rock)
        p.chest = angles(
            -2.8 * charge - 1.6 * rock, 0.96 * charge, -0.41 * charge - 2.15 * rock
        )
        p.arm(
            ".R",
            -5 - 9 * charge - 4.2 * release,
            4 - 2.0 * charge + 1.95 * release,
            0.006 - 0.0032 * release,
        )
        p.arm(".L", -5 - 2.5 * charge + 1.4 * rock, 4 + 0.65 * charge, 0.006)
    elif name == "Recoil" and MODEL == "Hackman":
        # The guide confirms one Gauss Rifle, but not its muzzle. React through
        # the turntable and both suspension chains without inventing a side.
        brace = glide(t, 0, 0.34) * (1 - glide(t, 1.05, 1.76))
        d = t - GAUSS_FRAME / FPS
        kick = curve(d, (0, 0), (0.067, 1), (0.19, 0.48), (0.38, 0.11), (0.54, 0))
        settle = curve(d, (0, 0), (0.135, 1), (0.38, -0.25), (0.61, 0.095), (0.9, 0))
        p.shift = vec(
            0, -0.009 * brace - 0.006 * settle, 0.004 * brace - 0.018 * settle
        )
        p.chest = angles(0, 0, 1.4 * brace - 3.6 * settle)
        p.pelvis = angles(0, 0, -1.32 * settle)
        for side in SIDES:
            p.arm(
                side,
                -5 - 7 * brace - 5.4 * kick,
                4 - 2 * brace + 2.8 * kick,
                0.006 - 0.004 * kick,
            )
    elif name == "Recoil":
        load = glide(u, 0, 0.145) * (1 - glide(u, 0.75, 1))
        shock = 0
        for s, start in [(".R", 0.33), (".L", 0.90)]:
            d = t - start
            pulse = curve(d, (0, 0), (0.066, 1), (0.18, 0.24), (0.36, 0))
            shock += curve(d, (0, 0), (0.12, 1), (0.27, -0.35), (0.48, 0))
            p.arm(
                s,
                -5 - 8 * load - 5 * pulse,
                4 - 2 * load + 2 * pulse,
                0.006 - 0.004 * pulse,
            )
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
    """Jet assist, a short coast, then two-foot contact and a damped left roll."""
    tuck, roll = 0.0, 0.0
    if name == "Jump Takeoff":
        # Fold before extension. At liftoff the ankle targets are still planted.
        load = curve(u, (0, 0), (0.28, 0.15), (0.69, 0.72), (0.8, 0.68), (1, -0.12))
        brace = glide(u, 0, 0.84)
    elif name == "Airborne":
        # Accelerate from rest, then transition to an unpowered falling arc.
        # Relative heights at the endpoints are both zero, with nonzero impact speed.
        p.delta[1] = JUMP["height"] * (256 / 27) * u**3 * (1 - u)
        tuck = glide(u, 0, 0.36) * (1 - glide(u, 0.72, 1))
        load = -0.12 + 0.15 * tuck
        brace = 1 + 0.18 * tuck
    else:
        # Hit, settle deep to the left, and progressively remove residual bounce.
        load = curve(
            u, (0, -0.12), (0.19, 1), (0.29, 0.91), (0.56, -0.09), (0.76, 0.09), (1, 0)
        )
        roll = curve(u, (0, 0), (0.23, 1), (0.53, -0.24), (0.81, 0.055), (1, 0))
        brace = 1 - glide(u, 0.22, 0.91)
    compression = JUMP["compression"] * load
    p.shift = vec(0.012 * roll, -compression, 0.009 * load)
    p.pelvis = angles(0, -1.45 * roll, 0.85 * load)
    p.chest = angles(-1.8 * roll, -4.8 * roll, 3.5 * load)
    for s, k in zip(SIDES, (1, -1)):
        p.arm(s, -5 - 7 * brace + 6 * load + 2.6 * k * tuck, 4 + 3 * brace - 5 * load)
        p.feet[s] = target(
            s,
            x=k * 0.009 * tuck,
            z=k * 0.015 * tuck,
            lift=(JUMP["tuck"] + k * 0.002) * tuck,
            pitch=3.1 * tuck,
        )


def evaluate(clip, i):
    name = clip["name"]
    t = i / FPS
    u = i / clip["frames"]
    p = Pose()
    if name in ["Idle", "Startup", "Shutdown"]:
        power(p, name, u)
    elif name in [
        "Walk Forward",
        "Walk In Place",
        "Accelerate",
        "Decelerate",
        "Heavy Stop",
    ]:
        forward(p, name, t)
    elif JUMP and name in JUMP["frames"]:
        jump(p, name, u)
    elif name in ["Aim", "Recoil", "Hit Reaction"]:
        torso(p, name, t, u)
    elif name.startswith(("Turn ", "Strafe ", "Walk Back")):
        change_heading(p, name, u)
    else:
        raise KeyError(name)
    if MODEL in {"Thor", "Summoner", "Ragnarok", "Ymir"} and name == "Aim":
        p.tower = radians(-6.0 * curve(u, (0, 0), (0.32, 1), (0.72, 0.48), (1, 0)))
    if MODEL in {"Catapult", "Bowman"}:
        # The skirt and the nose occupy the same radius outside a narrow sweep.
        # Keep full foot travel and damp only the relative movement at the waist.
        follow = {"Aim": 0.94, "Hit Reaction": 0.5}.get(name, 0.76)
        p.chest = orientation(p.pelvis, p.chest, follow)
    return p
