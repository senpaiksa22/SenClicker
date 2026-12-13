"""
dialogs.py — Reusable dialogs: HotkeyCapture and About.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QKeyEvent
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame,
)

from src import APP_NAME, APP_VERSION, GITHUB_REPO
from src.i18n import tr
from src.themes import apply_win11_titlebar_theme


# ======================================================================
# Hotkey capture dialog
# ======================================================================

class HotkeyCaptureDialog(QDialog):
    """
    Pops up and waits for the user to press a key.
    Stores the result in `.captured_key` (keyboard-library name, e.g. 'f5').
    Returns QDialog.accepted if a key was captured, rejected on Escape.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Hotkey Capture"))
        self.setFixedSize(320, 140)
        self.captured_key: str = ""
        self._build_ui()

    def showEvent(self, event) -> None:  # type: ignore[override]
        apply_win11_titlebar_theme(self)
        super().showEvent(event)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        self._label = QLabel(tr("Press a key (or Escape to cancel)"))
        self._label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        font = QFont()
        font.setPointSize(11)
        self._label.setFont(font)
        layout.addWidget(self._label)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep)

        btn_cancel = QPushButton(tr("Cancel"))
        btn_cancel.clicked.connect(self.reject)
        layout.addWidget(btn_cancel, alignment=Qt.AlignmentFlag.AlignRight)

    def keyPressEvent(self, event: QKeyEvent) -> None:  # type: ignore[override]
        key = event.key()
        if key == Qt.Key.Key_Escape:
            self.reject()
            return

        # Convert Qt key to a keyboard-library compatible name
        key_name = self._qt_key_to_kb(event)
        if key_name:
            self.captured_key = key_name
            self._label.setText(f"✓  {key_name.upper()}")
            self.accept()

    @staticmethod
    def _qt_key_to_kb(event: QKeyEvent) -> str:
        """Best-effort mapping from Qt key code to keyboard-lib key name."""
        key = event.key()
        # Function keys
        if Qt.Key.Key_F1 <= key <= Qt.Key.Key_F35:
            return f"f{key - Qt.Key.Key_F1 + 1}"
        # Named keys
        mapping = {
            Qt.Key.Key_Return:    "enter",
            Qt.Key.Key_Enter:     "enter",
            Qt.Key.Key_Space:     "space",
            Qt.Key.Key_Tab:       "tab",
            Qt.Key.Key_Backspace: "backspace",
            Qt.Key.Key_Delete:    "delete",
            Qt.Key.Key_Insert:    "insert",
            Qt.Key.Key_Home:      "home",
            Qt.Key.Key_End:       "end",
            Qt.Key.Key_PageUp:    "page up",
            Qt.Key.Key_PageDown:  "page down",
            Qt.Key.Key_Left:      "left",
            Qt.Key.Key_Right:     "right",
            Qt.Key.Key_Up:        "up",
            Qt.Key.Key_Down:      "down",
            Qt.Key.Key_Print:     "print screen",
            Qt.Key.Key_Pause:     "pause",
            Qt.Key.Key_CapsLock:  "caps lock",
            Qt.Key.Key_NumLock:   "num lock",
            Qt.Key.Key_ScrollLock: "scroll lock",
        }
        if key in mapping:
            return mapping[key]
        # Regular printable chars
        text = event.text().strip()
        if text and text.isprintable():
            return text.lower()
        return ""


# ======================================================================
# About dialog
# ======================================================================

class AboutDialog(QDialog):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("About SenClicker"))
        self.setFixedSize(360, 265)
        self._build_ui()

    def showEvent(self, event) -> None:  # type: ignore[override]
        apply_win11_titlebar_theme(self)
        super().showEvent(event)

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(24, 24, 24, 24)

        title = QLabel(APP_NAME)
        font = QFont()
        font.setPointSize(20)
        font.setBold(True)
        title.setFont(font)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel(tr("Advanced Auto Clicker"))
        subtitle.setObjectName("sectionLabel")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(subtitle)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep)

        for text in [
            tr("Version {v}", v=APP_VERSION),
            tr("Built with PyQt6"),
            tr("Cross-platform: Windows 11 & Linux"),
            tr("MIT License"),
        ]:
            lbl = QLabel(text)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(lbl)

        link = QLabel(f'<a href="{GITHUB_REPO}" style="color:#89b4fa;">{GITHUB_REPO}</a>')
        link.setOpenExternalLinks(True)
        link.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(link)

        layout.addStretch()

        btn_ok = QPushButton(tr("OK"))
        btn_ok.clicked.connect(self.accept)
        layout.addWidget(btn_ok, alignment=Qt.AlignmentFlag.AlignCenter)
