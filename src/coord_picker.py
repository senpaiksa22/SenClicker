"""
coord_picker.py — Transparent multi-monitor overlay that returns a clicked (x, y).

Fixes:
  - Uses custom `_done` signal emitted before hide() so QEventLoop never deadlocks.
  - Uses overlay.show() with combined virtual desktop geometry instead of
    showFullScreen() so ALL connected monitors are covered.
  - Captures physical OS coordinates via GetCursorPos on Windows so coordinates
    match SetCursorPos / ScreenToClient 1:1 regardless of High-DPI scaling (125%/150%/200%).
  - Displays live physical/global coordinates in the hover bubble and supports
    right-click or Esc to cancel.
"""
from __future__ import annotations

import sys
from typing import Optional, Tuple

from PyQt6.QtCore import Qt, QPoint, QEventLoop, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QFont, QPen, QBrush, QCursor
from PyQt6.QtWidgets import QWidget, QApplication

from src.clicker_engine import _get_cursor_pos
from src.i18n import tr


def _current_pick_coords() -> Tuple[int, int]:
    """Return physical coordinates on Windows, global coordinates elsewhere."""
    if sys.platform == "win32":
        return _get_cursor_pos()
    gp = QCursor.pos()
    return gp.x(), gp.y()


class CoordPickerOverlay(QWidget):
    """
    Full-virtual-screen semi-transparent overlay.
    • Left-click  → stores physical (x, y), emits _done, hides.
    • Right-click / Escape → stores None, emits _done, hides.
    """

    _done = pyqtSignal()

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self._result: Optional[Tuple[int, int]] = None

        # Cover the full virtual desktop (all monitors)
        primary = QApplication.primaryScreen()
        combined = primary.virtualGeometry() if primary else self.geometry()
        for screen in QApplication.screens():
            combined = combined.united(screen.geometry())
        self.setGeometry(combined)

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowOpacity(0.42)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(True)
        self._hover = self.mapFromGlobal(QCursor.pos())
        self._global_coords = _current_pick_coords()

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------

    def paintEvent(self, event) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Dark semi-transparent background
        p.fillRect(self.rect(), QColor(0, 0, 0, 95))

        cx, cy = self._hover.x(), self._hover.y()
        gx, gy = self._global_coords

        # Cross-hair lines
        p.setPen(QPen(QColor(255, 80, 80, 210), 1))
        p.drawLine(cx, 0, cx, self.height())
        p.drawLine(0, cy, self.width(), cy)

        # Instruction banner centered on the primary screen
        banner_rect = self.rect()
        primary = QApplication.primaryScreen()
        if primary is not None:
            pg = primary.geometry()
            top_left = self.mapFromGlobal(pg.topLeft())
            banner_rect = pg.translated(top_left - pg.topLeft())

        banner_font = QFont("Segoe UI", 15, QFont.Weight.Bold)
        p.setFont(banner_font)
        p.setPen(QColor(255, 255, 255, 230))
        p.drawText(
            banner_rect.adjusted(0, 36, 0, 0),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
            tr("Click anywhere to capture coordinates  •  Esc to cancel"),
        )

        # Coordinate bubble showing actual physical/global coordinates
        coord_text = f"  X: {gx}   Y: {gy}  "
        bubble_font = QFont("Consolas", 13, QFont.Weight.Bold)
        p.setFont(bubble_font)
        fm = p.fontMetrics()
        bw = fm.horizontalAdvance(coord_text) + 20
        bh = fm.height() + 12
        bx = cx + 18
        by = cy - bh - 10
        if bx + bw > self.width():
            bx = cx - bw - 18
        if by < 0:
            by = cy + 18

        p.setBrush(QBrush(QColor(20, 20, 40, 230)))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(bx, by, bw, bh, 7, 7)

        p.setPen(QColor(180, 255, 180, 245))
        p.drawText(bx, by, bw, bh, Qt.AlignmentFlag.AlignCenter, coord_text)
        p.end()

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        self._hover = event.pos()
        self._global_coords = _current_pick_coords()
        self.update()

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            self._result = _current_pick_coords()
            self._done.emit()
            self.hide()
        elif event.button() == Qt.MouseButton.RightButton:
            self._result = None
            self._done.emit()
            self.hide()

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        if event.key() == Qt.Key.Key_Escape:
            self._result = None
            self._done.emit()
            self.hide()

    # ------------------------------------------------------------------
    @property
    def result(self) -> Optional[Tuple[int, int]]:
        return self._result


# ──────────────────────────────────────────────────────────────────────────────

def pick_coordinate() -> Optional[Tuple[int, int]]:
    """
    Show the multi-monitor overlay and block until the user clicks or cancels.
    Returns physical (x, y) on success, None on cancel.
    """
    loop    = QEventLoop()
    overlay = CoordPickerOverlay()

    overlay._done.connect(loop.quit)

    # Use show() instead of showFullScreen() so multi-monitor virtual geometry is preserved
    overlay.show()
    overlay.activateWindow()
    overlay.raise_()

    loop.exec()

    result = overlay.result
    overlay.deleteLater()
    return result
