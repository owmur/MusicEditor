"""Audio I/O, loudness matching and edits that leave the surrounding audio intact."""

import math
from pathlib import Path

import numpy as np
import pyloudnorm as pyln
import soundfile as sf
from scipy.signal import resample_poly


def read_audio(path: Path, rate=None):
    data, native = sf.read(path, always_2d=True)
    if native < 8000 or data.shape[1] > 2 or not data.size or not np.isfinite(data).all():
        raise ValueError(f"Expected finite mono or stereo audio at 8 kHz or higher in {path}")
    if rate and native != rate:
        factor = math.gcd(rate, native)
        data = resample_poly(data, rate // factor, native // factor, axis=0)
    return data, rate or native


def stereo(audio):
    return np.broadcast_to(audio, (len(audio), 2))


def loudness(audio, rate):
    level = pyln.Meter(rate).integrated_loudness(stereo(audio))
    if not np.isfinite(level):
        raise ValueError("Cannot match loudness of silence or an entirely gated phrase")
    return float(level)


def replace(phrase, take, rate):
    """Equalize integrated loudness, then crossfade inside both ends of the selection."""
    target = loudness(phrase, rate)
    gain = 10 ** ((target - loudness(take, rate)) / 20)
    width = round(0.006 * rate)
    ramp = np.sin(np.linspace(0, np.pi / 2, width)) ** 2
    blend = np.ones((len(phrase), 1))
    blend[:width, 0] = ramp
    blend[-width:, 0] = ramp[::-1]
    return stereo(phrase) * (1 - blend) + stereo(take) * gain * blend


def peak(*signals):
    return max(float(np.max(np.abs(signal))) for signal in signals)
