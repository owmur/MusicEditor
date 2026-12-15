import json
import sys

import numpy as np
import pytest
import soundfile as sf

from musiceditor.benchmark import _measure, format_benchmark, pulse_centers
from musiceditor.cli import main
from musiceditor.session import render


def test_centroids_handle_edges_short_noise_and_silence():
    audio = np.zeros(1003)
    audio[:100] = 0.25
    audio[450:455] = 0.2
    audio[-200:] = 0.7
    np.testing.assert_allclose(pulse_centers(audio, 1000), [0.05, 0.903], atol=0.001)
    assert not pulse_centers(np.zeros(1000), 1000).size


def test_benchmark_measures_all_three_corrections(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["music-editor", "benchmark", "--json"])
    main()
    results = json.loads(capsys.readouterr().out)
    assert set(results) == {"late", "early", "drifting"}
    for raw, timed, tuned in results.values():
        assert raw["projected_mae_ms"] is None
        assert raw["measured_mae_ms"] > 60
        for processed in (timed, tuned):
            assert processed["measured_mae_ms"] < 12
            assert processed["max_error_ms"] < 25
            assert processed["coverage_pct"] > 85
        assert tuned["pitch_cents"] < 15 < timed["pitch_cents"]
    assert "Timing and pitch correction" in format_benchmark(results)


def test_measurement_depends_on_waveform_and_rejects_missing_pulses(manifest, tmp_path):
    folder = render(manifest, tmp_path / "out").parent
    before = _measure(folder, 5)[1]
    path = folder / "solo" / "02.wav"
    audio, rate = sf.read(path)
    # The stored projection is unchanged. A real 50 ms delay must still register.
    sf.write(path, np.roll(audio, round(0.05 * rate), axis=0), rate, subtype="PCM_24")
    after = _measure(folder, 5)[1]
    assert before["projected_mae_ms"] == after["projected_mae_ms"]
    assert after["measured_mae_ms"] == pytest.approx(50, abs=10)
    sf.write(path, np.zeros_like(audio), rate, subtype="PCM_24")
    with pytest.raises(ValueError, match="Detected 0 of 5"):
        _measure(folder, 5)
