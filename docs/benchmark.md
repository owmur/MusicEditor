# How close is the exported note to the target?

The optimizer fits a time map to supplied landmarks. The listener hears a waveform after resynthesis, loudness matching, crossfades and quantization. A small residual in the fitted map can hide a larger error in that waveform.

## Reproduce the test

From the root of a fresh checkout, run the following commands. The benchmark uses a temporary folder and requires no external models.

```sh
uv sync --locked --no-editable --python 3.12
uv run --no-sync music-editor benchmark
uv run --no-sync music-editor benchmark --json
```

Each case has five notes. The same take goes through three paths, with no correction, timing correction alone, and timing plus pitch correction. All three share a backing track and pass through the regular manifest reader and 24-bit WAV writer. The benchmark reopens the isolated reference and each exported take.

## Results

One local run on macOS with Python 3.12 and the locked dependencies gave the following mean absolute note timing errors. The last two columns concern the same fully corrected take.

| Source | Before | Timing only | Predicted after both corrections | Measured after both corrections |
| --- | ---: | ---: | ---: | ---: |
| Late and flat | 146.02 ms | 3.24 ms | 0.39 ms | 3.45 ms |
| Early and sharp | 129.98 ms | 4.36 ms | 0.65 ms | 4.36 ms |
| Starts early and ends late | 76.02 ms | 5.91 ms | 1.01 ms | 5.94 ms |

Timing alone left the late take about 130 cents off pitch. Pitch correction reduced that to about 6 cents with 96% voiced coverage. The mean timing error increased by 0.21 ms in that run. The extra pitch step is useful for this take, but a singer's intentional pitch bends may be worth preserving. The two corrections can be auditioned separately.

## Measurement choices

- **Find the notes again.** Split the isolated signal into 5 ms frames. Group consecutive frames above 1% of the strongest frame's energy and discard groups shorter than 50 ms. The center is the energy-weighted mean frame time. Compare those centers in sequence with the reference. If a note disappears, the benchmark fails instead of averaging over fewer events.
- **Keep errors interpretable.** The CLI reports mean and worst absolute timing errors in milliseconds. Pitch error is the median absolute distance in cents over jointly voiced frames. Coverage shows which fraction of voiced reference frames contribute.
- **Test the measurement itself.** A [regression test](../tests/test_benchmark.py) deliberately delays an exported WAV by 50 ms without changing the saved time map. The measured error must move with the audio. Replacing that file with silence must fail.
- **Test the edit boundaries.** A [separate test](../tests/test_session.py) places nonzero audio across both joins. The context and both boundary samples must match the exported reference exactly. This catches accidental muting that a silent lead-in would conceal.

These are synthetic regression cases with distinct note gaps. Continuous singing, consonants and overlapping voices require a different detector. For the earlier word-level study and its limitations, see the [18-take experiment](experiment.md).
