"""Film the exported Uller walk GLB on the Kit Fox proving ground (ModernGL EGL)."""

import argparse
import io
import json
import struct
import subprocess
import sys
import time
from math import cos, exp, radians, sin
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation, Slerp

base = Path(__file__).resolve().parent
repo = base.parents[3]
out = repo / "art/Uller/Walk"
sys.path.insert(0, str(repo / "tools/kf-walk"))
import runway

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--model", type=Path, default=out / "Uller-Walk-LOD0.glb")
parser.add_argument("--scratch", type=Path, default=repo / "tmp/uller-film")
parser.add_argument("--test", type=int, nargs="+")
parser.add_argument("--audio", type=Path)
parser.add_argument("--width", type=int, default=1440)
args = parser.parse_args()
args.scratch.mkdir(parents=True, exist_ok=True)
tic = time.time()


def stamp(*s):
    print(round(time.time() - tic, 2), *s, flush=True)


W = args.width
H = W * 9 // 16
data = args.model.read_bytes()
length = struct.unpack_from("<I", data, 12)[0]
doc = json.loads(data[20 : 20 + length])


def buf(i):
    d = doc["bufferViews"][i]
    start = 28 + length + d.get("byteOffset", 0)
    return memoryview(data)[start : start + d["byteLength"]]


def read(i):
    d = doc["accessors"][i]
    return np.frombuffer(
        buf(d["bufferView"]), {5121: "u1", 5125: "<u4", 5126: "<f4"}[d["componentType"]]
    ).reshape(d["count"], -1)


