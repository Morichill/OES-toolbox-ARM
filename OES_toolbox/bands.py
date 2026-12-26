"""Integrate measured spectral bands on their original wavelength grid."""

import numpy as np
from scipy.integrate import trapezoid


def integrate_band(wavelength, intensity, lower, upper, *, subtract_baseline=True):
    """Return signed area, or None if the measured data do not cover the band.

    The wavelength axis may run in either direction and need not be uniformly
    spaced. The interval boundaries are interpolated, and missing intensities
    within the interval or its interpolation brackets invalidate the result.
    """
    x = np.asarray(wavelength, dtype=float)
    y = np.asarray(intensity, dtype=float)
    if not np.isfinite([lower, upper]).all() or lower >= upper:
        raise ValueError("Band bounds must be finite and increasing")
    if x.ndim != 1 or x.shape != y.shape or x.size < 2 or not np.isfinite(x).all():
        return None
    if x[0] > x[-1]:
        x, y = x[::-1], y[::-1]
    if lower < x[0] or upper > x[-1] or not (np.diff(x) > 0).all():
        return None

    left = np.searchsorted(x, lower, side="right") - 1
    right = np.searchsorted(x, upper, side="left")
    measured = slice(left, right + 1)
    if not np.isfinite(y[measured]).all():
        return None

    band_x = np.concatenate(([lower], x[left + 1:right], [upper]))
    band_y = np.interp(band_x, x[measured], y[measured])
    if subtract_baseline:
        band_y -= np.interp(band_x, [lower, upper], band_y[[0, -1]])
    area = float(trapezoid(band_y, band_x))
    return area if np.isfinite(area) else None
