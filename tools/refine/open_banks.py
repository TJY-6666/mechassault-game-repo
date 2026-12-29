"""Fit missing corner tubes or true the bores behind sloping launcher plates.

Use the bind pose for all surgery. The original motion, textures and archive
remain intact. New cuts sample the nearest matching tube or its original floor.
"""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import struct
import sys

import manifold3d as m
import numpy as np
from scipy.spatial import cKDTree

from verify import load


# Window radius and vertical offset relative to the bore, in 1/1000 model units.
# Mad Cat's painted octagonal housing sits slightly below the axis of its insert.
WINDOW = {"Bowman": (22.0, 0), "Mad Cat": (None, -1.2), "Timber Wolf": (21.95, 0)}


def unit(v):
    length = np.linalg.norm(v, axis=1, keepdims=True)
    assert np.all(length > 1e-12)
    return v / length


def welded(vertices, faces):
    # Weld coincident positions for solid operations, retaining every UV split,
    # tangent and hard normal as a separate property vertex.
    _, first, rev = np.unique(vertices[:, :3], axis=0, return_index=True, return_inverse=True)
    to = first[rev.ravel()]
    fr = np.flatnonzero(to != np.arange(len(to)))
    solid = m.Manifold(m.Mesh64(vertices, faces, merge_from_vert=fr, merge_to_vert=to[fr]))
    assert solid.status() == m.Error.NoError and solid.volume() > 0
    return solid


def transplant(vertices, faces, centre, shift, name, segments):
    solid = welded(vertices, faces)
    radius, dy = WINDOW[name]
    if name == "Mad Cat":
        # Follow the eight flats of the housing so the yellow paint reaches
        # the corners without copying the next cell or the striped frame.
        contour = [(23, 12), (10, 22), (-10, 22), (-23, 12),
                   (-23, -12), (-10, -22), (10, -22), (23, -12)]
        profile = m.CrossSection([contour])
        window = profile.extrude(80)
        donor = profile.scale(1.011).extrude(82)
    else:
        window = m.Manifold.cylinder(80, radius, circular_segments=segments)
        donor = m.Manifold.cylinder(82, radius + 0.24, circular_segments=segments)
    # Narrow overlap in solid metal avoids coincident faces at the seam.
    window = window.translate(centre + [0, dy, -64])
    donor = donor.translate(centre + [0, dy, -65])
    replacement = solid.translate(shift) ^ donor
    result = (solid - window) + replacement
    return unpack_solid(result)


