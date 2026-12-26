import numpy as np
import pytest
from scipy.integrate import quad

from OES_toolbox.line_fitting import fit_emission_line


@pytest.mark.parametrize("model", ["gaussian", "lorentzian"])
def test_line_fit_recovers_center_width_and_finite_interval_area(model):
    center, height, fwhm = 511.37, 18.5, 0.62
    bounds = (509.0, 514.0)
    if model == "gaussian":
        def emission(x):
            return height * np.exp(-0.5 * ((x - center) / (fwhm / np.sqrt(8 * np.log(2))))**2)
    else:
        def emission(x):
            return height * (fwhm / 2)**2 / ((x - center)**2 + (fwhm / 2)**2)

    x = 508 + 7 * np.linspace(0, 1, 150)**1.17
    baseline = 10 + 0.9 * (x - center)
    y = baseline + emission(x)
    fit = fit_emission_line(x[::-1], y[::-1], *bounds, model)
    assert fit is not None
    assert fit.center == pytest.approx(center, abs=1e-5)
    assert fit.height == pytest.approx(height)
    assert fit.fwhm == pytest.approx(fwhm)
    assert fit.area == pytest.approx(quad(emission, *bounds)[0])
    assert fit.baseline_at_center == pytest.approx(10)
    assert fit.baseline_slope == pytest.approx(0.9)
    assert fit.rmse < 1e-6
    np.testing.assert_allclose(fit.evaluate(fit.wavelength), fit.intensity, atol=1e-6)


def test_line_fit_rejects_gaps_uncovered_intervals_and_unresolved_peaks():
    x = np.linspace(500, 510, 101)
    y = 10 + np.exp(-((x - 505) / 0.3)**2)
    assert fit_emission_line(x, y, 499, 507, "gaussian") is None
    assert fit_emission_line(x, y, 504.9, 505.1, "gaussian") is None
    assert fit_emission_line(x, 2 * x + 1, 503, 507, "gaussian") is None
    y[48] = np.nan
    assert fit_emission_line(x, y, 503, 507, "gaussian") is None

    spike = np.zeros_like(x)
    spike[50] = 1
    assert fit_emission_line(x, spike, 503, 507, "gaussian") is None
