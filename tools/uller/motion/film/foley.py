"""Synthesize electrical drive, servos and contact sounds from the film's timeline."""

import sys
import wave

import numpy as np
from playback import FPS, REPO
from scipy.ndimage import gaussian_filter1d
from scipy.signal import butter, fftconvolve, resample_poly, sosfilt

sys.path.insert(0, str(REPO / "tools/uller/walk"))
from audio import HZ, TAU, Stage, clock, strike


def ramp(t, start, end):
    u = np.clip((t - start) / (end - start), 0, 1)
    return u * u * (3 - 2 * u)


def oscillator(hz):
    return TAU * np.cumsum(hz) / HZ


class Mix(Stage):
    """Use the walking film's foot material, with an open-ended recording."""

    def __init__(self, seq, cam):
        super().__init__()
        self.seq = seq
        self.cam = cam
        self.time = clock(len(seq.pose) / FPS)
        self.audio = np.zeros((len(self.time), 2))

    def put(self, start, sound, pan):
        i = round(start * HZ)
        part = sound[max(0, -i) : len(self.audio) - i]
        self.audio[max(0, i) : max(0, i) + len(part)] += part[:, None] * np.sqrt(
            [1 - pan, 1 + pan]
        )

    def ticks(self, at, pitch, amplitude, pan):
        t = clock(0.57)
        stop = 0.7 * self.casting(t, pitch) + 0.27 * self.air(t, 230, 1010) * strike(
            t, 0.028
        )
        stop += 0.12 * self.air(t, 1350, 7900) * strike(t, 0.01)
        self.put(at, amplitude * stop, pan)
        self.put(at + 0.038, amplitude * 0.18 * self.casting(t, pitch * 1.75), pan)

    def valve(self, at, amplitude, length, pan):
        t = clock(length)
        hiss = self.air(t, 1350, 3340) + 0.68 * self.air(t, 560, 2300)
        spray = (
            hiss * strike(t, length * 0.196, 0.02) * (1 + 0.14 * self.air(t, 21, 90))
        )
        self.put(at, amplitude * spray, pan)

    def drive(self):
        # Servo motion tracks angular speed of shoulders and torso, and
        # axial travel between each leg's two rear piston attachment eyes.
        seq = self.seq
        t = self.time

        def trace(name):
            return seq.pose[:, seq.names.index(name)]

        def motion(x):
            speed = (
                np.linalg.norm(np.gradient(x.reshape(len(x), -1), axis=0), axis=1) * FPS
            )
            smoothed = gaussian_filter1d(speed, 1.57)
            return np.interp(t, np.arange(len(smoothed)) / FPS, smoothed)

        def actuator(speed, pitch, gain, pan):
            effort = 1 - np.exp(-speed)
            phase = oscillator(pitch * (1 + 0.57 * effort) + 0.9 * np.sin(TAU * 17 * t))
            sound = (
                np.sin(phase)
                + 0.37 * np.sin(3.08 * phase)
                + 0.27 * np.sin(5.15 * phase)
            )
            sound += 1.35 * self.air(t, 123, 530) + 0.46 * self.air(t, 584, 1730)
            self.put(0, gain * effort * sound, pan)

        actuator(motion(trace("Chassis")[:, :3, :3]) * 1.55, 138, 0.026, 0.0)
        for s, pan in [(".L", 0.24), (".R", -0.24)]:
            actuator(
                motion(trace("Shoulder" + s)[:, :3, :3]) * 1.37,
                199 + 11 * pan,
                0.013,
                pan,
            )
            span = np.linalg.norm(
                (trace("Cylinder" + s) - trace("Piston" + s))[:, :3, 3], axis=-1
            )
            actuator(motion(span) * 3.2, 83 + 3 * pan, 0.028, pan)

    def power(self):
        t = self.time
        off = self.seq.at("Shutdown").first / FPS
        live = ramp(t, 0.10, 1.57) * (1 - ramp(t, off + 0.18, off + 2.03))
        level = live + 0.51 * np.sin(live * np.pi)
        phase = oscillator(34 + live * (25 + 0.18 * np.sin(TAU * 1.7 * t)))
        turbine = (
            0.022 * np.sin(phase)
            + 0.012 * np.sin(phase * 2.058)
            + 0.009 * np.sin(phase * 3.965)
        )
        turbine += 0.004 * np.sin(phase * 9.134 + 0.6 * np.sin(TAU * 0.7 * t))
        turbine += 0.024 * self.air(t, 64, 147) + 0.013 * self.air(t, 220, 540)
        self.put(0, turbine * level, 0)
        for pan in [-0.78, 0.78]:
            wind = self.air(t, 113, 688) * 0.009 + self.air(t, 1011, 3900) * 0.0036
            self.put(0, wind * (1 + 0.32 * np.sin(t * 1.641 + pan)), pan)
        for at, pitch, level, pan in [
            (0.09, 1.5, 0.46, -0.19),
            (0.28, 0.8, 0.64, 0.22),
            (0.74, 1.42, 0.34, -0.23),
            (1.72, 0.69, 0.46, 0.22),
            (1.89, 1.33, 0.28, -0.27),
            (off + 0.43, 0.81, 0.37, -0.26),
            (off + 1.52, 0.57, 0.64, 0.18),
            (off + 1.78, 1.34, 0.31, -0.18),
        ]:
            self.ticks(at, pitch, level, pan)
        self.valve(0.31, 0.06, 0.98, 0.2)
        self.valve(1.72, 0.038, 0.82, -0.16)
        self.valve(off + 1.22, 0.059, 0.72, 0.16)

    def feet(self):
        for s in self.seq.strikes:
            at = s.frame / FPS
            pan = self.cam.pan(s.frame, np.r_[s.point, 0.42])
            pitch = (1.023 if s.side else 0.977) * self.vary(0.96, 1.03)
            strength = s.weight
            if any(
                a.name == "Heavy Landing" and a.first == s.frame
                for a in self.seq.actions
            ):
                pitch *= 0.8
                strength *= 0.8
            else:
                duration = (s.frame - s.lift) / FPS
                self.ticks(s.lift / FPS, 1.47, 0.19, pan)
                t = clock(duration)
                v = np.sin(np.pi * t / duration) ** 1.72
                phase = oscillator(pitch * (101 + 112 * v + 6 * t))
                swing = (
                    0.029 * np.sin(phase)
                    + 0.018 * np.sin(phase * 2.062)
                    + 0.011 * np.sin(phase * 4.53)
                )
                swing += 0.031 * self.air(t, 143, 409) + 0.012 * self.air(t, 712, 1620)
                self.put(s.lift / FPS, swing * v, pan)
            self.step(at, pan, pitch, strength * 1.22)

    def impulse(self, at, scale, pan):
        t = clock(1.2)
        tone = TAU * (47 * t - 1.5 * np.exp(-t / 0.034))
        rumble = (np.sin(tone) + 0.31 * np.sin(tone * 2.11)) * strike(t, 0.212, 0.006)
        rumble += 0.72 * self.air(t, 65, 191) * strike(t, 0.184, 0.011)
        rumble += 0.31 * self.air(t, 220, 688) * strike(t, 0.113, 0.004)
        self.put(at, scale * rumble, pan * 0.29)
        self.ticks(at, 0.63, scale * 1.84, pan)

    def accents(self):
        def start(name):
            return self.seq.at(name).first / FPS

        cues = getattr(self.seq, "recoil_cues", None)
        sounds = (
            [(frame / FPS, pan, strength) for frame, pan, strength, _ in cues]
            if cues is not None
            else [(0.33, -0.22, 0.46), (0.90, 0.22, 0.46)]
        )
        for offset, pan, strength in sounds:
            at = start("Recoil") + offset
            self.impulse(at, strength, pan)
            self.ticks(at + 0.1, 1.3, 0.55, pan)
            self.ticks(at + 0.29, 0.92, 0.37, pan)
            self.valve(at + 0.145, 0.042, 0.32, pan)
        at = start("Hit Reaction") + 0.17
        self.impulse(at, 0.68, 0.31)
        self.ticks(at, 1.71, 1.1, 0.34)
        self.ticks(at + 0.31, 0.79, 0.51, 0.26)
        self.valve(at + 0.35, 0.045, 0.62, 0.31)
        at = start("Heavy Stop")
        self.valve(at + 0.16, 0.08, 0.9, -0.09)
        self.ticks(at + 0.23, 0.69, 0.51, -0.09)
        # Air displacement accompanies lift and pressure release. No
        # assumptions are made about individual jet or weapon sockets.
        if not any(a.name == "Airborne" for a in self.seq.actions):
            return
        at = start("Airborne")
        self.ticks(at - 0.25, 0.69, 0.67, -0.12)
        t = clock(1.8)
        thrust = ramp(t, 0, 0.41) * (1 - ramp(t, 0.63, 1.68))
        gust = (
            0.13 * self.air(t, 53, 169)
            + 0.071 * self.air(t, 201, 551)
            + 0.027 * self.air(t, 490, 3300)
        )
        gust += 0.081 * np.sin(oscillator(48 + 21 * thrust + 0.67 * np.sin(27 * t)))
        self.put(at - 0.38, gust * thrust, 0)
        self.impulse(at - 0.016, 0.3, 0)
        at = start("Heavy Landing")
        self.impulse(at + 0.025, 0.57, 0)
        self.valve(at + 0.178, 0.093, 0.94, 0.16)
        self.ticks(at + 0.4, 0.81, 0.41, -0.27)

    def write(self, path):
        # Short reflections match the open yard. Filter below 32 Hz before
        # soft-knee compression so the landing leaves headroom for the latch.
        dry = self.audio.mean(axis=1)
        t = clock(1.1)
        for c in range(2):
            ir = self.air(t, 119, 4680) * strike(t, 0.192, 0.047)
            ir[: int(0.029 * HZ)] = 0
            ir *= 0.212 / np.linalg.norm(ir)
            for delay, gain in [(0.034, 0.121), (0.065, -0.093), (0.119, 0.055)]:
                ir[round(delay * self.vary(0.92, 1.09) * HZ)] += gain
            self.audio[:, c] += fftconvolve(dry, ir)[: len(dry)]
        mix = sosfilt(
            butter(3, (32, 10100), fs=HZ, btype="bandpass", output="sos"),
            self.audio,
            axis=0,
        )
        mix *= (
            ramp(self.time, 0, 0.05)
            * (1 - ramp(self.time, self.time[-1] - 0.29, self.time[-1]))
        )[:, None]
        mix = np.tanh(2.03 * mix)
        peak = np.max(np.abs(resample_poly(mix, 4, 1, axis=0)))
        mix *= min(0.82 / peak, 0.12 / np.sqrt(np.mean(mix * mix)))
        pcm = np.rint(32767 * mix + self.rng.triangular(-1, 0, 1, mix.shape)).astype(
            "<i2"
        )
        with wave.open(str(path), "wb") as output:
            output.setparams((2, 2, HZ, len(pcm), "NONE", "not compressed"))
            output.writeframes(pcm.tobytes())


def soundtrack(seq, cam, path):
    mix = Mix(seq, cam)
    mix.power()
    mix.drive()
    mix.feet()
    mix.accents()
    mix.write(path)
