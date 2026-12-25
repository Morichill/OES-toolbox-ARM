"""Exercise the unpacked portable application with its embedded Python."""

import sysconfig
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
from OES_toolbox.file_handling import COLUMN_LEVEL_NAMES, HAS_PYARROW, FileLoader
from OES_toolbox.molecules import model_for_fit
from OES_toolbox.toolbox import Window, about_dialog


def main():
    import Moose

    assert sysconfig.get_platform() == "win-arm64"
    assert not HAS_PYARROW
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
