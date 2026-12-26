"""Integrate measured spectral bands on their original wavelength grid."""

from dataclasses import dataclass

import numpy as np
from scipy.integrate import trapezoid


@dataclass(frozen=True)
class BandMeasurement:
    band_a: tuple[float, float]
    band_b: tuple[float, float] | None = None
    subtract_baseline: bool = True
    continuum_width: float | None = None
    continuum_gap: float = 0.0

    @property
    def columns(self):
        columns = ("A start [nm]", "A end [nm]", "Area A [intensity × nm]")
        if self.band_b is not None:
            columns += ("B start [nm]", "B end [nm]", "Area B [intensity × nm]", "A/B")
        columns += ("Baseline removed",)
        if self.continuum_width is not None:
            columns += ("Continuum window width [nm]", "Gap to continuum window [nm]")
        return columns

    def measure(self, wavelength, intensity):
        options = dict(subtract_baseline=self.subtract_baseline, continuum_width=self.continuum_width,
                       continuum_gap=self.continuum_gap)
        area_a = integrate_band(wavelength, intensity, *self.band_a, **options)
        area_b = None if self.band_b is None else integrate_band(wavelength, intensity, *self.band_b, **options)
        complete = area_a is not None and (self.band_b is None or area_b is not None)
        return self.result_row(area_a, area_b), complete

    def result_row(self, area_a, area_b):
        row = (*self.band_a, area_a)
        if self.band_b is not None:
            ratio = None
            if area_a is not None and area_b is not None and area_b > 0:
                ratio = area_a / area_b
                if not np.isfinite(ratio):
                    ratio = None
            row += (*self.band_b, area_b, ratio)
        row += (int(self.subtract_baseline),)
        if self.continuum_width is not None:
            row += (self.continuum_width, self.continuum_gap)
        return row


def integrate_band(wavelength, intensity, lower, upper, *, subtract_baseline=True,
                   continuum_width=None, continuum_gap=0.0):
    """Return signed area, or None if the measured data do not cover the band.

    The wavelength axis may run in either direction and need not be uniformly
    spaced. The interval boundaries are interpolated, and missing intensities
    within the interval or its interpolation brackets invalidate the result.
    A continuum width uses the means of two flanking wavelength windows as
    baseline anchors at their midpoints. The gap separates each window from
    the nearest band edge. Otherwise the baseline uses both band edges.
    """
    x = np.asarray(wavelength, dtype=float)
    y = np.asarray(intensity, dtype=float)
    if not np.isfinite([lower, upper]).all() or lower >= upper:
        raise ValueError("Band bounds must be finite and increasing")
    if continuum_width is not None and (
        not np.isfinite([continuum_width, continuum_gap]).all() or continuum_width <= 0 or continuum_gap < 0
    ):
        raise ValueError("Continuum width must be positive and gap must be non-negative")
    if x.ndim != 1 or x.shape != y.shape or x.size < 2 or not np.isfinite(x).all():
        return None
    if x[0] > x[-1]:
        x, y = x[::-1], y[::-1]
    if not (x[1:] > x[:-1]).all():
        return None

    band = _sample_interval(x, y, lower, upper)
    if band is None:
        return None
    band_x, band_y = band
    if subtract_baseline:
        anchors = [lower, upper]
        levels = band_y[[0, -1]]
        if continuum_width is not None:
            left_edge, right_edge = lower - continuum_gap, upper + continuum_gap
            left = _sample_interval(x, y, left_edge - continuum_width, left_edge)
            right = _sample_interval(x, y, right_edge, right_edge + continuum_width)
            if left is None or right is None:
                return None
            anchors = [window_x[0] + (window_x[-1] - window_x[0]) / 2 for window_x, _ in (left, right)]
            levels = [trapezoid(window_y, window_x) / (window_x[-1] - window_x[0])
                      for window_x, window_y in (left, right)]
        band_y -= np.interp(band_x, anchors, levels)
    area = float(trapezoid(band_y, band_x))
    return area if np.isfinite(area) else None


def _sample_interval(x, y, lower, upper):
    if lower < x[0] or upper > x[-1] or lower >= upper:
        return None

    left = np.searchsorted(x, lower, side="right") - 1
    right = np.searchsorted(x, upper, side="left")
    measured = slice(left, right + 1)
    if not np.isfinite(y[measured]).all():
        return None

    band_x = np.concatenate(([lower], x[left + 1:right], [upper]))
    band_y = np.interp(band_x, x[measured], y[measured])
    return band_x, band_y
