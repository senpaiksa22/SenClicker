"""
main.py — SenClicker entry point.

Usage:
    python main.py

Packaging:
    - Windows Dark Mode 11-Language Installer: build_installer.bat
    - Velopack auto-updating release:          build_velopack.bat
    - Standalone portable executable:          build_windows.bat / build_linux.sh
"""
from __future__ import annotations

import os
import sys

# ── Make sure the project root is on sys.path ──────────────────────────
_ROOT = os.path.dirname(os.path.abspath(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

# ── Velopack MUST run before any GUI / application initialization ──────
from src.updater import bootstrap_velopack
bootstrap_velopack()

# ── Single-Instance lock MUST run BEFORE QApplication / Window / Tray ──
from src.single_instance import SingleInstanceGuard

# ── High-DPI support (must be before QApplication) ─────────────────────
os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")

# ── Windows Taskbar AppUserModelID (shows SenClicker icon properly) ────
if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "SenClicker.AutoClicker.1"
        )
    except Exception:
        pass


def main() -> int:
    guard = SingleInstanceGuard()
    if not guard.acquire():
        # Primary instance was signaled to restore & focus — exit cleanly
        return 0

    from src.app         import SenClickerApp
    from src.themes      import apply_theme
    from src.main_window import MainWindow

    app = SenClickerApp(sys.argv)

    # Apply dark theme on startup (default — never saved to disk)
    apply_theme(app, dark=True)

    win = MainWindow(app, instance_guard=guard)
    app.setup_tray(win)
    guard.start_ipc_server(win.restore_and_focus, parent=win)

    def _on_exit() -> None:
        win.shutdown()
        app.cleanup_tray()
        guard.release()

    app.aboutToQuit.connect(_on_exit)

    win.show()
    guard.register_window(int(win.winId()))
    win.activateWindow()

    try:
        return app.exec()
    finally:
        _on_exit()


if __name__ == "__main__":
    sys.exit(main())
