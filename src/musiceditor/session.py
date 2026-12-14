"""Turn a manifest of audio files into synchronized, level-matched blind comparisons."""

import hashlib
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from .alignment import fit_warp, pitch_at, pitch_scores, resynthesize, validate_centers
from .audio import loudness, peak, read_audio, replace, stereo


def prepare_take(data, target, rate, settings, centers):
    """Preserve untouched stereo takes. Praat edits use a centered mono lead."""
    source = settings.get("centers_s", [])
    if not isinstance(source, list):
        raise ValueError("centers_s must be a list")
    pitch = settings.get("match_pitch", False)
    if not isinstance(pitch, bool):
        raise ValueError("match_pitch must be true or false")

    warp = fit_warp(len(data) / rate, len(target) / rate, source, centers if source else [])
    timing = {}
    if source:
        timing["input_mae_ms"] = float(np.mean(np.abs(np.asarray(source) - centers)) * 1000)
        timing["projected_mae_ms"] = float(np.mean(np.abs(warp.project(source) - centers)) * 1000)
    if source or pitch or abs(len(data) - len(target)) > 1:
        result = resynthesize(data.mean(axis=1), target.mean(axis=1), rate, warp, pitch)
        data = result[:, None]
    elif len(data) != len(target):
        data = np.pad(data[: len(target)], ((0, max(0, len(target) - len(data))), (0, 0)))
    return replace(target, data, rate), timing


def render(manifest: Path, output: Path):
    """Render the original and all candidates. Never merge two sessions on disk."""
    spec = json.loads(manifest.read_text(encoding="utf-8"))
    if output.exists():
        raise FileExistsError(f"Choose a new output directory. {output} already exists")
    if (
        not isinstance(spec, dict)
        or not isinstance(spec.get("takes"), list)
        or len(spec["takes"]) < 2
    ):
        raise ValueError("A blind session requires at least two takes")
    folder = manifest.parent
    vocal, rate = read_audio(folder / spec["vocal"])
    backing, backing_rate = read_audio(folder / spec["backing"])
    if len(vocal) != len(backing) or rate != backing_rate:
        raise ValueError("Vocal and backing stems must share a sample rate and frame count")
    vocal, backing = stereo(vocal), stereo(backing)
    start, stop = (round(t * rate) for t in spec["region_s"])
    if not 0 <= start < stop <= len(vocal) or stop - start < 0.4 * rate:
        raise ValueError("Choose a region within the stems lasting at least 0.4 seconds")
    target = vocal[start:stop]
    centers = validate_centers(spec.get("centers_s", []), len(target) / rate)
    times = np.arange(0.005, len(target) / rate, 0.01)
    reference = pitch_at(target.mean(axis=1), rate, times)
    candidates = []
    metrics = []
    names = set()
    maximum = peak(vocal, backing + vocal)
    for take in spec["takes"]:
        if not isinstance(take, dict):
            raise ValueError("Each take needs a name and file")
        name = take["name"]
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError("Give each take a unique nonempty name")
        names.add(name)
        data, _ = read_audio(folder / take["file"], rate)
        edited, timing = prepare_take(data, target, rate, take, centers)
        maximum = max(maximum, peak(edited, edited + backing[start:stop]))
        observed = pitch_at(edited.mean(axis=1), rate, times)
        metrics.append(
            {
                "name": name,
                **timing,
                **pitch_scores(reference, observed),
                "phrase_lufs": loudness(edited, rate),
            }
        )
        candidates.append(edited)

    # One gain across both listening modes and every take avoids level cues.
    gain = min(1.0, 0.945 / maximum)
    report = {
        "sample_rate": rate,
        "region_s": [start / rate, stop / rate],
        "gain": gain,
        "reference_lufs": loudness(target, rate),
        "takes": metrics,
    }
    output.mkdir(parents=True)
    digest = hashlib.sha256()
    for mode in ("mix", "solo"):
        (output / mode).mkdir()
    for index, phrase in enumerate([target, *candidates]):
        stem = vocal.copy()
        stem[start:stop] = phrase
        label = f"{index:02d}" if index else "reference"
        for mode, signal in (("mix", stem + backing), ("solo", stem)):
            path = output / mode / f"{label}.wav"
            sf.write(path, signal * gain, rate, subtype="PCM_24")
            with path.open("rb") as stream:
                digest.update(hashlib.file_digest(stream, "sha256").digest())

    payload = json.dumps(report, ensure_ascii=True, allow_nan=False, indent=2)
    (output / "report.json").write_text(payload + "\n", encoding="utf-8")
    digest.update(payload.encode())
    template = Path(__file__).with_name("player.html").read_text(encoding="utf-8")
    # The only dynamic content is JSON. Escape HTML script boundaries even in take names.
    html = template.replace("__SESSION__", digest.hexdigest()[:20]).replace(
        "__REPORT__", payload.replace("<", r"\u003c")
    )
    page = output / "index.html"
    page.write_text(html, encoding="utf-8")
    return page