def true_bores(vertices, faces, centers, name, segments):
    # The two engraved faces slope back but the tube axes are horizontal.
    # Cut to a common seat below the uneven old floor, well inside the
    # casing. Minimum rear depths measured on these parts are 76 and 406.
    # Keep the existing socket transforms and rear walls in place.
    solid = welded(vertices, faces)
    cuts = []
    for label, xyz in centers:
        number = int(label.removeprefix("Socket.Bank").lstrip("LR"))
        if name == "Vulture":
            radius = 10.08
            depth = (48, 53, 60, 68)[(number-1)//3]
        elif name == "Uziel":
            radius, depth = 6.64, 38.0
        else:
            raise ValueError(name)
        cuts.append(m.Manifold.cylinder(depth+11, radius, circular_segments=segments)
                    .translate(xyz - [0, 0, depth]))
    assert len(cuts) == (12 if name == "Vulture" else 8)
    # Use the tube floor for the newly cut (unmapped) facets. An arbitrary
    # nearest UV could pick up the bright metal of the front panel.
    uv = []
    tri = vertices[faces, :3]
    projected = tri.copy()
    projected[:, :, 2] = 1
    valid = abs(np.linalg.det(projected)) > 1e-9
    lo, hi = tri[:, :, :2].min(1), tri[:, :, :2].max(1)
    for _, center in centers:
        idx = np.flatnonzero(valid & (lo <= center[:2]).all(1) & (hi >= center[:2]).all(1))
        w = np.r_[center[:2], 1] @ np.linalg.inv(projected[idx])
        depth = np.where((w > -1e-7).all(1), center[2] - (w * tri[idx, :, 2]).sum(1), np.inf)
        i = depth.argmin()
        assert 10 < depth[i] < 80
        uv.append(w[i] @ vertices[faces[idx[i]], 6:8])
    surface = m.Manifold.batch_boolean([solid, *cuts], m.OpType.Subtract)
    return unpack_solid(surface, np.array([c for _, c in centers]), np.array(uv))


def unpack_solid(result, centers=None, floors=None):
    assert result.status() == m.Error.NoError and result.volume() > 0
    mesh = result.to_mesh64()
    v = mesh.vert_properties.copy()
    f = mesh.tri_verts.copy().astype(np.int64)
    # A small step where the two armor surfaces meet is closed by the boolean.
    # These joining facets have no inherited UVs. Sample adjacent edge paint
    # locally, keeping a flat tangent frame on each facet across atlas seams.
    bare = (v[:, 3:6] == 0).all(axis=1)
    seam = bare[f].all(axis=1)
    assert np.array_equal(bare[f].any(axis=1), seam)
    if seam.any():
        tri = v[f[seam], :3]
        a, b, c = tri.transpose(1, 0, 2)
        n = unit(np.cross(b-a, c-a))
        t = unit(b-a)
        if centers is not None:
            near = cKDTree(centers[:, :2]).query(tri.mean(axis=1)[:, :2])[1]
            uv = floors[near]
        else:
            source = v[~bare]
            near = cKDTree(source[:, :3]).query(tri.mean(axis=1))[1]
            uv = source[near, 6:8]
        offset = np.array([[0, 0], [1, 0], [0, 1]]) / 32768
        bridge = np.empty((len(tri), 3, 12))
        bridge[:, :, :3] = tri
        bridge[:, :, 3:6] = n[:, None]
        bridge[:, :, 6:8] = uv[:, None] + offset
        bridge[:, :, 8:11] = t[:, None]
        bridge[:, :, 11] = 1
        f[seam] = len(v) + np.arange(len(tri)*3).reshape(-1, 3)
        v = np.vstack([v, bridge.reshape(-1, 12)])
    used, indices = np.unique(f.ravel(), return_inverse=True)
    v, f = v[used], indices.reshape(-1, 3)
    v[:, 3:6] = n = unit(v[:, 3:6])
    t = v[:, 8:11]
    v[:, 8:11] = unit(t - n * np.sum(n*t, axis=1, keepdims=True))
    v[:, 11] = np.where(v[:, 11] < 0, -1, 1)
    v[:, :3] /= 1000
    # Check the actual exported precision. Every geometric edge must be used
    # twice with opposite winding, even where the UVs split across the seam.
    _, inverse = np.unique(v[:, :3].astype('f'), axis=0, return_inverse=True)
    ids = inverse.ravel()[f]
    start, end = ids.ravel(), np.roll(ids, -1, axis=1).ravel()
    edges = start * len(v) + end
    assert (start != end).all() and len(np.unique(edges)) == len(edges)
    assert np.array_equal(np.sort(edges), np.sort(end * len(v) + start))
    return v, f


def open_banks(doc, blocks, name):
    if name not in (*WINDOW, "Vulture", "Uziel"):
        raise ValueError(name)
    prim, = doc["meshes"][0]["primitives"]
    skin, = doc["skins"]
    nodes, joints = doc["nodes"], skin["joints"]
    assert joints == list(range(len(nodes)-1))
    assert doc["scenes"][0]["nodes"] == [0, len(joints)]
    slots = {n["name"]: i for i, n in enumerate(nodes)}
    attrs = prim["attributes"]

    def read(index):
        a = doc["accessors"][index]
        dtype = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]
        view = a["bufferView"]
        assert not a.get("byteOffset") and "byteStride" not in doc["bufferViews"][view]
        return np.frombuffer(blocks[view], dtype).reshape(a["count"], -1)

    def write(index, data):
        a = doc["accessors"][index]
        dtype = read(index).dtype
        if dtype.kind == "u":
            assert data.max() <= np.iinfo(dtype).max
        encoded = data.astype(dtype)
        view = a["bufferView"]
        blocks[view] = encoded.tobytes()
        doc["bufferViews"][view]["byteLength"] = len(blocks[view])
        a["count"] = len(data)
        if "min" in a:
            a["min"], a["max"] = encoded.min(0).tolist(), encoded.max(0).tolist()

    faces = read(prim["indices"]).reshape(-1, 3)
    segments = 32 if len(faces) > 30000 else 16
    inverse = read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).copy()
    poses = np.linalg.inv(inverse.astype(float))
    arrays = {k: read(i) for k, i in attrs.items()}
    owners = arrays["JOINTS_0"][:, 0]
    assert (owners[faces] == owners[faces[:, :1]]).all()
    assert (arrays["WEIGHTS_0"] == [1, 0, 0, 0]).all()
    pieces = {}

    def isolate(parent):
        part = faces[owners[faces[:, 0]] == parent]
        ids, remap = np.unique(part.ravel(), return_inverse=True)
        v = np.column_stack([arrays[k][ids] for k in ("POSITION", "NORMAL", "TEXCOORD_0", "TANGENT")]).astype(float)
        v[:, :3] *= 1000
        return v, remap.reshape(-1, 3)

    if name in ("Vulture", "Uziel"):
        parents = ("Roof",) if name == "Uziel" else ("Rack.L", "Rack.R")
        for bone in parents:
            parent = slots[bone]
            centers = [(nodes[k]["name"], poses[k, :3, 3] * 1000)
                       for k in nodes[parent]["children"] if nodes[k]["name"].startswith("Socket.Bank")]
            pieces[parent] = true_bores(*isolate(parent), centers, name, 24 if segments == 32 else 12)

    for side in ("LR" if name in WINDOW else ""):
        parent = slots[("Pod." if name == "Bowman" else "Rack.") + side]
        ref = slots[f"Socket.Bank{side}14"]
        col = slots[f"Socket.Bank{side}09"]
        assert {ref, col} <= set(nodes[parent]["children"])
        # Copy the row's slope and depth; take the inner column's X position.
        marker = deepcopy(nodes[ref])
        marker["name"] = f"Socket.Bank{side}13"
        marker["translation"][0] = nodes[col]["translation"][0]
        pose = poses[ref].copy()
        pose[0, 3] = poses[col, 0, 3]
        shift = 1000 * (pose[:3, 3] - poses[ref, :3, 3])
        if name == "Bowman":
            index = slots[f"Socket.Cap.{side}"]
            assert index in nodes[parent]["children"] and not (owners == index).any()
            nodes[index] = marker
        else:
            # Keep old joint and animation indices stable. Only the trailing
            # mesh node (never animated) moves when a marker is inserted.
            index = len(joints)
            nodes.insert(index, marker)
            nodes[parent]["children"].append(index)
            doc["scenes"][0]["nodes"][1] += 1
            joints.append(index)
            inverse = np.concatenate([inverse, inverse[ref:ref+1]])
        inverse[index] = np.linalg.inv(pose)
        pieces[parent] = transplant(*isolate(parent), pose[:3, 3]*1000, shift, name, segments)

    keep = ~np.isin(owners, list(pieces))
    faces = faces[keep[faces[:, 0]]]
    parts = [np.cumsum(keep)[faces] - 1]
    dest = {k: [v[keep]] for k, v in arrays.items()}
    count = int(keep.sum())
    for parent, (v, tri) in pieces.items():
        parts.append(tri + count)
        count += len(v)
        for k, values in zip(("POSITION", "NORMAL", "TEXCOORD_0", "TANGENT"), np.split(v, (3, 6, 8), axis=1)):
            dest[k].append(values)
        dest["JOINTS_0"].append(np.tile([parent, 0, 0, 0], (len(v), 1)))
        dest["WEIGHTS_0"].append(np.tile([1, 0, 0, 0], (len(v), 1)))
    for k, chunks in dest.items():
        write(attrs[k], np.concatenate(chunks))
    write(prim["indices"], np.concatenate(parts).reshape(-1, 1))
    write(skin["inverseBindMatrices"], inverse.transpose(0, 2, 1).reshape(-1, 16))


def pack(doc, blocks):
    binary = bytearray()
    for view, block in zip(doc["bufferViews"], blocks, strict=True):
        view["byteOffset"] = len(binary)
        binary.extend(block)
        binary.extend(b"\0" * (-len(binary) % 4))
    doc["buffers"][0]["byteLength"] = len(binary)
    meta = json.dumps(doc, separators=(",", ":")).encode()
    meta += b" " * (-len(meta) % 4)
    return (struct.pack("<4sIII4s", b"glTF", 2, 28+len(meta)+len(binary), len(meta), b"JSON")
            + meta + struct.pack("<I4s", len(binary), b"BIN\0") + binary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", help="A new game GLB, or - for standard output")
    args = parser.parse_args()
    doc, blocks, _ = load(args.source)
    open_banks(doc, blocks, args.source.parents[1].name)
    result = pack(doc, blocks)
    if args.output == "-":
        sys.stdout.buffer.write(result)
    else:
        with Path(args.output).open("xb") as output:
            output.write(result)
