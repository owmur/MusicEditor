# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["torch==2.8.0", "torchaudio==2.8.0", "numpy", "scipy", "soundfile"]
# ///
"""Estimate word centers in isolated English vocal phrases with Wav2Vec2 CTC."""

import argparse
import itertools
import json
import math
import re
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly


def centers_from_path(words, tokens, path, scores):
    """Reduce nonblank CTC runs to weighted letter times, then average within words."""
    letters = []
    observed = []
    for token, group in itertools.groupby(range(len(path)), key=path.__getitem__):
        if token == 0:
            continue
        frames = np.array(list(group))
        # This bundle has 25 ms receptive fields and a 20 ms stride.
        times = 0.0125 + frames * 0.020
        log_probs = scores[frames]
        letters.append(np.average(times, weights=np.exp(log_probs - log_probs.max())))
        observed.append(int(token))
    if observed != tokens:
        raise ValueError("Alignment did not recover the transcript")
    centers = []
    offset = 0
    for word in words:
        centers.append(float(np.mean(letters[offset : offset + len(word)])))
        offset += len(word) + 1  # Skip the separator emission.
    return centers


def analyze(audio_paths, transcript):
    import torch
    import torchaudio as ta

    words = re.findall("[A-Z']+", transcript.upper().replace("’", "'"))
    if not words:
        raise ValueError("Supply an English transcript with numbers spelled out")
    bundle = ta.pipelines.WAV2VEC2_ASR_BASE_960H
    labels = bundle.get_labels()
    tokens = [labels.index(char) for char in "|".join(words)]
    targets = torch.tensor([tokens], dtype=torch.int32)
    model = bundle.get_model().eval()
    results = []
    with torch.inference_mode():
        for path in audio_paths:
            samples, rate = sf.read(path, always_2d=True, dtype="float32")
            factor = math.gcd(rate, bundle.sample_rate)
            mono = resample_poly(samples.mean(axis=1), bundle.sample_rate // factor, rate // factor)
            emissions, _ = model(torch.from_numpy(mono)[None, :])
            ids, scores = ta.functional.forced_align(emissions.log_softmax(-1), targets, blank=0)
            centers = centers_from_path(words, tokens, ids[0].numpy(), scores[0].numpy())
            results.append({"file": str(path), "centers_s": centers})
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("transcript", type=Path, help="Plain text shared by these phrases")
    parser.add_argument("clips", type=Path, nargs="+", help="Isolated phrases, one WAV per take")
    args = parser.parse_args()
    print(json.dumps(analyze(args.clips, args.transcript.read_text(encoding="utf-8")), indent=2))
