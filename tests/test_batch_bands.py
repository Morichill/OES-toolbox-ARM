import csv

import numpy as np
import pytest

from OES_toolbox.bands import BandMeasurement
from OES_toolbox.batch_bands import BatchOutputIsSource, export_folder_bands


def save_spectra(path, wavelengths, intensities):
    np.savetxt(path, np.column_stack((wavelengths, intensities)), fmt="%.1f", delimiter=",")


def test_batch_csv_preserves_scans_settings_and_incomplete_files(tmp_path):
    x = np.arange(500, 521)
    baseline = 10 + 0.5 * (x - 500)
    emission = np.where((503 <= x) & (x <= 505), 8, 0) + np.where((513 <= x) & (x <= 515), 4, 0)
    save_spectra(tmp_path / "съёмка.csv", x, np.column_stack((baseline + emission, baseline + 2 * emission)))
    save_spectra(tmp_path / "short.csv", x[:10], (baseline + emission)[:10])
    (tmp_path / "unreadable.txt").write_text("no spectral data here\n", encoding="utf-8")
    (tmp_path / "nested").mkdir()
    save_spectra(tmp_path / "nested" / "ignored.csv", x, baseline)
    target = tmp_path / "batch.csv"
    settings = BandMeasurement((503, 505), (513, 515), continuum_width=2, continuum_gap=1)

    for _ in range(2):
        counts = export_folder_bands(tmp_path, target, settings, progress=lambda *_: None, cancelled=lambda: False)
        assert counts == (3, 3, 1)

    with target.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert [row["File"] for row in rows] == ["short.csv", "unreadable.txt", "съёмка.csv", "съёмка.csv"]
    assert [row["Status"] for row in rows] == ["incomplete", "unreadable", "ok", "ok"]
    assert rows[0]["Area A [intensity × nm]"] == "16.0"
    assert rows[0]["Area B [intensity × nm]"] == rows[0]["A/B"] == ""
    assert rows[1]["Area A [intensity × nm]"] == ""
    assert [row["Scan"] for row in rows[2:]] == ["1", "2"]
    assert [row["Area A [intensity × nm]"] for row in rows[2:]] == ["16.0", "32.0"]
    assert [row["Area B [intensity × nm]"] for row in rows[2:]] == ["8.0", "16.0"]
    assert [row["A/B"] for row in rows[2:]] == ["2.0", "2.0"]
    assert all(row["Continuum window width [nm]"] == "2" and row["Gap to continuum window [nm]"] == "1"
               for row in rows)


def test_batch_cancel_and_source_collision_preserve_existing_files(tmp_path):
    source = tmp_path / "input.csv"
    save_spectra(source, [500, 501, 502], [0, 4, 0])
    settings = BandMeasurement((500, 502))
    saved_data = source.read_bytes()
    with pytest.raises(BatchOutputIsSource):
        export_folder_bands(tmp_path, source, settings, progress=lambda *_: None, cancelled=lambda: False)
    assert source.read_bytes() == saved_data

    target = tmp_path / "report.csv"
    assert export_folder_bands(tmp_path, target, settings, progress=lambda *_: None, cancelled=lambda: False) == (1, 1, 0)
    first_report = target.read_bytes()

    started = []
    def on_progress(*args):
        started.append(args)

    assert export_folder_bands(tmp_path, target, settings, progress=on_progress, cancelled=lambda: bool(started)) is None
    assert started
    assert target.read_bytes() == first_report
    assert not list(tmp_path.glob(".oes-bands-*.tmp"))
