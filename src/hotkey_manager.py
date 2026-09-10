"""
hotkey_manager.py — Cross-platform global hotkey listener.

Uses the `keyboard` library which works on:
  - Windows: kernel-level hooks (no root needed)
  - Linux/X11: /dev/input access (may need root on some distros)
  - Linux/Wayland: needs root; graceful fallback warning is shown

Emits Qt signals so the main thread can safely call UI methods.
"""
from __future__ import annotations

import threading
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal


class HotkeySignals(QObject):
    """Thin QObject wrapper so we can emit from a non-Qt thread."""
    start_triggered = pyqtSignal()
    stop_triggered  = pyqtSignal()


class HotkeyManager:
    """
    Manages two global hotkeys: start and stop.

    Default keys: F5 (start), F6 (stop).
    Call `update(start_key, stop_key)` to change them at runtime.
    """

    def __init__(self) -> None:
        self.signals = HotkeySignals()
        self._start_key: str = "f5"
        self._stop_key:  str = "f6"
        self._available: bool = False
        self._keyboard = None
        self._lock = threading.Lock()

        self._try_import()

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _try_import(self) -> None:
        try:
            import keyboard  # type: ignore
            self._keyboard = keyboard
            self._available = True
        except Exception:
            self._available = False

    def _register(self) -> None:
        """Remove old hooks and register fresh ones."""
        if not self._available or self._keyboard is None:
            return
        kb = self._keyboard
        try:
            kb.unhook_all_hotkeys()
            kb.add_hotkey(
                self._start_key,
                lambda: self.signals.start_triggered.emit(),
                suppress=False,
            )
            kb.add_hotkey(
                self._stop_key,
                lambda: self.signals.stop_triggered.emit(),
                suppress=False,
            )
        except Exception:
            self._available = False

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def start(self) -> bool:
        """
        Activate hotkey listening. Returns True on success, False if
        the keyboard library is unavailable or permission was denied.
        """
        with self._lock:
            if not self._available:
                return False
            self._register()
            return self._available

    def stop(self) -> None:
        """Deactivate all hotkeys."""
        if self._available and self._keyboard is not None:
            try:
                self._keyboard.unhook_all_hotkeys()
            except Exception:
                pass

    def update(self, start_key: str, stop_key: str) -> None:
        """
        Update the hotkeys. Keys must be valid `keyboard` library names
        (e.g. 'f5', 'ctrl+shift+s', 'f9').
        """
        with self._lock:
            self._start_key = start_key.lower()
            self._stop_key  = stop_key.lower()
            self._register()

    @property
    def is_available(self) -> bool:
        return self._available

    @property
    def start_key(self) -> str:
        return self._start_key

    @property
    def stop_key(self) -> str:
        return self._stop_key
