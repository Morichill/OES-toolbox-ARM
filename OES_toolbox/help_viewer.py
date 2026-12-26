"""Browse the bundled, language-specific help without an internet connection."""

import re
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QTextCursor
from PyQt6.QtWidgets import (QApplication, QDialog, QDialogButtonBox, QListWidget, QSplitter,
                             QTextBrowser, QVBoxLayout)

from OES_toolbox.i18n import LANGUAGES, tr


HELP_DIR = Path(__file__).with_name("help")


def help_topics(language):
    language = language if language in LANGUAGES else "en"
    sections = re.split(r"^## (.+)$", (HELP_DIR / f"{language}.md").read_text(encoding="utf-8"), flags=re.MULTILINE)
    return tuple((title, body.strip()) for title, body in zip(sections[1::2], sections[2::2], strict=True))


class HelpViewer(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr("OES Toolbox Help"))
        self.resize(930, 640)
        language = getattr(QApplication.instance(), "oes_language", "en")
        self.topics = help_topics(language)

        topic_list = QListWidget(self)
        topic_list.setAccessibleName(tr("Help topics"))
        topic_list.setWordWrap(True)
        topic_list.addItems([title for title, _ in self.topics])
        self.browser = QTextBrowser(self)
        self.browser.setOpenExternalLinks(True)
        topic_list.currentRowChanged.connect(self.show_topic)
        topic_list.setCurrentRow(0)

        splitter = QSplitter(Qt.Orientation.Horizontal, self)
        splitter.addWidget(topic_list)
        splitter.addWidget(self.browser)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([250, 680])
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, parent=self)
        buttons.rejected.connect(self.close)
        layout = QVBoxLayout(self)
        layout.addWidget(splitter)
        layout.addWidget(buttons)

    def show_topic(self, index):
        if index >= 0:
            title, body = self.topics[index]
            self.browser.setMarkdown(f"# {title}\n\n{body}")
            self.browser.moveCursor(QTextCursor.MoveOperation.Start)
