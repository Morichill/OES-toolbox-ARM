"""Analysis tools for measured spectra in the main graph."""

import csv
from pathlib import Path

import numpy as np
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout,
                             QGroupBox, QHeaderView, QInputDialog, QLabel, QMessageBox, QProgressBar, QTableWidget,
                             QTableWidgetItem, QVBoxLayout)

from OES_toolbox.bands import BandMeasurement
from OES_toolbox.batch_bands import BatchOutputIsSource, export_folder_bands
from OES_toolbox.i18n import tr
from OES_toolbox.peaks import measure_peaks


def measured_spectra(window, title):
    spectra = []
    for curve in window.specplot.listDataItems():
        name = curve.name() or ""
        if name.startswith("file: ") and curve.isVisible():
            x, y = curve.getOriginalDataset()
            if x is not None and y is not None and x.size and np.isfinite(x).any():
                spectra.append((name.removeprefix("file: "), x, y))
    if not spectra:
        QMessageBox.information(window, title, tr("Plot a measured spectrum first."))
    return spectra


def show_spectral_peaks(window):
    title = tr("Spectral peaks")
    spectra = measured_spectra(window, title)
    if not spectra:
        return

    threshold, ok = QInputDialog.getDouble(window, title, tr(
        "Minimum prominence (% of each spectrum’s intensity range)"), 5, 0, 100, 2)
    if not ok:
        return

    rows = [(name, *peak) for name, x, y in spectra for peak in measure_peaks(x, y, threshold)]
    if not rows:
        QMessageBox.information(window, title, tr("No peaks met the prominence threshold."))
        return

    headers = ("Spectrum", "Wavelength [nm]", "Intensity", "Prominence", "Width at half prominence [nm]")
    show_results(window, title, headers, rows, tr("Export peak list…"), "peaks.csv", sort_column=1)


def show_results(window, title, headers, rows, export_title, filename, *, sort_column=0, note=""):
    dialog = QDialog(window)
    dialog.setWindowTitle(title)
    dialog.resize(850, 420)
    table = QTableWidget(len(rows), len(headers), dialog)
    table.setHorizontalHeaderLabels([tr(header) for header in headers])
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
    for row_index, row in enumerate(rows):
        for column, value in enumerate(row):
            cell = QTableWidgetItem()
            if value is not None:
                cell.setData(Qt.ItemDataRole.DisplayRole, float(value) if isinstance(value, np.floating) else value)
            table.setItem(row_index, column, cell)
    table.setSortingEnabled(True)
    table.sortItems(sort_column)

    def export():
        target, _ = QFileDialog.getSaveFileName(dialog, export_title, filename, "CSV (*.csv)")
        if not target:
            return
        try:
            path = Path(target)
            if not path.suffix:
                path = path.with_suffix(".csv")
            with path.open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(headers)
                writer.writerows(tuple(table.item(row, column).data(Qt.ItemDataRole.DisplayRole)
                                       for column in range(len(headers))) for row in range(table.rowCount()))
        except OSError as error:
            QMessageBox.warning(dialog, tr("Error saving file"), tr("Could not save {file}: {error}").format(
                file=target, error=error))

    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=dialog)
    buttons.addButton(export_title, QDialogButtonBox.ButtonRole.ActionRole).clicked.connect(export)
    buttons.rejected.connect(dialog.reject)
    layout = QVBoxLayout(dialog)
    if note:
        explanation = QLabel(note, dialog)
        explanation.setWordWrap(True)
        layout.addWidget(explanation)
    layout.addWidget(table)
    layout.addWidget(buttons)
    dialog.exec()


