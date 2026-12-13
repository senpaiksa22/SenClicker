"""
tab_settings.py — Settings tab: hotkeys, theme, language, updates, about.
"""
from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QPushButton, QLabel, QFrame, QMessageBox,
)

from src import APP_VERSION
from src.i18n import tr
from src.ui.dialogs import HotkeyCaptureDialog, AboutDialog


class SettingsTab(QWidget):
    """
    Emits signals instead of applying changes directly —
    MainWindow connects them to the appropriate handlers.
    """

    hotkeys_changed         = pyqtSignal(str, str)  # (start_key, stop_key)
    theme_changed           = pyqtSignal(bool)      # True = dark
    language_changed        = pyqtSignal(str)       # "en" or "ar"
    check_updates_requested = pyqtSignal()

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
        self._grp_hotkeys = QGroupBox(tr("Hotkeys"))
        hk_layout = QVBoxLayout(self._grp_hotkeys)
        hk_layout.setSpacing(10)

        # Start
        row_start = QHBoxLayout()
        self._lbl_start = QLabel(f"{tr('Start Hotkey')}:")
        self._key_start = QLabel(self._start_key.upper())
        self._key_start.setObjectName("sectionLabel")
        self._btn_change_start = QPushButton(tr("Change"))
        self._btn_change_start.setFixedWidth(96)
        self._btn_change_start.clicked.connect(self._capture_start)
        row_start.addWidget(self._lbl_start)
        row_start.addStretch()
        row_start.addWidget(self._key_start)
        row_start.addWidget(self._btn_change_start)
        hk_layout.addLayout(row_start)

        # Stop
        row_stop = QHBoxLayout()
        self._lbl_stop = QLabel(f"{tr('Stop Hotkey')}:")
        self._key_stop = QLabel(self._stop_key.upper())
        self._key_stop.setObjectName("sectionLabel")
        self._btn_change_stop = QPushButton(tr("Change"))
        self._btn_change_stop.setFixedWidth(96)
        self._btn_change_stop.clicked.connect(self._capture_stop)
        row_stop.addWidget(self._lbl_stop)
        row_stop.addStretch()
        row_stop.addWidget(self._key_stop)
        row_stop.addWidget(self._btn_change_stop)
        hk_layout.addLayout(row_stop)

        root.addWidget(self._grp_hotkeys)

        # ── Theme ──────────────────────────────────────────────────────
        self._grp_theme = QGroupBox(tr("Theme"))
        th_layout = QHBoxLayout(self._grp_theme)

        self._btn_dark  = QPushButton(tr("Dark Mode"))
        self._btn_light = QPushButton(tr("Light Mode"))
        self._btn_dark.setCheckable(True)
        self._btn_light.setCheckable(True)
        self._btn_dark.setChecked(True)
        self._btn_dark.clicked.connect(self._set_dark)
        self._btn_light.clicked.connect(self._set_light)
        th_layout.addWidget(self._btn_dark)
        th_layout.addWidget(self._btn_light)
        root.addWidget(self._grp_theme)

        # ── Language ───────────────────────────────────────────────────
        self._grp_lang = QGroupBox(tr("Language"))
        ln_layout = QHBoxLayout(self._grp_lang)

        self._btn_en = QPushButton("🇬🇧  " + tr("English"))
        self._btn_ar = QPushButton("🇸🇦  " + tr("Arabic"))
        self._btn_en.setCheckable(True)
        self._btn_ar.setCheckable(True)
        self._btn_en.setChecked(True)
        self._btn_en.clicked.connect(lambda: self._set_lang("en"))
        self._btn_ar.clicked.connect(lambda: self._set_lang("ar"))
        ln_layout.addWidget(self._btn_en)
        ln_layout.addWidget(self._btn_ar)
        root.addWidget(self._grp_lang)

        # ── Updates (Velopack / GitHub Releases) ───────────────────────
        self._grp_updates = QGroupBox(tr("Updates"))
        up_layout = QHBoxLayout(self._grp_updates)

        self._btn_updates = QPushButton("🔄  " + tr("Check for Updates"))
        self._btn_updates.clicked.connect(self.check_updates_requested.emit)
        self._lbl_update_status = QLabel(tr("Version {v}", v=APP_VERSION))
        self._lbl_update_status.setObjectName("sectionLabel")
        up_layout.addWidget(self._btn_updates)
        up_layout.addWidget(self._lbl_update_status)
        up_layout.addStretch()
        root.addWidget(self._grp_updates)

        # ── About ──────────────────────────────────────────────────────
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        root.addWidget(sep)

        self._btn_about = QPushButton(f"ℹ  {tr('About')}")
        self._btn_about.clicked.connect(self._show_about)
        root.addWidget(self._btn_about, alignment=Qt.AlignmentFlag.AlignLeft)

        root.addStretch()

    # ------------------------------------------------------------------
    # Private slots
    # ------------------------------------------------------------------

    def _capture_start(self) -> None:
        dlg = HotkeyCaptureDialog(self)
        if dlg.exec() == HotkeyCaptureDialog.DialogCode.Accepted:
            if dlg.captured_key.lower() == self._stop_key.lower():
                QMessageBox.warning(
                    self,
                    tr("Warning"),
                    tr("Start and Stop hotkeys cannot be the same key."),
                )
                return
            self._start_key = dlg.captured_key
            self._key_start.setText(self._start_key.upper())
            self.hotkeys_changed.emit(self._start_key, self._stop_key)

    def _capture_stop(self) -> None:
        dlg = HotkeyCaptureDialog(self)
        if dlg.exec() == HotkeyCaptureDialog.DialogCode.Accepted:
            if dlg.captured_key.lower() == self._start_key.lower():
                QMessageBox.warning(
                    self,
                    tr("Warning"),
                    tr("Start and Stop hotkeys cannot be the same key."),
                )
                return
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

    def set_update_status(self, message: str, busy: bool = False) -> None:
        self._lbl_update_status.setText(message)
        self._btn_updates.setEnabled(not busy)

    def retranslate(self) -> None:
        """Re-apply translated strings after language change."""
        self._grp_hotkeys.setTitle(tr("Hotkeys"))
        self._lbl_start.setText(f"{tr('Start Hotkey')}:")
        self._lbl_stop.setText(f"{tr('Stop Hotkey')}:")
        self._btn_change_start.setText(tr("Change"))
        self._btn_change_stop.setText(tr("Change"))

        self._grp_theme.setTitle(tr("Theme"))
        self._btn_dark.setText(tr("Dark Mode"))
        self._btn_light.setText(tr("Light Mode"))

        self._grp_lang.setTitle(tr("Language"))
        self._btn_en.setText("🇬🇧  " + tr("English"))
        self._btn_ar.setText("🇸🇦  " + tr("Arabic"))

        self._grp_updates.setTitle(tr("Updates"))
        self._btn_updates.setText("🔄  " + tr("Check for Updates"))
        self._lbl_update_status.setText(tr("Version {v}", v=APP_VERSION))

        self._btn_about.setText(f"ℹ  {tr('About')}")
