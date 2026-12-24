"""Validate serialized assets and compare silhouettes against the approved mesh."""

import ctypes as ct
import io
import json

from PIL import Image
from reduce import quality
from scipy.spatial import ConvexHull
from source import CACHE, MASTER, OUT, RES, doc, np, open_glb, world

raster = ct.CDLL(str(CACHE / "bake.so")).silhouette
raster.restype = None
raster.argtypes = [
    ct.c_void_p,
    ct.c_void_p,
    ct.c_int,
    ct.c_int,
    ct.c_float,
    ct.c_float,
    ct.c_void_p,
]


def masks(p, f):
    size = 1024
    out = np.zeros((8, size, size), "u1")
    for i, mask in enumerate(out):
        yaw = i * np.pi / 4
        x = p[:, 0] * np.cos(yaw) - p[:, 2] * np.sin(yaw)
        assert np.abs(x).max() < 0.55 and np.abs(p[:, 1]).max() < 0.55
        raster(
            p.ctypes.data,
            f.ctypes.data,
            len(f),
            size,
            np.cos(yaw),
            np.sin(yaw),
            mask.ctypes.data,
        )
    return out


def inspect(path, mesh_count=25, hull_count=23, *, view_scale=1.0):
    data, buf, read = open_glb(path)
    master = path == MASTER
    collision = path.parent.name == "Collision"
    assert len(data["nodes"]) == len(doc["nodes"])
    points = []
    faces = []
    count = 0
    for node, ref in zip(data["nodes"], doc["nodes"]):
        assert {k: v for k, v in node.items() if k != "mesh"} == {
            k: v for k, v in ref.items() if k != "mesh"
        }
        if "mesh" not in node:
            continue
        for prim in data["meshes"][node["mesh"]]["primitives"]:
            a = {k: read(i) for k, i in prim["attributes"].items()}
            p = a["POSITION"]
            f = read(prim["indices"]).astype("i").reshape(-1, 3)
            assert f.max() < len(p) and f.min() >= 0
            assert all(np.isfinite(x).all() and len(x) == len(p) for x in a.values())
            if not master:
                v, ids = np.unique(p, axis=0, return_inverse=True)
                assert quality(v.astype(float), ids.ravel()[f]), node["name"]
                if collision:
                    a0, b, c = p[f].astype(float).transpose(1, 0, 2)
                    volume = np.einsum("ij,ij->", a0, np.cross(b, c)) / 6
                    assert np.isclose(
                        volume, ConvexHull(v).volume, rtol=1e-5, atol=1e-12
                    )
                else:
                    n = a["NORMAL"]
                    uv = a["TEXCOORD_0"]
                    t = a["TANGENT"]
                    assert uv.min() >= 0 and uv.max() <= 1 and prim["material"] == 0
                    assert np.allclose(np.linalg.norm(n, axis=1), 1) and np.allclose(
                        np.linalg.norm(t[:, :3], axis=1), 1
                    )
                    assert np.max(abs((n * t[:, :3]).sum(1))) < 1e-5
                    assert (abs(t[:, 3]) == 1).all()
            points.append(p + world(node["name"]))
            faces.append(f + count)
            count += len(p)
    sizes = []
    for im in data.get("images", []):
        with Image.open(io.BytesIO(buf(im["bufferView"]))) as img:
            img.load()
            assert img.width == img.height
            sizes.append(img.width)
    if not master and not collision:
        assert (
            sizes == [RES[int(path.parent.name[-1])]] * 3
            and len(data["materials"]) == 1
        )
        assert len(faces) == mesh_count
    if collision:
        assert len(faces) == hull_count
    v = np.ascontiguousarray(np.vstack(points), "f")
    f = np.ascontiguousarray(np.vstack(faces), "i")
    info = {
        "triangles": len(f),
        "vertices": count,
        "primitives": len(faces),
        "materials": len(data.get("materials", [])),
        "bytes": path.stat().st_size,
        "textures": sizes,
        "rgba8MipMiB": round(sum(s * s for s in sizes) * 4 * 4 / 3 / 2**20, 2),
    }
    # Determine one camera scale from the high-poly master only. Wide arm tips
    # can clear the frame in front view but cross the border at 45 degrees.
    if master:
        axis = np.abs(v).max()
        diagonal = (np.abs(v[:, 0]) + np.abs(v[:, 2])).max() / np.sqrt(2)
        extent = float(max(axis, diagonal))
        if extent > 0.545:
            view_scale = 0.535 / extent
            info["silhouetteScale"] = view_scale
    if view_scale != 1.0:
        v *= view_scale
    return info, None if collision else masks(v, f)


def audit(model="Uller", mesh_count=25, hull_count=23):
    stats = {}
    stats["Master"], ref = inspect(MASTER)
    for name in ["LOD0", "LOD1", "LOD2", "LOD3", "Collision"]:
        info, mask = inspect(
            OUT / name / f"{model}-{name}.glb",
            mesh_count,
            hull_count,
            view_scale=stats["Master"].get("silhouetteScale", 1.0),
        )
        if mask is not None:
            iou = (mask & ref).sum((1, 2)) / (mask | ref).sum((1, 2))
            info.update(
                yawIoU=np.round(iou, 6).tolist(), meanIoU=round(float(iou.mean()), 6)
            )
            assert iou.min() > 0.95
        print(name, info, flush=True)
        stats[name] = info
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2) + "\n")


if __name__ == "__main__":
    audit()
