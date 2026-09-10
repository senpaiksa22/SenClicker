"""
main_window.py — MainWindow: tab container, hotkey wiring, tray behaviour,
theme application, and language refresh logic.
"""
from __future__ import annotations

import sys
import os
from typing import Optional

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtWidgets import (
    QMainWindow, QTabWidget, QWidget,
    QStatusBar, QMessageBox,
)

from src.i18n import tr, set_lang, get_layout_direction
from src.themes import apply_theme
from src.hotkey_manager import HotkeyManager
from src.ui.tab_basic    import BasicTab
from src.ui.tab_macro    import MacroTab
from src.ui.tab_settings import SettingsTab


class MainWindow(QMainWindow):
    """
    Top-level window:
      - QTabWidget hosting BasicTab, MacroTab, SettingsTab
      - Connects hotkey manager signals to tab start/stop slots
      - Handles close → minimize to tray
      - Applies theme and language changes globally
    """

    def __init__(self, app) -> None:
        super().__init__()
        self._app = app
        self._dark_mode = True
        self._lang = "en"

        self.setWindowTitle("SenClicker — Advanced Auto Clicker")
        self.setWindowIcon(app.icon)
        self.setMinimumSize(640, 580)
        self.resize(720, 660)

        self._hotkey_mgr = HotkeyManager()
        self._build_ui()
        self._connect_hotkeys()
        self._start_hotkeys()

    # ==================================================================
    # UI construction
    # ==================================================================

    def _build_ui(self) -> None:
        self._tabs = QTabWidget()
        self._tab_basic    = BasicTab()
        self._tab_macro    = MacroTab()
        self._tab_settings = SettingsTab()

        self._tabs.addTab(self._tab_basic,    tr("Basic Clicker"))
        self._tabs.addTab(self._tab_macro,    tr("Macro / Sequential"))
        self._tabs.addTab(self._tab_settings, tr("Settings"))

        self.setCentralWidget(self._tabs)

        # Status bar
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_bar.showMessage("SenClicker v1.0.0 — ready")

        # Wire settings signals
        self._tab_settings.theme_changed.connect(self._on_theme_changed)
        self._tab_settings.language_changed.connect(self._on_language_changed)
        self._tab_settings.hotkeys_changed.connect(self._on_hotkeys_changed)

    # ==================================================================
    # Hotkeys
    # ==================================================================

    def _connect_hotkeys(self) -> None:
        self._hotkey_mgr.signals.start_triggered.connect(self._hotkey_start)
        self._hotkey_mgr.signals.stop_triggered.connect(self._hotkey_stop)

    def _start_hotkeys(self) -> None:
        ok = self._hotkey_mgr.start()
        if not ok:
            # Check if Wayland is likely the cause
            is_wayland = (
                sys.platform.startswith("linux")
                and bool(os.environ.get("WAYLAND_DISPLAY"))
            )
            if is_wayland:
                QTimer.singleShot(500, self._warn_wayland_hotkeys)
            # App still works fine; hotkeys just won't fire globally

    def _warn_wayland_hotkeys(self) -> None:
        QMessageBox.warning(
            self,
            tr("Global hotkeys unavailable"),
            (
                "Global hotkeys require elevated privileges on Wayland.\n"
                "The app will work normally but Start/Stop hotkeys won't fire globally.\n"
                "Tip: launch with 'sudo' or switch to an X11 session."
            ),
        )

    def _hotkey_start(self) -> None:
        """Trigger Start on whichever tab is currently active."""
        idx = self._tabs.currentIndex()
        if idx == 0:
            self._tab_basic.start_clicking()
        elif idx == 1:
            self._tab_macro.start_macro()

    def _hotkey_stop(self) -> None:
        """Trigger Stop on whichever tab is currently active."""
        idx = self._tabs.currentIndex()
        if idx == 0:
            self._tab_basic.stop_clicking()
        elif idx == 1:
            self._tab_macro.stop_macro()

    def _on_hotkeys_changed(self, start_key: str, stop_key: str) -> None:
        self._hotkey_mgr.update(start_key, stop_key)

    # ==================================================================
    # Theme
    # ==================================================================

    def _on_theme_changed(self, dark: bool) -> None:
        self._dark_mode = dark
        apply_theme(self._app, dark)

    # ==================================================================
    # Language
    # ==================================================================

    def _on_language_changed(self, lang: str) -> None:
        self._lang = lang
        set_lang(lang)
        direction = get_layout_direction()
        self._app.setLayoutDirection(direction)
        self._retranslate_all()
        # Update tray labels
        self._app.update_tray_labels(tr("Restore"), tr("Quit"))

    def _retranslate_all(self) -> None:
        self.setWindowTitle(
            f"{tr('SenClicker')} — {tr('Advanced Auto Clicker')}"
        )
        # Tab labels
        self._tabs.setTabText(0, tr("Basic Clicker"))
        self._tabs.setTabText(1, tr("Macro / Sequential"))
        self._tabs.setTabText(2, tr("Settings"))
        # Let each tab retranslate its own strings
        self._tab_basic.retranslate()
        self._tab_macro.retranslate()
        self._tab_settings.retranslate()

    # ==================================================================
    # Close → tray
    # ==================================================================

    def closeEvent(self, event) -> None:  # type: ignore[override]
        """Hide to tray instead of quitting."""
        event.ignore()
        self.hide()
        # Show balloon message once
        tray = getattr(self._app, "_tray", None)
        if tray and tray.supportsMessages():
            tray.showMessage(
                "SenClicker",
                tr("SenClicker is still running in the background."),
                self._app.icon,
                3000,
            )