class BandDialog(QDialog):
    def __init__(self, window, limits, *, batch=False):
        super().__init__(window)
        self.setWindowTitle(tr("Batch band integration") if batch else tr("Band integration"))
        lower, upper = limits
        span = upper - lower
        layout = QVBoxLayout(self)
        if batch:
            explanation = QLabel(tr("Uses spectra from the selected folder without the current plot corrections."), self)
            explanation.setWordWrap(True)
            layout.addWidget(explanation)
        self.band_a = self.add_band(layout, tr("Band A"), lower + 0.2 * span, lower + 0.3 * span)
        self.ratio = QCheckBox(tr("Compare to band B (A/B)"), self)
        layout.addWidget(self.ratio)
        self.band_b = self.add_band(layout, tr("Band B"), lower + 0.7 * span, lower + 0.8 * span)
        self.band_b[0].parentWidget().setEnabled(False)
        self.ratio.toggled.connect(self.band_b[0].parentWidget().setEnabled)
        self.ratio.setChecked(batch)
        baseline_form = QFormLayout()
        self.baseline = QComboBox(self)
        self.baseline.addItem(tr("Straight line between band edges"), "edges")
        self.baseline.addItem(tr("Straight line from continuum windows"), "continuum")
        self.baseline.addItem(tr("No baseline subtraction"), "none")
        baseline_form.addRow(tr("Baseline correction"), self.baseline)
        self.continuum_width = QDoubleSpinBox(self)
        self.continuum_gap = QDoubleSpinBox(self)
        for field, caption, minimum, initial in (
            (self.continuum_width, "Continuum window width [nm]", 1e-6, 0.02 * span),
            (self.continuum_gap, "Gap to continuum window [nm]", 0, 0),
        ):
            field.setDecimals(6)
            field.setRange(minimum, 1e9)
            field.setValue(max(minimum, initial))
            line = baseline_form.rowCount()
            baseline_form.addRow(tr(caption), field)
            baseline_form.setRowVisible(line, False)
            self.baseline.currentIndexChanged.connect(
                lambda _, row=line: baseline_form.setRowVisible(row, self.baseline.currentData() == "continuum"))
        layout.addLayout(baseline_form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def add_band(self, layout, label, lower, upper):
        group = QGroupBox(label, self)
        form = QFormLayout(group)
        fields = []
        for caption, value in ((tr("From [nm]"), lower), (tr("To [nm]"), upper)):
            field = QDoubleSpinBox(group)
            field.setDecimals(6)
            field.setRange(-1e9, 1e9)
            field.setValue(value)
            form.addRow(caption, field)
            fields.append(field)
        layout.addWidget(group)
        return tuple(fields)

    def accept(self):
        a = tuple(field.value() for field in self.band_a)
        b = tuple(field.value() for field in self.band_b) if self.ratio.isChecked() else None
        if a[0] >= a[1] or (b is not None and (b[0] >= b[1] or (a[0] < b[1] and b[0] < a[1]))):
            QMessageBox.warning(self, self.windowTitle(), tr("Use increasing limits and non-overlapping bands."))
            return
        mode = self.baseline.currentData()
        width = self.continuum_width.value() if mode == "continuum" else None
        gap = self.continuum_gap.value() if width is not None else 0
        self.settings = BandMeasurement(a, b, mode != "none", width, gap)
        super().accept()


def show_band_integration(window):
    title = tr("Band integration")
    spectra = measured_spectra(window, title)
    if not spectra:
        return
    finite_axes = [x[np.isfinite(x)] for _, x, _ in spectra]
    limits = min(np.min(x) for x in finite_axes), max(np.max(x) for x in finite_axes)
    dialog = BandDialog(window, limits)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return

    settings = dialog.settings
    rows = [(name, *settings.measure(x, y)[0]) for name, x, y in spectra]
    note = tr("Blank areas indicate incomplete data. A/B requires a positive area B. Baseline: 1 = subtracted, 0 = unchanged.")
    if settings.continuum_width is not None:
        note += " " + tr("Both continuum windows must be covered by measured data.")
    show_results(window, title, ("Spectrum", *settings.columns), rows, tr("Export band measurements…"),
                 "bands.csv", note=note)


class BatchBandWorker(QThread):
    progress = pyqtSignal(int, int, str)

    def __init__(self, folder, target, settings, parent):
        super().__init__(parent)
        self.folder = folder
        self.target = target
        self.settings = settings
        self.result = None
        self.error = None

    def run(self):
        try:
            self.result = export_folder_bands(self.folder, self.target, self.settings,
                                              progress=self.progress.emit, cancelled=self.isInterruptionRequested)
        except Exception as error:
            self.error = error


class BatchBandProgress(QDialog):
    def __init__(self, window, folder, target, settings):
        super().__init__(window)
        self.setWindowTitle(tr("Batch band integration"))
        self.label = QLabel(tr("Reading folder…"), self)
        self.label.setTextFormat(Qt.TextFormat.PlainText)
        self.bar = QProgressBar(self)
        self.bar.setRange(0, 0)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel, parent=self)
        self.buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        layout.addWidget(self.bar)
        layout.addWidget(self.buttons)
        self.worker = BatchBandWorker(folder, target, settings, self)
        self.worker.progress.connect(self.show_progress)
        self.worker.finished.connect(self.accept)

    def show_progress(self, index, total, name):
        if not self.worker.isInterruptionRequested():
            self.label.setText(tr("File {number} of {total}: {name}").format(number=index + 1, total=total, name=name))
            self.bar.setRange(0, total)
            self.bar.setValue(index)

    def reject(self):
        self.worker.requestInterruption()
        self.buttons.setEnabled(False)
        self.label.setText(tr("Cancelling batch analysis…"))


def show_batch_band_integration(window):
    title = tr("Batch band integration")
    folder = QFileDialog.getExistingDirectory(window, tr("Select a folder of spectra"))
    if not folder:
        return
    dialog = BandDialog(window, (200, 1000), batch=True)
    if dialog.exec() != QDialog.DialogCode.Accepted:
        return
    filename, _ = QFileDialog.getSaveFileName(window, tr("Export batch band measurements…"),
                                             str(Path(folder) / "batch-bands.csv"), "CSV (*.csv)")
    if not filename:
        return
    target = Path(filename)
    if not target.suffix:
        target = target.with_suffix(".csv")
    progress = BatchBandProgress(window, folder, target, dialog.settings)
    progress.worker.start()
    progress.exec()
    progress.worker.wait()
    error, result = progress.worker.error, progress.worker.result
    progress.deleteLater()

    if isinstance(error, BatchOutputIsSource):
        QMessageBox.warning(window, title, tr("Choose a CSV path that does not overwrite an input file."))
    elif error is not None:
        QMessageBox.warning(window, title, tr("Could not complete the batch: {error}").format(error=str(error)))
    elif result is not None:
        files, scans, unreadable = result
        if files == 0:
            QMessageBox.information(window, title, tr("The selected folder contains no input files."))
        else:
            summary = tr("Files: {files}. Spectra: {scans}. Unreadable files: {unreadable}.").format(
                files=files, scans=scans, unreadable=unreadable)
            saved = tr("CSV saved to {path}").format(path=target)
            QMessageBox.information(window, title, f"{summary}\n{saved}")
