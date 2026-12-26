"""Export band measurements for the spectra in one folder."""

import csv
from pathlib import Path
from tempfile import NamedTemporaryFile

from OES_toolbox.file_handling import FileLoader


IDENTIFIERS = ("File", "Dataset index", "Dataset", "Scan")
REPORT_PREFIX = (",".join(IDENTIFIERS) + ",").encode("utf-8-sig")


class BatchOutputIsSource(ValueError):
    """The output path is an existing file in the source folder."""


def _check_destination(folder, target):
    if target.parent == folder and target.exists():
        if not target.is_file():
            raise BatchOutputIsSource(target)
        with target.open("rb") as handle:
            if handle.read(len(REPORT_PREFIX)) != REPORT_PREFIX:
                raise BatchOutputIsSource(target)


def export_folder_bands(folder, target, settings, *, progress, cancelled):
    """Return file, scan and unreadable counts, or None when cancelled."""
    folder, target = Path(folder).resolve(), Path(target).resolve()
    _check_destination(folder, target)
    paths = sorted((path for path in folder.iterdir() if path.is_file() and path.resolve() != target),
                   key=lambda path: (path.name.casefold(), path.name))
    if not paths:
        return (0, 0, 0)

    scans = unreadable = 0
    handle = NamedTemporaryFile(mode="w", encoding="utf-8-sig", newline="", dir=target.parent,
                                prefix=".oes-bands-", suffix=".tmp", delete=False)
    temporary = Path(handle.name)
    try:
        with handle:
            writer = csv.writer(handle)
            writer.writerow((*IDENTIFIERS, *settings.columns, "Status"))
            for index, path in enumerate(paths):
                if cancelled():
                    return None
                progress(index, len(paths), path.name)
                try:
                    datasets = FileLoader.open_any_spectrum(path)
                except Exception:
                    FileLoader.logger.exception("Could not read spectrum file %s", path.name)
                    datasets = []
                file_scans = 0
                for dataset_index, dataset in enumerate(datasets, start=1):
                    spectra = dataset.y[:, None] if dataset.y.ndim == 1 else dataset.y
                    if spectra.ndim != 2 or not spectra.size:
                        continue
                    for scan, intensity in enumerate(spectra.T, start=1):
                        if cancelled():
                            return None
                        try:
                            values, complete = settings.measure(dataset.x, intensity)
                        except (TypeError, ValueError):
                            values, complete = settings.result_row(None, None), False
                        writer.writerow((path.name, dataset_index, dataset.name, scan, *values,
                                         "ok" if complete else "incomplete"))
                        file_scans += 1
                if not file_scans:
                    unreadable += 1
                    writer.writerow((path.name, None, None, None, *settings.result_row(None, None), "unreadable"))
                scans += file_scans
        if cancelled():
            return None
        _check_destination(folder, target)
        temporary.replace(target)
    finally:
        temporary.unlink(missing_ok=True)
    return len(paths), scans, unreadable
