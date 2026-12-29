"""Audit the refined rigs between keys. Run from the repo with NumPy and SciPy.

    python tools/refine/check_joints.py --steps 8 > joints.jsonl
    python tools/refine/check_joints.py --surfaces Belial KitFox

One JSON record per model. Distances use raw glTF units. The checks sample
LINEAR animation channels with quaternion slerp, including each last key.
They do not bound motion continuously or blend across separate clips.
"""

import argparse
import json
import struct
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation


def load(path):
    glb = path.read_bytes()
    size = struct.unpack_from("<I", glb, 12)[0]
    doc = json.loads(glb[20 : 20 + size])
    buf = memoryview(glb)[28 + size :]

    def read(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        offset = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        dtype = np.dtype(
            {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        )
        width = {"VEC4": 4, "VEC3": 3, "MAT4": 16, "SCALAR": 1}[a["type"]]
        stride = v.get("byteStride", width * dtype.itemsize)
        return np.ndarray(
            (a["count"], width), dtype, buf, offset, (stride, dtype.itemsize)
        )

    return doc, read


def norm(v):
    return np.linalg.norm(v, axis=-1)


def dot(a, b):
    return (a * b).sum(axis=-1)


def sample(doc, read, steps):
    nodes = doc["nodes"]
    rest = np.tile(np.eye(4), (len(nodes), 1, 1))
    for i, n in enumerate(nodes):
        assert (
            not {"matrix", "weights"} & n.keys() and n.get("scale", [1] * 3) == [1] * 3
        )
        rest[i, :3, :3] = Rotation.from_quat(
            n.get("rotation", [0, 0, 0, 1])
        ).as_matrix()
        rest[i, :3, 3] = n.get("translation", [0, 0, 0])
    poses = [rest[None]]
    labels = ["rest"]
    nkeys = 0
    for clip in doc["animations"]:
        first = read(clip["samplers"][0]["input"])[:, 0]
        assert np.all(np.diff(first) > 0)
        nkeys += len(first)
        count = (len(first) - 1) * steps + 1
        idx = np.minimum(np.arange(count) // steps, len(first) - 2)
        t = (np.arange(count) / steps - idx)[:, None]
        pose = np.repeat(rest[None], count, axis=0)
        labels.extend(f"{clip['name']} key {k / steps:g}" for k in range(count))
        for c in clip["channels"]:
            i, kind = c["target"]["node"], c["target"]["path"]
            s = clip["samplers"][c["sampler"]]
            assert s.get("interpolation", "LINEAR") == "LINEAR"
            assert np.array_equal(first, read(s["input"])[:, 0])
            data = read(s["output"]).astype(float)
            if kind == "translation":
                pose[:, i, :3, 3] = data[idx] * (1 - t) + data[idx + 1] * t
            else:
                assert kind == "rotation"
                data /= norm(data)[:, None]
                a, b = data[idx], data[idx + 1]
                b = np.where(dot(a, b)[:, None] < 0, -b, b)
                half = np.arccos(np.clip(dot(a, b), -1, 1))[:, None]
                # Common scale cancels under quaternion normalization.
                q = a * (1 - t) * np.sinc(half * (1 - t) / np.pi) + b * t * np.sinc(
                    half * t / np.pi
                )
                pose[:, i, :3, :3] = Rotation.from_quat(q).as_matrix()
        poses.append(pose)
    world = np.concatenate(poses)
    for i, n in enumerate(nodes):
        for j in n.get("children", []):
            assert j > i
            world[:, j] = world[:, i] @ world[:, j]
    assert np.isfinite(world).all()
    return world, labels, nkeys


def geometry(doc, read, world):
    """Rigid bind-space triangles grouped by owning node and material."""
    inv = np.tile(np.eye(4), (len(world[0]), 1, 1))
    if doc.get("skins"):
        (skin,) = doc["skins"]
        bind = read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
        assert np.max(np.abs(world[0, skin["joints"]] @ bind - np.eye(4))) < 2e-5
        inv[skin["joints"]] = bind
    parts = {}
    for node, n in enumerate(doc["nodes"]):
        if "mesh" not in n:
            continue
        for p in doc["meshes"][n["mesh"]]["primitives"]:
            assert "targets" not in p and p.get("mode", 4) == 4
            a = p["attributes"]
            f = read(p["indices"]).reshape(-1, 3)
            v = read(a["POSITION"]).astype(float)
            assert np.isfinite(v).all()
            if "skin" in n:
                assert n["skin"] == 0 and "WEIGHTS_1" not in a
                assert np.all(read(a["WEIGHTS_0"]) == [1, 0, 0, 0])
                joint = np.array(skin["joints"])[read(a["JOINTS_0"])[:, 0]]
                assert np.all(joint[f] == joint[f[:, :1]])
                owners = joint[f[:, 0]]
            else:
                owners = np.full(len(f), node)
            for owner in np.unique(owners):
                parts.setdefault(int(owner), {}).setdefault(p["material"], []).append(
                    v[f[owners == owner]]
                )
    parts = {
        i: {m: np.concatenate(v) for m, v in mats.items()} for i, mats in parts.items()
    }
    return parts, inv


def inspect_pair(rod, tube, names, world, inv, parts, labels, chrome):
    r, b = names.index(rod), names.index(tube)
    delta = world[:, r, :3, 3] - world[:, b, :3, 3]
    distance = norm(delta)
    unit = delta / distance[:, None]

    # Model axes in local space, directed from cap pin to rod pin.
    def shaft(i, sign, subset=None):
        axis = world[0, i, :3, :3].T @ unit[0]
        verts = (
            np.concatenate(list(parts[i].values())) if subset is None else subset
        ).reshape(-1, 3)
        local = verts @ inv[i, :3, :3].T + inv[i, :3, 3]
        return world[:, i, :3, :3] @ axis, (local @ (sign * axis)).max()

    rb, length = shaft(b, 1)
    # Test the added chrome tip against the *original* barrel mouth. The
    # longer original rod and seal would otherwise overstate engagement.
    rr, tip = shaft(r, -1, parts[r].get(chrome))
    if chrome in parts[r]:
        _, case_end = shaft(b, 1, parts[b][0])
    else:
        case_end = length
    # Intersect the animated rod axis with the plane of the barrel mouth.
    reach = (dot(delta, rb) - length) / dot(rr, rb)
    at_case = (dot(delta, rb) - case_end) / dot(rr, rb)

    def deviation(at, depth):
        return norm(delta - at[:, None] * rr - depth * rb)

    offset = np.maximum(deviation(reach, length), deviation(at_case, case_end))
    errors = np.maximum(norm(rb - unit) * length, norm(rr - unit) * tip)
    out = {
        "rod": rod,
        "minDistance": distance.min(),
        "maxDistance": distance.max(),
        "minOverlap": (tip - at_case).min(),
        "maxAxisError": errors.max(),
        "maxMouthOffset": offset.max(),
        "worstPose": labels[offset.argmax()],
    }
    if chrome in parts[r]:
        # The original barrel has a closed end inside the added seal.
        # Compare the chrome section with the seal's inscribed 24-gon.
        axis = unit[0]
        tube_pts = np.concatenate([v for m, v in parts[b].items() if m != 0]).reshape(
            -1, 3
        )
        rel = tube_pts - world[0, b, :3, 3]
        radius = norm(np.cross(rel, axis))
        bore = radius[rel @ axis > length * 0.975].min() * np.cos(np.pi / 24)
        sleeve = parts[r][chrome].reshape(-1, 3) - world[0, r, :3, 3]
        outer = norm(np.cross(sleeve, axis)).max()
        gap = bore - outer / dot(rr, rb) - offset
        out.update(minRadialMargin=gap.min(), aperture=bore, rodRadius=outer)
    return out


def journal(side, names, world, inv, parts):
    """Measure both retaining shoulders, pin and bore of knee.mjs in motion."""
    i, j = (names.index(name + side) for name in ("Thigh.", "Shin."))
    pivot = world[0, j, :3, 3]
    sign = 1 if side == "L" else -1

    def rings(node, radius):
        # Find the two circular vertex courses by radius about the real axle.
        v = np.concatenate([v for m, v in parts[node].items() if m]).reshape(-1, 3)
        p = v - pivot
        points = p[(sign * p[:, 0] > 0.048) & (abs(norm(p[:, 1:]) - radius) < 1e-7)]
        return np.unique(points, axis=0)

    def in_frame(points, owner, reference):
        matrix = np.linalg.inv(world[:, reference] @ inv[reference]) @ (
            world[:, owner] @ inv[owner]
        )
        return (
            (points + pivot) @ matrix[:, :3, :3].transpose(0, 2, 1)
            + matrix[:, None, :3, 3]
            - pivot
        )

    pin, bore = rings(i, 0.0067), rings(j, 0.0069)
    sides = len(pin) // 2
    assert len(pin) == len(bore) == 2 * sides and sides >= 16
    pin_in_bore = in_frame(pin, i, j)
    bore_on_pin = in_frame(bore, j, i)
    # Inscribed regular polygons bound the free radius and flange coverage
    # even as the phases of the two polygonal rings change independently.
    facet = np.cos(np.pi / sides)
    clearance = norm(bore[:, 1:]).min() * facet - norm(pin_in_bore[:, :, 1:]).max()
    axial = sign * bore_on_pin[:, :, 0]
    seat, cap = rings(i, 0.012), rings(i, 0.0109)
    assert len(seat) == sides and len(cap) == sides * 2
    low = (sign * seat[:, 0]).max()
    high = (sign * cap[:, 0]).min()
    margin = min(axial.min() - low, high - axial.max())
    flange = norm(np.concatenate((seat, cap))[:, 1:]).min() * facet
    capture = flange - norm(bore_on_pin[:, :, 1:]).max()
    engagement = np.ptp(axial, axis=1).min()
    assert min(clearance, margin, capture) > 0 and engagement > 0.009
    return {
        "shin": names[j],
        "minRadialMargin": clearance,
        "minEndClearance": margin,
        "minFlangeOverlap": capture,
        "minJournalLength": engagement,
    }


def contacts(doc, world, inv, parts, labels):
    """Check actual parent/child triangle distances at distinct motion extrema.

    Only directly related nodes that both own geometry are compared. A gap
    can be intentional, e.g. a muzzle inside a sliding recoil sleeve.
    """
    import fcl

    def model(node):
        v = np.concatenate(list(parts[node].values())).reshape(-1, 3)
        v, indices = np.unique(v, axis=0, return_inverse=True)
        v = v @ inv[node, :3, :3].T + inv[node, :3, 3]
        faces = indices.reshape(-1, 3).astype(np.int32)
        mesh = fcl.BVHModel()
        mesh.beginModel(len(faces), len(v))
        mesh.addSubModel(v, faces)
        mesh.endModel()
        return fcl.CollisionObject(mesh)

    objects = {i: model(i) for i in parts}
    gaps = []
    pairs = samples = 0
    for i, parent in enumerate(doc["nodes"]):
        if i not in parts:
            continue
        for j in parent.get("children", []):
            if j not in parts:
                continue
            pairs += 1
            # Find extrema in parent space, not global travel or waist rotation.
            rel = world[:, i, :3, :3].transpose(0, 2, 1) @ (
                world[:, j, :3] - world[:, i, :3]
            )
            coords = rel.reshape(len(rel), -1)
            moving = coords[:, np.ptp(coords, axis=0) > 1.0e-6]
            extrema = np.unique(np.r_[0, moving.argmin(0), moving.argmax(0)])
            high, worst = 0.0, 0
            for t in extrema:
                samples += 1
                for k in (i, j):
                    objects[k].setTransform(
                        fcl.Transform(world[t, k, :3, :3], world[t, k, :3, 3])
                    )
                dist = fcl.distance(
                    objects[i], objects[j], fcl.DistanceRequest(), fcl.DistanceResult()
                )
                if dist > high:
                    high, worst = dist, t
            if high > 1.0e-6:
                gaps.append(
                    {
                        "parent": parent["name"],
                        "child": doc["nodes"][j]["name"],
                        "maxSampledGap": high,
                        "pose": labels[worst],
                    }
                )
    return {"pairs": pairs, "samples": samples, "separations": gaps}


def check(path, steps, surfaces=False):
    doc, read = load(path)
    names = [n["name"] for n in doc["nodes"]]
    world, labels, keys = sample(doc, read, steps)
    parts, inv = geometry(doc, read, world)
    chrome = next(
        (i for i, m in enumerate(doc["materials"]) if m["name"] == "chrome"), None
    )
    bind_error = max(
        np.abs(inv[i, :3, :3].T @ inv[i, :3, :3] - np.eye(3)).max() for i in parts
    )
    pin_error = 0.0
    pairs = []
    for side in ("L", "R"):
        for anchor, joint in [
            ("UpperPin.", "Cylinder."),
            ("LowerPin.", "Piston."),
            ("AnkleUpperPin.", "AnkleCylinder."),
            ("AnkleLowerPin.", "AnklePiston."),
            ("HipAxle.", "Thigh."),
            ("KneeAxle.", "Shin."),
            ("AnkleAxle.", "Foot."),
        ]:
            if anchor + side in names:
                delta = (
                    world[:, names.index(joint + side), :3, 3]
                    - world[:, names.index(anchor + side), :3, 3]
                )
                pin_error = max(pin_error, norm(delta).max())
        for rod, tube in [
            ("Piston.", "Cylinder."),
            ("AnklePiston.", "AnkleCylinder."),
            ("Slide_", "Ram_"),
            ("Rod.", "Link."),
        ]:
            if rod + side in names:
                pairs.append(
                    inspect_pair(
                        rod + side,
                        tube + side,
                        names,
                        world,
                        inv,
                        parts,
                        labels,
                        chrome,
                    )
                )
    assert len(pairs) >= 2 and pin_error < 1e-5 and bind_error < 5e-5
    for p in pairs:
        assert p["minOverlap"] > 0 and p.get("minRadialMargin", 1) > 0, p
    out = {
        "name": path.parents[2 if path.parent.name == "LODs" else 1].name,
        "clips": len(doc["animations"]),
        "keys": keys,
        "between": len(labels) - 1 - keys,
        "owners": len(parts),
        "maxBindError": bind_error,
        "maxPinError": pin_error,
        "pairs": pairs,
    }
    if out["name"] in ("Cougar", "Puma"):
        out["journals"] = [
            journal(side, names, world, inv, parts) for side in ("L", "R")
        ]
    if surfaces:
        out["surfaceContacts"] = contacts(doc, world, inv, parts, labels)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("models", nargs="*")
    parser.add_argument("--steps", type=int, default=4)
    parser.add_argument(
        "--surfaces",
        action="store_true",
        help="sample parent contact at motion extrema (requires python-fcl)",
    )
    parser.add_argument("--lods", action="store_true", help="use game variants in Refined/LODs")
    args = parser.parse_args()
    assert args.steps >= 2
    pattern = "*/Refined/LODs/*.glb" if args.lods else "*/Refined/*-Refined.glb"
    for path in sorted(Path("art").glob(pattern)):
        if not args.models or path.parts[1] in args.models:
            data = check(path, args.steps, args.surfaces)
            print(json.dumps(dict(data, file=path.name)), flush=True)
