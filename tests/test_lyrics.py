import json
import sys
from itertools import product

import pytest

from musiceditor.cli import main
from musiceditor.lyrics import audit, format_audit


def test_missing_line_does_not_shift_later_lyrics():
    result = audit("First light\n\nA passing train\nThen silence", "First light then silence")
    assert result["edits"] == 3
    assert result["word_error_rate"] == pytest.approx(3 / 7)
    assert result["flagged_lines"] == [
        dict(
            line=3, expected="a passing train", heard="", substitutions=0, deletions=3, insertions=0
        )
    ]
    assert "[no words aligned]" in format_audit(result)


def test_normalize_timestamps_case_unicode_and_apostrophes():
    assert audit("Café, DON'T go!\nStay", "<|0.00|>Cafe\u0301 don’t go<|2.40|>stay")["edits"] == 0
    assert audit("two", "2")["edits"] == 1


def test_insertions_at_boundaries_and_substitutions():
    report = audit("a b\nc d", "start a b extra c x end")
    first, last = report["flagged_lines"]
    assert first["heard"] == "start a b extra"
    assert first["insertions"] == 2
    assert last["heard"] == "c x end"
    assert last["substitutions"] == 1 and last["insertions"] == 1


def test_empty_transcript_and_excess_words():
    assert audit("a b\nc", "")["edits"] == 3
    assert audit("yes", "yes yes yes yes")["word_error_rate"] == 3
    with pytest.raises(ValueError, match="reference"):
        audit("...!", "word")
    with pytest.raises(ValueError, match="Split"):
        audit("yes " * 3200, "no " * 3200)


def test_repeat_alignment_agrees_with_exhaustive_edit_distance():
    def distance(x, y):
        if not x or not y:
            return len(x) + len(y)
        return min(
            distance(x[1:], y[1:]) + (x[0] != y[0]),
            1 + distance(x[1:], y),
            1 + distance(x, y[1:]),
        )

    phrases = [seq for n in range(4) for seq in product(("do", "re"), repeat=n)]
    for x in phrases[1:]:
        for y in phrases:
            result = audit("\n".join(x), " ".join(y))
            assert result["edits"] == distance(x, y)


def test_json_command(tmp_path, capsys, monkeypatch):
    reference, transcript = tmp_path / "lyrics.txt", tmp_path / "asr.txt"
    reference.write_text("out of time\ncatch a train")
    transcript.write_text("out of tune catch a train")
    monkeypatch.setattr(
        sys, "argv", ["music-editor", "check-lyrics", str(reference), str(transcript), "--json"]
    )
    main()
    assert json.loads(capsys.readouterr().out)["flagged_lines"][0]["substitutions"] == 1
