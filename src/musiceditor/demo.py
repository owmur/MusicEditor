"""Make an original, repeatable five-note phrase with known timing errors."""

import json
from pathlib import Path

import numpy as np
import soundfile as sf

RATE = 24000


def lead(centers, detune, brightness):
    """A harmonic source with a soft vowel-like spectrum and a little vibrato."""
    t = np.arange(3 * RATE) / RATE
    voice = np.zeros_like(t)
    for center, midi in zip(centers, [60, 64, 67, 69, 67], strict=True):
        local = t - center
        envelope = np.cos(np.pi * np.clip(local / 0.39, -0.5, 0.5)) ** 1.3
        hz = 440 * 2 ** ((midi - 69 + detune + 0.10 * np.sin(31 * local)) / 12)
        phase = np.cumsum(hz) * 2 * np.pi / RATE
        wave = np.sin(phase) + brightness * (0.44 * np.sin(2 * phase) + 0.24 * np.sin(3 * phase))
        voice += envelope * wave
    return 0.24 * voice


def accompaniment():
    """A short, stereo plucked chord pattern with alternating bass notes."""
    time = np.arange(4 * RATE) / RATE
    audio = np.zeros((len(time), 2))
    for index, note in enumerate([48, 55, 64, 67, 45, 52, 60, 64, 41, 48, 57, 60, 43, 50, 59, 62]):
        age = np.maximum(0, time - index * 0.25)
        env = np.minimum(age * 160, 1) * np.exp(-4 * age)
        angle = 2 * np.pi * 440 * 2 ** ((note - 69) / 12) * age
        wave = env * (np.sin(angle) + 0.26 * np.sin(2 * angle))
        audio += 0.10 * wave[:, None] * ([0.7, 1] if index % 2 else [1, 0.7])
    return audio * np.clip((4 - time) * 20, 0, 1)[:, None]


def make_demo(folder: Path):
    folder.mkdir(parents=True)
    reference = [0.35, 0.87, 1.42, 1.91, 2.53]
    late = [0.48, 1.01, 1.56, 2.09, 2.67]
    vocal = np.pad(lead(reference, 0, 1), RATE // 2)
    for name, data in [
        ("lead", vocal),
        ("backing", accompaniment()),
        ("late", lead(late, -1.3, 1)),
        ("bright", lead(reference, 0.48, 1.65)),
    ]:
        sf.write(folder / f"{name}.wav", data, RATE, subtype="PCM_24")
    spec = {
        "vocal": "lead.wav",
        "backing": "backing.wav",
        "region_s": [0.5, 3.5],
        "centers_s": reference,
        "takes": [
            {"name": "Late and flat", "file": "late.wav"},
            {"name": "Timing correction", "file": "late.wav", "centers_s": late},
            {
                "name": "Timing and pitch correction",
                "file": "late.wav",
                "centers_s": late,
                "match_pitch": True,
            },
            {"name": "Brighter tone", "file": "bright.wav"},
        ],
    }
    path = folder / "session.json"
    path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    return path
