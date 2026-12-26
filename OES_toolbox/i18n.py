"""Application translations shared by the Designer UI and Python widgets."""

import csv
from pathlib import Path

from PyQt6.QtCore import QCoreApplication, QLibraryInfo, QLocale, QSettings, QTranslator
from PyQt6.QtGui import QActionGroup
from PyQt6.QtWidgets import QMessageBox


LANGUAGES = {
    "en": "English",
    "ru": "Русский",
    "de": "Deutsch",
    "fr": "Français",
    "ja": "日本語",
    "zh_CN": "简体中文",
    "zh_TW": "繁體中文",
}
CATALOG = Path(__file__).with_name("ui") / "translations.csv"


def load_catalog(language):
    with CATALOG.open(encoding="utf-8", newline="") as handle:
        return {row["en"]: row[language] for row in csv.DictReader(handle, delimiter="|")}


def system_language(locale=None):
    language, _, territory = (locale or QLocale.system().name()).partition("_")
    if language == "zh":
        return "zh_TW" if territory in {"TW", "HK", "MO"} else "zh_CN"
    return language if language in LANGUAGES else "en"


def tr(message):
    return QCoreApplication.translate("OESToolbox", message)


class CatalogTranslator(QTranslator):
    def __init__(self, language, parent):
        super().__init__(parent)
        self.messages = load_catalog(language)

    def isEmpty(self):
        return not self.messages

    def translate(self, context, sourceText, disambiguation=None, n=-1):
        return self.messages.get(sourceText) or None


def install_language(app, language=None):
    settings = QSettings("OES toolbox", "OES toolbox")
    requested = language or settings.value("language", "system", type=str)
    active = requested if requested in LANGUAGES else system_language()
    app.oes_language = active
    QLocale.setDefault(QLocale(active) if requested in LANGUAGES else QLocale.system())
    # Keep Qt's standard dialog translations and the application catalog alive.
    for translator in getattr(app, "oes_translators", ()):
        app.removeTranslator(translator)
        translator.deleteLater()
    app.oes_translators = []
    if active != "en":
        qt = QTranslator(app)
        directory = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
        if qt.load(QLocale(active), "qtbase", "_", directory):
            app.installTranslator(qt)
        catalog = CatalogTranslator(active, app)
        app.installTranslator(catalog)
        app.oes_translators = [qt, catalog]
    return active


def add_language_menu(window):
    menu = window.menuView.addMenu(tr("Language"))
    group = QActionGroup(menu)
    current = window.conf.value("language", "system", type=str)

    def choose(action):
        language = action.data()
        if language != window.conf.value("language", "system", type=str):
            window.conf.setValue("language", language)
            QMessageBox.information(window, tr("Language"), tr("Restart OES Toolbox to apply the language change."))

    for language, name in {"system": tr("System language"), **LANGUAGES}.items():
        action = menu.addAction(name)
        action.setCheckable(True)
        action.setData(language)
        action.setChecked(language == current)
        group.addAction(action)
    group.triggered.connect(choose)
