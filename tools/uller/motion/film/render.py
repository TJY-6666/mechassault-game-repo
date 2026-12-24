"""Render Uller's motion playlist with synchronized mechanics on the proving ground."""

import argparse
import io
import json
import subprocess
import sys
import time
from pathlib import Path

import moderngl as gl
import numpy as np
from camera import Camera, camera, unit
from PIL import Image
from playback import FPS, HERE, OUT, REPO, Sequence

sys.path.insert(0, str(REPO / "tools/kf-walk"))
import runway
from foley import soundtrack

MATERIALS = REPO / "tools/uller/walk/film"
VERTEX = (MATERIALS / "lit.vert").read_text()
TIC = time.monotonic()


def stamp(*items):
    print(round(time.monotonic() - TIC, 2), *items, flush=True)


def matrix(r):
    return np.ascontiguousarray(r.swapaxes(-1, -2), dtype="f").tobytes()


def screen_lighting(seq, scratch, ctx):
    """Set up the same tangent-space material, PBR maps and scenery used by Walk."""
    lit = ctx.program(
        vertex_shader=VERTEX, fragment_shader=(MATERIALS / "lit.frag").read_text()
    )
    for index, key in enumerate(("albedo", "mr", "bump")):
        raster = seq.buffer(seq.doc["images"][index]["bufferView"])
        rgb = Image.open(io.BytesIO(raster)).convert("RGB")
        tex = ctx.texture(rgb.size, 3, rgb.tobytes())
        tex.build_mipmaps()
        tex.anisotropy = 2
        tex.use(index)
        lit[key].value = index
    # Concrete and props are completely static. Only the mech and camera move.
    lit["travel"].value = 0
    lit["world"].write(matrix(np.eye(4)))
    cache = scratch / "terrain.npy"
    if not cache.exists():
        np.save(cache, runway.build())
    city = ctx.vertex_array(
        lit, [(ctx.buffer(np.load(cache).tobytes()), "3f 3f 3f", "p", "normal", "tint")]
    )
    plane = np.array(
        [
            [i * 168, j * 168, -0.002, 0, 0, 1]
            for i, j in [(-1, -1), (1, -1), (-1, 1), (1, 1)]
        ],
        "f",
    )
    floor = ctx.vertex_array(
        lit, [(ctx.buffer(plane.tobytes()), "3f 3f", "p", "normal")]
    )
    return lit, city, floor


