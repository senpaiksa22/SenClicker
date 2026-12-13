"""
make_assets.py — Generates branded Catppuccin Mocha Dark Mode wizard images
(banner.bmp 328x628 and small.bmp 110x116) for Inno Setup 6 using PyQt6.
"""
from __future__ import annotations

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32":
    os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")

from PyQt6.QtCore import Qt, QPointF, QRectF
from PyQt6.QtGui import (
    QGuiApplication, QImage, QPainter, QColor, QLinearGradient,
    QRadialGradient, QFont, QBrush, QPen,
)

from src import APP_NAME, APP_VERSION
from src.app import _render_icon_image, export_icon_ico


def make_banner(path: str) -> None:
    """Create 328x628 (2x HiDPI) Catppuccin Mocha vertical wizard sidebar BMP."""
    w, h = 328, 628
    img = QImage(w, h, QImage.Format.Format_RGB32)

    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    # Smooth Catppuccin Mocha vertical gradient
    bg = QLinearGradient(0, 0, w, h)
    bg.setColorAt(0.0,  QColor("#232236"))
    bg.setColorAt(0.55, QColor("#181825"))
    bg.setColorAt(1.0,  QColor("#11111b"))
    p.fillRect(0, 0, w, h, QBrush(bg))

    # Subtle ambient lavender glow behind logo
    glow = QRadialGradient(w / 2, 210, 145)
    glow.setColorAt(0.0, QColor(203, 166, 247, 72))
    glow.setColorAt(0.6, QColor(137, 220, 235, 20))
    glow.setColorAt(1.0, QColor(24, 24, 37, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(glow))
    p.drawEllipse(QPointF(w / 2, 210), 145, 145)

    # Render crisp Lavender Gloss icon centered
    icon_img = _render_icon_image(164)
    p.drawImage(int((w - 164) / 2), 128, icon_img)

    # App title & version
    title_font = QFont("Segoe UI", 22, QFont.Weight.Bold)
    p.setFont(title_font)
    p.setPen(QColor("#cdd6f4"))
    p.drawText(QRectF(0, 316, w, 46), Qt.AlignmentFlag.AlignCenter, APP_NAME)

    sub_font = QFont("Segoe UI", 11)
    p.setFont(sub_font)
    p.setPen(QColor("#a6adc8"))
    p.drawText(QRectF(0, 364, w, 28), Qt.AlignmentFlag.AlignCenter, "Advanced Auto Clicker")

    # Accent divider bar (lavender -> mint)
    bar_grad = QLinearGradient(84, 412, w - 84, 412)
    bar_grad.setColorAt(0.0, QColor("#cba6f7"))
    bar_grad.setColorAt(1.0, QColor("#a6e3a1"))
    p.setBrush(QBrush(bar_grad))
    p.drawRoundedRect(QRectF(84, 410, w - 168, 4), 2, 2)

    # Version badge at bottom
    ver_font = QFont("Segoe UI", 10, QFont.Weight.DemiBold)
    p.setFont(ver_font)
    p.setPen(QColor("#89dceb"))
    p.drawText(QRectF(0, h - 58, w, 28), Qt.AlignmentFlag.AlignCenter, f"v{APP_VERSION}")

    p.end()
    img.save(path, "BMP")


def make_small(path: str) -> None:
    """Create 110x116 (2x HiDPI) dark header corner icon BMP."""
    w, h = 110, 116
    img = QImage(w, h, QImage.Format.Format_RGB32)
    img.fill(QColor("#1e1e2e"))

    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

    icon_img = _render_icon_image(92)
    p.drawImage((w - 92) // 2, (h - 92) // 2, icon_img)
    p.end()
    img.save(path, "BMP")


def main() -> None:
    _ = QGuiApplication.instance() or QGuiApplication([])
    out_dir = os.path.dirname(os.path.abspath(__file__))
    export_icon_ico(os.path.join(ROOT, "icon.ico"))
    make_banner(os.path.join(out_dir, "banner.bmp"))
    make_small(os.path.join(out_dir, "small.bmp"))
    print("Installer assets generated cleanly.")


if __name__ == "__main__":
    main()
