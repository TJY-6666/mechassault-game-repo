"""建立 Hi3D 静态母版，保留原始顶点、非重复三角面、逐角 UV 和内嵌 PBR 图片。

/workspace/.kf-blender/bin/python -B tools/owens/master/build.py
/workspace/.kf-blender/bin/python -B tools/owens/master/build.py --check
--test-uller 仅从 Uller 原始 GLB 读取，所有测试输出都在 tmp/owens-master/uller-test。
"""

import argparse
import hashlib
import json
import os
import struct
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def source(path):
    """仅接受 Hi3D 的单图元静态母版，拒绝需要解码或重排的输入。"""
    raw = path.read_bytes()
    magic, version, size, n, kind = struct.unpack_from("<4sIII4s", raw)
    require(
        (magic, version, size, kind) == (b"glTF", 2, len(raw), b"JSON"),
        "GLB 文件头不符",
    )
    doc = json.loads(raw[20 : 20 + n])
    length, kind = struct.unpack_from("<I4s", raw, 20 + n)
    require(kind == b"BIN\0" and 28 + n + length == size, "GLB 数据块不符")
    (buffer,) = doc["buffers"]
    require(
        "uri" not in buffer and 0 <= length - buffer["byteLength"] < 4, "需完整内嵌数据"
    )
    require(
        not doc.get("extensionsRequired")
        and not doc.get("animations")
        and not doc.get("skins"),
        "不支持扩展、动画或蒙皮",
    )
    data = memoryview(raw)[28 + n :]
    (mesh,) = doc["meshes"]
    (prim,) = mesh["primitives"]
    require(prim.get("mode", 4) == 4 and not prim.get("targets"), "需要普通三角网格")

    def view(i):
        v = doc["bufferViews"][i]
        start, count = v.get("byteOffset", 0), v["byteLength"]
        require(
            v["buffer"] == 0
            and 0 <= start < start + count <= buffer["byteLength"]
            and "byteStride" not in v,
            "需要连续且未越界的缓冲区",
        )
        return data[start : start + count]

    def accessor(i, kind, width):
        a = doc["accessors"][i]
        code = a["componentType"]
        require(
            a["type"] == kind
            and "sparse" not in a
            and not a.get("normalized")
            and (code in (5121, 5123, 5125) if width == 1 else code == 5126),
            "不支持的源数据格式",
        )
        dtype = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[code]
        values = np.frombuffer(
            view(a["bufferView"]), dtype, a["count"] * width, a.get("byteOffset", 0)
        )
        require(values.size and np.isfinite(values).all(), "源数据为空或含无效数值")
        return values.reshape(-1, width)

    positions = accessor(prim["attributes"]["POSITION"], "VEC3", 3)
    uv = accessor(prim["attributes"]["TEXCOORD_0"], "VEC2", 2)
    ids = accessor(prim["indices"], "SCALAR", 1).ravel()
    require(
        len(ids) % 3 == 0 and ids.max() < len(positions) == len(uv), "索引或 UV 无效"
    )
    # glTF 的 (x,y,z) 对应 Blender 的 (x,-z,y)，两者纹理原点的 V 相反。
    vertices = positions[:, [0, 2, 1]].copy()
    vertices[:, 1] *= -1
    corners = uv[ids]
    corners[:, 1] = 1 - corners[:, 1]
    mat = doc["materials"][prim["material"]]
    pbr = mat["pbrMetallicRoughness"]
    images = {}
    for role, key in [
        ("BaseColor", "baseColorTexture"),
        ("MetallicRoughness", "metallicRoughnessTexture"),
        ("Normal", "normalTexture"),
        ("Occlusion", "occlusionTexture"),
        ("Emissive", "emissiveTexture"),
    ]:
        info = pbr.get(key) or mat.get(key)
        if info is None:
            continue
        require(info.get("texCoord", 0) == 0, "需要第一 UV 通道")
        entry = doc["images"][doc["textures"][info["index"]]["source"]]
        suffix = {"image/jpeg": ".jpg", "image/png": ".png"}[entry["mimeType"]]
        images[role] = (role + suffix, view(entry["bufferView"]))
    require({"BaseColor", "MetallicRoughness"} <= images.keys(), "缺少 PBR 贴图")
    return sha(raw), vertices, ids, corners, images


def model():
    (ob,) = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    require(
        ob.matrix_world == Matrix.Identity(4) and not ob.modifiers,
        "网格有未处理的变换或修改器",
    )
    return ob


