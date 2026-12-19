"""Procedural, sample-accurate walking foley. Run with Python and NumPy.

Six strides at 30 fps. Left foot contact at frame 0 and right at frame 30.
Events, the air bed and the reflected field all wrap in a 12-second buffer.
"""
from pathlib import Path
import wave

import numpy as np

SR = 48000
LENGTH = 12
N = SR * LENGTH
TAU = 2 * np.pi
OUT = Path(__file__).with_suffix('.wav')
rng = np.random.default_rng(824095)
rand = rng.uniform
track = np.zeros((N, 2))


def times(seconds):
    return np.arange(round(seconds * SR)) / SR


def band(f, lo, hi, power=6):
    return 1 / np.sqrt((1 + (lo / np.maximum(.01, f)) ** power) * (1 + (f / hi) ** power))


def texture(t, lo, hi, power=6):
    """Periodic band-limited noise, RMS 1."""
    f = np.fft.rfftfreq(t.size, 1 / SR)
    spec = np.fft.rfft(rng.normal(size=t.size)) * band(f, lo, hi, power)
    x = np.fft.irfft(spec, n=len(t))
    return x / x.std()


def envelope(t, attack, decay):
    return (1 - np.exp(-t / attack)) * np.exp(-t / decay) * np.minimum(1, (t[-1] - t) / .01)


def place(start, sound, pan):
    """Pan and write circularly, retaining the end of the preceding loop."""
    stereo = sound[:, None] * np.sqrt([1 - pan, 1 + pan])
    index = round(start * SR) % N
    n = min(len(sound), N - index)
    track[index:index+n] += stereo[:n]
    track[:len(sound)-n] += stereo[n:]


def plate(when, side, mass, rate):
    """Broad hard contact, irregular cast-metal partials and a rattling latch."""
    t = times(.6)
    x = .24 * texture(t, 560, 5050) * envelope(t, .00025, .008)
    x += .17 * texture(t, 210, 1220) * envelope(t, .0006, .021)
    x += .21 * texture(t, 76, 235) * envelope(t, .0018, .029)
    modes = [(149, .31, .062), (221, .18, .052), (353, .14, .069),
             (502, .097, .039), (816, .08, .049), (1104, .064, .042),
             (1617, .052, .076), (2149, .048, .054), (3062, .033, .032)]
    for f, level, decay in modes:
        freq = f * rate * rand(.993, 1.007)
        phase = TAU * freq * (t + .00048 * (1 - np.exp(-t / .024)))
        level *= 1.43 if f > 450 else .88
        x += level * np.sin(phase + rand(0, TAU)) * envelope(t, .0005, decay * 1.23)
    place(when, .93 * mass * np.tanh(x * 1.26), side)

    t = times(.19)
    for delay, gain in [(.012, .19), (.045, .21), (.126, .099)]:
        x = texture(t, 710, 4880) * envelope(t, .0004, .009)
        x += .74 * np.sin(TAU * rand(605, 715) * t) * envelope(t, .0003, .024)
        x += .83 * np.sin(TAU * rand(1120, 1310) * t) * envelope(t, .0005, .019)
        place(when + delay * rand(.74, 1.26), gain * x, side * 1.13)


def compression(when, side, mass, rate):
    """Weight transfers to the planted leg just under three frames later."""
    t = times(.88)
    phase = TAU * rate * (48.8 * t + 1.28 * (1 - np.exp(-t / .026)))
    low = np.sin(phase) + .36 * np.sin(2 * phase + .4) + .16 * np.sin(3 * phase + .7)
    low *= envelope(t, .005, .164)
    x = .61 * low + .34 * texture(t, 61, 136) * envelope(t, .003, .096)
    x += .21 * texture(t, 134, 374) * envelope(t, .0016, .06)
    x += .19 * texture(t, 405, 1070) * envelope(t, .001, .026)
    x += .20 * np.sin(TAU * rate * 132 * t) * envelope(t, .002, .106)
    # Harmonic saturation keeps the mass audible on small speakers.
    place(when, mass * np.tanh(1.15 * x), side * .53)
    t = times(.54)
    place(when + rand(.023, .041), .12 * texture(t, 94, 338) *
          envelope(t, .013, .095), -side * .35)


def gravel(when, side, gain):
    """A dry scuff and a handful of individually bouncing fragments."""
    t = times(.39)
    x = (.13 * texture(t, 340, 2150) + .057 * texture(t, 1640, 6870))
    x *= envelope(t, .025, .095) * np.clip(1 + texture(t, 12, 61) * .46, .1, 2)
    place(when, gain * x, side)
    for _ in range(47):
        delay = rand(0, 1) ** 1.83 * .36
        t = times(.028)
        f = rand(630, 3920)
        grain = texture(t, f * .68, f * 1.7) + .63 * np.sin(TAU * f * t)
        grain *= envelope(t, .00042, rand(.0017, .0054))
        place(when + delay, gain * rand(.027, .092) * (1 - 1.83 * delay) * grain,
              side + rand(-.29,.29))


def pneumatics(when, side, rate):
    """A vent opens sharply, resonating lower as the pressure falls."""
    t = times(.62)
    valve = texture(t, 480, 1800) * envelope(t, .0009, .016)
    place(when, .084 * valve, side)
    slide = TAU * rate * (635 * t + 123 * (1 - np.exp(-t / .137)))
    air = .076 * texture(t, 1870, 7610) * np.exp(-t / .21)
    air += .063 * texture(t, 720, 2640)
    air += .039 * np.sin(slide) * texture(t, 65, 415)
    air *= (1 + .18 * texture(t, 21, 53)) * envelope(t, .021, rand(.122,.218))
    air *= rand(.54,1.08)
    place(when + .009, air, side + rand(-.09, .09))


