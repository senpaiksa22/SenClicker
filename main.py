"""
main.py — SenClicker entry point.

Usage:
    python main.py

To compile to a standalone binary, see build_windows.bat / build_linux.sh.
"""
from __future__ import annotations

import sys
import os

# ── Make sure the project root is on the path ──────────────────────────
# (needed when running as a script rather than a package)
_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

# ── High-DPI support (must be before QApplication) ─────────────────────
os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication

from src.app         import SenClickerApp
from src.themes      import apply_theme
from src.main_window import MainWindow


def main() -> int:
    app = SenClickerApp(sys.argv)

    # Apply dark theme on startup (default)
    apply_theme(app, dark=True)

    win = MainWindow(app)
    app.setup_tray(win)

    win.show()
    win.activateWindow()

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