def studio(name, vertices):
    """沿用 Uller 五盏面光源，并按实际网格轮廓计算相机留白。"""
    scene = bpy.context.scene
    ob = model()
    ob.name = ob.data.name = name
    center = Vector((vertices.max(0) + vertices.min(0)) / 2)
    scale = float(np.ptp(vertices, axis=0).max())
    require(scale > 0, "空网格")
    scene.world = bpy.data.worlds.new("Studio")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.64, 0.73, 0.88, 1)
    bg.inputs[1].default_value = 0.56
    lights = bpy.data.collections.new("Studio")
    scene.collection.children.link(lights)

    def point(data, pos):
        obj = bpy.data.objects.new(data.name, data)
        obj.location = center + Vector(pos) * scale
        obj.rotation_euler = (-Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        lights.objects.link(obj)
        obj.hide_set(True)
        return obj

    for label, pos, power, size, rgb in [
        ("Key", (-1.45, -1.7, 1.9), 100, 1.65, (1, 0.9, 0.77)),
        ("Fill", (1.6, -1.15, 0.35), 48, 1.4, (0.66, 0.81, 1)),
        ("Rim", (0.45, 1.1, 1.45), 110, 1.2, (0.72, 0.86, 1)),
        ("Back", (-1.4, 1.1, 0.1), 45, 1.6, (1, 0.88, 0.74)),
        ("Front", (-0.65, -1, -0.6), 12, 1, (1, 0.91, 0.84)),
    ]:
        light = bpy.data.lights.new(label, "AREA")
        light.energy, light.shape, light.size, light.color = (
            power * scale**2,
            "DISK",
            size * scale,
            rgb,
        )
        point(light, pos)
    cam = point(bpy.data.cameras.new("Review"), (-1.6, -2.65, 0.65))
    scene.camera = cam
    cam.data.type = "ORTHO"
    local = (vertices - np.array(center)) @ np.array(cam.rotation_euler.to_matrix())
    cam.data.ortho_scale = float(np.abs(local[:, :2]).max() * 2 / 0.88)
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 10
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = scene.render.resolution_y = 1100
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.film_transparent = True
    scene.render.filepath = f"//renders/{name}.png"
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.overlay.show_overlays = False
                space.shading.color_type = "TEXTURE"
                space.region_3d.view_rotation = cam.rotation_euler.to_quaternion()
                space.region_3d.view_distance = 1.75 * scale
                space.region_3d.view_location = center
                space.region_3d.view_perspective = "ORTHO"
                space.clip_start = 0.001
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)


