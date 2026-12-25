import string
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
import pytest

from OES_toolbox.i18n import CATALOG, LANGUAGES, load_catalog, system_language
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
