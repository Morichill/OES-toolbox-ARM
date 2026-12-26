import string
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest

from OES_toolbox.i18n import CATALOG, LANGUAGES, load_catalog, system_language
from OES_toolbox.bands import integrate_band
from OES_toolbox.help_viewer import help_topics
from OES_toolbox.peaks import measure_peaks


@pytest.mark.parametrize("language", LANGUAGES)
def test_designer_translations_and_placeholders(language):
    catalog = load_catalog(language)
    ui = ET.parse(Path(CATALOG).with_name("main.ui"))
    for element in ui.iter("string"):
        if element.text and element.text.strip() and element.get("notr") != "true":
            assert catalog[element.text], element.text

    formatter = string.Formatter()
    for source, translation in catalog.items():
        assert translation
        assert sorted(field for _, field, _, _ in formatter.parse(source) if field) == sorted(
            field for _, field, _, _ in formatter.parse(translation) if field)


@pytest.mark.parametrize("language", LANGUAGES)
def test_offline_help_covers_required_topics(language):
    topics = help_topics(language)
    assert len(topics) == 7
    assert all(title and len(body) > 160 for title, body in topics)
    assert all(command in topics[0][1] for command in ("x64", "ARM64", "sudo apt"))
    assert "NIST" in topics[3][1]
    assert all(command in topics[4][1] for command in ("A/B", "CSV"))
    if language != "en":
        assert all(localized != english for localized, english in zip(topics, help_topics("en"), strict=True))


def test_chinese_variants_follow_system_region():
    assert system_language("zh_HK") == "zh_TW"
    assert system_language("zh_CN") == "zh_CN"
    assert load_catalog("zh_TW")["Files"] != load_catalog("zh_CN")["Files"] or (
        load_catalog("zh_TW")["Language"] != load_catalog("zh_CN")["Language"])


def test_peak_width_tracks_wavelength_axis_and_respects_invalid_gaps():
    x = [500, 501, 503, 504, np.nan, 510, 511, 513]
    y = [0, 4, 0, 0, 12, 0, 2, 0]
    np.testing.assert_allclose(measure_peaks(x, y, 80), [[501, 4, 4, 1.5]])
    peaks = measure_peaks(x[::-1], y[::-1], 40)
    np.testing.assert_allclose(peaks, [[511, 2, 2, 1.5], [501, 4, 4, 1.5]])
    assert measure_peaks([1, 2, 3], [0, np.nan, 0], 5).shape == (0, 4)


def test_band_integration_interpolates_bounds_and_subtracts_the_linear_baseline():
    x = np.array([0, 1, 3, 4])
    y = 2 + 3 * x + [0, 4, 0, 0]
    assert integrate_band(x, y, 0, 4, subtract_baseline=False) == pytest.approx(38)
    assert integrate_band(x, y, 0, 4) == pytest.approx(6)
    assert integrate_band(x[::-1], y[::-1], 0.5, 3.5) == pytest.approx(2.5)
    assert integrate_band(x, -y, 0, 4) == pytest.approx(-6)


def test_band_integration_does_not_extrapolate_or_interpolate_across_missing_values():
    x = [0, 1, 2, 3, 4]
    y = [np.nan, 0, 2, 0, np.nan]
    assert integrate_band(x, y, 1, 3) == pytest.approx(2)
    assert integrate_band(x, y, 0.5, 3) is None
    assert integrate_band(x, y, 1, 5) is None
    assert integrate_band([0, 1, 1, 3, 4], y, 1, 3) is None
    with pytest.raises(ValueError):
        integrate_band(x, y, 3, 1)


def test_continuum_windows_recover_signal_on_uneven_grids_with_elevated_band_edges():
    x = np.array([-5, -4, -2.5, -1, -0.5, 0, 1.3, 3, 4, 4.5, 5, 6, 8])
    y = 10 + 3 * x
    y[5:9] += [2, 4, 2, 2]
    y[[4, 9]] = np.nan  # Outside the band and continuum windows.
    options = dict(continuum_width=2, continuum_gap=1)
    assert integrate_band(x, y, 0, 4) == pytest.approx(3)
    assert integrate_band(x, y, 0, 4, **options) == pytest.approx(11)
    assert integrate_band(x[::-1], y[::-1], 0, 4, **options) == pytest.approx(11)


def test_continuum_windows_require_finite_coverage_on_both_sides():
    x = np.arange(10)
    y = x.astype(float)
    assert integrate_band(x, y, 2, 7, continuum_width=3) is None
    y[8] = np.nan
    assert integrate_band(x, y, 2, 7, continuum_width=2) is None
    assert integrate_band(x, y, 2, 7) == pytest.approx(0)
    with pytest.raises(ValueError):
        integrate_band(x, y, 2, 7, continuum_width=0)
