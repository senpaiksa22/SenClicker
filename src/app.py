"""
app.py — QApplication subclass with system tray icon, Lavender Gloss icon
renderer / multi-size .ico exporter, and clean shutdown.

Features:
  - Loads bundled `icon.ico` (works from source, PyInstaller --onedir/--onefile,
    and Velopack installs), falling back to the matching multi-size programmatic
    Lavender Gloss renderer.
  - `export_icon_ico(path)` writes a crisp 7-resolution (16..256px) transparent
    Windows .ico using PyQt6 alone (zero extra dependencies).
  - System tray menu with "Restore" and "Quit".
  - Cleanly shuts down active threads/hotkeys before exiting to prevent Qt crashes.
"""
from __future__ import annotations

import os
import struct
import sys
from typing import Optional

from PyQt6.QtCore import Qt, QPointF, QRectF, QBuffer, QIODevice
from PyQt6.QtGui import (
    QGuiApplication, QIcon, QImage, QPixmap, QColor, QPainter,
    QPen, QBrush, QPolygonF, QPainterPath, QLinearGradient, QRadialGradient,
)
from PyQt6.QtWidgets import QApplication, QSystemTrayIcon, QMenu

from src import APP_NAME, APP_VERSION

ICON_SIZES = (16, 24, 32, 48, 64, 128, 256)


def _find_icon_path() -> Optional[str]:
    """Locate icon.ico across PyInstaller frozen bundles and source runs."""
    candidates: list[str] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(os.path.join(meipass, "icon.ico"))
    if getattr(sys, "frozen", False):
        candidates.append(os.path.join(os.path.dirname(sys.executable), "icon.ico"))
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates.append(os.path.join(project_root, "icon.ico"))

    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def _render_icon_image(size: int = 256) -> QImage:
    """
    Render SenClicker's 'Lavender Gloss' icon (Catppuccin Mocha palette)
    into a transparent ARGB32 QImage at any resolution.
    """
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)

    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)
    p.scale(size / 256.0, size / 256.0)

    # Rounded squircle base path
    squircle = QPainterPath()
    squircle.addRoundedRect(QRectF(14.0, 14.0, 228.0, 228.0), 54.0, 54.0)

    bg_grad = QLinearGradient(14.0, 14.0, 242.0, 242.0)
    bg_grad.setColorAt(0.0,  QColor("#dfc3ff"))
    bg_grad.setColorAt(0.48, QColor("#cba6f7"))
    bg_grad.setColorAt(1.0,  QColor("#8b5cf6"))
    p.fillPath(squircle, QBrush(bg_grad))

    # Inner clipped layers (glass sheen + click ripples)
    p.save()
    p.setClipPath(squircle)

    # Top ClipGrab-style curved glass reflection
    gloss_grad = QLinearGradient(128.0, -74.0, 128.0, 110.0)
    gloss_grad.setColorAt(0.0, QColor(255, 255, 255, 118))
    gloss_grad.setColorAt(1.0, QColor(255, 255, 255, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(gloss_grad))
    p.drawEllipse(QPointF(128.0, 18.0), 145.0, 92.0)

    # Soft luminous click aura
    glow_grad = QRadialGradient(114.0, 96.0, 70.0)
    glow_grad.setColorAt(0.0,  QColor(255, 255, 255, 204))
    glow_grad.setColorAt(0.55, QColor(166, 227, 161, 90))
    glow_grad.setColorAt(1.0,  QColor(203, 166, 247, 0))
    p.setBrush(QBrush(glow_grad))
    p.drawEllipse(QPointF(114.0, 96.0), 70.0, 70.0)

    # Outer translucent white ripple ring
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(255, 255, 255, 108), 5.0))
    p.drawEllipse(QPointF(114.0, 96.0), 54.0, 54.0)

    # Coral-pink (#f38ba8) active click ripple ring
    p.setPen(QPen(QColor(243, 139, 168, 242), 6.5))
    p.drawEllipse(QPointF(114.0, 96.0), 35.0, 35.0)

    # Mint-green (#a6e3a1) click core dot
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(QColor(166, 227, 161, 236)))
    p.drawEllipse(QPointF(114.0, 96.0), 16.0, 16.0)
    p.restore()

    # Crisp glass inner rim
    rim_path = QPainterPath()
    rim_path.addRoundedRect(QRectF(15.5, 15.5, 225.0, 225.0), 52.5, 52.5)
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(QColor(255, 255, 255, 115), 3.0))
    p.drawPath(rim_path)

    # Cursor geometry
    cursor_poly = QPolygonF([
        QPointF(118.0,  99.0),
        QPointF(118.0, 190.0),
        QPointF(139.0, 167.0),
        QPointF(157.0, 205.0),
        QPointF(173.0, 197.0),
        QPointF(155.0, 159.0),
        QPointF(184.0, 159.0),
    ])

    # Soft multi-pass drop shadow behind cursor
    p.setPen(Qt.PenStyle.NoPen)
    for dy, alpha in ((10.0, 24), (7.0, 36), (4.5, 48)):
        p.save()
        p.translate(0.0, dy)
        p.setBrush(QBrush(QColor(17, 17, 27, alpha)))
        p.drawPolygon(cursor_poly)
        p.restore()

    # Deep Mocha glossy cursor arrow with light rim (#cdd6f4)
    cur_grad = QLinearGradient(118.0, 99.0, 184.0, 205.0)
    cur_grad.setColorAt(0.0,  QColor("#313244"))
    cur_grad.setColorAt(0.55, QColor("#1e1e2e"))
    cur_grad.setColorAt(1.0,  QColor("#11111b"))
    cur_pen = QPen(
        QColor("#cdd6f4"), 4.0,
        Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin,
    )
    p.setPen(cur_pen)
    p.setBrush(QBrush(cur_grad))
    p.drawPolygon(cursor_poly)

    p.end()
    return img


