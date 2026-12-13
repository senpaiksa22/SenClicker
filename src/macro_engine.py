"""
macro_engine.py — QThread worker that plays back a sequential list of
click steps (a "macro").

Each MacroStep defines:
  - x, y coordinates (or 0,0 for current cursor)
  - button: "left" or "right"
  - mode:   "single" or "double"
  - delay_after_ms: milliseconds to wait AFTER the click
  - use_current_pos: if True, ignore x/y and use live cursor position
  - target_hwnd: 0 for normal click, non-zero for background window
  - description: human-readable label (used in UI only)

The macro can loop N times or continuously.
JSON import/export uses simple list-of-dicts serialisation.
"""
from __future__ import annotations

import json
import random
import sys
import time
from dataclasses import dataclass, field, asdict
from typing import Optional

from PyQt6.QtCore import QThread, pyqtSignal

# Re-use the low-level click helpers from clicker_engine
from src.clicker_engine import (
    IS_WINDOWS,
    IS_MACOS,
    _win_normal_click,
    _win_bg_click,
    _macos_normal_click,
    _macos_bg_click,
    _linux_normal_click,
    _linux_bg_click,
    _get_cursor_pos,
)


# ======================================================================
# Data model
# ======================================================================

@dataclass
class MacroStep:
    x: int = 0
    y: int = 0
    button: str = "left"          # "left" | "right"
    mode:   str = "single"        # "single" | "double"
    delay_after_ms: int = 500     # wait after click
    use_current_pos: bool = False  # ignore x/y
    target_hwnd: int = 0          # 0 = no background window
    description: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @staticmethod
    def from_dict(d: dict) -> "MacroStep":
        return MacroStep(
            x=int(d.get("x", 0)),
            y=int(d.get("y", 0)),
            button=str(d.get("button", "left")),
            mode=str(d.get("mode", "single")),
            delay_after_ms=int(d.get("delay_after_ms", 500)),
            use_current_pos=bool(d.get("use_current_pos", False)),
            target_hwnd=int(d.get("target_hwnd", 0)),
            description=str(d.get("description", "")),
        )


def steps_to_json(steps: list[MacroStep]) -> str:
    """Serialise a list of MacroStep to a JSON string."""
    return json.dumps([s.to_dict() for s in steps], indent=2, ensure_ascii=False)


def steps_from_json(text: str) -> list[MacroStep]:
    """Deserialise a JSON string to a list of MacroStep."""
    raw = json.loads(text)
    if not isinstance(raw, list):
        raise ValueError("Expected a JSON array of steps.")
    return [MacroStep.from_dict(item) for item in raw]


# ======================================================================
# Worker thread
# ======================================================================

class MacroWorker(QThread):
    """
    Plays back the macro step list on a background thread.

    Signals:
        step_done(int, int)  — (step_index, loop_number)
        loop_done(int)       — loop number completed
        finished_all()       — all loops finished
        error(str)           — unrecoverable error
    """

    step_done    = pyqtSignal(int, int)
    loop_done    = pyqtSignal(int)
    finished_all = pyqtSignal()
    error        = pyqtSignal(str)

    def __init__(
        self,
        steps: list[MacroStep],
        repeat_mode:  str = "continuous",  # "continuous" | "count"
        repeat_count: int = 1,
        humanize: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.steps        = steps
        self.repeat_mode  = repeat_mode
        self.repeat_count = repeat_count
        self.humanize     = humanize
        self._stop_flag   = False

    def stop(self) -> None:
        self._stop_flag = True

    # ------------------------------------------------------------------
    def run(self) -> None:
        if not self.steps:
            self.finished_all.emit()
            return

        loop    = 0
        max_loops = self.repeat_count if self.repeat_mode == "count" else -1

        while not self._stop_flag:
            loop += 1
            for idx, step in enumerate(self.steps):
                if self._stop_flag:
                    break

                # Resolve coordinates
                if step.use_current_pos:
                    cx, cy = _get_cursor_pos()
                else:
                    cx, cy = step.x, step.y

                # Humanize: ±3px noise
                if self.humanize:
                    cx += random.randint(-3, 3)
                    cy += random.randint(-3, 3)

                double = step.mode == "double"

                # Dispatch click
                try:
                    if step.target_hwnd:
                        if IS_WINDOWS:
                            _win_bg_click(step.target_hwnd, cx, cy, step.button, double)
                        elif IS_MACOS:
                            _macos_bg_click(step.target_hwnd, cx, cy, step.button, double)
                        else:
                            _linux_bg_click(step.target_hwnd, cx, cy, step.button, double)
                    else:
                        if IS_WINDOWS:
                            _win_normal_click(cx, cy, step.button, double)
                        elif IS_MACOS:
                            _macos_normal_click(cx, cy, step.button, double)
                        else:
                            _linux_normal_click(cx, cy, step.button, double)
                except Exception as exc:
                    self.error.emit(str(exc))
                    return

                self.step_done.emit(idx, loop)

                # Wait delay_after_ms (humanize: ±10-20%)
                delay_s = step.delay_after_ms / 1000.0
                if self.humanize:
                    jitter  = random.uniform(0.10, 0.20)
                    sign    = random.choice([-1, 1])
                    delay_s = max(0.001, delay_s + sign * jitter * delay_s)

                end_time = time.monotonic() + delay_s
                while not self._stop_flag and time.monotonic() < end_time:
                    time.sleep(0.01)

            if not self._stop_flag:
                self.loop_done.emit(loop)

            if max_loops > 0 and loop >= max_loops:
                break

        self.finished_all.emit()
