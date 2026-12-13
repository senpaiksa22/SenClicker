"""
hotkey_manager.py — Cross-platform global hotkey listener.

Architecture:
  A dedicated _ListenerThread (QThread) polls two thread-safe threading.Events
  set by the `keyboard` OS hook callback. Emitting PyQt6 signals from QThread.run()
  guarantees reliable queued delivery to the main GUI thread.
  The registered hook handle is unhooked cleanly in a `finally` block on stop.
"""
from __future__ import annotations

import threading
import time
from typing import Optional

from PyQt6.QtCore import QThread, QObject, pyqtSignal


class HotkeySignals(QObject):
    """Stable signals object owned by HotkeyManager (survives hotkey updates)."""
    start_triggered = pyqtSignal()
    stop_triggered  = pyqtSignal()


class _ListenerThread(QThread):
    """Runs the keyboard listener polling loop inside a Qt-managed thread."""

    def __init__(
        self,
        start_key: str,
        stop_key:  str,
        signals:   HotkeySignals,
    ) -> None:
        super().__init__()
        self._start_key = start_key.lower()
        self._stop_key  = stop_key.lower()
        self._signals   = signals
        self._running   = False
        self._ev_start  = threading.Event()
        self._ev_stop   = threading.Event()

    def run(self) -> None:
        hook = None
        try:
            import keyboard  # type: ignore

            def _on_key(event) -> None:
                raw_name = getattr(event, "name", None)
                if not raw_name:
                    return
                name = str(raw_name).lower()
                if name == self._start_key:
                    self._ev_start.set()
                elif name == self._stop_key:
                    self._ev_stop.set()

            hook = keyboard.on_press(_on_key, suppress=False)
            self._running = True

            while self._running:
                if self._ev_start.is_set():
                    self._ev_start.clear()
                    self._signals.start_triggered.emit()
                if self._ev_stop.is_set():
                    self._ev_stop.clear()
                    self._signals.stop_triggered.emit()
                time.sleep(0.02)          # 50 Hz — imperceptible latency
        except Exception:
            self._running = False
        finally:
            if hook is not None:
                try:
                    import keyboard  # type: ignore
                    keyboard.unhook(hook)
                except Exception:
                    pass

    def request_stop(self) -> None:
        self._running = False


class HotkeyManager:
    """
    Manages two customisable global hotkeys (default F5 / F6).
    MainWindow connects to `manager.signals.start_triggered` / `stop_triggered`.
    """

    def __init__(self) -> None:
        self.signals    = HotkeySignals()   # stable — never replaced
        self._start_key = "f5"
        self._stop_key  = "f6"
        self._thread: Optional[_ListenerThread] = None
        self._available = self._check_available()

    @staticmethod
    def _check_available() -> bool:
        try:
            import keyboard  # noqa: F401
            return True
        except ImportError:
            return False

    def start(self) -> bool:
        """Register hotkeys and start listening. Returns False if unavailable."""
        if not self._available:
            return False
        if self._thread and self._thread.isRunning():
            return True
        self._thread = _ListenerThread(self._start_key, self._stop_key, self.signals)
        self._thread.start()
        return True

    def stop(self) -> None:
        """Deactivate hotkeys and wait cleanly for the listener thread to stop."""
        if self._thread is not None:
            if self._thread.isRunning():
                self._thread.request_stop()
                self._thread.wait(1000)
            self._thread.deleteLater()
            self._thread = None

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

    @property
    def is_available(self) -> bool:
        return self._available

    @property
    def start_key(self) -> str:
        return self._start_key

    @property
    def stop_key(self) -> str:
        return self._stop_key