def _make_icon() -> QIcon:
    """Build a multi-resolution QIcon for window, taskbar, and tray."""
    icon = QIcon()
    for sz in ICON_SIZES:
        icon.addPixmap(QPixmap.fromImage(_render_icon_image(sz)))
    return icon


def export_icon_ico(output_path: str = "icon.ico") -> str:
    """
    Generate a crisp multi-resolution (16..256px) transparent Windows `.ico`
    file using PyQt6 PNG frames (no Pillow/Cairo required).
    """
    _ = QGuiApplication.instance() or QGuiApplication([])

    frames: list[tuple[int, bytes]] = []
    for sz in ICON_SIZES:
        img = _render_icon_image(sz)
        buf = QBuffer()
        buf.open(QIODevice.OpenModeFlag.WriteOnly)
        img.save(buf, "PNG")
        frames.append((sz, bytes(buf.data())))
        buf.close()

    # Standard Windows ICO container with embedded PNG frames
    header = struct.pack("<HHH", 0, 1, len(frames))
    offset = 6 + 16 * len(frames)
    entries = bytearray()
    payload = bytearray()

    for sz, data in frames:
        dim = 0 if sz >= 256 else sz
        entries += struct.pack(
            "<BBBBHHII", dim, dim, 0, 0, 1, 32, len(data), offset
        )
        payload += data
        offset += len(data)

    with open(output_path, "wb") as f:
        f.write(header + entries + payload)

    return os.path.abspath(output_path)


def _load_app_icon() -> QIcon:
    icon_path = _find_icon_path()
    if icon_path:
        icon = QIcon(icon_path)
        if not icon.isNull():
            return icon
    return _make_icon()


class SenClickerApp(QApplication):
    """
    Subclasses QApplication to own the system tray and global icon.
    The MainWindow reference is stored here so the tray menu can restore/quit cleanly.
    """

    def __init__(self, argv: list[str]) -> None:
        super().__init__(argv)
        self.setApplicationName(APP_NAME)
        self.setApplicationVersion(APP_VERSION)
        self.setQuitOnLastWindowClosed(False)   # keep running in tray

        self._icon = _load_app_icon()
        self.setWindowIcon(self._icon)

        self._tray: Optional[QSystemTrayIcon] = None
        self._tray_menu: Optional[QMenu] = None
        self._main_window = None

    # ------------------------------------------------------------------

    def setup_tray(self, main_window) -> None:
        """Call after MainWindow is created."""
        self._main_window = main_window

        if not QSystemTrayIcon.isSystemTrayAvailable():
            self.setQuitOnLastWindowClosed(True)
            return

        self._tray = QSystemTrayIcon(self._icon, self)

        self._tray_menu = QMenu()
        act_restore = self._tray_menu.addAction("Restore")
        act_restore.triggered.connect(self._restore)
        self._tray_menu.addSeparator()
        act_quit = self._tray_menu.addAction("Quit")
        act_quit.triggered.connect(self._quit)

        self._tray.setContextMenu(self._tray_menu)
        self._tray.setToolTip(APP_NAME)
        self._tray.activated.connect(self._tray_activated)
        self._tray.show()

    def update_tray_labels(self, restore_text: str, quit_text: str) -> None:
        """Update tray menu labels after a language change."""
        if self._tray_menu is None:
            return
        actions = self._tray_menu.actions()
        if len(actions) >= 1:
            actions[0].setText(restore_text)
        if len(actions) >= 3:
            actions[2].setText(quit_text)

    # ------------------------------------------------------------------

    def _restore(self) -> None:
        if self._main_window:
            self._main_window.restore_and_focus()

    def cleanup_tray(self) -> None:
        """Remove System Tray icon cleanly so no ghost icon remains after exit."""
        if self._tray is not None:
            try:
                self._tray.hide()
                self._tray.setIcon(QIcon())
                self._tray.deleteLater()
            except Exception:
                pass
            self._tray = None
            try:
                self.processEvents()
            except Exception:
                pass

    def _quit(self) -> None:
        if self._main_window is not None:
            self._main_window.shutdown()
        self.cleanup_tray()
        self.quit()

    def _tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._restore()

    @property
    def icon(self) -> QIcon:
        return self._icon
