import json

import numpy as np
import pytest
import soundfile as sf

from musiceditor.audio import read_audio
from musiceditor.session import render


def test_demo_improves_pitch_and_voiced_overlap(listening_session):
    _, report = listening_session
    raw, timed, corrected, _ = report["takes"]
    assert timed["projected_mae_ms"] < 2 < timed["input_mae_ms"]
    assert corrected["pitch_cents"] < 15 < raw["pitch_cents"]
    assert corrected["coverage_pct"] > 90 > raw["coverage_pct"]
    for take in report["takes"]:
        assert abs(take["phrase_lufs"] - report["reference_lufs"]) < 0.05


def test_same_backing_and_untouched_context(listening_session):
    folder, report = listening_session
    a, b = (round(t * report["sample_rate"]) for t in report["region_s"])
    reference, sr = sf.read(folder / "solo/reference.wav")
    backing = sf.read(folder / "mix/reference.wav")[0] - reference
    assert sr == report["sample_rate"]
    for i in range(1, len(report["takes"]) + 1):
        vocal, _ = sf.read(folder / f"solo/{i:02d}.wav")
        mix, _ = sf.read(folder / f"mix/{i:02d}.wav")
        np.testing.assert_allclose(mix - vocal, backing, atol=3e-7)
        np.testing.assert_array_equal(vocal[:a], reference[:a])
        np.testing.assert_array_equal(vocal[b:], reference[b:])
        assert np.linalg.norm(vocal[a:b] - reference[a:b]) > 1
        assert np.all(np.isfinite(mix)) and np.max(np.abs(mix)) <= 0.946


def test_loud_mix_uses_one_protective_gain(manifest, tmp_path):
    source, rate = sf.read(manifest.parent / "backing.wav")
    sf.write(manifest.parent / "backing.wav", source * 15, rate, subtype="FLOAT")
    render(manifest, tmp_path / "hot")
    report = json.loads((tmp_path / "hot/report.json").read_text())
    assert 0 < report["gain"] < 1
    for file in (tmp_path / "hot/mix").glob("*.wav"):
        assert np.max(abs(sf.read(file)[0])) <= 0.946


def test_rejects_silent_candidate_before_creating_session(manifest, tmp_path):
    sf.write(manifest.parent / "late.wav", np.zeros(48000), 16000)
    with pytest.raises(ValueError, match="silence"):
        render(manifest, tmp_path / "silent")
    assert not (tmp_path / "silent").exists()


def test_resample_stereo(tmp_path):
    source = np.column_stack((np.ones(16000), np.zeros(16000)))
    sf.write(tmp_path / "stereo.wav", source, 16000)
    audio, rate = read_audio(tmp_path / "stereo.wav", 24000)
    assert audio.shape == (24000, 2) and rate == 24000
    assert not audio[:, 1].any()


def test_no_overwrite(manifest):
    with pytest.raises(FileExistsError):
        render(manifest, manifest.parent)


@pytest.mark.parametrize(
    "field, value",
    [
        ("region_s", [-1, 1]),
        ("region_s", [0.1, 0.2]),
        ("region_s", [0, 500]),
        ("takes", []),
        ("centers_s", [0.1, 0.3]),
    ],
)
def test_manifest_validation(manifest, tmp_path, field, value):
    spec = json.loads(manifest.read_text())
    spec[field] = value
    manifest.write_text(json.dumps(spec))
    with pytest.raises(ValueError):
        render(manifest, tmp_path / "invalid")


def test_names_are_data_in_player(manifest, tmp_path):
    spec = json.loads(manifest.read_text())
    text = "</script><script>broken()</script>"
    spec["takes"][0]["name"] = text
    manifest.write_text(json.dumps(spec))
    page = render(manifest, tmp_path / "untrusted").read_text()
    assert text not in page
    assert page.count("</script>") == 1


def test_non_silent_context_survives_across_both_joins(manifest, tmp_path):
    path = manifest.parent / "lead.wav"
    lead, rate = sf.read(path)
    time = np.arange(len(lead)) / rate
    lead += 0.025 * np.cos(2 * np.pi * 173 * time)
    sf.write(path, lead, rate, subtype="PCM_24")
    folder = render(manifest, tmp_path / "voiced").parent
    ref, _ = sf.read(folder / "solo" / "reference.wav")
    a, b = round(0.5 * rate), round(3.5 * rate)
    assert abs(ref[a, 0]) > 0.01 and abs(ref[b - 1, 0]) > 0.01
    for path in (folder / "solo").glob("[0-9]*.wav"):
        audio, _ = sf.read(path)
        np.testing.assert_array_equal(audio[: a + 1], ref[: a + 1])
        np.testing.assert_array_equal(audio[b - 1 :], ref[b - 1 :])
        assert not np.array_equal(audio[a:b], ref[a:b])