def verify(path, source_hash, vertices, ids, corners, images):
    bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
    scene, me = bpy.context.scene, model().data
    require(scene["source_sha256"] == source_hash, "母版与源 GLB 不匹配")
    dropped = {}
    if len(me.loops) == len(ids) - 3:
        # Blender glTF 读取器会舍弃共用相同顶点的反向重面。只允许明确
        # 验证过的独立双面三角碎片，其余面、顶点顺序和 UV 仍须逐一相等。
        faces = ids.reshape(-1, 3)
        repeated = np.flatnonzero((faces[1:] == faces[:-1, [0, 2, 1]]).all(1)) + 1
        require(len(repeated) == 1, "无法唯一确定反向重面")
        face = int(repeated[0])
        require(
            (np.bincount(ids)[faces[face]] == 2).all(),
            "重面与其他几何体共用顶点",
        )
        dropped = {"source_triangles": len(faces), "omitted_reverse_face_index": face}
        skip = slice(3 * face, 3 * face + 3)
        ids = np.delete(ids, skip)
        corners = np.delete(corners, skip, axis=0)
    require(
        len(me.polygons) * 3 == len(me.loops) == len(ids) and len(me.uv_layers) == 1,
        "面数或 UV 层数变化",
    )
    for collection, prop, expected in [
        (me.vertices, "co", vertices),
        (me.loops, "vertex_index", ids),
        (me.uv_layers.active.data, "uv", corners),
    ]:
        actual = np.empty(expected.shape, "i" if prop == "vertex_index" else "f")
        collection.foreach_get(prop, actual.ravel())
        require(np.array_equal(actual, expected), f"{prop} 与源 GLB 不一致")
    (material,) = me.materials
    (shader,) = [
        node for node in material.node_tree.nodes if node.type == "BSDF_PRINCIPLED"
    ]
    packed = {sha(im.packed_file.data): im for im in bpy.data.images if im.packed_file}
    report = {}
    for role, (filename, raw) in images.items():
        digest = sha(raw)
        require(digest in packed, f"{role} 内嵌图片不一致")
        im = packed[digest]
        space = "sRGB" if role in ("BaseColor", "Emissive") else "Non-Color"
        require(
            im.colorspace_settings.name == space and min(im.size) > 0,
            f"{role} 色彩空间或尺寸异常",
        )
        report[role] = {
            "file": "textures/" + filename,
            "size": im.size[:],
            "space": space,
            "sha256": digest,
        }
    base = shader.inputs["Base Color"].links[0].from_node
    require(base.image == packed[report["BaseColor"]["sha256"]], "基础色贴图连接错误")
    for socket, channel in (("Roughness", "Green"), ("Metallic", "Blue")):
        link = shader.inputs[socket].links[0]
        tex = link.from_node.inputs[0].links[0].from_node
        require(
            link.from_socket.name == channel
            and tex.image == packed[report["MetallicRoughness"]["sha256"]],
            f"{socket} 通道连接错误",
        )
    cam = scene.camera
    require(cam and cam.data.type == "ORTHO", "需要正交相机")
    view = (vertices - np.array(cam.location)) @ np.array(cam.matrix_world.to_3x3())
    fill = float(np.abs(view[:, :2]).max() * 2 / cam.data.ortho_scale)
    require(
        fill < 1
        and (-view[:, 2] > cam.data.clip_start).all()
        and (-view[:, 2] < cam.data.clip_end).all(),
        "相机裁切了网格",
    )
    return {
        **dropped,
        "blender": bpy.app.version_string,
        "glb_sha256": source_hash,
        "blend_sha256": sha(path.read_bytes()),
        "vertices": len(vertices),
        "triangles": len(ids) // 3,
        "uv_corners": len(corners),
        "dimensions_xyz": np.ptp(vertices, axis=0).tolist(),
        "camera_fill": fill,
        "images": report,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="只读复检工程与下载包")
    mode.add_argument(
        "--render", action="store_true", help="按母版默认视角在临时目录输出透明背景 PNG"
    )
    parser.add_argument(
        "--test-uller", action="store_true", help="只用 Uller 原始 GLB 做隔离测试"
    )
    parser.add_argument("--name", default="Owens", help="art 下的机体目录")
    args = parser.parse_args()
    name = "Uller" if args.test_uller else args.name
    require(all(w.isalpha() for w in name.split(" ")), "机体名格式不正确")
    slug = name.lower().replace(" ", "-")
    work = (
        ROOT
        / "tmp"
        / ("owens-master/uller-test" if args.test_uller else slug + "-master")
    )
    glb = ROOT / "art" / name / "Hi3D" / (name + "-Hi3D.glb")
    blend = (work if args.test_uller else glb.parent) / glb.with_suffix(".blend").name
    source_data = source(glb)
    if not args.check:
        work.mkdir(parents=True, exist_ok=True)
        if not blend.exists():
            with TemporaryDirectory(dir=work) as tmp:
                bpy.ops.wm.read_factory_settings(use_empty=True)
                bpy.ops.import_scene.gltf(
                    filepath=str(glb), merge_vertices=False, import_shading="SMOOTH"
                )
                studio(name, source_data[1])
                bpy.context.scene["source_sha256"] = source_data[0]
                bpy.ops.file.pack_all()
                temp = Path(tmp) / blend.name
                bpy.ops.wm.save_as_mainfile(filepath=str(temp), compress=True)
                verify(temp, *source_data)
                # 复检后才创建正式文件。目标已存在时，硬链接会失败，不覆盖已有工程。
                os.link(temp, blend)
    result = verify(blend, *source_data)
    manifest = work / "report.json"
    files = []
    for filename, raw in source_data[-1].values():
        path = work / "textures" / filename
        if not args.check:
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(raw)
        require(path.read_bytes() == raw, f"解包贴图不符 {filename}")
        files.append((path, "textures/" + filename))
    if not args.check:
        manifest.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    require(
        json.loads(manifest.read_text()) == json.loads(json.dumps(result)),
        "工程与复检记录不同",
    )
    files.append((manifest, manifest.name))
    for suffix, members in [
        ("Textures", files),
        ("Hi3D", files + [(glb, glb.name), (blend, blend.name)]),
    ]:
        archive = work / f"{name}-{suffix}.zip"
        if not args.check:
            with ZipFile(archive, "w") as pack:
                for path, entry in members:
                    pack.write(path, entry)
        with ZipFile(archive) as pack:
            require(pack.namelist() == [entry for _, entry in members], "归档清单不符")
            for path, entry in members:
                require(pack.read(entry) == path.read_bytes(), f"解包内容不符 {entry}")
    if args.render:
        bpy.context.scene.render.filepath = str(work / (name + ".png"))
        bpy.ops.render.render(write_still=True)
    print("已复检", blend, json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
