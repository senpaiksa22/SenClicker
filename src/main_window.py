"""
main_window.py — Frameless MainWindow with Kairos-style integrated title bar,
native Windows 11 rounded corners, inline navigation pills, Always on Top,
live mouse coordinates readout, global hotkey wiring, Velopack auto-updater,
theme switching, and full EN (LTR) / AR (RTL) support.
"""
from __future__ import annotations

import os
import sys
from typing import Any, Optional

from PyQt6.QtCore import Qt, QEvent, QPoint, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QFrame, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QPushButton, QLabel, QButtonGroup, QMessageBox,
)

from src import APP_NAME, APP_VERSION
from src.clicker_engine import _get_cursor_pos
from src.i18n import tr, set_lang, get_layout_direction
from src.single_instance import force_bring_hwnd_to_front
from src.themes import apply_theme, apply_win11_rounded_corners
from src.hotkey_manager import HotkeyManager
from src.updater import UpdateCheckWorker, UpdateApplyWorker
from src.ui.tab_basic    import BasicTab
from src.ui.tab_macro    import MacroTab
from src.ui.tab_settings import SettingsTab


# ======================================================================
# Integrated Kairos-style Title Bar (Brand + Nav Tabs + Window Controls)
# ======================================================================

class _TitleBar(QWidget):
    """
    Custom frameless header bar matching SenClicker's Dark/Light palette.
    Supports native OS dragging (Aero Snap via startSystemMove) and
    double-click maximize/restore. Automatically mirrors in Arabic RTL.
    """

    def __init__(self, win: "MainWindow", icon) -> None:
        super().__init__(win)
        self._win = win
        self._drag_offset: Optional[QPoint] = None
        self.setObjectName("titleBar")
        self.setFixedHeight(46)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 8, 0)
        layout.setSpacing(6)

        # Brand icon + app name
        self._lbl_icon = QLabel()
        self._lbl_icon.setPixmap(icon.pixmap(22, 22))
        self._lbl_icon.setFixedSize(24, 24)
        self._lbl_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._lbl_title = QLabel(tr("SenClicker"))
        self._lbl_title.setObjectName("appTitle")

        layout.addWidget(self._lbl_icon)
        layout.addWidget(self._lbl_title)
        layout.addSpacing(12)

        # Inline navigation tab pills
        self._nav_group = QButtonGroup(self)
        self._nav_group.setExclusive(True)
        self._nav_buttons: list[QPushButton] = []

        for idx, label in enumerate([
            tr("Basic Clicker"),
            tr("Macro / Sequential"),
            tr("Settings"),
        ]):
            btn = QPushButton(label)
            btn.setObjectName("navTab")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if idx == 0:
                btn.setChecked(True)
            self._nav_group.addButton(btn, idx)
            self._nav_buttons.append(btn)
            layout.addWidget(btn)

        layout.addStretch()

        # Window controls (Minimize, Maximize/Restore, Close)
        self._btn_min = QPushButton("─")
        self._btn_min.setObjectName("winCtrlBtn")
        self._btn_min.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_min.clicked.connect(win.showMinimized)

        self._btn_max = QPushButton("□")
        self._btn_max.setObjectName("winCtrlBtn")
        self._btn_max.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_max.clicked.connect(win._toggle_maximize)

        self._btn_close = QPushButton("✕")
        self._btn_close.setObjectName("winCloseBtn")
        self._btn_close.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_close.clicked.connect(win.close)

        layout.addWidget(self._btn_min)
        layout.addWidget(self._btn_max)
        layout.addWidget(self._btn_close)

    # ------------------------------------------------------------------
    @property
    def nav_group(self) -> QButtonGroup:
        return self._nav_group

    def set_maximized(self, maximized: bool) -> None:
        self._btn_max.setText("❐" if maximized else "□")

    def retranslate(self) -> None:
        self._lbl_title.setText(tr("SenClicker"))
        labels = [tr("Basic Clicker"), tr("Macro / Sequential"), tr("Settings")]
        for btn, text in zip(self._nav_buttons, labels):
            btn.setText(text)

    # ------------------------------------------------------------------
    # Native dragging & double-click maximize
    # ------------------------------------------------------------------

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            wh = self._win.windowHandle()
            win_pos = self.mapTo(self._win, event.position().toPoint())
            edges = self._win._edge_at(win_pos)
            if edges is not None and wh is not None and wh.startSystemResize(edges):
                event.accept()
                return
            if wh is not None and wh.startSystemMove():
                event.accept()
                return
            self._drag_offset = (
                event.globalPosition().toPoint() - self._win.frameGeometry().topLeft()
            )
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        if self._drag_offset is not None and (event.buttons() & Qt.MouseButton.LeftButton):
            self._win.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # type: ignore[override]
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self._win._toggle_maximize()
            event.accept()
            return
        super().mouseDoubleClickEvent(event)


