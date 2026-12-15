# MusicEditor

Replace a vocal phrase without moving the rest of the song. MusicEditor lines up alternative takes, matches their loudness, and gives you a blind A/B player to hear each edit in context.

The project grew out of a question about editing lyrics. **Can a generated line keep the rhythm and melody of the recording and still sound natural?** A pitch score can miss a broken syllable. The player hides the method names and measurements until you finish listening.

MusicEditor is an independent, AI-assisted Python project. Its core is the timing solver, pitch correction, audio renderer, transcript comparison and listening interface. The [original experiments](docs/experiment.md) used external models to generate candidate performances. The editing tools run locally on audio you provide.

[Reproduce the benchmark](docs/benchmark.md) · [Read the development roadmap](docs/roadmap.md) · [Check the latest test run](https://github.com/owmur/MusicEditor/actions/workflows/ci.yml)

## Try it in a minute

With [uv](https://docs.astral.sh/uv/) and Python 3.12, run these commands from the repository root.

```sh
uv sync --locked --no-editable --python 3.12
uv run --no-sync music-editor demo demo
```

Open `demo/listen/index.html` locally after generation. You can also install with `python -m pip install .` in a virtual environment and run `music-editor demo demo`. Choose a new folder for each run.

The demo synthesizes a five-note lead and a plucked accompaniment from scratch. Compare a deliberately late and flat performance, two different corrections, and a brighter alternative. It runs on CPU without model weights, source recordings, API keys or a server.

![Blind listening player with controls to compare two takes, hear the reference and switch between the mix and solo vocals](docs/listening.png)

Use **Play A then B** to audition the edit, or switch takes during playback to follow the same moment. Keep your preferred take until every challenger has played. The final screen reveals the methods and lets you save the winning mix. Progress stays in browser storage when available.

## Measure the exported audio

```sh
uv run --no-sync music-editor benchmark
```

The benchmark renders early, late and drifting takes, reopens the WAVs and measures where each note landed. In the late example, mean absolute note timing error fell from **146.02 ms to 3.45 ms** after timing and pitch correction. The fitted map predicted 0.39 ms. [See all three cases](docs/benchmark.md) and why the measured result matters.

## What the earlier vocal experiment found

In an earlier [18-take reconstruction experiment](docs/experiment.md), the same continuous AuK performance was evaluated before and after timing and pitch correction.

| Measurement | Original take | Corrected take |
| --- | ---: | ---: |
| Mean absolute word timing error | 164 ms | 10 ms |
| Median absolute pitch error | 115 cents | 19 cents |
| Voiced reference frames covered | 77% | 93% |

These measurements describe one 7.42-second passage with 23 words. The correction uses the reference timing and melody directly. Listening is still needed to judge pronunciation, timbre and artifacts. The original recordings stay private. The synthetic demo is a separate, repeatable exercise.

## Use your own material

Provide synchronized vocal and backing stems plus at least two isolated takes of a replacement phrase. Candidates can come from a microphone, a synthesizer or an external singing model. MusicEditor starts with audio files. The external singing models are separate downloads.

```sh
uv run --no-sync music-editor compare demo/session.json another-session
```

See the [input format and output guide](docs/sessions.md) for word landmarks, pitch matching, audio formats and the optional Wav2Vec2 aligner. Use audio and voices you have permission to work with.

For a separate check on pronunciation and missing lines, run `music-editor check-lyrics lyrics.txt transcript.txt` in the activated environment. The [transcript checker](docs/sessions.md#check-the-words) reports the affected lines and word error rate. It works with an existing transcript.

## How it works

1. [Fit a time map](src/musiceditor/alignment.py) from corresponding word centers with bounded least squares. Smooth the local duration ratios and normalize the endpoint to the desired length.
2. Transfer voiced pitch where requested. Ignore large pitch jumps and taper correction through unvoiced gaps. Praat resynthesizes the phrase with overlap-add.
3. [Match integrated loudness](src/musiceditor/audio.py) and crossfade inside the edit. A shared gain protects the loudest mix from clipping.
4. [Render and score](src/musiceditor/session.py) synchronized 24-bit WAVs, then [compare blind](src/musiceditor/player.html). The player runs locally and switches between full mixes and vocal stems.

## Development

```sh
uv sync --locked --no-editable --group browser --python 3.12
uv run --no-sync playwright install chromium
uv run --no-sync python -m pytest -q
uv run --no-sync ruff check src tests examples
uv run --no-sync ruff format --check src tests examples
```

With Chrome installed, skip the Chromium download and set `BROWSER_CHANNEL=chrome` when running pytest. Omit the browser group for audio-only tests. Repeat the non-editable install after package changes to refresh the installed CLI.

## In progress

The next step is to check word timing in exported singing against human annotations, then extend the solver to replacements with different syllable counts. The [roadmap](docs/roadmap.md) describes the experiments, estimated effort and criteria for judging each change.
