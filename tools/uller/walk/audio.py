"""Uller walk foley. Run with Python 3.11, NumPy and SciPy: audio.py out.wav.

Each planted shoe excites a stack of short inharmonic resonances. Separate
events follow the leg as it takes the load, unlocks and swings to its next mark.
The whole mix, including room reflections, is periodic at the clip boundary.
"""

import argparse
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, resample_poly, sosfilt

HZ = 48000
FPS = 30
STEP = 30 / FPS
LOAD = 4 / FPS
RELEASE = 6 / FPS
N = 12 * HZ
TAU = 2 * np.pi


def clock(seconds):
    return np.arange(round(seconds * HZ)) / HZ


def strike(t, decay, rise=0.0008):
    return -np.expm1(-t / rise) * np.exp(-t / decay) * np.minimum(1, (t[-1] - t) / 0.01)


class Stage:
    def __init__(self):
        self.audio = np.zeros((N, 2))
        self.rng = np.random.default_rng(200215)
        self.vary = self.rng.uniform

    def air(self, t, low, high):
        sos = butter(3, (low, high), btype="bandpass", fs=HZ, output="sos")
        # Warm up the narrow resonances before opening the envelope.
        y = sosfilt(sos, self.rng.standard_normal(len(t) + 4096))[4096:]
        return y / np.std(y)

    def put(self, start, sound, pan):
        channels = sound[:, None] * np.sqrt([1 - pan, 1 + pan])
        i = round(start * HZ) % N
        first = min(N - i, len(sound))
        self.audio[i : i + first] += channels[:first]
        self.audio[: len(sound) - first] += channels[first:]

    def casting(self, t, pitch):
        # Frequency, excitation strength, decay of the steel foot assembly.
        modes = [
            (132, 0.35, 0.105),
            (187, 0.22, 0.087),
            (319, 0.16, 0.063),
            (493, 0.12, 0.073),
            (767, 0.13, 0.060),
            (1066, 0.084, 0.053),
            (1680, 0.065, 0.071),
            (2381, 0.044, 0.043),
            (3642, 0.026, 0.026),
        ]
        y = np.zeros_like(t)
        for freq, level, decay in modes:
            phase = TAU * freq * pitch * (t - 0.0011 * np.exp(-t / 0.022))
            y += (
                level
                * self.vary(0.78, 1.13)
                * strike(t, decay)
                * np.sin(phase + self.vary(0, TAU))
            )
        return y

    def step(self, at, pan, pitch, mass):
        t = clock(0.73)
        # Front pad contacts, followed by a wider strike as the shoe seats.
        pad = 0.25 * self.air(t, 700, 4800) * strike(t, 0.008, 0.00025)
        pad += 0.23 * self.air(t, 180, 990) * strike(t, 0.025)
        pad += self.casting(t, pitch)
        # Three toe sections seat in succession on the rough concrete.
        for delay in (0.006, 0.023):
            dt = np.maximum(t - delay * self.vary(0.88, 1.18), 0)
            pad += 0.10 * self.air(t, 440, 2890) * strike(dt, 0.014, 0.002)
        self.put(at, mass * np.tanh(pad), pan)
        # A rapid pitch fall carries weight. Upper harmonics keep it audible
        # on small speakers. Keep the low end close to mono.
        phase = TAU * pitch * (55 * t - 2.27 * np.exp(-t / 0.033))
        mass_tone = (
            np.sin(phase) + 0.38 * np.sin(2 * phase + 0.15) + 0.21 * np.sin(3 * phase)
        )
        thump = 0.57 * mass_tone * strike(t, 0.122, 0.004)
        thump += 0.34 * self.air(t, 68, 196) * strike(t, 0.082, 0.004)
        thump += 0.17 * self.air(t, 180, 810) * strike(t, 0.04, 0.003)
        self.put(at + self.vary(0.011, 0.019), mass * np.tanh(thump), 0.31 * pan)

        # Suspension reaches its lowest point, locks, then bleeds pressure.
        stop = 0.32 * self.air(t, 103, 510) * strike(t, 0.057, 0.002)
        stop += 0.32 * self.casting(t, pitch * 0.77)
        self.put(at + LOAD, mass * stop, 0.8 * pan)
        for dt, gain in [
            (LOAD - 0.019, 0.13),
            (LOAD + 0.023, 0.085),
            (LOAD + 0.081, 0.035),
        ]:
            y = self.air(t, 850, 3980) * strike(t, 0.008, 0.0003)
            y += 0.62 * np.sin(TAU * pitch * 808 * t) * strike(t, 0.028)
            self.put(
                at + dt + self.vary(-0.005, 0.006),
                gain * y,
                pan + self.vary(-0.09, 0.09),
            )
        hiss = self.air(t, 1560, 6300) + 0.8 * self.air(t, 620, 1760)
        hiss *= 1 + 0.14 * self.air(t, 25, 68)
        self.put(
            at + LOAD + 0.036,
            0.042 * hiss * strike(t, self.vary(0.082, 0.135), 0.016),
            pan,
        )

    def swing(self, landing, pan, pitch):
        duration = STEP - RELEASE
        t = clock(duration)
        u = t / duration
        # Ratchet frees the knee at liftoff, then the drive accelerates.
        latch = 0.105 * self.air(t, 340, 1620) * strike(t, 0.028)
        latch += 0.11 * np.sin(TAU * pitch * 513 * t) * strike(t, 0.039)
        self.put(landing - duration, latch, pan)
        speed = np.sin(np.pi * u) ** 1.25
        hz = pitch * (106 + 92 * speed + 14 * u + 2.1 * np.sin(TAU * 11 * t))
        phase = TAU * np.cumsum(hz) / HZ
        motor = (
            0.034 * np.sin(phase)
            + 0.022 * np.sin(phase * 2.014)
            + 0.016 * np.sin(phase * 4.41)
            + 0.009 * np.sin(phase * 7.3)
        )
        motor *= 1 + 0.19 * np.sin(phase * 0.137)
        motor += 0.038 * self.air(t, 145, 469) + 0.013 * self.air(t, 730, 1680)
        self.put(landing - duration, self.vary(0.85, 1.12) * motor * speed, pan)
        # A short intake sound at the return valve before contact.
        intake = self.air(t, 829, 3400) * strike(t, 0.084, 0.024)
        self.put(landing - 0.224, 0.028 * intake, pan)

    def room(self):
        t = clock(N / HZ)
        drone = np.sin(TAU * 63 * t + 0.64 * np.sin(TAU * t / 4))
        drone += 0.33 * np.sin(TAU * 127 * t + 0.32 * np.sin(TAU * t))
        self.put(0, 0.013 * drone, 0)
        # Early reflections and a short, diffuse return for each channel.
        dry = np.fft.rfft(self.audio.mean(axis=1))
        t = clock(1.0)
        for ch in range(2):
            ir = self.air(t, 120, 4400) * strike(t, 0.16, 0.037)
            ir[: round(0.027 * HZ)] = 0
            ir *= 0.16 / np.linalg.norm(ir)
            for delay, level in [(0.031, 0.10), (0.067, -0.074), (0.112, 0.052)]:
                ir[round(delay * self.vary(0.91, 1.09) * HZ)] += level
            self.audio[:, ch] += np.fft.irfft(dry * np.fft.rfft(ir, n=N))
        # Gentle subsonic and ultrasonic roll-off across the loop.
        f = np.fft.rfftfreq(N, 1 / HZ)
        gain = 1 / np.sqrt((1 + (34 / np.maximum(f, 1)) ** 8) * (1 + (f / 10200) ** 8))
        gain[0] = 0
        self.audio = np.fft.irfft(
            np.fft.rfft(self.audio, axis=0) * gain[:, None], axis=0
        )


