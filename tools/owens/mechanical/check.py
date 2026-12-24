"""在 Blender 里比较拆件母版与导回的 GLB，验证几何、层级、轴心与表面贴图。"""

import json
import sys
from hashlib import sha256
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(1, str(Path(__file__).resolve().parents[1]))
from variant import ART, MODEL, PARENTS, PART_COUNT

BASE = ART
OUT = BASE / "Mechanical"


def geometry(mesh):
    p = np.empty(len(mesh.vertices) * 3, "f")
    mesh.vertices.foreach_get("co", p)
    positions = p.reshape(-1, 3).astype(float)
    indices = np.empty(len(mesh.loops), "i")
    mesh.loops.foreach_get("vertex_index", indices)
    assert len(indices) == 3 * len(mesh.polygons)
    coords, weld = np.unique(positions, axis=0, return_inverse=True)
    f = weld.reshape(-1)[indices.reshape(-1, 3)].astype("i8")
    assert np.isfinite(coords).all()
    a = f.ravel()
    b = f[:, [1, 2, 0]].ravel()
    e = a * len(coords) + b
    assert len(e) == len(np.unique(e)) and np.array_equal(
        np.sort(e), np.sort(b * len(coords) + a)
    ), mesh.name
    x, y, z = coords[f].transpose(1, 0, 2)
    normals = np.cross(y - x, z - x)
    vol = np.einsum("ij,ij->", x, normals) / 6
    assert (np.linalg.norm(normals, axis=1) > 0).all() and vol > 0, mesh.name
    return coords, f, vol


def inspect():
    objs = {ob.name: ob for ob in bpy.context.scene.objects if ob.type == "MESH"}
    assert {ob.name for ob in objs.values() if ob.parent is None} == {"Pelvis"}
    records = {}
    for name, ob in objs.items():
        p, f, vol = geometry(ob.data)
        matrix = np.array(ob.matrix_world)
        assert np.allclose(matrix[:3, :3], np.eye(3), atol=1e-7)
        records[name] = {
            "parent": ob.parent.name if ob.parent else None,
            "pivot": matrix[:3, 3].tolist(),
            "triangles": len(f),
            "volume": vol,
            "bounds": [p.min(0).tolist(), p.max(0).tolist()],
            "positions": sha256(p.astype("<f4").tobytes()).hexdigest(),
        }
    images = json.loads((BASE / "Hi3D/geometry.json").read_text())["images"]
    assert {i["sha256"] for i in images} == {
        sha256(i.packed_file.data).hexdigest() for i in bpy.data.images if i.packed_file
    }
    for s in (".L", ".R"):
        for child, parent in [
            ("Thigh", "Pelvis"),
            ("Shin", "Thigh"),
            ("Foot", "Shin"),
            ("Cylinder", "Thigh"),
            ("Piston", "Shin"),
            ("Pod", "Shoulder"),
        ]:
            assert records[child + s]["parent"] == parent + (
                "" if parent == "Pelvis" else s
            )
    assert len(records) == PART_COUNT
    if PARENTS:
        assert {k: v["parent"] for k, v in records.items()} == PARENTS
    return records


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(
        filepath=str(OUT / f"{MODEL}-Mechanical.blend"),
        load_ui=False,
        use_scripts=False,
    )
    orig = inspect()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(
        filepath=str(OUT / f"{MODEL}-Mechanical.glb"), merge_vertices=False
    )
    new = inspect()
    assert orig.keys() == new.keys()
    for name, item in orig.items():
        for field in ("parent", "triangles", "positions"):
            assert item[field] == new[name][field], (name, field)
        for field in ("pivot", "volume", "bounds"):
            assert np.allclose(item[field], new[name][field], rtol=1e-6, atol=1e-8), (
                name,
                field,
            )
    (OUT / "parts.json").write_text(json.dumps(orig, indent=2) + "\n")
    print(
        "拆件工程和 GLB 复开检查通过",
        len(orig),
        "件",
        sum(x["triangles"] for x in orig.values()),
        "三角面",
    )
