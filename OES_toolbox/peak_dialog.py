"""Report peaks in the displayed measured spectra."""

import csv
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QDialog, QDialogButtonBox, QFileDialog, QInputDialog,
                             QHeaderView, QMessageBox, QTableWidget, QTableWidgetItem, QVBoxLayout)

from OES_toolbox.i18n import tr
from OES_toolbox.peaks import measure_peaks


def show_spectral_peaks(window):
    curves = [curve for curve in window.specplot.listDataItems()
              if (curve.name() or "").startswith("file: ") and curve.isVisible()]
    title = tr("Spectral peaks")
    if not curves:
        QMessageBox.information(window, title, tr("Plot a measured spectrum first."))
        return

    threshold, ok = QInputDialog.getDouble(window, title, tr(
        "Minimum prominence (% of each spectrum’s intensity range)"), 5, 0, 100, 2)
    if not ok:
        return

    rows = []
    for curve in curves:
        x, y = curve.getOriginalDataset()
        if x is not None and y is not None:
            rows.extend((curve.name().removeprefix("file: "), *peak) for peak in measure_peaks(x, y, threshold))
    if not rows:
        QMessageBox.information(window, title, tr("No peaks met the prominence threshold."))
        return

    headers = ("Spectrum", "Wavelength [nm]", "Intensity", "Prominence", "Width at half prominence [nm]")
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
            cell.setData(Qt.ItemDataRole.DisplayRole, value if column == 0 else float(value))
            table.setItem(row_index, column, cell)
    table.setSortingEnabled(True)
    table.sortItems(1)

    def export():
        filename, _ = QFileDialog.getSaveFileName(dialog, tr("Export peak list…"), "peaks.csv", "CSV (*.csv)")
        if not filename:
            return
        try:
            with Path(filename).open("w", encoding="utf-8-sig", newline="") as handle:
                writer = csv.writer(handle)
                writer.writerow(headers)
                writer.writerows(tuple(table.item(row, column).data(Qt.ItemDataRole.DisplayRole)
                                       for column in range(len(headers))) for row in range(table.rowCount()))
        except OSError as error:
            QMessageBox.warning(dialog, tr("Error saving file"), tr("Could not save {file}: {error}").format(
                file=filename, error=error))

    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=dialog)
    buttons.addButton(tr("Export peak list…"), QDialogButtonBox.ButtonRole.ActionRole).clicked.connect(export)
    buttons.rejected.connect(dialog.reject)
    layout = QVBoxLayout(dialog)
    layout.addWidget(table)
    layout.addWidget(buttons)
    dialog.exec()