def render(path):
    stage = Stage()
    for i in range(12):
        # The leading left foot is screen right in the front three-quarter
        # view, near the center in profile, and screen left from behind.
        side = 1 if i % 2 == 0 else -1
        width = 0.33 if i < 4 else 0.08 if i < 7 else 0.17 if i < 9 else -0.34
        pan = side * width * stage.vary(0.92, 1.08)
        pitch = (1 - side * 0.023) * stage.vary(0.985, 1.015)
        stage.step(i * STEP, pan, pitch, stage.vary(0.92, 1.04))
        stage.swing(i * STEP, pan, pitch)
    # Bring the mechanisms closer for the foot insert at seconds 7 to 9.
    time = clock(N / HZ)
    level = np.interp(time, [0, 6.83, 7, 8.84, 9, 12], [1, 1, 1.25, 1.25, 0.94, 1])
    stage.audio *= level[:, None]
    stage.room()
    stereo = np.tanh(1.58 * stage.audio)
    peak = np.max(np.abs(resample_poly(stereo, 4, 1, axis=0, padtype="wrap")))
    stereo *= min(0.76 / peak, 0.104 / np.sqrt(np.mean(stereo**2)))
    dither = stage.rng.triangular(-1, 0, 1, stereo.shape)
    pcm = np.rint(32767 * stereo + dither).astype("<i2")
    with wave.open(str(path), "wb") as output:
        output.setparams((2, 2, HZ, N, "NONE", "not compressed"))
        output.writeframes(pcm.tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output)
