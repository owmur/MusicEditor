import numpy as np
import pytest

from musiceditor.alignment import fit_warp, guide_pitch, pitch_scores


def test_warp_preserves_endpoints_and_improves_timing():
    source = [0.22, 0.71, 1.12, 1.46, 1.86]
    goal = np.array([0.18, 0.51, 0.92, 1.23, 1.55])
    warp = fit_warp(2.1, 1.8, source, goal)
    assert np.all(np.diff(warp.mapped) > 0)
    assert warp.mapped[0] == 0
    assert warp.mapped[-1] == pytest.approx(1.8)
    assert np.mean(abs(warp.project(source) - goal)) < 0.005


@pytest.mark.parametrize(
    "source, goal",
    [
        ([0.1], []),
        ([0.2, 0.1], [0.1, 0.2]),
        ([0.1, 0.1], [0.1, 0.2]),
        ([-0.1], [0.3]),
        ([0.2], [float("nan")]),
        ([0.1], [1.0]),
    ],
)
def test_rejects_invalid_landmarks(source, goal):
    with pytest.raises(ValueError):
        fit_warp(1, 1, source, goal)


def test_uniform_stretch_without_landmarks():
    warp = fit_warp(1.2, 1.5)
    np.testing.assert_allclose(warp.stretch, 1.25)
    with pytest.raises(ValueError, match="duration"):
        fit_warp(1.1, 4)


def test_pitch_error_excludes_unvoiced_frames_and_exposes_coverage():
    ref = np.array([220, 220, 0])
    assert pitch_scores(ref, np.array([440, 0, 220])) == {"pitch_cents": 1200, "coverage_pct": 50}
    assert pitch_scores(ref, np.zeros(3)) == {"pitch_cents": None, "coverage_pct": 0}
    assert pitch_scores(np.zeros(3), ref) == {"pitch_cents": None, "coverage_pct": None}


def test_correction_ignores_octave_errors_and_preserves_unvoiced_gaps():
    source = np.full(80, 220.0)
    np.testing.assert_equal(guide_pitch(source, source * 2), source)
    target = source * 1.05
    source[20:60] = 0
    fixed = guide_pitch(source, target)
    assert 220 < fixed[10] < 231
    assert not fixed[20:60].any()