skin = doc["skins"][0]
nodes = doc["nodes"]
clip = next(action for action in doc["animations"] if action["name"] == "Walk Forward")
bind = read(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
bones = skin["joints"]
names = [nodes[i]["name"] for i in bones]
assert len(bones) == 42 and bones == list(range(42))


def build_motion():
    timeline = np.arange(61) / 30.0
    pose = np.repeat(np.eye(4)[None, None, :, :], len(bones), axis=1).repeat(
        len(timeline), axis=0
    )
    for i in bones:
        pose[:, i, :3, :3] = Rotation.from_quat(nodes[i]["rotation"]).as_matrix()
        pose[:, i, :3, 3] = nodes[i]["translation"]
    for c in clip["channels"]:
        s = clip["samplers"][c["sampler"]]
        t = read(s["input"]).flatten()
        key = c["target"]
        values = read(s["output"])
        if key["path"] == "rotation":
            pose[:, key["node"], :3, :3] = Slerp(t, Rotation.from_quat(values))(
                timeline
            ).as_matrix()
        elif key["path"] == "translation":
            pose[:, key["node"], :3, 3] = np.array(
                [np.interp(timeline, t, x) for x in values.T]
            ).T
    for i in bones:
        for j in nodes[i].get("children", []):
            pose[:, j] = pose[:, i] @ pose[:, j]
    # glTF is +Y up and +Z forward. Keep the root near the camera by
    # applying its travel to the ground, runway objects and impact clouds.
    scale = 8.0
    speed = (pose[-1, 0, 2, 3] - pose[0, 0, 2, 3]) * 0.5 * scale
    stamp(clip["name"], speed, "travel / s")
    pose[:, :, 2, 3] -= timeline[:, None] * speed / scale
    conv = np.array(
        [
            [scale, 0, 0, -0.08],
            [0, 0, -scale, -0.51],
            [0, scale, 0, -scale * doc["scenes"][0]["extras"]["ground"]],
            [0, 0, 0, 1.0],
        ]
    )
    return speed, conv @ pose


speed, motion = build_motion()
poses = motion @ bind
feet = motion[:, :, :3, 3][:, [names.index("Foot.L"), names.index("Foot.R")]]


def camera(eye, target, height, ortho=False):
    z = unit(eye - target)
    x = unit(np.cross([0, 0, 1], z))
    y = np.cross(z, x)
    R = np.stack([x, y, z])
    view = np.eye(4)
    view[:3, :3] = R
    view[:3, 3] = -R @ eye
    if ortho:
        return np.diag([1 / height, 1 / height, -0.04, 1.0]) @ view
    h = height * 0.5 / np.linalg.norm(eye - target)
    w = h * W / H
    n = 0.2
    f = 190.0
    ray = np.array([R[0] * w, R[1] * h, -R[2]]).T
    return np.array(
        [
            [1 / w, 0, 0, 0],
            [0, 1 / h, 0, 0],
            [0, 0, -(f + n) / (f - n), -2 * f * n / (f - n)],
            [0, 0, -1, 0],
        ]
    ) @ view, ray


def unit(a):
    return a / np.linalg.norm(a)


def v(x, y, z):
    return np.array([x, y, z], dtype="d")


def m(r):
    return np.ascontiguousarray(r.swapaxes(-1, -2), dtype="f").tobytes()


def setv(p, k, a):
    p[k].value = tuple(map(float, a))


def shader(name):
    return (base / name).read_text()


ctx = gl.create_standalone_context(require=430, backend="egl")
stamp(ctx.info["GL_RENDERER"])
lit = ctx.program(vertex_shader=shader("lit.vert"), fragment_shader=shader("lit.frag"))
shad = ctx.program(
    vertex_shader=shader("lit.vert"),
    fragment_shader="""#version 430
void main(){}""",
)
post = ctx.program(
    vertex_shader="""#version 430
out vec2 st;void main(){st=vec2(gl_VertexID%2,gl_VertexID/2);gl_Position=vec4(st*2.-1.,0.,1.);}""",
    fragment_shader=shader("post.frag"),
)
quad = ctx.vertex_array(post, [])
nd = ctx.texture((W, H), 4, dtype="f2")
nd.filter = gl.NEAREST, gl.NEAREST
nd.repeat_x = nd.repeat_y = False
beauty = ctx.texture((W, H), 4, dtype="f2")
surface = ctx.framebuffer(
    color_attachments=[beauty, nd], depth_attachment=ctx.depth_renderbuffer((W, H))
)
output = ctx.simple_framebuffer((W, H), components=3)
shadow = ctx.depth_texture((1536, 1536))
shadow.repeat_x = shadow.repeat_y = False
shadow.filter = gl.LINEAR, gl.LINEAR
shadow_fbo = ctx.framebuffer(depth_attachment=shadow)
textures = []
for i, name in enumerate(["albedo", "mr", "bump"]):
    rgb = Image.open(io.BytesIO(buf(doc["images"][i]["bufferView"]))).convert("RGB")
    tex = ctx.texture(rgb.size, 3, rgb.tobytes())
    tex.build_mipmaps()
    tex.anisotropy = 2
    tex.use(i)
    textures.append(tex)
    lit[name].value = i
shadow.use(3)
lit["zmap"].value = 3
beauty.use(4)
nd.use(5)
post["nd"].value = 5
post["beauty"].value = 4
pr = doc["meshes"][0]["primitives"][0]
a = pr["attributes"]
# One bone per vertex, including the sliding hydraulic rods.
if not np.all(read(a["WEIGHTS_0"]) == [1, 0, 0, 0]):
    raise ValueError("This shader expects rigid parts with a single joint influence.")
V = np.column_stack(
    [read(a[k]) for k in ("POSITION", "NORMAL", "TEXCOORD_0", "TANGENT")]
    + [read(a["JOINTS_0"])[:, 0]]
)
vb = ctx.buffer(V.astype("f").tobytes())
ib = ctx.buffer(read(pr["indices"]).astype("i").tobytes())
va = ctx.vertex_array(
    lit, [(vb, "3f 3f 2f 4f 1f", "p", "normal", "uv", "tangent", "joint")], ib
)
vs = ctx.vertex_array(shad, [(vb, "3f 36x 1f", "p", "joint")], ib)
stamp(len(V), "vertices")
cache = args.scratch / "terrain.npy"
if not cache.exists():
    np.save(cache, runway.build())
rocks = ctx.buffer(np.load(cache).tobytes())
city = ctx.vertex_array(lit, [(rocks, "3f 3f 3f", "p", "normal", "tint")])
plane = ctx.buffer(
    np.array(
        [
            [i * 168, j * 168, -0.002, 0, 0, 1]
            for i, j in [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        ],
        "f",
    ).tobytes()
)
ground = ctx.vertex_array(lit, [(plane, "3f 3f", "p", "normal")])
sun = unit(v(0.87, -0.63, 1.17))
depth = camera(sun * 9 + v(0, 0, 3.83), v(0, 0, 3.83), 8.67, True)
setv(lit, "lightDir", sun)
setv(post, "L", sun)
lit["sunPV"].write(m(depth))
shad["PV"].write(m(depth))
post["speed"].value = speed
post["contacts"].value = [tuple(feet[i * 30, i, :2]) for i in range(2)]
stamp("Ready")


def shot(sec):
    if sec < 4.0:
        a = radians(26 + 22 * sec / 4)
        dist = 19.8
        eye = v(dist * sin(a), -dist * cos(a), 2.66 + sec * 0.258)
        look = v(0, -0.16, 3.92)
        height = 10.7
    elif sec < 7.0:
        a = radians(80 + 6.5 * (sec - 4))
        dist = 25.1
        eye = v(dist * sin(a), -dist * cos(a), 3.02)
        look = v(0, -0.49, 3.9)
        height = 10.32
    elif sec < 9.0:
        a = radians(116 + 13 * (sec - 7))
        dist = 12.24
        eye = v(dist * sin(a), -dist * cos(a), 1.52)
        look = v(0, 0.04, 2.04)
        height = 5.81
    else:
        a = radians(207 + 9 * (sec - 9))
        dist = 19.3
        eye = v(dist * sin(a), -dist * cos(a), 3.38 + 0.54 * (sec - 9))
        look = v(0, -0.21, 3.88)
        height = 10.61
    t = sec % 1
    eye[2] += 0.035 * exp(-8 * t) * sin(t * 39)
    look[2] -= 0.022 * exp(-7 * t) * sin(t * 34)
    return eye, look, height


def draw(frame):
    sec = frame / 30
    step = frame % 60
    travel = sec * speed
    skin = m(poses[step])
    eye, look, height = shot(sec)
    PV, rays = camera(eye, look, height)
    t = np.eye(4)
    t[1, 3] = travel
    ctx.enable(gl.DEPTH_TEST)
    shadow_fbo.use()
    shadow_fbo.clear(depth=1.0)
    shad["mode"].value = 0
    shad["bones"].write(skin)
    vs.render()
    surface.use()
    surface.clear(0, 0, 0, 0, depth=1.0)
    lit["PV"].write(m(PV))
    setv(lit, "eye", eye)
    lit["travel"].value = travel
    lit["feet"].value = [tuple(f) for f in feet[step]]
    lit["mode"].value = 0
    lit["bones"].write(skin)
    va.render()
    lit["world"].write(m(t))
    lit["mode"].value = 3
    city.render()
    lit["world"].write(m(np.eye(4)))
    lit["mode"].value = 2
    ground.render(gl.TRIANGLE_STRIP)
    output.use()
    ctx.disable(gl.DEPTH_TEST)
    post["rays"].write(m(rays))
    post["sec"].value = sec
    post["travel"].value = travel
    setv(post, "eye", eye)
    quad.render(gl.TRIANGLE_STRIP, vertices=4)
    return output.read(components=3, alignment=1)


if args.test:
    for frame in args.test:
        b = draw(frame)
        Image.frombytes("RGB", (W, H), b).transpose(
            Image.Transpose.FLIP_TOP_BOTTOM
        ).save(args.scratch / f"pass{frame:03}.png")
        stamp(frame)
else:
    if not args.audio or not args.audio.is_file():
        parser.error("Supply --audio with a WAV file, or --test with frame numbers.")
    enc = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        str(W) + "x" + str(H),
        "-r",
        "30",
        "-i",
        "-",
        "-i",
        str(args.audio),
        "-vf",
        "vflip,scale=1280:720:flags=lanczos:out_color_matrix=bt709,format=yuv420p",
        "-colorspace",
        "bt709",
        "-color_trc",
        "bt709",
        "-color_primaries",
        "bt709",
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-crf",
        "16",
        "-preset",
        "fast",
        "-c:a",
        "aac",
        "-b:a",
        "224k",
        "-movflags",
        "+faststart",
        str(out / "Uller-Walk.mp4"),
    ]
    ffproc = subprocess.Popen(enc, stdin=subprocess.PIPE)
    for frame in range(360):
        b = draw(frame)
        ffproc.stdin.write(b)
        if frame in (68, 248):
            Image.frombytes("RGB", (W, H), b).transpose(
                Image.Transpose.FLIP_TOP_BOTTOM
            ).save(out / ("Uller-Walk.png" if frame == 68 else "Suspension.png"))
        if frame % 30 == 0:
            stamp(frame)
    ffproc.stdin.close()
    if ffproc.wait() != 0:
        raise RuntimeError("FFmpeg failed to encode the walk film.")
    stamp("done")
