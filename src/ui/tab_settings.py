"""
tab_settings.py — Settings tab: hotkeys, theme, language, about.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QPushButton, QLabel, QFrame,
)

from src.i18n import tr
from src.ui.dialogs import HotkeyCaptureDialog, AboutDialog


class SettingsTab(QWidget):
    """
    Emits signals instead of applying changes directly —
    the MainWindow connects them to the appropriate handlers.
    """

    # (start_key, stop_key)
    hotkeys_changed   = pyqtSignal(str, str)
    theme_changed     = pyqtSignal(bool)    # True = dark
    language_changed  = pyqtSignal(str)     # "en" or "ar"

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._start_key = "f5"
        self._stop_key  = "f6"
        self._dark_mode = True
        self._lang      = "en"
        self._build_ui()

    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(14)
        root.setContentsMargins(16, 16, 16, 16)

        # ── Hotkeys ────────────────────────────────────────────────────
        grp_hotkeys = QGroupBox(tr("Hotkeys"))
        hk_layout = QVBoxLayout(grp_hotkeys)
        hk_layout.setSpacing(10)

        # Start
        row_start = QHBoxLayout()
        self._lbl_start = QLabel(f"{tr('Start Hotkey')}:")
        self._key_start = QLabel(self._start_key.upper())
        self._key_start.setObjectName("sectionLabel")
        btn_change_start = QPushButton(tr("Change"))
        btn_change_start.setFixedWidth(90)
        btn_change_start.clicked.connect(self._capture_start)
        row_start.addWidget(self._lbl_start)
        row_start.addStretch()
        row_start.addWidget(self._key_start)
        row_start.addWidget(btn_change_start)
        hk_layout.addLayout(row_start)

        # Stop
        row_stop = QHBoxLayout()
        self._lbl_stop = QLabel(f"{tr('Stop Hotkey')}:")
        self._key_stop = QLabel(self._stop_key.upper())
        self._key_stop.setObjectName("sectionLabel")
        btn_change_stop = QPushButton(tr("Change"))
        btn_change_stop.setFixedWidth(90)
        btn_change_stop.clicked.connect(self._capture_stop)
        row_stop.addWidget(self._lbl_stop)
        row_stop.addStretch()
        row_stop.addWidget(self._key_stop)
        row_stop.addWidget(btn_change_stop)
        hk_layout.addLayout(row_stop)

        root.addWidget(grp_hotkeys)

        # ── Theme ──────────────────────────────────────────────────────
        grp_theme = QGroupBox(tr("Theme"))
        th_layout = QHBoxLayout(grp_theme)

        self._btn_dark  = QPushButton(tr("Dark Mode"))
        self._btn_light = QPushButton(tr("Light Mode"))
        self._btn_dark.setCheckable(True)
        self._btn_light.setCheckable(True)
        self._btn_dark.setChecked(True)
        self._btn_dark.clicked.connect(self._set_dark)
        self._btn_light.clicked.connect(self._set_light)
        th_layout.addWidget(self._btn_dark)
        th_layout.addWidget(self._btn_light)
        root.addWidget(grp_theme)

        # ── Language ───────────────────────────────────────────────────
        grp_lang = QGroupBox(tr("Language"))
        ln_layout = QHBoxLayout(grp_lang)

        self._btn_en = QPushButton("🇬🇧  " + tr("English"))
        self._btn_ar = QPushButton("🇸🇦  " + tr("Arabic"))
        self._btn_en.setCheckable(True)
        self._btn_ar.setCheckable(True)
        self._btn_en.setChecked(True)
        self._btn_en.clicked.connect(lambda: self._set_lang("en"))
        self._btn_ar.clicked.connect(lambda: self._set_lang("ar"))
        ln_layout.addWidget(self._btn_en)
        ln_layout.addWidget(self._btn_ar)
        root.addWidget(grp_lang)

        # ── About ──────────────────────────────────────────────────────
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        root.addWidget(sep)

        btn_about = QPushButton(f"ℹ  {tr('About')}")
        btn_about.clicked.connect(self._show_about)
        root.addWidget(btn_about, alignment=Qt.AlignmentFlag.AlignLeft)

        root.addStretch()

    # ------------------------------------------------------------------
    # Private slots
    # ------------------------------------------------------------------

    def _capture_start(self) -> None:
        dlg = HotkeyCaptureDialog(self)
        if dlg.exec() == HotkeyCaptureDialog.DialogCode.Accepted:
            self._start_key = dlg.captured_key
            self._key_start.setText(self._start_key.upper())
            self.hotkeys_changed.emit(self._start_key, self._stop_key)

    def _capture_stop(self) -> None:
        dlg = HotkeyCaptureDialog(self)
        if dlg.exec() == HotkeyCaptureDialog.DialogCode.Accepted:
            self._stop_key = dlg.captured_key
            self._key_stop.setText(self._stop_key.upper())
            self.hotkeys_changed.emit(self._start_key, self._stop_key)

    def _set_dark(self) -> None:
        self._dark_mode = True
        self._btn_dark.setChecked(True)
        self._btn_light.setChecked(False)
        self.theme_changed.emit(True)

    def _set_light(self) -> None:
        self._dark_mode = False
        self._btn_dark.setChecked(False)
        self._btn_light.setChecked(True)
        self.theme_changed.emit(False)

    def _set_lang(self, lang: str) -> None:
        self._lang = lang
        self._btn_en.setChecked(lang == "en")
        self._btn_ar.setChecked(lang == "ar")
        self.language_changed.emit(lang)

    def _show_about(self) -> None:
        AboutDialog(self).exec()

    # ------------------------------------------------------------------
    # Public helpers for MainWindow
    # ------------------------------------------------------------------

    def retranslate(self) -> None:
        """Re-apply translated strings after language change."""
        parent = self.parent()
        # Re-build UI labels
        self._lbl_start.setText(f"{tr('Start Hotkey')}:")
        self._lbl_stop.setText(f"{tr('Stop Hotkey')}:")
        self._btn_dark.setText(tr("Dark Mode"))
        self._btn_light.setText(tr("Light Mode"))
        self._btn_en.setText("🇬🇧  " + tr("English"))
        self._btn_ar.setText("🇸🇦  " + tr("Arabic"))
        # GroupBoxes need parent container to retranslate title — done at MainWindow level.
