"""Depth-tested jump exhaust in the turntable film. Coordinates use glTF space."""

from pathlib import Path

import numpy as np


class Exhaust:
    def __init__(self, seq):
        self.mount = seq.names.index("Jet")
        self.nozzle = seq.names.index("Socket.Thruster")
        self.air = seq.at("Airborne")
        self.seq = seq

    def shader(self, src):
        plume = Path(__file__).with_suffix(".glsl").read_text()
        return src.replace("void main(){", plume + "\nvoid main(){").replace(
            "float vign=",
            "if(throttle>0.) col+=exhaust(dir,dst<.01?100.:dst);\n float vign=",
        )

    def update(self, frame, post):
        start, end = self.air.first, self.air.last
        throttle = np.interp(
            frame,
            [start - 9, start - 1, start + 19, end - 12, end - 3, end],
            [0, 1, 0.97, 0.40, 0.13, 0],
        )
        post["throttle"].value = float(throttle)
        if throttle <= 0:
            return
        mat = self.seq.skin[frame, self.mount]
        # Lateral nozzle centres are measured on the back of the reconstructed jet.
        x, y, z = self.seq.manifest.get("sideVent", [0.097, 0.254, -0.315])
        centers = [
            self.seq.pose[frame, self.nozzle, :3, 3],
            *(mat[:3] @ [s * x, y, z, 1] for s in (-1, 1)),
        ]
        directions = [
            mat[:3, :3] @ d
            for d in [[0, -1, 0], [-0.61, -0.42, -0.66], [0.61, -0.42, -0.66]]
        ]
        post["port"].value = [tuple(x) for x in centers]
        post["axis"].value = [tuple(x / np.linalg.norm(x)) for x in directions]
