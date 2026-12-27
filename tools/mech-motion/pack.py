"""Verify the animated package on disk, decode both MP4 tracks, create a portable archive."""

import argparse
import base64
import hashlib
import json
import subprocess
import zipfile
from pathlib import Path

import numpy as np


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def validate(folder, stem):
    manifest = json.loads((folder / "motion.json").read_text())
    frames = {c["name"]: c["frames"] for c in manifest["clips"]}
    total = sum(frames[c] for c in manifest["playlist"])
    duration = total / manifest["fps"]
    film = folder / (stem + ".mp4")
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(film)]
        )
    )["streams"]
    v, a = streams
    assert (v["codec_name"], v["width"], v["height"], int(v["nb_frames"])) == (
        "h264",
        1280,
        720,
        total,
    )
    assert (a["codec_name"], a["channels"], a["sample_rate"]) == ("aac", 2, "48000")
    assert all(abs(float(x["duration"]) - duration) < 0.03 for x in streams)
    ffmpeg = ["ffmpeg", "-v", "error", "-xerror", "-threads", "2", "-i", str(film)]
    subprocess.run([*ffmpeg, "-map", "0:v", "-f", "null", "-"], check=True)
    pcm = np.frombuffer(
        subprocess.check_output([*ffmpeg, "-map", "0:a", "-f", "f32le", "-"]), "<f4"
    ).reshape(-1, 2)
    level = np.sqrt(np.mean(pcm**2, axis=0))
    assert np.isfinite(pcm).all() and (level > 0.01).all() and np.max(abs(pcm)) < 1
    assert np.max(abs(pcm[:, 0] - pcm[:, 1])) > 0.01
    if manifest["mech"] in {"Puma", "Uziel", "Belial", "Mad Dog", "Mad Cat", "Timber Wolf", "Atlas", "Prometheus", "Ragnarok", "Ymir"}:
        cues = manifest["playlist"]
        start = sum(frames[name] for name in cues[: cues.index("Recoil")])
        samples = 48000 // manifest["fps"]
        shot = pcm[start * samples : (start + frames["Recoil"]) * samples].reshape(
            -1, samples, 2
        )
        rms = np.sqrt(np.mean(shot**2, axis=(1, 2)))
        attack = np.flatnonzero(rms > 0.26)
        if manifest["mech"] in {"Mad Dog", "Mad Cat", "Timber Wolf", "Atlas", "Prometheus", "Ragnarok", "Ymir"}:
            second = 22 if manifest["mech"] == "Mad Dog" else 27
            assert len(attack) and attack.min() == 10 and second in attack
            assert all(
                10 <= frame <= 14 or second <= frame <= second + 4 for frame in attack
            )
        else:
            assert len(attack) and 20 <= attack.min() <= 22 and attack.max() < 27
        assert rms.min() > 0.01
    page = (folder / "Inspect.html").read_bytes()
    data = page.split(b'id="inline">', 1)[1].split(b"</script>", 1)[0]
    assert (
        base64.b64decode(data, validate=True)
        == (folder / (stem + "-LOD0.glb")).read_bytes()
    )
    print(
        stem,
        total,
        duration,
        "seconds, stereo RMS",
        level,
        "peak",
        abs(pcm).max(),
        flush=True,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name")
    parser.add_argument("--output", type=Path, default=Path("tmp"))
    args = parser.parse_args()
    stem = args.name + "-Motion"
    folder = Path(__file__).resolve().parents[2] / "art" / args.name / "Motion"
    validate(folder, stem)
    files = [
        folder / (stem + suffix)
        for suffix in [".blend", ".mp4", ".png", *[f"-LOD{i}.glb" for i in range(4)]]
    ]
    files.extend(
        folder / k
        for k in ["Hydraulics.png", "Inspect.html", "motion.json", "checks.json"]
    )
    files.append(
        folder.parent / "GameReady" / "Collision" / f"{args.name}-Collision.glb"
    )
    if any(
        c["name"] == "Airborne"
        for c in json.loads((folder / "motion.json").read_text())["clips"]
    ):
        files.append(folder / "Airborne.png")
    summary = "\n".join(f"{digest(f)}  {f.name}" for f in files) + "\n"
    (folder / "SHA256SUMS").write_text(summary)
    args.output.mkdir(parents=True, exist_ok=True)
    target = args.output / (stem + ".zip")
    tmp = target.with_suffix(".zip.tmp")
    mount = (
        "左右臂端的 Muzzle 标记双 PPC，Thruster 标记背部跳喷口，其余开口用途待核。"
        if args.name == "Uziel"
        else "两臂 Muzzle 为推定的高斯炮口，Thruster 位于后背下缘。激光与导弹开口待核。"
        if args.name == "Belial"
        else "Muzzle 为两侧长管，RingAux 为机首短管。Cap 对应四个补绘封盖，实际发射位置待核。"
        if args.name == "Mad Dog"
        else "每个 Socket 仅标记对应开口的几何轴心，不指派武器。"
    )
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED) as out:
        for f in files:
            out.write(f, f.name)
        out.writestr("SHA256SUMS", summary)
        out.writestr(
            "使用说明.txt",
            f"{args.name}   /   {len(json.loads((folder / 'motion.json').read_text())['clips'])} 段动作\n\n双击 Inspect.html 断网旋转、逐帧和检查液压。按空格暂停，方向键逐帧，B 显示骨架。\n单独打开 {stem}.mp4 播放有声样片。Blender 4.5.3 可打开 {stem}.blend。\n四级 GLB 均已嵌入贴图与动作。碰撞 GLB 是独立刚体代理。\n{mount}\n",
        )
    with zipfile.ZipFile(tmp) as z:
        assert z.testzip() is None and len(z.namelist()) == len(files) + 2
        for path in files:
            assert hashlib.sha256(z.read(path.name)).hexdigest() == digest(path)
    tmp.replace(target)
    print(target, target.stat().st_size, digest(target))


if __name__ == "__main__":
    main()
