"""Read Uller's rigid glTF and concatenate root-space actions on one fixed runway."""

import json
import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
OUT = REPO / "art/Uller/Motion"
FPS = 30
SCALE = 8.0


@dataclass
class Action:
    name: str
    first: int
    last: int


@dataclass
class Strike:
    side: int
    lift: int
    frame: int
    point: np.ndarray
    weight: float


class Sequence:
    def __init__(self, path, manifest):
        data = path.read_bytes()
        length = struct.unpack_from("<I", data, 12)[0]
        self.doc = json.loads(data[20 : 20 + length])
        self.binary = memoryview(data)[28 + length :]
        self.nodes = self.doc["nodes"]
        skin = self.doc["skins"][0]
        self.names = [self.nodes[i]["name"] for i in skin["joints"]]
        assert skin["joints"] == list(range(len(self.names)))
        self.bind = (
            self.read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        )
        pr = self.doc["meshes"][0]["primitives"][0]
        a = pr["attributes"]
        if not np.all(self.read(a["WEIGHTS_0"]) == [1, 0, 0, 0]):
            raise ValueError("Expected one rigid bone per vertex.")
        self.vertices = np.column_stack(
            [self.read(a[k]) for k in ("POSITION", "NORMAL", "TEXCOORD_0", "TANGENT")]
            + [self.read(a["JOINTS_0"])[:, 0]]
        )
        self.indices = self.read(pr["indices"]).astype("i")
        self.manifest = manifest
        self.pose = self.compose()
        self.skin = self.pose @ self.bind
        self.root = self.pose[:, 0, :3, 3]
        self.feet = self.pose[:, :, :3, 3][
            :, [self.names.index("Foot." + s) for s in "LR"]
        ]
        self.strikes = sorted(self.contacts(), key=lambda x: x.frame)

    def buffer(self, i):
        v = self.doc["bufferViews"][i]
        start = v.get("byteOffset", 0)
        return self.binary[start : start + v["byteLength"]]

    def read(self, i):
        a = self.doc["accessors"][i]
        return np.frombuffer(
            self.buffer(a["bufferView"]),
            {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]],
            offset=a.get("byteOffset", 0),
        ).reshape(a["count"], -1)

    def sample(self, clip, frames):
        timeline = np.arange(frames + 1) / FPS
        count = len(self.names)
        pose = np.tile(np.eye(4), (len(timeline), count, 1, 1))
        for i, n in enumerate(self.nodes[:count]):
            pose[:, i, :3, :3] = Rotation.from_quat(n["rotation"]).as_matrix()
            pose[:, i, :3, 3] = n["translation"]
        for c in clip["channels"]:
            s = clip["samplers"][c["sampler"]]
            values = self.read(s["output"])
            t = self.read(s["input"]).ravel()
            node = c["target"]["node"]
            if c["target"]["path"] == "rotation":
                r = Rotation.from_quat(values)
                if len(t) != len(timeline) or not np.allclose(t, timeline):
                    r = Slerp(t, r)(timeline.clip(t[0], t[-1]))
                pose[:, node, :3, :3] = r.as_matrix()
            elif c["target"]["path"] == "translation":
                pose[:, node, :3, 3] = np.column_stack(
                    [np.interp(timeline, t, x) for x in values.T]
                )
            else:
                raise ValueError(c["target"])
        for i, n in enumerate(self.nodes[:count]):
            for j in n.get("children", []):
                pose[:, j] = pose[:, i] @ pose[:, j]
        return pose

    def compose(self):
        cfg = self.manifest
        assert cfg["fps"] == FPS
        clips = {c["name"]: c for c in self.doc["animations"]}
        details = {c["name"]: c for c in cfg["clips"]}
        conv = np.array(
            [
                [SCALE, 0, 0, -0.08],
                [0, 0, -SCALE, -1.04],
                [0, SCALE, 0, -SCALE * cfg["ground"]],
                [0, 0, 0, 1],
            ]
        )
        origin = np.eye(4)
        parts = []
        self.actions = []
        first = 0
        last = None
        for name in cfg["playlist"]:
            length = details[name]["frames"]
            samples = self.sample(clips[name], length)
            # Only horizontal displacement and yaw carry into the following
            # action. The jump arc is fully contained in Airborne.
            aligned = origin @ samples
            origin = aligned[-1, 0] @ self.bind[0]
            origin[1, 3] = 0
            if last is not None:
                error = np.max(np.abs(last - aligned[0]))
                if error > 0.002:
                    raise ValueError(f"{name} transition delta {error:.6g}")
            last = aligned[-1]
            parts.append(aligned[:-1])
            self.actions.append(Action(name, first, first + length))
            first += length
        return conv @ np.concatenate(parts)

    def contacts(self):
        # Detect contact on the actual transformed lower mesh envelope.
        # The ankle moves even when a toe or heel stays anchored.
        for side, letter in enumerate("LR"):
            joint = self.names.index("Foot." + letter)
            xyz = self.vertices[self.vertices[:, -1] == joint, :3]
            sole = xyz[xyz[:, 1] < xyz[:, 1].min() + 0.045]
            bone = self.skin[:, joint]
            gap = (bone[:, 2, :3] @ sole.T).min(1) + bone[:, 2, 3]
            edge = np.diff(np.r_[False, gap > 0.0009, False].astype(int))
            for lift, hit in zip(np.where(edge == 1)[0], np.where(edge == -1)[0]):
                if hit == len(gap) or hit - lift < 4:
                    continue
                peak = gap[lift:hit].max()
                if peak < 0.025:
                    continue
                point = self.feet[hit, side, :2].copy()
                weight = np.clip(
                    0.59 + 0.74 * peak + 0.42 * max(0, gap[hit - 3] - 0.06), 0.65, 1.49
                )
                yield Strike(side, lift, hit, point, float(weight))

    def at(self, name):
        return next(x for x in self.actions if x.name == name)

    def print_schedule(self):
        for x in self.actions:
            delta = self.root[x.last - 1] - self.root[x.first]
            hits = " ".join(
                f"{'LR'[s.side]}{s.frame}"
                for s in self.strikes
                if x.first <= s.frame < x.last
            )
            print(
                f"{x.first:4}–{x.last:4}  {x.name:24} {np.round(delta, 2)}  {hits}",
                flush=True,
            )