def swing(landing, side, rate):
    """Lifting latch, gearing and moving actuator for the incoming foot."""
    duration = rand(.64, .824)
    t = times(duration)
    u = t / duration
    speed = np.interp(u, [0,.12,.39,.59,.84,.94,1], [0,.21,rand(.58,.93),rand(.79,.95),1,.57,.22])
    speed += .017 * np.sin(TAU * t * rand(9, 13)) + .009 * texture(t, 28, 45)
    freq = (96 + speed * rand(56, 85)) * rate
    phase = TAU * np.cumsum(freq) / SR
    gear = (.052 * np.sin(phase) + .024 * np.sin(phase * 2.01 + .3)
            + .022 * np.sin(phase * 3.79) + .022 * np.sin(phase * 6.34))
    gear *= 1 + .29 * np.sin(phase * .138) + .13 * texture(t, 12, 33)
    gear += .049 * texture(t, 115, 388) + .024 * texture(t, 540, 2170)
    motion = np.sin(np.pi * u) ** .62 * (.43 + .8 * speed) * rand(.78,1)
    place(landing - duration, gear * motion, side * 1.18)
    t = times(.23)
    release = texture(t, 260, 1420) * envelope(t, .001, .026)
    release += .59 * np.sin(TAU * rate * 466 * t) * envelope(t, .001, .04)
    place(landing - duration + .021, release * .116, side)
    gravel(landing - duration + .046, side, .52)
    # A loose hinge takes up play partway through the lift.
    at = landing - rand(.48,.57)
    for _ in range(rng.integers(2,5)):
        t = times(.13)
        click = .095 * texture(t, 1300, 4800) * envelope(t,.0004,.007)
        click += .07 * np.sin(TAU * rate * 905 * t) * envelope(t,.0005,.019)
        click += .048 * np.sin(TAU * rate * 1587 * t) * envelope(t,.0005,.023)
        click += .084 * texture(t, 310, 850) * envelope(t,.0007,.013)
        place(at, click*rand(.62,1.23), side*1.1)
        at += rand(.018,.052)


def bed():
    t = times(LENGTH)
    engine = 0
    for f, gain in [(35,.018), (70,.009), (106,.005), (173,.003)]:
        engine += gain * np.sin(TAU * f * t + .75 * np.sin(TAU * t / 3 + f))
    engine += .017 * texture(t, 36, 153)
    place(0, engine, 0)
    for side in [-.84, .84]:
        wind = .012 * texture(t, 140, 538) + .005 * texture(t, 637, 2820)
        wind *= np.clip(.92 + .33 * texture(t, .18, .54), .26, 1.8)
        place(0, wind, side)


def reflections():
    """Sparse early reflections and a short outdoor diffuse field."""
    f = np.fft.rfftfreq(N, 1/SR)
    dry = track.mean(1)
    for channel in [0,1]:
        t = times(1.34)
        ir = texture(t, 112, 3760) * envelope(t, .041, .249)
        ir[:round(.047 * SR)] = 0
        ir *= .124 / np.linalg.norm(ir)
        for delay, amp in [(.055,.08), (.112,-.065), (.171,.051), (.295,.029)]:
            ir[round(delay * SR * rand(.91, 1.09))] += amp
        wet = np.fft.rfft(ir, n=N) * np.fft.rfft(dry) * band(f, 85, 3360)
        track[:,channel] += np.fft.irfft(wet)
        track[:,channel] = np.fft.irfft(np.fft.rfft(track[:,channel]) * band(f, 28, 11400, 8))


def measure(mix):
    db = lambda x: 20 * np.log10(np.maximum(1e-12,x))
    rms = lambda x: np.sqrt(np.mean(x*x))
    peak = max(np.max(np.abs(4*np.fft.irfft(np.fft.rfft(ch), n=N*4))) for ch in mix.T)
    mono = mix.mean(1)
    f = np.fft.rfftfreq(N, 1/SR)
    mid = np.fft.irfft(np.fft.rfft(mono)*band(f,210,5600))
    print('48 kHz stereo, 12 s, 576000 frames')
    print(f'4x interpolated peak {db(peak):.2f} dBTP, RMS {db(rms(mix)):.2f} dBFS')
    print(f'Mono RMS {db(rms(mono)):.2f} dBFS, 210-5600 Hz {db(rms(mid)):.2f} dBFS')
    print('L/R correlation %.3f' % np.corrcoef(mix.T)[0,1])
    print('Per-step RMS in dBFS',np.round(db(np.sqrt(np.mean(mix.reshape(12,SR,2)**2,axis=(1,2)))),1))
    print('Wrap delta %.5f / max internal delta %.5f' %
          (max(abs(mix[0]-mix[-1])),np.max(abs(np.diff(mix,axis=0)))))
    assert peak < .93


if __name__ == '__main__':
    bed()
    for i in range(LENGTH):
        side = (-1 if i % 2 == 0 else 1) * rand(.21,.29)
        pitch = (1.015 if side < 0 else .982) * rand(.984, 1.016)
        gain = rand(.873, 1.046)
        plate(i, side, gain, pitch)
        compression(i + rand(.086,.094), side, gain, pitch)
        gravel(i + rand(.028,.067), side, gain*1.27)
        pneumatics(i + rand(.161,.217), side, pitch)
        swing(i, side, pitch)
    reflections()
    track = .86 * np.tanh(1.13 * track)
    measure(track)
    pcm = np.rint(track * 32767 + rand(-.5,.5,track.shape) + rand(-.5,.5,track.shape)).astype('<i2')
    with wave.open(str(OUT),'wb') as output:
        output.setparams((2,2,SR,N,'NONE','not compressed'))
        output.writeframes(pcm.tobytes())
