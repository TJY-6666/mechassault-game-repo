"""Keep each approved skin and its material bytes intact, replace the test action."""

import json
import struct

import numpy as np
from gait import DIST, FPS, FRAMES, GROUND, OUT, RIG
from skin import local_tracks


def export(level, names, parents, bind, poses):
    label = f"Uller-Walk-LOD{level}"
    path = OUT / (label + ".glb")
    extras = {
        "stride": DIST,
        "ground": GROUND,
        "fps": FPS,
        "contacts": {"L": 0, "R": 1},
        "release": 1.2,
    }
    export_actions(
        level,
        names,
        bind,
        path,
        extras,
        "Uller mechanical walk",
        lambda store: walk_clips(store, names, parents, bind, poses),
    )


def export_actions(level, names, bind, path, extras, generator, actions):
    """Repack an approved rigid skin, replacing only the animation data."""
    label = path.stem
    raw = (RIG / f"Uller-Rig-LOD{level}.glb").read_bytes()
    end = 20 + struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:end])
    assert names == [n["name"] for n in doc["nodes"][:-1]]
    views = doc["bufferViews"]
    acc = doc["accessors"]
    # In the rig writer, skin attributes and inverse bind matrices precede the
    # inspection animation. Keep that prefix; repack the animation and images.
    ibm = doc["skins"][0]["inverseBindMatrices"]
    ibv = acc[ibm]["bufferView"]
    old = memoryview(raw)[end + 8 :]

    def data(v):
        start = v.get("byteOffset", 0)
        return old[start : start + v["byteLength"]]

    images = [data(views[im["bufferView"]]) for im in doc["images"]]
    inv = np.frombuffer(data(views[ibv]), "<f4").reshape(-1, 4, 4).swapaxes(1, 2)
    assert np.max(abs(inv @ bind - np.eye(4))) < 1e-5
    binary = bytearray(old[: views[ibv]["byteOffset"] + views[ibv]["byteLength"]])
    del views[ibv + 1 :]
    del acc[ibm + 1 :]

    def append(b):
        binary.extend(b"\0" * (-len(binary) % 4))
        views.append({"buffer": 0, "byteOffset": len(binary), "byteLength": len(b)})
        binary.extend(b)
        return len(views) - 1

    def store(a):
        a = np.array(a, dtype="<f4")
        v = append(a.tobytes())
        acc.append(
            {
                "bufferView": v,
                "componentType": 5126,
                "count": len(a),
                "type": {1: "SCALAR", 3: "VEC3", 4: "VEC4"}[a.shape[1]],
                "min": a.min(0).tolist(),
                "max": a.max(0).tolist(),
            }
        )
        return len(acc) - 1

    doc["animations"] = actions(store)
    for im, buf in zip(doc["images"], images):
        im["bufferView"] = append(buf)
    doc["asset"]["generator"] = generator
    doc["scenes"][0]["name"] = doc["nodes"][-1]["name"] = doc["meshes"][0]["name"] = (
        label
    )
    doc["scenes"][0]["extras"] = extras
    doc["buffers"][0]["byteLength"] = len(binary)
    binary.extend(b"\0" * (-len(binary) % 4))
    raw = json.dumps(
        doc, ensure_ascii=True, allow_nan=False, separators=(",", ":")
    ).encode()
    raw += b" " * (-len(raw) % 4)
    temp = path.with_suffix(".tmp")
    with temp.open("wb") as f:
        f.write(
            struct.pack(
                "<4sIII4s", b"glTF", 2, 28 + len(raw) + len(binary), len(raw), b"JSON"
            )
        )
        f.write(raw)
        f.write(struct.pack("<I4s", len(binary), b"BIN\0"))
        f.write(binary)
    temp.replace(path)
    print("Saved", path, flush=True)


def walk_clips(store, names, parents, bind, poses):
    times = store(np.arange(FRAMES + 1)[:, None] / FPS)
    tracks = local_tracks(bind, poses, parents)
    clips = []
    for root_motion in (True, False):
        clip = {
            "name": "Walk Forward" if root_motion else "Walk In Place",
            "channels": [],
            "samplers": [],
        }
        for path_name, d in tracks.items():
            for j, n in enumerate(names):
                rest, samples = d[0, j], d[1:, j]
                if np.max(abs(samples - rest)) < 1.0e-6:
                    continue
                if not root_motion and j == 0 and path_name == "translation":
                    output = store(np.tile(rest, (len(samples), 1)))
                elif not root_motion:
                    output = clips[0]["samplers"][len(clip["samplers"])]["output"]
                else:
                    output = store(samples)
                clip["channels"].append(
                    {
                        "sampler": len(clip["samplers"]),
                        "target": {"node": j, "path": path_name},
                    }
                )
                clip["samplers"].append(
                    {"input": times, "output": output, "interpolation": "LINEAR"}
                )
        clips.append(clip)
    return clips
