"""
coord_picker.py — Transparent full-screen overlay that returns a clicked (x, y).  (FIXED)

Root cause of the original bug:
  overlay.destroyed was connected to loop.quit.  QWidget.close() only *hides*
  the widget — it does NOT destroy the C++ object.  "destroyed" therefore never
  fired while the nested QEventLoop was running, so loop.exec() blocked forever
  and pick_coordinate() never returned → X/Y spinboxes were never updated.

Fix:
  A custom `_done` signal is emitted inside mousePressEvent / keyPressEvent
  *before* close() is called.  The event loop is connected to that signal and
  quits reliably as soon as the user clicks or presses Escape.
"""
from __future__ import annotations

from typing import Optional, Tuple

from PyQt6.QtCore import Qt, QPoint, QEventLoop, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QFont, QPen, QBrush, QPolygon
from PyQt6.QtWidgets import QWidget, QApplication


class CoordPickerOverlay(QWidget):
    """
    Full-screen semi-transparent overlay.
    • Left-click → stores (x, y), emits _done, hides.
    • Escape      → stores None,   emits _done, hides.
    """

    # Custom signal: fired immediately when the user makes a choice.
    # Connected to the QEventLoop in pick_coordinate() so it quits promptly.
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
        combined = QApplication.primaryScreen().virtualGeometry()
        for screen in QApplication.screens():
            combined = combined.united(screen.geometry())
        self.setGeometry(combined)

        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowOpacity(0.38)
        self.setCursor(Qt.CursorShape.CrossCursor)
        self.setMouseTracking(True)
        self._hover = QPoint(0, 0)

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------

    def paintEvent(self, event) -> None:  # type: ignore[override]
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Dark semi-transparent background
        p.fillRect(self.rect(), QColor(0, 0, 0, 95))

        cx, cy = self._hover.x(), self._hover.y()

        # Cross-hair lines
        p.setPen(QPen(QColor(255, 80, 80, 210), 1))
        p.drawLine(cx, 0, cx, self.height())
        p.drawLine(0, cy, self.width(), cy)

        # Instruction banner
        banner_font = QFont("Segoe UI", 15, QFont.Weight.Bold)
        p.setFont(banner_font)
        p.setPen(QColor(255, 255, 255, 220))
        p.drawText(
            self.rect().adjusted(0, 36, 0, 0),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
            "Click anywhere to capture coordinates  •  Esc to cancel",
        )

        # Coordinate bubble
        coord_text = f"  X: {cx}   Y: {cy}  "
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

        p.setBrush(QBrush(QColor(20, 20, 40, 220)))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(bx, by, bw, bh, 7, 7)

        p.setPen(QColor(180, 255, 180, 240))
        p.drawText(bx, by, bw, bh, Qt.AlignmentFlag.AlignCenter, coord_text)
        p.end()

    # ------------------------------------------------------------------
    # Events
    # ------------------------------------------------------------------

    def mouseMoveEvent(self, event) -> None:  # type: ignore[override]
        self._hover = event.pos()
        self.update()

    def mousePressEvent(self, event) -> None:  # type: ignore[override]
        if event.button() == Qt.MouseButton.LeftButton:
            gp = event.globalPosition().toPoint()
            self._result = (gp.x(), gp.y())
            # ⚠️  Emit BEFORE close() — the loop listener catches it here
            self._done.emit()
            self.hide()

    def keyPressEvent(self, event) -> None:  # type: ignore[override]
        if event.key() == Qt.Key.Key_Escape:
            self._result = None
            self._done.emit()   # ⚠️  Emit BEFORE close()
            self.hide()

    # ------------------------------------------------------------------
    @property
    def result(self) -> Optional[Tuple[int, int]]:
        return self._result


# ──────────────────────────────────────────────────────────────────────────────

def pick_coordinate() -> Optional[Tuple[int, int]]:
    """
    Show the overlay and block the caller until the user clicks or Escapes.
    Returns (x, y) on success, None on cancel.

    The fix: we connect the overlay's custom `_done` signal to loop.quit()
    BEFORE showing the window.  When the user clicks, _done is emitted inside
    mousePressEvent (before hide()), loop.exec() returns, and we read
    overlay.result while the Python object is still alive.
    """
    loop    = QEventLoop()
    overlay = CoordPickerOverlay()

    # Connect done signal → quit loop  (must be done before exec)
    overlay._done.connect(loop.quit)

    overlay.showFullScreen()
    overlay.activateWindow()
    overlay.raise_()

    loop.exec()          # Blocks until _done is emitted

    result = overlay.result
    overlay.deleteLater()   # Schedule clean-up (safe)
    return result