class Studio:
    def __init__(self, seq, cam, scratch, width, effect=None):
        self.seq = seq
        self.cam = cam
        self.size = (width, width * 9 // 16)
        ctx = self.ctx = gl.create_standalone_context(require=430, backend="egl")
        stamp(ctx.info["GL_RENDERER"], *self.size)
        lit, self.city, self.floor = screen_lighting(seq, scratch, ctx)
        self.lit = lit
        shadow = ctx.program(
            vertex_shader=VERTEX, fragment_shader="#version 430\nvoid main(){}"
        )
        self.shadow = shadow
        self.effect = effect
        post_src = (HERE / "post.frag").read_text()
        self.post = post = ctx.program(
            vertex_shader="""#version 430
out vec2 st;
void main(){
  st=vec2(gl_VertexID%2,gl_VertexID/2);
  gl_Position=vec4(st*2.-1.,0.,1.);
}""",
            fragment_shader=effect.shader(post_src) if effect else post_src,
        )
        self.quad = ctx.vertex_array(post, [])
        nd = ctx.texture(self.size, 4, dtype="f2")
        nd.filter = gl.NEAREST, gl.NEAREST
        nd.repeat_x = nd.repeat_y = False
        beauty = ctx.texture(self.size, 4, dtype="f2")
        self.surface = ctx.framebuffer([beauty, nd], ctx.depth_renderbuffer(self.size))
        self.output = ctx.simple_framebuffer(self.size, components=3)
        zmap = ctx.depth_texture((1792, 1792))
        zmap.repeat_x = zmap.repeat_y = False
        zmap.filter = gl.LINEAR, gl.LINEAR
        self.depth = ctx.framebuffer(depth_attachment=zmap)
        for unit_id, (tex, prog, key) in enumerate(
            [(zmap, lit, "zmap"), (beauty, post, "beauty"), (nd, post, "nd")], 3
        ):
            tex.use(unit_id)
            prog[key].value = unit_id
        vb = ctx.buffer(seq.vertices.astype("f").tobytes())
        ib = ctx.buffer(seq.indices.tobytes())
        self.mech = ctx.vertex_array(
            lit, [(vb, "3f 3f 2f 4f 1f", "p", "normal", "uv", "tangent", "joint")], ib
        )
        self.occluder = ctx.vertex_array(shadow, [(vb, "3f 36x 1f", "p", "joint")], ib)
        sun = unit(np.array([0.87, -0.63, 1.17]))
        lit["lightDir"].value = post["L"].value = tuple(sun)
        # Anchor the shadow map to the runway, eliminating moving shadow jitter.
        loc = np.mean(seq.root, axis=0) + [0, 0, 3.63]
        depth = camera(sun * 9 + loc, loc, 11.7, True)
        lit["sunPV"].write(matrix(depth))
        shadow["PV"].write(matrix(depth))
        stamp("Ready")

    def draw(self, frame):
        ctx, lit, post = self.ctx, self.lit, self.post
        skin = matrix(self.seq.skin[frame])
        eye, look, height = self.cam.pose(frame)
        pv, rays = camera(eye, look, height)
        ctx.enable(gl.DEPTH_TEST)
        self.depth.use()
        self.depth.clear(depth=1)
        self.shadow["mode"].value = 0
        self.shadow["bones"].write(skin)
        self.occluder.render()
        self.surface.use()
        self.surface.clear(0, 0, 0, 0, depth=1)
        lit["PV"].write(matrix(pv))
        lit["eye"].value = tuple(eye)
        lit["feet"].value = [tuple(f) for f in self.seq.feet[frame]]
        lit["mode"].value = 0
        lit["bones"].write(skin)
        self.mech.render()
        lit["mode"].value = 3
        self.city.render()
        lit["mode"].value = 2
        self.floor.render(gl.TRIANGLE_STRIP)
        self.output.use()
        ctx.disable(gl.DEPTH_TEST)
        post["rays"].write(matrix(rays))
        post["sec"].value = frame / FPS
        post["eye"].value = tuple(eye)
        strikes = [
            (*s.point, (frame - s.frame) / FPS, s.weight)
            for s in self.seq.strikes
            if 0 <= frame - s.frame < 1.42 * FPS
        ]
        assert len(strikes) <= 3
        post["count"].value = len(strikes)
        post["contacts"].value = strikes + [(0.0, 0.0, 0.0, 0.0)] * (3 - len(strikes))
        if self.effect:
            self.effect.update(frame, post)
        self.quad.render(gl.TRIANGLE_STRIP, vertices=4)
        return self.output.read(components=3, alignment=1)

    def still(self, raw, path):
        Image.frombytes("RGB", self.size, raw).transpose(
            Image.Transpose.FLIP_TOP_BOTTOM
        ).save(path)


def encode(studio, wav, output=OUT / "Uller-Motion.mp4", stills=None):
    temporary = output.with_suffix(".part.mp4")
    dimensions = f"{studio.size[0]}x{studio.size[1]}"
    enc = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        dimensions,
        "-r",
        str(FPS),
        "-i",
        "-",
        "-i",
        str(wav),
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
        "17",
        "-preset",
        "fast",
        "-c:a",
        "aac",
        "-b:a",
        "224k",
        "-movflags",
        "+faststart",
        str(temporary),
    ]
    if stills is None:
        stills = {235: "Uller-Motion.png", 1011: "Airborne.png"}
    with subprocess.Popen(enc, stdin=subprocess.PIPE) as proc:
        for frame in range(len(studio.seq.pose)):
            pixels = studio.draw(frame)
            proc.stdin.write(pixels)
            if frame in stills:
                studio.still(pixels, output.parent / stills[frame])
            if not frame % 60:
                stamp(frame)
    if proc.returncode:
        raise RuntimeError("FFmpeg could not write the motion showcase.")
    temporary.replace(output)
    stamp("Saved", output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", type=Path, default=OUT / "Uller-Motion-LOD0.glb")
    parser.add_argument("--scratch", type=Path, default=REPO / "tmp/uller-motion-film")
    parser.add_argument("--width", type=int, default=1440)
    parser.add_argument("--test", type=int, nargs="+")
    parser.add_argument("--audio-only", action="store_true")
    args = parser.parse_args()
    args.scratch.mkdir(parents=True, exist_ok=True)
    seq = Sequence(args.model, json.loads((OUT / "motion.json").read_text()))
    seq.print_schedule()
    cam = Camera(seq)
    wav = args.scratch / "motion.wav"
    if not args.test:
        soundtrack(seq, cam, wav)
        stamp("Audio", wav)
    if args.audio_only:
        return
    studio = Studio(seq, cam, args.scratch, args.width)
    if args.test:
        for frame in args.test:
            studio.still(studio.draw(frame), args.scratch / f"shot{frame:04}.png")
            stamp(frame)
    else:
        encode(studio, wav)


if __name__ == "__main__":
    main()
