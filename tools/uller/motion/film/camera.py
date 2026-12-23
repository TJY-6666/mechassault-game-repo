"""Camera moves on Uller's proving ground. Shot lengths follow the playlist."""

from math import cos, exp, radians, sin

import numpy as np
from playback import FPS

# Rig settings at each end of a move: azimuth, radius, lens height, focus
# height, vertical field at subject. +90 looks at the pilot's left side.
MOVES = [
    ("Startup", (42, 19, 2.6, 3.8, 10.45), (24, 17, 3.5, 3.9, 10.2)),
    ("Idle", (14, 13.2, 5.3, 5.57, 5.7), (-8, 14.2, 6, 5.55, 5.84)),
    ("Accelerate", (128, 13.9, 1.1, 2.35, 6.0), (108, 15, 1.7, 2.5, 6.41)),
    ("Walk Forward", (58, 19, 3.25, 3.92, 10.5), (80, 21.5, 4.8, 3.8, 10.25)),
    ("Walk Backward", (225, 20, 4.2, 3.9, 10.68), (204, 20, 3.1, 3.85, 10.5)),
    ("Turn Left", (6, 18.8, 13, 3.25, 11.6), (-18, 17.4, 10, 3.42, 11.2)),
    ("Strafe Left", (183, 22, 5.5, 3.8, 10.57), (161, 21.2, 3.2, 3.75, 10.34)),
    ("Accelerate", (-47, 19, 1.42, 3.85, 10.8), (-27, 19.6, 2.14, 3.8, 10.54)),
    ("Aim", (-32, 15.7, 4.6, 5.32, 6.68), (-8, 14.5, 5.84, 5.3, 6.45)),
    ("Recoil", (-56, 12.5, 3.02, 4.94, 5.3), (-62, 12.9, 3.38, 4.86, 5.22)),
    ("Jump Takeoff", (-22, 21, 5.8, 4.29, 12.88), (-45, 21, 4.8, 4.46, 12.60)),
    ("Hit Reaction", (4, 18.4, 2.5, 3.87, 10.6), (32, 19, 2.9, 3.82, 10.5)),
]


def unit(a):
    return a / np.linalg.norm(a)


def camera(eye, target, height, ortho=False):
    z = unit(eye - target)
    x = unit(np.cross([0, 0, 1], z))
    y = np.cross(z, x)
    r = np.stack([x, y, z])
    view = np.eye(4)
    view[:3, :3] = r
    view[:3, 3] = -r @ eye
    if ortho:
        return np.diag([1 / height, 1 / height, -0.04, 1.0]) @ view
    h = height * 0.5 / np.linalg.norm(eye - target)
    w = h * 16 / 9
    n, f = 0.2, 190.0
    rays = np.array([r[0] * w, r[1] * h, -r[2]]).T
    return np.array(
        [
            [1 / w, 0, 0, 0],
            [0, 1 / h, 0, 0],
            [0, 0, -(f + n) / (f - n), -2 * f * n / (f - n)],
            [0, 0, -1, 0],
        ]
    ) @ view, rays


class Camera:
    def __init__(self, seq):
        self.seq = seq
        cuts = []
        playlist = iter(seq.actions)
        for name, _, _ in MOVES:
            cuts.append(next(a.first for a in playlist if a.name == name))
        self.cuts = np.array(cuts + [len(seq.pose)])
        self.shocks = [(x.frame, x.weight) for x in seq.strikes]
        self.shocks.extend(
            [
                (seq.at("Hit Reaction").first + 5, 1.4),
                *(
                    (seq.at("Recoil").first + frame, strength)
                    for frame, _, _, strength in getattr(
                        seq, "recoil_cues", [(10, 0, 0, 0.52), (27, 0, 0, 0.48)]
                    )
                ),
            ]
        )

    def pose(self, frame):
        i = np.searchsorted(self.cuts, frame, side="right") - 1
        start, end = self.cuts[i : i + 2]
        name, a, b = MOVES[i]
        t = (frame - start) / (end - start)
        k = 0.6 * t + 0.4 * t * t * (3 - 2 * t)
        angle, radius, z, look, span = np.array(a) * (1 - k) + np.array(b) * k
        angle = radians(angle)
        # Hold the axis across the paired side-steps, so viewers can read
        # absolute displacement. Follow horizontal motion on the other shots.
        x, y, _ = self.seq.root[frame]
        if name == "Strafe Left":
            x = self.seq.root[start:end, 0].mean()
        if name == "Jump Takeoff":
            look += 0.39 * self.seq.root[frame, 2]
        eye = np.array([x + radius * sin(angle), y - radius * cos(angle), z])
        aim = np.array([x, y - 0.48, look])
        for hit, w in self.shocks:
            if hit <= frame < hit + 15:
                age = (frame - hit) / FPS
                eye[2] += 0.036 * w * exp(-8 * age) * sin(39 * age)
                aim[2] -= 0.025 * w * exp(-7 * age) * sin(34 * age)
        return eye, aim, span

    def pan(self, frame, point):
        eye, aim, h = self.pose(frame)
        pv, _ = camera(eye, aim, h)
        projected = pv @ np.r_[point, 1]
        return np.clip(projected[0] / projected[3], -0.48, 0.48)
