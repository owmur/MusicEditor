# Development roadmap

The next goal is to edit a line with a different syllable count and check whether listeners can hear the join. The current release takes isolated vocal performances as inputs. It can match hand-supplied landmarks, compare takes blind, and flag transcript differences. The [synthetic benchmark](benchmark.md) measures exported notes. Connected singing is the next test.

## Planned work

These estimates cover roughly 100 hours of future development. They are planning estimates and can change as experiments expose new problems.

| Work | Estimate | What would demonstrate progress |
| --- | ---: | --- |
| Measure timing on sung words | 25 h | Crop each rendered phrase automatically, run the optional aligner again, and compare word times against hand-marked examples. Flag uncertain alignments. |
| Support unequal syllable counts | 25 h | Match stressed syllables to beats while allowing extra or missing syllables. Compare with manual anchors on shorter and longer replacement lines. |
| Evaluate audio quality | 20 h | Compare at least two voices and three tempos on cleared recordings. Record pairwise preferences alongside pitch, coverage, timing and transcript differences. |
| Improve editing controls | 20 h | Let a listener adjust anchors and loop a join in the browser. Save an updated manifest that the CLI can replay. |
| Test and document the workflow | 10 h | Exercise mono, stereo, sample-rate changes and malformed inputs from a clean install. Publish a worked example using shareable material. |

## First experiment

Pick short, isolated phrases with matching words and manually annotate the word centers. Use separate phrases to tune settings and to evaluate the frozen settings. Compare uncorrected, timing-only and timing-plus-pitch renders. Keep the reference backing and playback gain identical across each set.

The same aligner can repeat the same mistake during fitting and evaluation. Keep manual annotations out of the optimizer on the evaluation set. Report median and worst word error, aligner failures, voiced coverage and the number of usable phrases. Inspect cases where listeners prefer a take with a worse numerical score before choosing a default.

## Working locally

Use small changes that can be rerun from the terminal. When evaluating an AI-generated edit, identify the failure case, compare proposals on the same inputs and inspect the diff for changed assumptions. A change to the time map should preserve duration and monotonicity. A change to the mixer should preserve surrounding samples and the shared backing.

```sh
uv run --no-sync python -m pytest -q tests/test_alignment.py tests/test_session.py tests/test_benchmark.py
uv run --no-sync python -m musiceditor.cli benchmark
git diff --check
git diff --stat
```

Run the [full test suite](../README.md#development) before pushing. Refresh the non-editable install before benchmarking a changed package. Keep source recordings, transcripts, model checkpoints and listening sessions local.
