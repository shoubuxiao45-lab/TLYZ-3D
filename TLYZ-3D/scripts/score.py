"""铜陵市第一中学影像原创配乐《晴光入卷》《绿道风铃》。

运行 python scripts/score.py --out work/tlmovie
需要 NumPy，FFmpeg 含 ebur128 滤镜。无录音采样、外部音源、MIDI 或人声。
48 kHz 双声道 PCM 16 bit。脚本只生成 WAV 和电平报告。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import shutil
import subprocess
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np

SR = 48000
TAU = math.tau
# Eighth-note lattice. Mirrored chords are not repeated in the melody.
# Each tuple holds five left-hand notes, three sustained notes, then an
# independent line in onset:pitch:touch notation. A dot marks a breath.
PAGES = [
    # A. The book in the square. The opening fourth returns at the close.
    ("Bb2 F3 Bb3 C4 D4", "D3 F3 Bb3", "0.55:F4:72 2:Bb4:86 4:D5:73 5:C5:64 6:Bb4:70"),
    ("D2 A2 D3 F3 C4", "F3 A3 C4", "0:A4:74 3:F4:62 4:D4:66 6:.:0 7:F4:53"),
    ("Eb2 Bb2 Eb3 G3 Bb3", "Eb3 G3 Bb3", "0:G4:78 2:Bb4:70 3:F5:76 5:Eb5:66 7:D5:54"),
    ("F2 C3 F3 A3 C4", "F3 A3 C4", "0:C5:73 3:A4:61 4:F4:68 6:.:0"),
    ("G2 D3 G3 Bb3 F4", "D3 G3 Bb3", "0.4:D4:62 1:G4:75 2:Bb4:78 4:D5:75 6:G5:74"),
    ("D2 Bb2 F3 Bb3 D4", "D3 F3 Bb3", "0:F5:78 2:D5:69 3:Bb4:60 5:D5:71 7:F4:54"),
    ("Eb2 Bb2 D3 G3 Bb3", "G3 Bb3 D4", "0:G4:77 2:Bb4:70 4:Eb5:80 5:D5:63 7:Bb4:60"),
    ("F2 C3 Eb3 F3 A3", "Eb3 A3 C4", "0:C5:79 2:A4:67 3:F4:59 4:Eb4:64 6:F4:67"),
    # B. Lower-register call, a sequence on the upper strings.
    ("C2 G2 C3 Eb3 G3", "G3 C4 Eb4", "0:Eb4:65 1:F4:57 2:G4:72 4:C5:70 7:Bb4:53"),
    ("F2 C3 F3 A3 C4", "F3 A3 C4", "0:A4:74 2:F4:62 4:C4:61 6:.:0 7:A4:57"),
    ("D2 A2 F3 A3 D4", "F3 A3 D4", "0:D5:79 1:C5:65 2:A4:76 4:F4:68 6:A4:68 7:C5:61"),
    ("G2 D3 G3 Bb3 D4", "D3 Bb3 D4", "0:D5:81 2:Bb4:67 4:G4:66 5:A4:57 7:Bb4:67"),
    ("C2 G2 C3 Eb3 Bb3", "Eb3 G3 C4", "0:Eb4+G4:72 2:C5:74 3:Eb5:78 4:G5:83 7:F5:56"),
    ("D2 A2 D3 F#3 C4", "F#3 A3 C4", "0:F#5:81 2:D5:69 4:A4:74 5:C5:66 6:D5:72"),
    ("G2 D3 G3 Bb3 F4", "D3 G3 Bb3", "0:G5:87 2:F5:74 3:D5:62 4:Bb4:74 6:G4:65"),
    ("F2 C3 Eb3 F3 A3", "C3 Eb3 A3", "0:A4:76 1:C5:64 2:F5:80 4:Eb5:74 5:C5:61 7:A4:58"),
    # C. The same fourth over the subdominant. Broader cadence, then a breath.
    ("Eb2 Bb2 Eb3 G3 D4", "G3 Bb3 D4", "0:Bb4:76 2:Eb5:83 4:G5:75 5:F5:69 6:Eb5:69"),
    ("D2 Bb2 D3 F3 Bb3", "D3 F3 Bb3", "0:D5:79 2:Bb4:67 4:F4:65 7:G4:60"),
    ("C2 G2 C3 Eb3 Bb3", "Eb3 G3 C4", "0:Eb4+G4:76 1:Bb4:69 2:C5:72 4:Eb5:74 6:C5:67"),
    ("F2 C3 F3 A3 C4", "F3 A3 C4", "0:A4:72 2:F4:62 4:C4:58 6:.:0"),
    ("G2 D3 G3 Bb3 D4", "D3 G3 Bb3", "0.4:F4:65 2:Bb4:81 4:D5:74 5:C5:62 6:Bb4:65"),
    ("Eb2 Bb2 G3 Bb3 D4", "Eb3 G3 Bb3", "0:G4:73 3:Eb4:57 4:G4:66 6:Bb4:63"),
    ("F2 C3 Eb3 F3 A3", "F3 A3 C4", "0:C5:72 2:A4:66 4:F4:64 6:D4:56 7:C4:48"),
    ("Bb2 F3 Bb3 D4 G4", "D3 F3 Bb3", "0:Bb3:69 0.22:D4:54 0.53:F4:49 0.91:Bb4:55 1.38:D5:38"),
]
GREENWAY = [
    # Short independent compound-time cue. An answering bell takes the last two notes.
    (
        "D2 A2 D3 F#3 E4",
        "D3 A3 E4",
        "0.52:F#4:65 2:E4:58 3:D4:72 5:A4:68 6:D5:78 9:F#5:73 11:E5:55",
    ),
    ("B2 F#3 A3 B3 D4", "F#3 B3 D4", "0:D5:78 3:B4:71 6:F#4:63 8:A4:65 9:B4:70"),
    ("G2 D3 G3 B3 D4", "D3 G3 B3", "0:G4:75 2:A4:63 3:B4:68 6:D5:78 8:F#5:60 9:E5:71"),
    ("A2 E3 G3 A3 C#4", "G3 A3 C#4", "0:C#5:76 3:A4:71 5:G4:57 6:E4:64 9:.:0 11:E4:53"),
    ("F#2 C#3 F#3 A3 E4", "C#3 A3 C#4", "0:A4:74 2:C#5:70 3:F#5:81 6:E5:69 8:C#5:60 9:A4:71"),
    ("G2 D3 G3 B3 D4", "D3 G3 B3", "0:B4:74 2:D5:71 3:G5:81 6:F#5:74 8:D5:65 9:B4:66"),
    ("E2 B2 E3 G3 D4", "G3 B3 D4", "0:E5:78 2:D5:62 3:B4:71 5:G4:62 6:E4+G4:73 9:B4:71"),
    ("A2 E3 G3 A3 C#4", "E3 A3 C#4", "0:C#5:79 3:E5:75 5:C#5:57 6:A4:68 8:G4:60 9:E4:64"),
    ("G2 D3 G3 B3 D4", "D3 G3 B3", "0:B4:78 2:A4:62 3:G4:70 5:D5:72 6:G5:82 9:B5:64 11:A5:55"),
    ("D2 A2 D3 F#3 A3", "D3 F#3 A3", "0:F#5:75 3:D5:72 6:A4:70 8:F#4:60 9:A4:65"),
    ("A2 E3 G3 A3 C#4", "E3 G3 C#4", "0:E5:74 2:C#5:65 3:A4:69 5:G4:57 6:E4:62 9:C#4:56 11:.:0"),
    ("D2 A2 D3 F#3 B3", "D3 F#3 A3", "0:D4:71 0.32:F#4:57 0.68:A4:49 1.25:D5:46"),
]
PIECES = {
    60: dict(
        title="晴光入卷",
        tonic="Bb major",
        signature="4/4",
        bpm=96,
        subdivision=2,
        bars=PAGES,
        level=[
            0.77,
            0.79,
            0.87,
            0.82,
            0.92,
            0.95,
            0.91,
            0.84,
            0.77,
            0.82,
            0.88,
            0.96,
            1.00,
            1.03,
            1.06,
            0.99,
            1.00,
            0.93,
            0.90,
            0.86,
            0.88,
            0.84,
            0.77,
            0.69,
        ],
        bed=[
            0.05,
            0.14,
            0.21,
            0.25,
            0.32,
            0.34,
            0.38,
            0.31,
            0.22,
            0.23,
            0.34,
            0.37,
            0.40,
            0.41,
            0.49,
            0.45,
            0.43,
            0.38,
            0.37,
            0.32,
            0.35,
            0.30,
            0.26,
            0.22,
        ],
        chimes={
            0: [(2, "Bb5", 0.040)],
            3: [(4, "F5", 0.049)],
            6: [(4, "Eb6", 0.032)],
            9: [(4, "C5", 0.047)],
            12: [(2, "C6", 0.047)],
            14: [(0, "G5", 0.063)],
            18: [(4, "Eb6", 0.032)],
            20: [(2, "Bb5", 0.051)],
            23: [(1.65, "F5", 0.042)],
        },
    ),
    36: dict(
        title="绿道风铃",
        tonic="D major",
        signature="12/8",
        bpm=80,
        subdivision=3,
        bars=GREENWAY,
        level=[0.82, 0.88, 0.91, 0.85, 0.95, 0.98, 1.00, 0.97, 1.01, 0.92, 0.80, 0.72],
        bed=[0.08, 0.16, 0.24, 0.30, 0.34, 0.39, 0.41, 0.43, 0.44, 0.36, 0.24, 0.18],
        chimes={
            0: [(3, "D5", 0.071), (9, "F#5", 0.063)],
            1: [(9, "B5", 0.049)],
            3: [(9, "A5", 0.048), (10, "E5", 0.038)],
            4: [(3, "F#6", 0.038)],
            5: [(3, "G6", 0.034)],
            7: [(6, "A5", 0.046)],
            8: [(6, "G5", 0.069)],
            10: [(6, "E5", 0.049)],
            11: [(1.6, "A5", 0.052), (3, "D6", 0.035)],
        },
    ),
}


def note(name):
    return (
        12 * (int(name[-1]) + 1)
        + {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[name[0]]
        + name.count("#")
        - name.count("b")
    )


def hz(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def seconds(duration):
    return np.arange(round(duration * SR), dtype="f") / SR


def ease(x):
    t = np.clip(x, 0, 1)
    return t * t * (3 - 2 * t)


def smooth_noise(rng, n, step):
    return np.interp(
        np.arange(n), np.arange(0, n + step, step), rng.normal(size=1 + math.ceil(n / step))
    ).astype("f")


def noise(rng, n, lo, hi):
    # Band-limited air and mechanical noise, no sourced samples.
    x = rng.standard_normal(n, dtype=np.float32)
    f = np.fft.rfftfreq(n, 1 / SR)
    shape = np.exp(-((f / hi) ** 2)) * (1 - np.exp(-((f / lo) ** 2)))
    w = np.fft.irfft(np.fft.rfft(x) * shape.astype("f"), n).astype("f")
    return w / (np.std(w) + 1e-8)


@lru_cache(None)
def felt(n):
    """Hammer impulse exciting a mildly inharmonic, detuned unison."""
    f = hz(n)
    t = seconds(4.91)
    rng = np.random.default_rng(4110 + n)
    y = np.zeros_like(t)
    loss = 0.52 + 0.00118 * f
    stiffness = 0.000104 + 0.0000000006 * f * f + 0.21 / f**2
    # Hammer strike, missing harmonics at the strike point, soundboard resonances.
    for k in range(1, min(16, 1 + int(7400 / f))):
        fk = f * k * math.sqrt((1 + stiffness * k * k) / (1 + stiffness))
        level = abs(math.sin(0.385 * k) / math.sin(0.385)) * k**-1.83
        level *= (
            1
            + 0.37 * math.exp(-(((fk - 520) / 240) ** 2))
            + 0.29 * math.exp(-(((fk - 1160) / 480) ** 2))
        )
        level *= math.exp(-((fk / 2600) ** 1.30)) * rng.uniform(0.87, 1.08)
        if k == 1 and f < 174:
            level *= 0.70
        if k == 2 and f > 465:
            level *= 0.72
        # Slight phase separation between the strings gives a slow natural bloom.
        arg = TAU * fk * t + rng.uniform(-0.35, 0.35)
        pair = np.sin(arg) * 0.62 + 0.38 * np.sin(
            arg * (1.00055 + 0.00014 * math.sin(k * 0.7)) + 0.275
        )
        decay = loss * (1 + 0.205 * (k - 1) ** 1.38)
        y += level * pair * (0.70 * np.exp(-t * decay) + 0.35 * np.exp(-t * decay * 4.9))
        # A hammer imparts a transient high partial spectrum. At lower velocity
        # these partials vanish rapidly, long before the underlying string.
        if k > 1:
            hit = 0.18 * math.exp(-fk / 3600) / (k**0.33)
            y += hit * pair * np.exp(-t * (7 + fk / 760))
    y *= (1 - np.exp(-t / 0.0024)) * ease(t / 0.0013)
    nt = round(0.122 * SR)
    knock = noise(rng, nt, 230, 3800) * 0.153 + noise(rng, nt, 90, 540) * 0.067
    y[:nt] += knock * ease(t[:nt] / 0.002) * np.exp(-t[:nt] * 54) * ease((0.122 - t[:nt]) / 0.04)
    y *= ease((4.91 - t) / 0.41)
    # Balance the perceptual loudness of the high notes and the bass.
    y *= np.clip((340 / f) ** 0.14, 0.84, 1.28)
    return y


@lru_cache(None)
def bow(n):
    """Small section of bowed strings with independent drift and bow changes."""
    f = hz(n)
    t = seconds(4.87)
    rng = np.random.default_rng(61001 + n)
    y = np.zeros((len(t), 2), dtype="f")
    for j in range(4):
        arg = rng.uniform(0, TAU)
        cents = (-7, -2.2, 2.9, 7.4)[j] + rng.uniform(-1.4, 1.4)
        phase = TAU * f * (2 ** (cents / 1200)) * t
        phase += 0.00059 * f * np.sin(TAU * rng.uniform(4.45, 5.54) * t + arg)
        phase += 0.32 * np.sin(2.5 * t + arg * 3)
        s = np.zeros_like(t)
        for k in range(1, 10):
            fk = k * f
            amp = 1.25 * k**-1.30 * math.exp(-((fk / 2480) ** 2))
            amp *= (
                0.73
                + math.exp(-(((fk - 590) / 230) ** 2)) * 0.55
                + math.exp(-(((fk - 1280) / 400) ** 2)) * 0.33
            )
            s += amp * np.sin(k * phase + rng.uniform(0, TAU))
        s *= 0.78 + 0.15 * np.sin(t * 2.7 + arg) + 0.05 * smooth_noise(rng, len(t), 4100)
        pan = (0.23, 0.65, 0.38, 0.77)[j]
        y[:, 0] += s * math.sqrt(1 - pan) * 0.44
        y[:, 1] += s * math.sqrt(pan) * 0.44
    y += noise(rng, len(t), 630, 2400)[:, None] * 0.011
    return y


def mix(target, time, x, amp, pan=0.5):
    i = round(time * SR)
    first = max(0, -i)
    count = min(len(x) - first, len(target) - max(i, 0))
    if count <= 0:
        return
    v = x[first : first + count]
    region = target[max(i, 0) : max(i, 0) + count]
    if v.ndim == 1:
        region[:, 0] += v * (amp * math.sqrt(1 - pan))
        region[:, 1] += v * (amp * math.sqrt(pan))
    else:
        region += v * amp


def piano(dst, rng, time, name, sustain, energy, right=False):
    n = note(name)
    tone = felt(n)
    release = 0.215 if right else 0.24
    length = min(len(tone), round((sustain + release * 6.1) * SR))
    t = np.arange(length, dtype="f") / SR
    v = tone[:length] * np.exp(-np.maximum(t - sustain, 0) / release)
    v *= ease(((length - 1) / SR - t) / 0.15)
    pan = 0.49 + np.clip((n - 57) * 0.010, -0.21, 0.20) + rng.uniform(-0.016, 0.016)
    amp = (0.96 if right else 0.705) * energy * rng.uniform(0.95, 1.05)
    mix(dst, time + rng.uniform(-0.009, 0.009), v, amp, pan)


def pulse(rng):
    t = seconds(0.59)
    s = np.sin(TAU * (57 * t + 1.62 * (1 - np.exp(-t * 24)))) * np.exp(-t * 10.4)
    s += 0.19 * np.sin(TAU * 111 * t) * np.exp(-t * 22)
    s += 0.073 * noise(rng, len(t), 140, 720) * np.exp(-t * 65)
    return s * ease(t / 0.008) * ease((0.59 - t) / 0.21)


@lru_cache(None)
def chime(n):
    """A lightly struck stone chime. Its upper modes fade ahead of its pitch."""
    t = seconds(3.75)
    f = hz(n)
    rng = np.random.default_rng(21841 + n)
    y = np.zeros_like(t)
    for ratio, gain, loss in [
        (1, 0.8, 1.24),
        (1.0021, 0.29, 1.55),
        (2.006, 0.22, 2.8),
        (2.78, 0.083, 4.32),
        (3.983, 0.063, 3.4),
        (5.27, 0.029, 6.4),
    ]:
        y += gain * np.sin(TAU * f * ratio * t + rng.uniform(0, TAU)) * np.exp(-loss * t)
    y += 0.047 * noise(rng, len(t), 590, 5200) * np.exp(-65 * t)
    return y * ease(t / 0.0045) * ease((3.75 - t) / 0.52)


@lru_cache(None)
def pizz(n):
    """Short stopped string, with a small pitch fall after the attack."""
    t = seconds(1.29)
    f = hz(n)
    rng = np.random.default_rng(100271 + n)
    phase = TAU * f * (t + 0.00013 * (1 - np.exp(-42 * t)))
    y = np.zeros_like(t)
    for k in range(1, 11):
        size = math.sin(k * 0.95) * math.exp(-k * f / 3300) / k**1.24
        y += size * np.sin(k * phase) * np.exp(-(4.6 + 0.69 * k + f * 0.003) * t)
    y += 0.033 * noise(rng, len(t), 310, 2300) * np.exp(-50 * t)
    return y * ease(t / 0.003) * ease((1.29 - t) / 0.23)


def hand(steps, b, total):
    """Left-hand rolls. Return (finger index, eighth-note offset, energy)."""
    if b == total - 1:
        return [(0, 0, 0.90), (1, 0.10, 0.67), (2, 0.23, 0.53), (3, 0.38, 0.49), (4, 0.62, 0.36)]
    if b == total - 2:
        return [
            (0, 0, 0.80),
            (1, steps / 8, 0.50),
            (2, steps / 4, 0.47),
            (4, steps / 2, 0.46),
            (2, steps * 0.64, 0.31),
        ]
    if b == 0:
        return [
            (0, 0.07, 0.72),
            (1, 0.29, 0.46),
            (3, 0.62, 0.42),
            (2, steps / 2, 0.47),
            (4, steps * 0.76, 0.37),
        ]
    if steps == 12:
        patterns = [
            [
                (0, 0, 0.82),
                (1, 1, 0.48),
                (2, 2, 0.45),
                (3, 4, 0.40),
                (4, 5, 0.38),
                (2, 6, 0.51),
                (1, 8, 0.40),
                (3, 10, 0.33),
            ],
            [
                (0, 0, 0.78),
                (1, 2, 0.49),
                (3, 3, 0.47),
                (4, 5, 0.39),
                (1, 6, 0.50),
                (2, 8, 0.40),
                (3, 9, 0.42),
            ],
            [
                (0, 0, 0.85),
                (1, 1, 0.53),
                (3, 2, 0.48),
                (2, 3, 0.48),
                (1, 5, 0.38),
                (3, 6, 0.49),
                (4, 7, 0.40),
                (3, 8, 0.38),
                (1, 10, 0.39),
            ],
            [
                (0, 0, 0.76),
                (1, 1, 0.48),
                (2, 3, 0.46),
                (4, 4, 0.39),
                (3, 6, 0.45),
                (2, 8, 0.37),
                (1, 10, 0.31),
            ],
        ]
    else:
        patterns = [
            [
                (0, 0, 0.80),
                (2, 1, 0.47),
                (3, 1.06, 0.42),
                (1, 3, 0.50),
                (2, 4, 0.47),
                (4, 5, 0.42),
                (2, 7, 0.35),
            ],
            [
                (0, 0, 0.78),
                (1, 1, 0.47),
                (2, 2, 0.44),
                (4, 3, 0.39),
                (1, 4, 0.52),
                (2, 5, 0.45),
                (3, 6, 0.42),
            ],
            [
                (0, 0, 0.83),
                (1, 1, 0.50),
                (3, 1.98, 0.48),
                (4, 2.04, 0.38),
                (1, 4, 0.49),
                (3, 5, 0.41),
                (4, 7, 0.34),
            ],
            [(0, 0, 0.79), (1, 1, 0.49), (2, 2, 0.48), (3, 3, 0.42), (1, 4, 0.42), (4, 5, 0.38)],
        ]
    return patterns[b % 4]


def lead(dst, rng, text, base, step, steps, level, b, last):
    line = []
    for raw in text.split():
        start, pitches, vel = raw.split(":")
        line.append((float(start), pitches.split("+"), float(vel) / 100))
    for j, (start, chord, energy) in enumerate(line):
        if chord == ["."]:
            continue
        nxt = steps if last or j + 1 == len(line) else line[j + 1][0]
        assert 0 <= start < nxt <= steps
        hold = step * (nxt - start) + 0.062
        timing = 0.011 + 0.013 * math.sin(0.8 * b + start / 2.7)
        for i, name in enumerate(chord):
            gain = level * energy * (0.61 if i < len(chord) - 1 else 1.0)
            piano(dst, rng, base + start * step + timing + i * 0.012, name, hold, gain, True)


def string_bed(dst, rng, b, base, bar, bass, voicing, dynamic):
    # Independent desks drift gently across bar lines, with a shaped overlap
    # adapted to each film's tempo and a quieter sustain below the melody.
    for j, pitch in enumerate([bass] + voicing.split()):
        raw = bow(note(pitch))
        v = raw[(b * 2801 + j * 2609) % 19600 :]
        t = np.arange(len(v), dtype="f") / SR
        env = ease(t / rng.uniform(0.55, 0.79)) * ease((bar + 1.0 - t) / 1.18)
        env *= 0.85 + 0.12 * np.cos(1.84 * t + b * 2.2 + 1.85 * j)
        mix(
            dst,
            base - 0.32 + rng.uniform(-0.06, 0.06),
            v * env[:, None],
            dynamic * (0.41, 0.32, 0.27, 0.23)[j],
        )


def arrange(duration):
    dst = np.zeros((SR * duration, 2), dtype="f")
    rng = np.random.default_rng(3501938 + duration)
    piece = PIECES[duration]
    n = len(piece["bars"])
    bar = 4 * 60 / piece["bpm"]
    steps = 4 * piece["subdivision"]
    step = bar / steps
    assert n * bar == duration and n == len(piece["level"]) == len(piece["bed"])
    pulse_tone = pulse(rng)
    for b, (left, voicing, melody) in enumerate(piece["bars"]):
        base = bar * b
        last = b == n - 1
        chord = left.split()
        level = piece["level"][b]
        for finger, start, weight in hand(steps, b, n):
            hold = bar - start * step
            if finger and not last:
                hold = min(1.1, hold)
            piano(dst, rng, base + step * start, chord[finger], hold, level * weight)
        lead(dst, rng, melody, base, step, steps, level, b, last)
        string_bed(dst, rng, b, base, bar, chord[0], voicing, piece["bed"][b])
        for offset, name, gain in piece["chimes"].get(b, []):
            mix(dst, base + offset * step + 0.022, chime(note(name)), gain, 0.26 if b % 2 else 0.72)
        if b in ((4, 8) if steps == 12 else (4, 8, 12, 16, 20)):
            t = seconds(1.61)
            w = noise(rng, len(t), 1650, 5540) * ease(t / 1.01) * ease((1.61 - t) / 0.60)
            mix(dst, base - 1.00, w, 0.005, 0.66 if b % 8 == 0 else 0.31)
        moving = (1 <= b <= 9) if steps == 12 else (4 <= b <= 7 or 10 <= b <= 20)
        if not moving:
            continue
        # In compound time the plucked upper parts answer the two long beats.
        # The 4/4 cue has a syncopated bass and lighter off-beat chords.
        plucks = (
            [
                (0, 0, 0.242),
                (3, 3, 0.134),
                (5, 1, 0.12),
                (6, 2, 0.175),
                (9, 3, 0.134),
                (11, 1, 0.09),
            ]
            if steps == 12
            else [
                (0, 0, 0.27),
                (2, 2, 0.16),
                (3.45, 1, 0.135),
                (4, 0, 0.184),
                (5, 3, 0.138),
                (6, 2, 0.122),
            ]
        )
        for k, (offset, finger, gain) in enumerate(plucks):
            if b % 4 == 3 and offset > steps * 0.65:
                continue
            pan = 0.48 if finger < 2 else (0.25 if k % 3 else 0.71)
            note_time = base + offset * step + rng.uniform(-0.012, 0.015)
            mix(dst, note_time, pizz(note(chord[finger])), gain * level, pan)
        for offset, gain in [(0, 0.152), (steps * 0.5, 0.090)]:
            mix(dst, base + offset * step, pulse_tone, gain * level, 0.5)
        for j, offset in enumerate((steps * 0.25, steps * 0.75)):
            t = seconds(0.34)
            brush = (
                noise(rng, len(t), 840, 4900)
                * ease(t / 0.021)
                * np.exp(-t * 16)
                * ease((0.34 - t) / 0.082)
            )
            mix(
                dst,
                base + step * offset + rng.uniform(0.004, 0.017),
                brush,
                0.023 * level,
                0.35 + 0.30 * j,
            )
    return dst


def room(dry):
    """Stereo early reflections and a short, frequency-dependent diffuse tail."""
    n = len(dry)
    t = seconds(2.66)
    rng = np.random.default_rng(853301959)
    wet = dry * 0.846
    size = 1 << (n + len(t) - 1).bit_length()
    f = np.fft.rfftfreq(size, 1 / SR)
    # Gentle spectral shaping avoids sharp upper partials.
    eq = (
        (1 - np.exp(-((f / 42) ** 4)))
        * (1 - 0.115 * np.exp(-(((f - 400) / 180) ** 2)))
        * (0.92 + 0.08 * np.exp(-(((f - 1200) / 850) ** 2)))
    )
    eq *= np.exp(-((f / 7900) ** 2))
    for ch in (0, 1):
        tail = noise(rng, len(t), 100, 2450) * np.exp(-t * 3.3) + noise(
            rng, len(t), 1000, 5900
        ) * 0.38 * np.exp(-t * 5.8)
        tail *= ease((t - 0.021) / 0.043)
        tail *= 0.198 / np.sqrt(np.sum(tail**2))
        for ms, g in [
            (21, 0.069),
            (33, 0.065),
            (42, -0.055),
            (58, 0.052),
            (81, 0.044),
            (116, -0.042),
        ]:
            tail[round((ms + rng.uniform(-4, 4)) * SR / 1000)] += g
        # A little crossfeed prevents hard-panned notes from sounding isolated.
        bus = 0.69 * dry[:, ch] + 0.31 * dry[:, 1 - ch]
        spec = np.fft.rfft(bus, size) * np.fft.rfft(tail, size) + np.fft.rfft(wet[:, ch], size)
        wet[:, ch] = np.fft.irfft(spec * eq.astype("f"), size)[:n]
    return wet


def meter(dst):
    cmd = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-nostats",
        "-i",
        str(dst),
        "-af",
        "ebur128=peak=true:framelog=verbose",
        "-f",
        "null",
        "-",
    ]
    log = (
        subprocess.run(cmd, capture_output=True, check=True)
        .stderr.decode("utf8", "replace")
        .split("Summary:")[-1]
    )

    def val(label):
        return float(re.search(label + r":\s*(-?[0-9.]+)", log)[1])

    return {"integrated_lufs": val("I"), "true_peak_dbtp": val("Peak"), "lra_lu": val("LRA")}


def write(path, x):
    # Fixed TPDF dither and exact sample count for picture synchronization.
    rng = np.random.default_rng(1302)
    signal = x * 32767
    signal += rng.random(x.shape, dtype="f") - rng.random(x.shape, dtype="f")
    data = np.rint(signal).clip(-32767, 32767).astype("<i2")
    data[[0, -1]] = 0
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(2)
        wav.setsampwidth(2)
        wav.setframerate(SR)
        wav.writeframes(data.tobytes())


def render(out, duration):
    path = out / f"score{duration}.wav"
    y = room(arrange(duration))
    t = seconds(duration)
    y *= (ease(t / 0.126) * ease((duration - t) / (1.54 if duration == 60 else 2.0)))[:, None]
    # Subtle soft knee, then one fixed gain for the entire composition.
    y = np.tanh(y * 0.36)
    y *= 0.77 / np.max(np.abs(y))
    write(path, y)
    first = meter(path)
    delta = min(-17 - first["integrated_lufs"], -1.55 - first["true_peak_dbtp"])
    y *= 10 ** (delta / 20)
    write(path, y)
    level = meter(path)
    with wave.open(str(path), "rb") as w:
        assert w.getnframes() == duration * SR and w.getnchannels() == 2 and w.getframerate() == SR
        assert w.getsampwidth() == 2
        samples = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").reshape(-1, 2)
        assert not samples[[0, -1]].any()
        assert np.max(np.abs(samples.astype("i"))) < 32767
        assert np.all(np.max(np.abs(samples.reshape(duration, SR, 2)), axis=1) > 25)
        assert not np.array_equal(samples[:, 0], samples[:, 1])
    assert np.isfinite(y).all() and level["true_peak_dbtp"] < -1.0
    piece = PIECES[duration]
    return {
        "title": piece["title"],
        "file": path.name,
        "seconds": duration,
        "sample_rate": SR,
        "channels": 2,
        "frames": duration * SR,
        "bpm": piece["bpm"],
        "bars": len(piece["bars"]),
        "time_signature": piece["signature"],
        "tonic": piece["tonic"],
        "bit_depth": 16,
        "tempo_unit": "dotted quarter" if duration == 36 else "quarter",
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "lr_correlation": round(float(np.corrcoef(y.T)[0, 1]), 4),
        **level,
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, default=Path("work/tlmovie"))
    ap.add_argument("--duration", type=int, choices=(60, 36), nargs="+", default=[60, 36])
    args = ap.parse_args()
    if not shutil.which("ffmpeg"):
        ap.error("Install FFmpeg with ebur128 and add it to PATH.")
    args.out.mkdir(parents=True, exist_ok=True)
    result = []
    for d in args.duration:
        report = render(args.out, d)
        result.append(report)
        print(report, flush=True)
    (args.out / "score-meter.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf8"
    )


if __name__ == "__main__":
    main()
