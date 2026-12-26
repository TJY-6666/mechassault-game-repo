"""Depth-tested jump exhaust in the turntable film. Coordinates use glTF space."""

from pathlib import Path

import numpy as np


class Exhaust:
    def __init__(self, seq):
        self.twin = "Socket.Thruster.L" in seq.names
        nozzle = seq.manifest.get("thruster", {})
        self.axis = nozzle.get("axis", [0, -1, 0])
        self.mount = seq.names.index(
            nozzle.get("mount", "Chassis" if self.twin else "Jet")
        )
        self.nozzles = [
            seq.names.index("Socket.Thruster" + side)
            for side in ((".L", ".R") if self.twin else ("",))
        ]
        self.gauss = seq.manifest["mech"] == "Belial"
        self.charge = self.gauss or seq.manifest["mech"] == "Uziel"
        if self.charge:
            self.muzzles = [seq.names.index("Socket.Muzzle" + s) for s in (".L", ".R")]
            self.recoil = seq.at("Recoil").first
        self.air = seq.at("Airborne")
        self.seq = seq

    def shader(self, src):
        plume = Path(__file__).with_suffix(".glsl").read_text()
        if self.charge:
            glow = Path(__file__).with_name("charge.glsl").read_text()
            if self.gauss:
                glow = "#define TWIN_GAUSS\n" + glow
            src = src.replace("void main(){", glow + "\nvoid main(){").replace(
                "float vign=",
                "if(power>0.) col+=charge(dir,dst<.01?100.:dst);\n float vign=",
            )
        return src.replace("void main(){", plume + "\nvoid main(){").replace(
            "float vign=",
            "if(throttle>0.) col+=exhaust(dir,dst<.01?100.:dst);\n float vign=",
        )

    def update(self, frame, post):
        if self.charge:
            t = frame - self.recoil
            energy = np.interp(
                t, [0, 6, 18, 20, 21, 23, 27], [0, 0.13, 0.85, 1, 1.25, 0.35, 0]
            )
            if self.gauss:
                energy = np.interp(t, [19, 20, 21, 23, 25], [0, 1, 0.82, 0.2, 0])
            post["power"].value = float(energy)
            if energy > 0:
                post["tips"].value = [
                    tuple(self.seq.pose[frame, j, :3, 3]) for j in self.muzzles
                ]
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
        post["portCount"].value = 1 if self.gauss else 2 if self.twin else 3
        if self.twin or self.gauss:
            centers = [tuple(self.seq.pose[frame, j, :3, 3]) for j in self.nozzles]
            axis = mat[:3, :3] @ self.axis
            post["port"].value = centers + [(0.0, 0.0, 0.0)] * (3 - len(centers))
            post["axis"].value = [tuple(axis / np.linalg.norm(axis))] * 3
            return
        # Lateral nozzle centres are measured on the back of the reconstructed jet.
        x, y, z = self.seq.manifest.get("sideVent", [0.097, 0.254, -0.315])
        centers = [
            self.seq.pose[frame, self.nozzles[0], :3, 3],
            *(mat[:3] @ [s * x, y, z, 1] for s in (-1, 1)),
        ]
        directions = [
            mat[:3, :3] @ d
            for d in [[0, -1, 0], [-0.61, -0.42, -0.66], [0.61, -0.42, -0.66]]
        ]
        post["port"].value = [tuple(x) for x in centers]
        post["axis"].value = [tuple(x / np.linalg.norm(x)) for x in directions]
