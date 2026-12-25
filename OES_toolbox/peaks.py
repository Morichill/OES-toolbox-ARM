"""Peak measurements in the coordinate system of a plotted spectrum."""

import numpy as np
from scipy.signal import find_peaks


def measure_peaks(wavelength, intensity, prominence_percent):
    """Return wavelength, intensity, prominence and half-prominence width in nm.

    Gaps break a spectrum into independent segments. The prominence threshold
    is a percentage of the finite intensity range of the entire spectrum.
    """
    x = np.asarray(wavelength, dtype=float)
    y = np.asarray(intensity, dtype=float)
    finite = np.isfinite(x) & np.isfinite(y)
    if finite.sum() < 3:
        return np.empty((0, 4))

    threshold = np.ptp(y[finite]) * (prominence_percent / 100)
    edges = np.flatnonzero(np.diff(finite, prepend=False, append=False))
    measurements = []
    for start, stop in edges.reshape(-1, 2):
        peaks, properties = find_peaks(y[start:stop], prominence=threshold, width=(None, None))
        sample = np.arange(start, stop)
        left = np.interp(properties["left_ips"] + start, sample, x[start:stop])
        right = np.interp(properties["right_ips"] + start, sample, x[start:stop])
        measurements.append(np.column_stack((x[start + peaks], y[start + peaks],
                                             properties["prominences"], np.abs(right - left))))
    return np.concatenate(measurements)
