"""Measure timing in exported audio independently of the fitted duration curve."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import soundfile as sf

from .alignment import pitch_at, pitch_scores
from .demo import LATE, make_example
from .session import render

# Each source has five separated pulses. Include early, late and changing offsets.
CASES = {
    "late": (LATE, -1.3),
    "early": ([0.22, 0.73, 1.30, 1.78, 2.40], 0.8),
    "drifting": ([0.24, 0.81, 1.42, 1.99, 2.66], -0.6),
}


def pulse_centers(audio: np.ndarray, rate: int) -> np.ndarray:
    """Energy centroids of separated notes, suitable for the synthetic fixtures only."""
    width = round(rate * 0.005)
    padded = np.pad(audio, (0, -len(audio) % width))
    energy = np.square(padded.reshape(-1, width)).sum(axis=1)
    # Split at gaps below 1% of the strongest frame's energy. Discard runs under 50 ms.
    active = energy > 0.01 * energy.max()
    edges = np.flatnonzero(np.diff(active.astype(int), prepend=0, append=0))
    centers = []
    for left, right in edges.reshape(-1, 2):
        if (right - left) * width >= 0.05 * rate:
            times = (np.arange(left, right) + 0.5) * width / rate
            centers.append(np.average(times, weights=energy[left:right]))
    return np.array(centers)


def _measure(folder: Path, expected_count: int):
    report = json.loads((folder / "report.json").read_text(encoding="utf-8"))
    rate = report["sample_rate"]
    start, stop = (round(t * rate) for t in report["region_s"])

    def read(label):
        audio, sr = sf.read(
            folder / "solo" / f"{label}.wav", start=start, stop=stop, always_2d=True
        )
        if sr != rate or len(audio) != stop - start:
            raise ValueError(f"Unexpected audio dimensions in {label}")
        mono = audio.mean(axis=1)
        centers = pulse_centers(mono, rate)
        if len(centers) != expected_count:
            raise ValueError(f"Detected {len(centers)} of {expected_count} notes in {label}")
        return centers, pitch_at(mono, rate, np.arange(0.005, len(audio) / rate, 0.01))

    target, melody = read("reference")
    results = []
    for i, take in enumerate(report["takes"], 1):
        centers, pitch = read(f"{i:02d}")
        errors = np.abs(centers - target) * 1000
        results.append(
            {
                "method": take["name"],
                "measured_mae_ms": float(errors.mean()),
                "max_error_ms": float(errors.max()),
                "projected_mae_ms": take.get("projected_mae_ms"),
                **pitch_scores(melody, pitch),
            }
        )
    return results


def benchmark():
    """Run every case through the same JSON manifest, renderer and PCM export as a user."""
    results = {}
    with TemporaryDirectory(prefix="musiceditor-") as temp:
        for case, (centers, detune) in CASES.items():
            folder = Path(temp) / case
            manifest = make_example(folder, centers, detune)
            page = render(manifest, folder / "listen")
            results[case] = _measure(page.parent, len(centers))
    return results


def format_benchmark(results):
    rows = [
        f"{'Case':<11} {'Method':<28} {'MAE (ms)':>10} {'Max (ms)':>10} {'Cents':>8} {'Voiced':>8}"
    ]
    for case, takes in results.items():
        for take in takes:
            cents = take["pitch_cents"]
            share = take["coverage_pct"]
            pitch = f"{cents:.1f}" if cents is not None else "-"
            coverage = f"{share:.1f}%" if share is not None else "-"
            rows.append(
                f"{case:<11} {take['method']:<28} {take['measured_mae_ms']:10.2f} "
                f"{take['max_error_ms']:10.2f} {pitch:>8} {coverage:>8}"
            )
    return "\n".join(rows)
