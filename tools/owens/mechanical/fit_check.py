"""Check real contact between the moving hardware and the shells that carry it."""

import json
import sys
from functools import lru_cache
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from variant import ART, MODEL, PROFILE

folder = ART / "Mechanical"


@lru_cache(maxsize=12)
def mesh(name):
    obj = bpy.context.scene.objects[name]
    geo = obj.data
    p = np.empty(len(geo.vertices) * 3, "f")
    geo.vertices.foreach_get("co", p)
    matrix = np.asarray(obj.matrix_world)
    f = np.empty(len(geo.loops), "i")
    geo.loops.foreach_get("vertex_index", f)
    return p.reshape(-1, 3) @ matrix[:3, :3].T + matrix[:3, 3], f.reshape(-1, 3)


@lru_cache(maxsize=12)
def tree(name, slide=0):
    p, f = mesh(name)
    return BVHTree.FromPolygons(
        (p + [0, slide, 0]).tolist(), f.tolist(), all_triangles=True
    )


def check():
    bpy.ops.wm.open_mainfile(
        filepath=str(folder / f"{MODEL}-Mechanical.blend"),
        load_ui=False,
        use_scripts=False,
    )
    events = {}
    for obj in sorted(bpy.context.scene.objects, key=lambda ob: ob.name):
        if obj.type != "MESH" or not obj.parent:
            continue
        key = obj.name.split(".")[0]
        if (
            key.endswith("Pin")
            or key in {"Vent", "RingBrow", "RingAux"}
            or key in PROFILE.get("mounts", [])
        ):
            hosts = [obj.parent.name]
        elif key in PROFILE["bearings"]:
            child = PROFILE["bearings"][key][0]
            hosts = [obj.parent.name, child + obj.name[len(key) :]]
        else:
            continue
        for host in hosts:
            n = len(tree(host).overlap(tree(obj.name)))
            # Fully enclosed hardware can lie inside a shell without any crossing.
            pos = obj.matrix_world.translation
            point, normal, _, _ = tree(host).find_nearest(pos)
            gap = (pos - point).dot(normal)
            events[obj.name + " / " + host] = {
                "crossings": n,
                "signedOffset": round(gap, 7),
            }
            if n == 0 and gap > 1e-6:
                print("unseated", obj.name, host, gap)
    misses = [
        key
        for key, result in events.items()
        if not result["crossings"] and result["signedOffset"] > 1e-6
    ]
    assert not misses, misses
    measured = {"seats": events}
    if travel := PROFILE.get("barrelTravel"):
        # Check intermediate positions too, independent of the animation samples.
        steps = np.linspace(0, travel, 53)
        for s in (".L", ".R"):
            pod = tree("Pod" + s)
            for slide in steps:
                assert not pod.overlap(tree("Muzzle" + s, float(slide))), (s, slide)
        measured["barrelSweep"] = {"perArm": len(steps), "travel": travel}
    print("PASS", MODEL, len(events), "seat checks", measured.get("barrelSweep", ""))
    (folder / "fit.json").write_text(json.dumps(measured, indent=2) + "\n")


if __name__ == "__main__":
    check()
