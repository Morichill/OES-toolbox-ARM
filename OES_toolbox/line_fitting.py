"""Fit an isolated emission line and a local linear baseline."""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares
from scipy.special import erf


GAUSSIAN_FACTOR = 4 * np.log(2)


def _profile(offset, model):
    if model == "gaussian":
        return np.exp(-GAUSSIAN_FACTOR * offset**2)
    return 1 / (1 + 4 * offset**2)


@dataclass(frozen=True)
class LineFit:
    model: str
    center: float
    height: float
    fwhm: float
    area: float
    baseline_at_center: float
    baseline_slope: float
    rmse: float
    wavelength: np.ndarray
    intensity: np.ndarray

    def baseline(self, wavelength):
        return self.baseline_at_center + self.baseline_slope * (wavelength - self.center)

    def evaluate(self, wavelength):
        return self.baseline(wavelength) + self.height * _profile((wavelength - self.center) / self.fwhm, self.model)


def fit_emission_line(wavelength, intensity, lower, upper, model):
    """Return a fit, or None when the requested interval cannot resolve a line.

    Areas describe the fitted emission above baseline within the requested
    wavelength interval. The fit uses the original samples in that interval.
    """
    if model not in ("gaussian", "lorentzian"):
        raise ValueError(f"Unknown line profile: {model}")
    span = upper - lower
    if not np.isfinite([lower, upper, span]).all() or span <= 0:
        raise ValueError("Fit bounds must be finite and increasing")
    x = np.asarray(wavelength, dtype=float)
    y = np.asarray(intensity, dtype=float)
    if x.ndim != 1 or x.shape != y.shape or x.size < 7 or not np.isfinite(x).all():
        return None
    if x[0] > x[-1]:
        x, y = x[::-1], y[::-1]
    if lower < x[0] or upper > x[-1] or not (x[1:] > x[:-1]).all():
        return None
    samples = slice(np.searchsorted(x, lower), np.searchsorted(x, upper, side="right"))
    x, y = x[samples], y[samples]
    if x.size < 7 or not np.isfinite(y).all():
        return None

    midpoint = lower + span / 2
    t = (x - midpoint) / span
    scale = np.ptp(y)
    if not np.isfinite(scale) or scale <= 0:
        return None
    z = (y - y[0]) / scale
    slope = (z[-1] - z[0]) / (t[-1] - t[0])
    intercept = z[0] - slope * t[0]
    signal = z - (intercept + slope * t)
    peak = np.argmax(signal[1:-1]) + 1
    height = signal[peak]
    if height <= 32 * np.finfo(float).eps:
        return None

    left = np.flatnonzero(signal[:peak] <= height / 2)
    right = np.flatnonzero(signal[peak + 1:] <= height / 2)
    measured_span = t[-1] - t[0]
    width = t[peak + 1 + right[0]] - t[left[-1]] if left.size and right.size else measured_span / 5
    min_width = np.min(np.diff(t)) / 2
    if min_width <= 0:
        return None
    initial = (height, t[peak], np.clip(width, min_width, measured_span), intercept, slope)

    def residual(parameters):
        amplitude, center, fwhm, baseline, tilt = parameters
        return amplitude * _profile((t - center) / fwhm, model) + baseline + tilt * t - z

    result = least_squares(
        residual, initial,
        bounds=([0, t[0], min_width, -np.inf, -np.inf], [np.inf, t[-1], measured_span, np.inf, np.inf]),
        max_nfev=300,
    )
    if not result.success or result.active_mask[:3].any():
        return None
    amplitude, center, fwhm, baseline, tilt = result.x
    # Require the half-maximum interval to be inside the data and sampled.
    half_left, half_right = center - fwhm / 2, center + fwhm / 2
    if half_left <= t[0] or half_right >= t[-1] or np.count_nonzero((half_left <= t) & (t <= half_right)) < 3:
        return None

    center_nm = float(midpoint + center * span)
    width_nm = float(fwhm * span)
    height = float(amplitude * scale)
    offsets = (np.array([lower, upper]) - center_nm) / width_nm
    if model == "gaussian":
        root = np.sqrt(GAUSSIAN_FACTOR)
        fraction = np.diff(erf(root * offsets))[0] * np.sqrt(np.pi) / (2 * root)
    else:
        fraction = np.diff(np.arctan(2 * offsets))[0] / 2
    area = float(height * (width_nm * fraction))
    baseline_at_center = float(y[0] + (baseline + tilt * center) * scale)
    baseline_slope = float(tilt * scale / span)
    rmse = float(np.sqrt(np.mean(result.fun**2)) * scale)
    if not np.isfinite([center_nm, width_nm, height, area, baseline_at_center, baseline_slope, rmse]).all():
        return None
    return LineFit(model, center_nm, height, width_nm, area, baseline_at_center, baseline_slope, rmse, x, y)
