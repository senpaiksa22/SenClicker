"""
app.py — QApplication subclass with system tray icon.

The tray icon has:
  - "Restore" action (shows the window)
  - "Quit" action    (exits the process)

Setting setQuitOnLastWindowClosed(False) ensures closing the window
only hides it (minimizes to tray).

The app icon is generated programmatically — no external asset file needed.
"""
from __future__ import annotations

import sys
from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QPixmap, QColor, QPainter, QFont, QPen, QBrush
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu


def _make_icon(size: int = 64) -> QIcon:
    """
    Draw a simple click-cursor icon programmatically.
    Returns a QIcon that works as both window and tray icon.
    """
    px = QPixmap(size, size)
    px.fill(Qt.GlobalColor.transparent)

    p = QPainter(px)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Background circle
    p.setBrush(QBrush(QColor("#cba6f7")))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawEllipse(2, 2, size - 4, size - 4)

    # Mouse cursor arrow (simplified)
    p.setBrush(QBrush(QColor("#1e1e2e")))
    p.setPen(Qt.PenStyle.NoPen)
    scale = size / 64
    points_x = [int(v * scale) for v in [14, 14, 22, 26, 32, 36, 28, 30, 22]]
    points_y = [int(v * scale) for v in [10, 44, 36, 44, 44, 38, 30, 20, 14]]

    from PyQt6.QtGui import QPolygon
    from PyQt6.QtCore import QPoint
    poly = QPolygon([QPoint(x, y) for x, y in zip(points_x, points_y)])
    p.drawPolygon(poly)

    # Click ripple circles
    pen = QPen(QColor("#f38ba8"), int(2 * scale))
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    cx, cy, r = int(38 * scale), int(38 * scale), int(10 * scale)
    p.drawEllipse(cx - r, cy - r, r * 2, r * 2)
    r2 = int(16 * scale)
    pen2 = QPen(QColor("#f38ba8"), int(scale))
    p.setPen(pen2)
    p.drawEllipse(cx - r2, cy - r2, r2 * 2, r2 * 2)

    p.end()
    return QIcon(px)


class SenClickerApp(QApplication):
    """
    Subclasses QApplication to own the system tray and global icon.
    The MainWindow reference is stored here so the tray menu can show/hide it.
    """

    def __init__(self, argv: list[str]) -> None:
        super().__init__(argv)
        self.setApplicationName("SenClicker")
        self.setApplicationVersion("1.0.0")
        self.setQuitOnLastWindowClosed(False)   # keep running in tray

        self._icon = _make_icon(64)
        self.setWindowIcon(self._icon)

        self._tray: Optional[QSystemTrayIcon] = None
        self._main_window = None

    # ------------------------------------------------------------------

    def setup_tray(self, main_window) -> None:
        """Call after MainWindow is created."""
        self._main_window = main_window

        if not QSystemTrayIcon.isSystemTrayAvailable():
            return

        self._tray = QSystemTrayIcon(self._icon, self)

        menu = QMenu()
        act_restore = menu.addAction("Restore")
        act_restore.triggered.connect(self._restore)
        menu.addSeparator()
        act_quit = menu.addAction("Quit")
        act_quit.triggered.connect(self._quit)

        self._tray.setContextMenu(menu)
        self._tray.setToolTip("SenClicker")
        self._tray.activated.connect(self._tray_activated)
        self._tray.show()

    def update_tray_labels(self, restore_text: str, quit_text: str) -> None:
        """Update tray menu labels after a language change."""
        if self._tray is None:
            return
        menu = self._tray.contextMenu()
        if menu is None:
            return
        actions = menu.actions()
        if len(actions) >= 1:
            actions[0].setText(restore_text)
        if len(actions) >= 3:
            actions[2].setText(quit_text)

    # ------------------------------------------------------------------

    def _restore(self) -> None:
        if self._main_window:
            self._main_window.showNormal()
            self._main_window.activateWindow()
            self._main_window.raise_()

    def _quit(self) -> None:
        if self._tray:
            self._tray.hide()
        self.quit()

    def _tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._restore()

    @property
    def icon(self) -> QIcon:
        return self._icon
