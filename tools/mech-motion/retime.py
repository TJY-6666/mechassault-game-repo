"""Reuse the workshop mechanical effects on matching ground and flight actions."""

import json
import subprocess
import wave
from pathlib import Path

BASE = Path(__file__).resolve().parents[2] / "art/Uller/Motion"


def flight_audio(manifest, dest):
    """Fit flight time and align a single release to the existing impact."""
    original = json.loads((BASE / "motion.json").read_text())
    assert manifest["fps"] == original["fps"] == 30
    assert manifest["playlist"] == original["playlist"]
    rate = 48000
    per_frame = rate // manifest["fps"]

    def counts(lib):
        lengths = {clip["name"]: clip["frames"] for clip in lib["clips"]}
        return [lengths[key] * per_frame for key in lib["playlist"]]

    src, target = counts(original), counts(manifest)
    pos = original["playlist"].index("Airborne")
    assert src[:pos] == target[:pos] and src[pos + 1 :] == target[pos + 1 :]
    a, b = sum(src[:pos]), sum(src[: pos + 1])
    # Keep the attack of the landing sound exactly at the next action boundary.
    n = target[pos]
    tempo = (b - a) / n
    assert 0.5 <= tempo <= 2
    if manifest["mech"] in {"Puma", "Uziel", "Belial"}:
        # The source has two impacts at clip frames 10 and 27. Keep only
        # the latter, shifting its attack to frame 20 without pitch change.
        recoil = original["playlist"].index("Recoil")
        assert src[recoil] == 54 * per_frame
        r = sum(src[:recoil])
        fade = 384
        intro = 18 * per_frame + fade
        decay = 23 * per_frame + fade
        filters = (
            "[0:a:0]asplit=7[ground][brace][hit][tail][lift][jump][land];"
            f"[ground]atrim=end_sample={r},asetpts=PTS-STARTPTS[walk];"
            f"[brace]atrim=start_sample={r}:end_sample={r + 9 * per_frame},asetpts=PTS-STARTPTS,"
            f"atempo=0.7,atempo={9 * per_frame / (intro + 3 * per_frame) / 0.7},atrim=end_sample={intro}[before];"
            f"[hit]atrim=start_sample={r + 25 * per_frame}:end_sample={r + 38 * per_frame},asetpts=PTS-STARTPTS[attack];"
            f"[tail]atrim=start_sample={r + 38 * per_frame}:end_sample={r + 54 * per_frame},asetpts=PTS-STARTPTS,"
            f"atempo={16 * per_frame / (decay + 2 * per_frame)},atrim=end_sample={decay}[after];"
            f"[lift]atrim=start_sample={r + 54 * per_frame}:end_sample={a},asetpts=PTS-STARTPTS[up];"
            f"[before][attack]acrossfade=ns={fade}[beat];"
            f"[beat][after]acrossfade=ns={fade}[single];"
            "[walk][single][up]concat=n=3:v=0:a=1[pre];"
        )
    else:
        filters = (
            "[0:a:0]asplit=3[ground][jump][land];"
            f"[ground]atrim=end_sample={a},asetpts=PTS-STARTPTS[pre];"
        )
    filters += (
        f"[jump]atrim=start_sample={a}:end_sample={b},asetpts=PTS-STARTPTS,"
        f"atempo={tempo},apad=whole_len={n},atrim=end_sample={n}[mid];"
        f"[land]atrim=start_sample={b}:end_sample={sum(src)},asetpts=PTS-STARTPTS[post];"
        "[pre][mid][post]concat=n=3:v=0:a=1[track]"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-nostdin",
            "-y",
            "-i",
            str(BASE / "Uller-Motion.mp4"),
            "-filter_complex",
            filters,
            "-map",
            "[track]",
            "-ar",
            str(rate),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(dest),
        ],
        check=True,
    )
    with wave.open(str(dest)) as wav:
        assert wav.getnchannels() == 2
        assert wav.getframerate() == rate
        assert wav.getnframes() == sum(target)


def ground_audio(manifest, dest):
    """Use Owens' mechanical effects only with an identical ground playlist."""
    base = BASE.parents[1] / "Owens/Motion"
    ref = json.loads((base / "motion.json").read_text())

    def timing(d):
        lengths = {clip["name"]: clip["frames"] for clip in d["clips"]}
        return [(name, lengths[name]) for name in d["playlist"]]

    assert ref["fps"] == manifest["fps"] == 30
    assert timing(ref) == timing(manifest)
    rate = 48000
    samples = sum(n for _, n in timing(ref)) * (rate // ref["fps"])
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-v",
            "error",
            "-y",
            "-i",
            str(base / "Owens-Motion.mp4"),
            "-map",
            "0:a:0",
            "-af",
            f"atrim=end_sample={samples}",
            "-ar",
            str(rate),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(dest),
        ],
        check=True,
    )
    with wave.open(str(dest)) as audio:
        assert (
            audio.getnchannels() == 2
            and audio.getframerate() == rate
            and audio.getnframes() == samples
        )
    if manifest["mech"] == "Mad Dog":
        # The second arm starts moving five frames earlier on this chassis.
        # Slip just this effect between two short ambience crossfades. Keep
        # the original samples for the gait, brake and subsequent shutdown.
        import numpy as np

        with wave.open(str(dest), "rb") as wav:
            params = wav.getparams()
            assert params.sampwidth == 2
            track = np.frombuffer(wav.readframes(samples), "<i2").reshape(-1, 2).copy()
        cues = timing(manifest)
        hit = cues.index(("Recoil", 54))
        unit = rate // manifest["fps"]
        start = sum(frames for _, frames in cues[:hit]) * unit
        shift = 5 * unit
        a, b = start + 20 * unit, start + 46 * unit
        fade = np.ones((b - a, 1))
        fade[:unit, 0] = np.sin(np.linspace(0, np.pi / 2, unit)) ** 2
        fade[-unit:] = fade[:unit][::-1]
        track[a:b] = np.rint(
            track[a:b] * (1 - fade) + track[a + shift : b + shift] * fade
        )
        with wave.open(str(dest), "wb") as wav:
            wav.setparams(params)
            wav.writeframes(track.tobytes())