# ======================================================================
# Main Window
# ======================================================================

class MainWindow(QMainWindow):
    """
    Top-level frameless window with Kairos-style integrated title bar:
      - Custom title bar hosting Logo + Tab Pills + Minimize/Maximize/Close
      - QStackedWidget hosting BasicTab, MacroTab, SettingsTab
      - Integrated rounded bottom bar with status, live X/Y cursor & Always on Top
      - Global hotkeys with universal Stop kill-switch across all tabs
      - Background Velopack / GitHub Releases update checker
      - Clean shutdown of all workers and timers before quitting
    """

    _RESIZE_MARGIN = 6

    def __init__(self, app, instance_guard=None) -> None:
        super().__init__()
        self._app = app
        self._instance_guard = instance_guard
        self._dark_mode = True
        self._lang = "en"
        self._tray_notified = False
        self._shutdown_done = False

        self._update_check_worker: Optional[UpdateCheckWorker] = None
        self._update_apply_worker: Optional[UpdateApplyWorker] = None

        # Frameless native window with rounded corners on Windows 11
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Window
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowMaximizeButtonHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

        self.setWindowTitle(f"{APP_NAME} — {tr('Advanced Auto Clicker')}")
        self.setWindowIcon(app.icon)
        self.setMinimumSize(740, 730)
        self.resize(800, 755)

        self._hotkey_mgr = HotkeyManager()
        self._build_ui()
        self._connect_hotkeys()
        self._start_hotkeys()

        # Live mouse coordinate readout timer (only ticks while window is visible)
        self._cursor_timer = QTimer(self)
        self._cursor_timer.setInterval(80)
        self._cursor_timer.timeout.connect(self._update_live_cursor)
        self._cursor_timer.start()

        # Delayed silent update check on startup (only activates if Velopack-installed)
        QTimer.singleShot(3000, lambda: self._check_for_updates(silent=True))

    # ==================================================================
    # UI construction
    # ==================================================================

    def _build_ui(self) -> None:
        # Rounded outer frame container
        self._frame = QFrame(self)
        self._frame.setObjectName("windowFrame")
        self._frame.setProperty("maximized", "false")

        frame_layout = QVBoxLayout(self._frame)
        frame_layout.setContentsMargins(0, 0, 0, 0)
        frame_layout.setSpacing(0)

        # 1. Integrated Title Bar (Brand + Tab Pills + Window Controls)
        self._title_bar = _TitleBar(self, self._app.icon)
        frame_layout.addWidget(self._title_bar)

        # 2. Main Tab Stack
        self._stack = QStackedWidget()
        self._tab_basic    = BasicTab()
        self._tab_macro    = MacroTab()
        self._tab_settings = SettingsTab()

        self._stack.addWidget(self._tab_basic)
        self._stack.addWidget(self._tab_macro)
        self._stack.addWidget(self._tab_settings)
        frame_layout.addWidget(self._stack, stretch=1)

        self._title_bar.nav_group.idClicked.connect(self._stack.setCurrentIndex)

        # 3. Integrated Rounded Bottom Bar (Status + Live X/Y + Always on Top)
        self._bottom_bar = QWidget()
        self._bottom_bar.setObjectName("bottomBar")
        self._bottom_bar.setFixedHeight(36)

        bot_layout = QHBoxLayout(self._bottom_bar)
        bot_layout.setContentsMargins(12, 0, 10, 0)
        bot_layout.setSpacing(8)

        self._lbl_app_status = QLabel(f"{APP_NAME} v{APP_VERSION} — {tr('Ready')}")
        self._lbl_app_status.setObjectName("sectionLabel")

        self._lbl_cursor_pos = QLabel("X: 0   Y: 0")
        self._lbl_cursor_pos.setObjectName("counterLabel")

        self._btn_pin = QPushButton("📌 " + tr("Always on Top"))
        self._btn_pin.setObjectName("pinButton")
        self._btn_pin.setCheckable(True)
        self._btn_pin.setCursor(Qt.CursorShape.PointingHandCursor)
        self._btn_pin.toggled.connect(self._toggle_always_on_top)

        bot_layout.addWidget(self._lbl_app_status)
        bot_layout.addStretch()
        bot_layout.addWidget(self._lbl_cursor_pos)
        bot_layout.addWidget(self._btn_pin)
        frame_layout.addWidget(self._bottom_bar)

        self.setCentralWidget(self._frame)

        # Wire settings signals
        self._tab_settings.theme_changed.connect(self._on_theme_changed)
        self._tab_settings.language_changed.connect(self._on_language_changed)
        self._tab_settings.hotkeys_changed.connect(self._on_hotkeys_changed)
        self._tab_settings.check_updates_requested.connect(
            lambda: self._check_for_updates(silent=False)
        )

    # ==================================================================
    # Frameless resize, maximize, Always on Top & live cursor
    # ==================================================================

    def _edge_at(self, pos: QPoint) -> Optional[Qt.Edge]:
        """Return window edge(s) under pos for native OS edge resizing."""
        if self.isMaximized():
            return None
        m = self._RESIZE_MARGIN
        w, h = self.width(), self.height()
        edges: Optional[Qt.Edge] = None

        if pos.x() <= m:
            edges = Qt.Edge.LeftEdge
        elif pos.x() >= w - m:
            edges = Qt.Edge.RightEdge

        if pos.y() <= m:
            edges = Qt.Edge.TopEdge if edges is None else (edges | Qt.Edge.TopEdge)
        elif pos.y() >= h - m:
            edges = Qt.Edge.BottomEdge if edges is None else (edges | Qt.Edge.BottomEdge)

        return edges

    def _update_resize_cursor(self, pos: QPoint) -> None:
        edges = self._edge_at(pos)
        if edges is None:
            self.unsetCursor()
            return
        left   = bool(edges & Qt.Edge.LeftEdge)
        right  = bool(edges & Qt.Edge.RightEdge)
        top    = bool(edges & Qt.Edge.TopEdge)
        bottom = bool(edges & Qt.Edge.BottomEdge)
        if (left and top) or (right and bottom):
            self.setCursor(Qt.CursorShape.SizeFDiagCursor)
        elif (right and top) or (left and bottom):
            self.setCursor(Qt.CursorShape.SizeBDiagCursor)
        elif left or right:
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif top or bottom:
            self.setCursor(Qt.CursorShape.SizeVerCursor)

    def event(self, ev) -> bool:  # type: ignore[override]
        if ev.type() == QEvent.Type.HoverMove:
            self._update_resize_cursor(ev.position().toPoint())
        elif ev.type() == QEvent.Type.HoverLeave:
            self.unsetCursor()
        return super().event(ev)

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            edges = self._edge_at(event.position().toPoint())
            if edges is not None:
                wh = self.windowHandle()
                if wh is not None and wh.startSystemResize(edges):
                    event.accept()
                    return
        super().mousePressEvent(event)

    def _toggle_maximize(self) -> None:
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def changeEvent(self, event) -> None:  # type: ignore[override]
        if event.type() == QEvent.Type.WindowStateChange and hasattr(self, "_frame"):
            is_max = self.isMaximized()
            self._frame.setProperty("maximized", "true" if is_max else "false")
            self._frame.style().unpolish(self._frame)
            self._frame.style().polish(self._frame)
            self._title_bar.set_maximized(is_max)
        super().changeEvent(event)

    def _update_live_cursor(self) -> None:
        if not self.isVisible():
            return
        x, y = _get_cursor_pos()
        self._lbl_cursor_pos.setText(f"X: {x}   Y: {y}")

    def _toggle_always_on_top(self, checked: bool) -> None:
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, checked)
        self.show()
        apply_win11_rounded_corners(self)
        if self._instance_guard is not None:
            self._instance_guard.register_window(int(self.winId()))

    def restore_and_focus(self) -> None:
        """Unhide from tray / unminimize and bring window cleanly to the foreground."""
        if self.isMinimized():
            self.showNormal()
        else:
            self.show()
        self.raise_()
        self.activateWindow()
        hwnd = int(self.winId())
        if self._instance_guard is not None:
            self._instance_guard.register_window(hwnd)
        force_bring_hwnd_to_front(hwnd)
        apply_win11_rounded_corners(self)

    def hideEvent(self, event) -> None:  # type: ignore[override]
        if hasattr(self, "_cursor_timer"):
            self._cursor_timer.stop()
        super().hideEvent(event)

    def showEvent(self, event) -> None:  # type: ignore[override]
        apply_win11_rounded_corners(self)
        if self._instance_guard is not None:
            self._instance_guard.register_window(int(self.winId()))
        if hasattr(self, "_cursor_timer") and not self._cursor_timer.isActive():
            self._cursor_timer.start()
        super().showEvent(event)

    # ==================================================================
    # Hotkeys
    # ==================================================================

    def _connect_hotkeys(self) -> None:
        self._hotkey_mgr.signals.start_triggered.connect(self._hotkey_start)
        self._hotkey_mgr.signals.stop_triggered.connect(self._hotkey_stop)

    def _start_hotkeys(self) -> None:
        ok = self._hotkey_mgr.start()
        if not ok:
            is_wayland = (
                sys.platform.startswith("linux")
                and bool(os.environ.get("WAYLAND_DISPLAY"))
            )
            if is_wayland:
                QTimer.singleShot(500, self._warn_wayland_hotkeys)

    def _warn_wayland_hotkeys(self) -> None:
        QMessageBox.warning(
            self,
            tr("Global hotkeys unavailable"),
            tr(
                "Global hotkeys require elevated privileges on Wayland.\n"
                "The app will work normally but Start/Stop hotkeys won't fire globally.\n"
                "Tip: launch with 'sudo' or switch to an X11 session."
            ),
        )

    def _hotkey_start(self) -> None:
        """Trigger Start on whichever clicking tab is currently active."""
        idx = self._stack.currentIndex()
        if idx == 0:
            self._tab_basic.start_clicking()
        elif idx == 1:
            self._tab_macro.start_macro()

    def _hotkey_stop(self) -> None:
        """Emergency kill-switch: stop active clicking/macro on ALL tabs."""
        self._tab_basic.stop_clicking()
        self._tab_macro.stop_macro()

    def _on_hotkeys_changed(self, start_key: str, stop_key: str) -> None:
        self._hotkey_mgr.update(start_key, stop_key)
        self._tab_basic.set_hotkey_labels(start_key, stop_key)
        self._tab_macro.set_hotkey_labels(start_key, stop_key)

    # ==================================================================
    # Auto-Updates (Velopack + GitHub Releases fallback)
    # ==================================================================

    def _check_for_updates(self, silent: bool = True) -> None:
        if self._shutdown_done:
            return
        if self._update_check_worker and self._update_check_worker.isRunning():
            return

        if not silent:
            self._tab_settings.set_update_status(
                tr("Checking for updates..."), busy=True
            )

        worker = UpdateCheckWorker(silent=silent)
        worker.update_available.connect(self._on_update_available)
        worker.up_to_date.connect(lambda: self._on_up_to_date(silent))
        worker.failed.connect(self._on_update_failed)
        worker.finished.connect(self._clear_update_check_worker)
        self._update_check_worker = worker
        worker.start()

    def _clear_update_check_worker(self) -> None:
        if self._update_check_worker is not None:
            self._update_check_worker.deleteLater()
            self._update_check_worker = None

    def _clear_update_apply_worker(self) -> None:
        if self._update_apply_worker is not None:
            self._update_apply_worker.deleteLater()
            self._update_apply_worker = None

    def _on_up_to_date(self, silent: bool) -> None:
        self._tab_settings.set_update_status(
            tr("You are up to date (v{v}).", v=APP_VERSION), busy=False
        )
        if not silent:
            QMessageBox.information(
                self,
                tr("Updates"),
                tr("You are up to date (v{v}).", v=APP_VERSION),
            )

    def _on_update_failed(self, err: str) -> None:
        msg = tr("Update check failed: {err}", err=err)
        self._tab_settings.set_update_status(msg, busy=False)

    def _on_update_available(
        self, version: str, payload: Any, is_velopack: bool
    ) -> None:
        self._tab_settings.set_update_status(f"v{version}", busy=False)

        if is_velopack:
            reply = QMessageBox.question(
                self,
                tr("Update Available"),
                tr(
                    "Version {v} is available. Download, install, and restart now?",
                    v=version,
                ),
            )
            if reply == QMessageBox.StandardButton.Yes:
                manager, update_info = payload
                self._tab_settings.set_update_status(
                    tr("Downloading update..."), busy=True
                )
                self._lbl_app_status.setText(tr("Downloading update..."))
                self._hotkey_stop()
                apply_worker = UpdateApplyWorker(manager, update_info)
                apply_worker.failed.connect(self._on_update_failed)
                apply_worker.finished.connect(self._clear_update_apply_worker)
                self._update_apply_worker = apply_worker
                apply_worker.start()
        else:
            reply = QMessageBox.question(
                self,
                tr("Update Available"),
                tr(
                    "Version {v} is available on GitHub Releases. Open download page?",
                    v=version,
                ),
            )
            if reply == QMessageBox.StandardButton.Yes:
                QDesktopServices.openUrl(QUrl(str(payload)))

    # ==================================================================
    # Theme & Language
    # ==================================================================

    def _on_theme_changed(self, dark: bool) -> None:
        self._dark_mode = dark
        apply_theme(self._app, dark, rtl=(self._lang == "ar"))

    def _on_language_changed(self, lang: str) -> None:
        self._lang = lang
        set_lang(lang)
        direction = get_layout_direction()
        self._app.setLayoutDirection(direction)
        apply_theme(self._app, self._dark_mode, rtl=(lang == "ar"))
        self._retranslate_all()
        self._app.update_tray_labels(tr("Restore"), tr("Quit"))

    def _retranslate_all(self) -> None:
        self.setWindowTitle(
            f"{tr('SenClicker')} — {tr('Advanced Auto Clicker')}"
        )
        self._title_bar.retranslate()
        self._btn_pin.setText("📌 " + tr("Always on Top"))
        self._lbl_app_status.setText(
            f"{tr('SenClicker')} v{APP_VERSION} — {tr('Ready')}"
        )
        self._tab_basic.retranslate()
        self._tab_macro.retranslate()
        self._tab_settings.retranslate()

    # ==================================================================
    # Close → tray & Clean Shutdown
    # ==================================================================

    def shutdown(self) -> None:
        """Stop all background threads, timers, and keyboard hooks cleanly."""
        if self._shutdown_done:
            return
        self._shutdown_done = True

        if hasattr(self, "_cursor_timer"):
            self._cursor_timer.stop()

        self._hotkey_mgr.stop()
        self._tab_basic.shutdown()
        self._tab_macro.shutdown()

        for worker in (self._update_check_worker, self._update_apply_worker):
            if worker is not None and worker.isRunning():
                worker.wait(1500)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        """Hide to tray if available; otherwise shut down cleanly."""
        tray = getattr(self._app, "_tray", None)
        if tray is None or not tray.isVisible():
            self.shutdown()
            event.accept()
            return

        event.ignore()
        self.hide()
        if not self._tray_notified and tray.supportsMessages():
            self._tray_notified = True
            tray.showMessage(
                APP_NAME,
                tr("SenClicker is still running in the background."),
                self._app.icon,
                3000,
            )
