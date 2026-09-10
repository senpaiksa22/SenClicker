"""
coord_picker.py — Transparent full-screen overlay that captures a single
mouse click and returns the screen coordinates (x, y).

Works on Windows and Linux (X11 and Wayland via Qt's global cursor query).
"""
from __future__ import annotations

from typing import Optional, Tuple

from PyQt6.QtCore import Qt, QPoint
from PyQt6.QtGui import QColor, QPainter, QFont, QCursor
from PyQt6.QtWidgets import QWidget, QApplication


class CoordPickerOverlay(QWidget):
    """
    Full-screen semi-transparent overlay.
    - Shows crosshair cursor and instruction text.
    - On left-click → stores (x, y) and closes.
    - On Escape → closes with result = None.
    """

    def __init__(self) -> None:
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool,
        )
        self._result: Optional[Tuple[int, int]] = None

        # Cover all screens
        combined = QApplication.primaryScreen().virtualGeometry()
        for screen in QApplication.screens():
            combined = combined.united(screen.geometry())
        self.setGeometry(combined)

        self.setWindowOpacity(0.35)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(True)
        self._hover: QPoint = QPoint(0, 0)

    # ------------------------------------------------------------------
    def paintEvent(self, event) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Dark overlay
        p.fillRect(self.rect(), QColor(0, 0, 0, 90))

        # Cross-hair lines at current cursor position
        pen_color = QColor(255, 100, 100, 200)
        p.setPen(pen_color)
        cx, cy = self._hover.x(), self._hover.y()
        p.drawLine(cx, 0, cx, self.height())
        p.drawLine(0, cy, self.width(), cy)

        # Instruction text
        font = QFont("Segoe UI", 16, QFont.Weight.Bold)
        p.setFont(font)
        p.setPen(QColor(255, 255, 255, 220))
        text = "Click anywhere to pick coordinates  |  Esc to cancel"
        rect = self.rect().adjusted(0, 40, 0, 0)
        p.drawText(rect, Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop, text)

        # Coordinates bubble
        coord_text = f"  X: {cx}   Y: {cy}  "
        font2 = QFont("Consolas", 13, QFont.Weight.Bold)
        p.setFont(font2)
        fm = p.fontMetrics()
        bw = fm.horizontalAdvance(coord_text) + 16
        bh = fm.height() + 10
        bx = cx + 16
        by = cy - bh - 8
        if bx + bw > self.width():
            bx = cx - bw - 16
        if by < 0:
            by = cy + 16
        p.setBrush(QColor(30, 30, 50, 210))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(bx, by, bw, bh, 6, 6)
        p.setPen(QColor(200, 255, 200, 240))
        p.drawText(bx, by, bw, bh, Qt.AlignmentFlag.AlignCenter, coord_text)

        p.end()

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        self._hover = event.pos()
        self.update()

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            # Map widget-local coords to global screen coords
            global_pos = event.globalPosition().toPoint()
            self._result = (global_pos.x(), global_pos.y())
            self.close()

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        if event.key() == Qt.Key.Key_Escape:
            self._result = None
            self.close()

    @property
    def result(self) -> Optional[Tuple[int, int]]:
        return self._result


def pick_coordinate() -> Optional[Tuple[int, int]]:
    """
    Show the overlay and block until the user clicks or presses Escape.
    Returns (x, y) on success, None on cancel.
    """
    overlay = CoordPickerOverlay()
    overlay.showFullScreen()
    overlay.activateWindow()
    overlay.raise_()

    # Spin the event loop until the overlay closes
    loop = __import__("PyQt6.QtCore", fromlist=["QEventLoop"]).QEventLoop()
    overlay.destroyed.connect(loop.quit)
    loop.exec()

    return overlay.result
