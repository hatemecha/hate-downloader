from urllib.parse import urlsplit

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from app.ui.icons import application_icon


class UrlPanel(QFrame):
    analyze_clicked = Signal(str)
    search_clicked = Signal(str)
    download_clicked = Signal(str)
    mode_changed = Signal(bool)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("urlPanel")
        self._search_busy = False
        self._analyze_busy = False
        self._setup_ui()
        self._update_action()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 14, 20, 14)
        layout.setSpacing(10)

        header = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(application_icon().pixmap(20, 20))
        header.addWidget(logo)
        title = QLabel("Hate Downloader")
        title.setObjectName("sectionTitle")
        header.addWidget(title)
        header.addStretch()

        self.advanced_check = QCheckBox("Advanced options")
        self.advanced_check.toggled.connect(self._toggle_mode)
        header.addWidget(self.advanced_check)

        input_row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Paste a link or search YouTube")
        self.input.setAccessibleName("Link or search terms")
        self.input.setClearButtonEnabled(True)
        self.input.setMinimumHeight(36)
        self.input.returnPressed.connect(self._on_action)
        self.input.textChanged.connect(self._update_action)
        input_row.addWidget(self.input, 1)

        self.media_combo = QComboBox()
        self.media_combo.addItem("Video", "video")
        self.media_combo.addItem("Audio", "audio")
        self.media_combo.setAccessibleName("Download as")
        self.media_combo.setMinimumSize(100, 36)
        input_row.addWidget(self.media_combo)

        self.action_btn = QPushButton()
        self.action_btn.setObjectName("primaryButton")
        self.action_btn.setMinimumSize(112, 36)
        self.action_btn.clicked.connect(self._on_action)
        input_row.addWidget(self.action_btn)

        self.advanced_row = QWidget()
        options_row = QHBoxLayout(self.advanced_row)
        options_row.setContentsMargins(0, 0, 0, 0)
        self.provider_combo = QComboBox()
        self.provider_combo.addItem("YouTube", "youtube")
        self.provider_combo.addItem("All sources", "all")
        self.provider_combo.addItem("Internet Archive", "archive")
        self.provider_combo.addItem("Web", "web")
        self.provider_combo.addItem("Scan page for media", "scan")
        self.provider_combo.currentIndexChanged.connect(self._update_action)
        source_label = QLabel("Search source")
        source_label.setBuddy(self.provider_combo)
        source_label.setObjectName("muted")
        options_row.addWidget(source_label)
        options_row.addWidget(self.provider_combo)
        options_row.addStretch()
        self.folder_btn = QPushButton("Save folder…")
        self.folder_btn.setObjectName("ghostButton")
        options_row.addWidget(self.folder_btn)
        self.advanced_row.hide()

        layout.addLayout(header)
        layout.addLayout(input_row)
        layout.addWidget(self.advanced_row)

    @staticmethod
    def _link(text: str) -> str:
        youtube_hosts = ("youtube.com/", "www.youtube.com/", "youtu.be/", "m.youtube.com/")
        if text.lower().startswith(youtube_hosts):
            text = f"https://{text}"
        try:
            url = urlsplit(text)
            if url.scheme in ("http", "https", "ytdl") and url.hostname:
                return text
        except ValueError:
            pass
        return ""

    def _action(self) -> str:
        if self._link(self.get_text()) and self.get_provider() != "scan":
            return "Analyze" if self.is_advanced() else "Download"
        return "Search"

    def _update_action(self) -> None:
        action = self._action()
        busy = {"Search": self._search_busy, "Analyze": self._analyze_busy}.get(action, False)
        self.action_btn.setText(action)
        self.action_btn.setEnabled(bool(self.get_text()) and not busy)

    def _on_action(self) -> None:
        if not self.action_btn.isEnabled():
            return
        text = self.get_text()
        action = self._action()
        if action == "Search":
            if self.get_provider() == "scan":
                text = self._link(text) or text
            self.search_clicked.emit(text)
        elif action == "Analyze":
            self.analyze_clicked.emit(self._link(text))
        else:
            self.download_clicked.emit(self._link(text))

    def _toggle_mode(self, checked: bool) -> None:
        self.advanced_row.setVisible(checked)
        self.media_combo.setVisible(not checked)
        self.input.setPlaceholderText(
            "Paste a link or enter search terms" if checked else "Paste a link or search YouTube"
        )
        self._update_action()
        self.mode_changed.emit(checked)

    def set_busy(self, *, search: bool, analyze: bool) -> None:
        self._search_busy = search
        self._analyze_busy = analyze
        self._update_action()

    def set_advanced(self, advanced: bool) -> None:
        self.advanced_check.setChecked(advanced)

    def get_provider(self) -> str:
        return self.provider_combo.currentData() if self.is_advanced() else "youtube"

    def get_text(self) -> str:
        return self.input.text().strip()

    def set_text(self, text: str) -> None:
        self.input.setText(text)

    def is_advanced(self) -> bool:
        return self.advanced_check.isChecked()
