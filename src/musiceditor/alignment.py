"""Fit a smooth musical time map, then control duration and F0 with Praat."""

from dataclasses import dataclass

import numpy as np
import parselmouth as pm
from parselmouth.praat import call
from scipy.ndimage import distance_transform_edt, gaussian_filter1d, median_filter
from scipy.optimize import lsq_linear

STEP = 0.005
FLOOR = 65
CEILING = 500


@dataclass(frozen=True)
class Warp:
    # Seconds on the input clock, corresponding output times, and local duration ratios.
    time: np.ndarray
    mapped: np.ndarray
    stretch: np.ndarray

    def project(self, landmarks):
        return np.interp(landmarks, self.time, self.mapped)


def validate_centers(values, duration):
    centers = np.asarray(values, dtype=float)
    if (
        centers.ndim != 1
        or not np.isfinite(centers).all()
        or np.any((centers <= 0) | (centers >= duration))
        or np.any(np.diff(centers) <= 0)
    ):
        raise ValueError("Word centers must increase strictly inside their phrase, in seconds")
    return centers


def fit_warp(source_s, target_s, source_centers=(), target_centers=()):
    """Estimate a positive local rate every 85 ms. Empty centers give a uniform stretch."""
    if source_s <= 0 or not 0.5 <= target_s / source_s <= 2.0:
        raise ValueError("Take duration must be between half and twice the target duration")
    x = validate_centers(source_centers, source_s)
    y = validate_centers(target_centers, target_s)
    if len(x) != len(y):
        raise ValueError("Source and target need the same number of word centers")

    t = np.linspace(0, source_s, 1 + max(1, round(source_s / STEP)))
    if not len(x):
        ratio = target_s / source_s
        return Warp(t, t * ratio, np.full_like(t, ratio))

    # The integral of a piecewise constant stretch is linear in the unknown rates.
    # Penalize abrupt changes and favor uniform stretch in gaps between words.
    edges = np.linspace(0, source_s, 1 + max(2, round(source_s / 0.085)))
    widths = np.diff(edges)
    overlap = np.clip(np.r_[x, source_s][:, None] - edges[:-1], 0, widths)
    weights = np.r_[np.full(len(x), 4.0), 120.0]
    eye = np.eye(len(widths))
    matrix = np.vstack((overlap * weights[:, None], 0.12 * np.diff(eye, axis=0), 0.025 * eye))
    rhs = np.r_[
        np.r_[y, target_s] * weights,
        np.zeros(len(widths) - 1),
        np.full(len(widths), 0.025 * target_s / source_s),
    ]
    fit = lsq_linear(matrix, rhs, bounds=(0.46, 2.1))
    if not fit.success:
        raise ValueError("Could not fit the requested word centers")
    rates = gaussian_filter1d(np.interp(t, edges[:-1] + widths / 2, fit.x), 1.8)
    mapped = np.r_[0, np.cumsum((rates[:-1] + rates[1:]) * 0.5 * np.diff(t))]
    scale = target_s / mapped[-1]
    return Warp(t, mapped * scale, rates * scale)


def pitch_at(mono, sample_rate, times):
    """Nearest measured pitch in Hz. Preserve unvoiced frames and edges as zero."""
    pitch = pm.Sound(mono, sample_rate).to_pitch_ac(
        time_step=STEP, pitch_floor=FLOOR, pitch_ceiling=CEILING
    )
    index = np.rint((times - pitch.x1) / pitch.dx).astype(int)
    valid = (index >= 0) & (index < pitch.nx)
    values = np.zeros(len(times))
    values[valid] = pitch.selected_array["frequency"][index[valid]]
    return values


def pitch_scores(reference, candidate):
    """Report cents together with the share of voiced reference frames being compared."""
    voiced = reference > 0
    shared = voiced & (candidate > 0)
    cents = None
    if shared.any():
        errors = 1200 * np.log2(candidate[shared] / reference[shared])
        cents = float(np.median(np.abs(errors)))
    coverage = float(shared.sum() / voiced.sum() * 100) if voiced.any() else None
    return {"pitch_cents": cents, "coverage_pct": coverage}


def guide_pitch(source, target):
    """Suppress octave errors and fade the correction out across unvoiced gaps."""
    shared = (source > 0) & (target > 0)
    delta = np.zeros_like(source, dtype=float)
    delta[shared] = 12 * np.log2(target[shared] / source[shared])
    good = shared & (np.abs(delta) < 8.2)
    anchors = np.flatnonzero(good)
    if len(anchors) < 2:
        return source.copy()
    interpolated = np.interp(np.arange(len(source)), anchors, delta[good])
    smooth = gaussian_filter1d(median_filter(interpolated, 5), 3.4)
    distance = distance_transform_edt(~good) * STEP
    strength = np.clip(1 - (distance - 0.027) / 0.068, 0, 1)
    return source * 2 ** (np.clip(smooth, -6, 6) * 0.95 * strength / 12)


def resynthesize(mono, target, sample_rate, warp, correct_pitch):
    """Resynthesize on the source clock using the target F0 at each mapped time."""
    sound = pm.Sound(mono, sample_rate)
    manipulation = call(sound, "To Manipulation", STEP, FLOOR, CEILING)
    duration = call("Create DurationTier", "timing", 0, sound.duration)
    for time, scale in zip(warp.time, warp.stretch, strict=True):
        call(duration, "Add point", time, scale)
    call([duration, manipulation], "Replace duration tier")

    if correct_pitch:
        source = pitch_at(mono, sample_rate, warp.time)
        goal = pitch_at(target, sample_rate, warp.mapped)
        corrected = guide_pitch(source, goal)
        if np.any(corrected != source):
            tier = call("Create PitchTier", "melody", 0, sound.duration)
            for time, hz in zip(warp.time, corrected, strict=True):
                if hz > 0:
                    call(tier, "Add point", time, hz)
            call([tier, manipulation], "Replace pitch tier")

    output = call(manipulation, "Get resynthesis (overlap-add)").values[0]
    if abs(len(output) - len(target)) > sample_rate * 0.004:
        raise ValueError("Resynthesis missed the phrase length by more than 4 ms")
    return np.pad(output[: len(target)], (0, max(0, len(target) - len(output))))
