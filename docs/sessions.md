# Preparing a listening session

Start with short, synchronized WAV excerpts. Keep a little music on each side of the edit so listeners can hear the joins. Both stems must start together with identical frame counts and sample rates. The player saves full-length mixes, so long stems increase memory and disk use.

This example replaces seconds 0.5 through 3.5 in the generated demo. Put the JSON file beside the audio or use paths relative to the JSON file.

```json
{
  "vocal": "lead.wav",
  "backing": "backing.wav",
  "region_s": [0.5, 3.5],
  "centers_s": [0.35, 0.87, 1.42, 1.91, 2.53],
  "takes": [
    {"name": "Uncorrected", "file": "late.wav"},
    {
      "name": "Time and pitch",
      "file": "late.wav",
      "centers_s": [0.48, 1.01, 1.56, 2.09, 2.67],
      "match_pitch": true
    }
  ]
}
```

Run `music-editor compare session.json audition` with the environment activated. The output directory must be new.

| Field | Meaning |
| --- | --- |
| `region_s` | Start and end seconds on the stems. Use at least 0.4 seconds for loudness measurement. |
| Top-level `centers_s` | Optional word or note centers in seconds from the **start of the edit**. |
| Take `centers_s` | Corresponding centers from the **start of the candidate file**. Use the same count in increasing order, strictly inside the phrase. Omit for uniform duration fitting. |
| `match_pitch` | Optional boolean, default false. Use the recorded phrase as a pitch guide. |
| `name` | Unique method label revealed at the end. |

Each take contains just the replacement phrase and can last between half and twice the selected duration. The loader resamples candidates to the stem rate. Mono and stereo files at 8 kHz or above are supported. Praat edits work on a mono lead and center it in the mix. Same-length stereo candidates retain their width when no corrections are requested. Prefer dry, isolated vocals. Check octave jumps on voices outside the 65–500 Hz analysis range.

## Optional word alignment

The [standalone alignment helper](../examples/word_centers.py) estimates word centers for isolated English phrases that share a transcript. Crop the reference to the selected region before analysis. Provide plain text with numbers spelled out. Run this from the repository root.

```sh
uv run --python 3.12 examples/word_centers.py words.txt reference.wav alternative.wav
```

The script pins Torch and TorchAudio 2.8 for the forced alignment API. Its first run downloads those dependencies and the pretrained Wav2Vec2 ASR model. Inference runs locally. Copy the reference centers into the top-level array and each alternative's centers into its take. The estimator averages letter emission times, so inspect the results when singing differs from speech. With different lyrics, choose matching musical anchors manually.

## Reading the output

- `index.html` opens offline next to `solo/` and `mix/`. Each folder has a reference and one numbered WAV per take. Playback starts up to 750 ms before the edit.
- `report.json` lists the methods in file order. Avoid reading it before auditioning if you want a blind comparison. The order in the player is randomized. A listener can undo a pick or restart.
- `pitch_cents` is the median absolute difference where both signals are voiced. A semitone equals 100 cents. `coverage_pct` is the percentage of voiced reference frames matched by voiced candidate frames. Missing scores are null.
- `input_mae_ms` and `projected_mae_ms` compare supplied word centers before and after applying the fitted map. The latter is a model prediction. Re-align the rendered phrase to measure actual performance.
- `phrase_lufs` is measured after crossfading, before the common output gain. The six-millisecond transitions can slightly change loudness. The shared gain is linear.

The player hides names during voting, but anyone inspecting the local files can find them. A winner-stays sequence is order dependent. Treat its result as an editing preference for one session.

## Check the words

A take can follow the melody and still drop a line. Save the intended lyrics as UTF-8 text with one phrase per line. Transcribe the performance separately, without feeding the transcriber the intended words. Remove stage directions and duplicated text from overlapping transcript windows.

```sh
uv run --no-sync music-editor check-lyrics lyrics.txt transcript.txt
uv run --no-sync music-editor check-lyrics lyrics.txt transcript.txt --json
```

The command compares two text files locally. It ignores case, punctuation, apostrophes and numeric Whisper timestamp tags. Spelling and numbers still matter. It aligns all words together, so a skipped phrase can be flagged without shifting the following lines. The JSON includes the original line numbers and counts of substitutions, deletions and insertions. Extra words between lines count against the preceding line. Repeated choruses can have several equally good alignments.

Word error rate is total word edits divided by reference words. It can exceed 100% with enough insertions. Listen to flagged lines before making changes since a transcription error can look like a performance error. Split long documents at the same verse boundary if the alignment exceeds ten million cells.
