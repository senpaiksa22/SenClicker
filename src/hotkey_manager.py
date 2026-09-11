"""
hotkey_manager.py — Cross-platform global hotkey listener.  (FIXED)

Root cause of the original bug:
  The keyboard library calls its hotkey callbacks from its own internal OS
  thread.  Emitting a PyQt6 signal directly from that thread was unreliable
  because Qt could not queue it correctly.

Fix:
  A dedicated _ListenerThread (QThread) runs a polling loop.  The keyboard
  library's callback sets a plain threading.Event.  The QThread polls those
  events and emits Qt signals from *within its own run() method*, which is a
  proper Qt-managed thread.  PyQt6 automatically delivers those signals as
  queued connections to the main thread's event loop.
"""
from __future__ import annotations

import threading
import time
from typing import Optional

from PyQt6.QtCore import QThread, QObject, pyqtSignal


# ── Stable signals object ──────────────────────────────────────────────────
# Created once in HotkeyManager.__init__ and never replaced.
# MainWindow connects to this object's signals; connections survive hotkey updates.

class HotkeySignals(QObject):
    start_triggered = pyqtSignal()
    stop_triggered  = pyqtSignal()


# ── Background listener thread ─────────────────────────────────────────────

class _ListenerThread(QThread):
    """
    Runs the keyboard listener loop.
    • The keyboard library callback only sets threading.Events (thread-safe).
    • This QThread's run() polls the events and emits signals.
      Signals emitted from run() are in the QThread's worker thread →
      auto-queued by PyQt6 to the main thread's event loop.  ✅
    """

    def __init__(
        self,
        start_key: str,
        stop_key:  str,
        signals:   HotkeySignals,
    ) -> None:
        super().__init__()
        self._start_key  = start_key.lower()
        self._stop_key   = stop_key.lower()
        self._signals    = signals
        self._running    = False
        self._ev_start   = threading.Event()
        self._ev_stop    = threading.Event()

    # ------------------------------------------------------------------
    def run(self) -> None:
        try:
            import keyboard  # type: ignore

            def _on_key(event) -> None:
                name = getattr(event, "name", "").lower()
                if name == self._start_key:
                    self._ev_start.set()
                elif name == self._stop_key:
                    self._ev_stop.set()

            keyboard.on_press(_on_key, suppress=False)
            self._running = True

            # Polling loop — signals are emitted from this Qt-managed thread
            while self._running:
                if self._ev_start.is_set():
                    self._ev_start.clear()
                    self._signals.start_triggered.emit()
                if self._ev_stop.is_set():
                    self._ev_stop.clear()
                    self._signals.stop_triggered.emit()
                time.sleep(0.02)          # 50 Hz — imperceptible latency

            keyboard.unhook_all()
        except Exception:
            self._running = False

    def request_stop(self) -> None:
        self._running = False


# ── Public manager ─────────────────────────────────────────────────────────

class HotkeyManager:
    """
    Manages two customisable global hotkeys (default F5 / F6).
    MainWindow connects to `manager.signals.start_triggered` etc.
    """

    def __init__(self) -> None:
        self.signals     = HotkeySignals()   # stable — never replaced
        self._start_key  = "f5"
        self._stop_key   = "f6"
        self._thread: Optional[_ListenerThread] = None
        self._available  = self._check_available()

    # ------------------------------------------------------------------
    @staticmethod
    def _check_available() -> bool:
        try:
            import keyboard  # noqa: F401
            return True
        except ImportError:
            return False

    # ------------------------------------------------------------------
    def start(self) -> bool:
        """Register hotkeys and start listening.  Returns False if unavailable."""
        if not self._available:
            return False
        if self._thread and self._thread.isRunning():
            return True          # already running — no-op
        self._thread = _ListenerThread(self._start_key, self._stop_key, self.signals)
        self._thread.start()
        return True

    def stop(self) -> None:
        """Deactivate hotkeys."""
        if self._thread and self._thread.isRunning():
            self._thread.request_stop()
            self._thread.wait(800)

    def update(self, start_key: str, stop_key: str) -> None:
        """Hot-swap hotkeys — stops the listener and restarts with new keys."""
        self._start_key = start_key.lower()
        self._stop_key  = stop_key.lower()
        self.stop()
        if self._available:
            self._thread = _ListenerThread(
                self._start_key, self._stop_key, self.signals
            )
            self._thread.start()

    # ------------------------------------------------------------------
    @property
    def is_available(self) -> bool:
        return self._available

    @property
    def start_key(self) -> str:
        return self._start_key

    @property
    def stop_key(self) -> str:
        return self._stop_key
