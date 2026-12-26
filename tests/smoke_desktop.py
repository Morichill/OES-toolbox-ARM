"""Exercise the packaged application with its bundled Python."""

import csv
import sys
import sysconfig
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import erfa
import numpy as np
import pandas as pd
from astroquery.nist import Nist
from pandas.testing import assert_frame_equal
from PyQt6.QtCore import QCoreApplication
from PyQt6.QtWidgets import QApplication

from OES_toolbox.exporters import FileExport
from OES_toolbox.bands import BandMeasurement, integrate_band
from OES_toolbox.batch_bands import export_folder_bands
from OES_toolbox.file_handling import COLUMN_LEVEL_NAMES, HAS_PYARROW, FileLoader
from OES_toolbox.line_fitting import fit_emission_line
from OES_toolbox.molecules import model_for_fit
from OES_toolbox.toolbox import Window, about_dialog
from OES_toolbox.i18n import LANGUAGES, install_language, load_catalog


def main():
    import Moose

    expected_platform = sys.argv[1]
    assert sysconfig.get_platform().endswith(expected_platform)
    if len(sys.argv) > 2:
        assert version("OES-toolbox") == sys.argv[2]
    assert HAS_PYARROW == (expected_platform != "win-arm64")
    assert erfa.anp(0.5) == 0.5
    assert callable(Nist.query)
    wavelengths = np.linspace(510, 518, 100)
    database = Moose.query_DB("C2_swan", wl=(510, 518))
    simulation = model_for_fit(wavelengths, 3000, 3000, database,
                               lambda x: np.exp(-((x - x.mean()) / 0.1) ** 2))
    assert np.isfinite(simulation).all() and np.max(simulation) > 0

    app = QApplication([])
    QCoreApplication.setApplicationName("OES toolbox CI")
    window = Window()
    window.show()
    app.processEvents()
    assert window.isVisible()
    assert about_dialog().windowTitle() == "About OES toolbox"
    for language in LANGUAGES:
        install_language(app, language)
        localized = Window()
        assert localized.menuFile.title() == load_catalog(language)["File"]
        localized.actionDocumentation.trigger()
        assert localized.help_viewer.isVisible()
        assert len(localized.help_viewer.topics) == 7
        localized.help_viewer.show_topic(4)
        assert "A/B" in localized.help_viewer.browser.toPlainText()
        localized.help_viewer.close()
        localized.close()
    install_language(app, "en")
    wavelengths = np.linspace(640, 660, 101)
    offset = wavelengths - 650.25
    fitted = fit_emission_line(wavelengths, 5 + 0.1 * offset + 10 / (1 + offset**2), 644, 656, "lorentzian")
    assert fitted is not None
    np.testing.assert_allclose((fitted.center, fitted.height, fitted.fwhm), (650.25, 10, 2), rtol=0, atol=1e-6)
    assert integrate_band([500, 501, 503], [0, 4, 0], 500, 503) == 6
    axis = np.arange(500, 509)
    intensity = axis - 500 + np.where((503 <= axis) & (axis <= 505), 4, 0)
    assert integrate_band(axis, intensity, 503, 505, continuum_width=2, continuum_gap=1) == 8
    with TemporaryDirectory() as directory:
        folder = Path(directory)
        spectrum = np.column_stack((axis, [0, 4, 0, 0, 2, 0, 0, 0, 0]))
        for name in ("first.csv", "second.csv"):
            np.savetxt(folder / name, spectrum, fmt="%.1f", delimiter=",")
        target = folder / "bands.csv"
        settings = BandMeasurement((500, 502), (503, 505))
        assert export_folder_bands(folder, target, settings,
                                   progress=lambda *_: None, cancelled=lambda: False) == (2, 2, 0)
        with target.open(encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
        assert [(row["File"], row["A/B"]) for row in rows] == [("first.csv", "2.0"), ("second.csv", "2.0")]

    fixtures = Path(__file__).with_name("test_files")
    for name in ("Andor_kinetic.sif", "Horiba.txt", "avasoft8_demo.RAW8"):
        assert FileLoader.open_any_spectrum(fixtures / name), name

    columns = pd.MultiIndex.from_tuples(
        [("spectrum", "test.txt", "0", "example", axis) for axis in ("x", "y")],
        names=COLUMN_LEVEL_NAMES,
    )
    spectra = pd.DataFrame([[300.0, 3.0], [301.0, 5.0]], columns=columns)
    FileExport.add_attrs(spectra, "plot export")
    with TemporaryDirectory() as directory:
        path = Path(directory) / "spectra.par"
        FileExport.store_dataframe(path, spectra)
        loaded = FileLoader.read_oestoolbox_export(path)
        assert_frame_equal(loaded, spectra)
        assert loaded.attrs == spectra.attrs

    window.close()


if __name__ == "__main__":
    main()
