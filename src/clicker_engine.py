"""
clicker_engine.py — QThread worker that performs clicking.

Supports:
  - Left / Right button
  - Single / Double click
  - Configurable interval (H:M:S:ms)
  - Repeat N times or continuously
  - Current cursor position OR fixed (x, y)
  - Background window clicking (Windows: PostMessage, Linux: XSendEvent)
  - Humanize mode: ±10-20% interval jitter, ±3px position noise
"""
from __future__ import annotations

import random
import sys
import time
from dataclasses import dataclass, field
from typing import Optional

from PyQt6.QtCore import QThread, pyqtSignal


# ======================================================================
# Config dataclass — plain data, safe to pass across threads
# ======================================================================

@dataclass
class ClickConfig:
    # What to click
    click_type:  str = "left"    # "left" | "right"
    click_mode:  str = "single"  # "single" | "double"

    # Interval between clicks (milliseconds total)
    interval_ms: int = 1000

    # Repetition
    repeat_mode:  str = "continuous"  # "continuous" | "count"
    repeat_count: int = 10

    # Location
    location_mode: str = "current"  # "current" | "fixed" | "window"
    fixed_x: int = 0
    fixed_y: int = 0

    # Background window
    target_hwnd:  int = 0      # 0 = not used
    target_title: str = ""

    # Humanize
    humanize: bool = False


# ======================================================================
# Platform clicking helpers
# ======================================================================

IS_WINDOWS = sys.platform == "win32"
IS_LINUX   = sys.platform.startswith("linux")


# ── Windows ────────────────────────────────────────────────────────────

def _win_normal_click(x: int, y: int, button: str, double: bool) -> None:
    """Move cursor and fire mouse events via ctypes (no extra deps)."""
    import ctypes

    MOUSEEVENTF_MOVE     = 0x0001
    MOUSEEVENTF_LEFTDOWN = 0x0002
    MOUSEEVENTF_LEFTUP   = 0x0004
    MOUSEEVENTF_RIGHTDOWN = 0x0008
    MOUSEEVENTF_RIGHTUP  = 0x0010
    MOUSEEVENTF_ABSOLUTE = 0x8000

    user32 = ctypes.windll.user32
    sw = user32.GetSystemMetrics(0)
    sh = user32.GetSystemMetrics(1)
    ax = int(x * 65535 / sw)
    ay = int(y * 65535 / sh)

    user32.mouse_event(MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE, ax, ay, 0, 0)

    if button == "left":
        down_f, up_f = MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP
    else:
        down_f, up_f = MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP

    user32.mouse_event(down_f, 0, 0, 0, 0)
    user32.mouse_event(up_f,   0, 0, 0, 0)
    if double:
        user32.mouse_event(down_f, 0, 0, 0, 0)
        user32.mouse_event(up_f,   0, 0, 0, 0)


def _win_bg_click(hwnd: int, x: int, y: int, button: str, double: bool) -> None:
    """Send WM_BUTTON* messages to a window without focusing it."""
    try:
        import win32api   # type: ignore
        import win32con   # type: ignore
        import win32gui   # type: ignore

        def _make_lparam(lx: int, ly: int) -> int:
            return (ly & 0xFFFF) << 16 | (lx & 0xFFFF)

        lp = _make_lparam(x, y)

        if button == "left":
            wm_down = win32con.WM_LBUTTONDOWN
            wm_up   = win32con.WM_LBUTTONUP
            mk      = win32con.MK_LBUTTON
        else:
            wm_down = win32con.WM_RBUTTONDOWN
            wm_up   = win32con.WM_RBUTTONUP
            mk      = win32con.MK_RBUTTON

        win32api.PostMessage(hwnd, wm_down, mk, lp)
        win32api.PostMessage(hwnd, wm_up,   0,  lp)
        if double:
            win32api.PostMessage(hwnd, wm_down, mk, lp)
            win32api.PostMessage(hwnd, wm_up,   0,  lp)
    except Exception:
        pass


# ── Linux ──────────────────────────────────────────────────────────────

def _linux_normal_click(x: int, y: int, button: str, double: bool) -> None:
    """Simulate mouse click via python-xlib fake_input."""
    try:
        from Xlib import display as xdisplay, X  # type: ignore
        from Xlib.ext import xtest               # type: ignore

        disp = xdisplay.Display()
        btn_num = 1 if button == "left" else 3

        xtest.fake_input(disp, X.MotionNotify, False, X.CurrentTime, X.NONE, x, y, None)
        xtest.fake_input(disp, X.ButtonPress,  btn_num)
        xtest.fake_input(disp, X.ButtonRelease, btn_num)
        if double:
            xtest.fake_input(disp, X.ButtonPress,  btn_num)
            xtest.fake_input(disp, X.ButtonRelease, btn_num)
        disp.sync()
    except Exception:
        pass


def _linux_bg_click(wid: int, x: int, y: int, button: str, double: bool) -> None:
    """Send ButtonPress / ButtonRelease events to an X11 window."""
    try:
        from Xlib import display as xdisplay, X  # type: ignore
        from Xlib.protocol import event as xevent  # type: ignore

        disp  = xdisplay.Display()
        win   = disp.create_resource_object("window", wid)
        btn_num = 1 if button == "left" else 3
        state   = 0x100 if button == "left" else 0x400

        for _ in range(2 if double else 1):
            press = xevent.ButtonPress(
                time=X.CurrentTime,
                root=disp.screen().root,
                window=win,
                same_screen=True,
                child=X.NONE,
                root_x=x, root_y=y,
                event_x=x, event_y=y,
                state=0,
                detail=btn_num,
            )
            release = xevent.ButtonRelease(
                time=X.CurrentTime,
                root=disp.screen().root,
                window=win,
                same_screen=True,
                child=X.NONE,
                root_x=x, root_y=y,
                event_x=x, event_y=y,
                state=state,
                detail=btn_num,
            )
            win.send_event(press,    event_mask=X.ButtonPressMask)
            win.send_event(release,  event_mask=X.ButtonReleaseMask)
        disp.sync()
    except Exception:
        pass


def _get_cursor_pos() -> tuple[int, int]:
    """Return current cursor position cross-platform."""
    if IS_WINDOWS:
        import ctypes
        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
        pt = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y
    else:
        try:
            from Xlib import display as xdisplay  # type: ignore
            disp = xdisplay.Display()
            data = disp.screen().root.query_pointer()
            return data.root_x, data.root_y
        except Exception:
            return 0, 0


# ======================================================================
# Worker thread
# ======================================================================

class ClickerWorker(QThread):
    """
    Runs the clicking loop on a background thread.

    Signals:
        click_done(int)   — emitted after each click with current count
        finished_all()    — emitted when the worker completes its work
        error(str)        — emitted if an unrecoverable error occurs
    """

    click_done   = pyqtSignal(int)
    finished_all = pyqtSignal()
    error        = pyqtSignal(str)

    def __init__(self, config: ClickConfig, parent=None) -> None:
        super().__init__(parent)
        self.config = config
        self._stop_flag = False

    def stop(self) -> None:
        self._stop_flag = True

    # ------------------------------------------------------------------
    def run(self) -> None:
        cfg   = self.config
        count = 0
        limit = cfg.repeat_count if cfg.repeat_mode == "count" else -1

        while not self._stop_flag:
            # Determine coordinates
            if cfg.location_mode == "current":
                cx, cy = _get_cursor_pos()
            else:
                cx, cy = cfg.fixed_x, cfg.fixed_y

            # Humanize: add position noise
            if cfg.humanize:
                cx += random.randint(-3, 3)
                cy += random.randint(-3, 3)

            double = cfg.click_mode == "double"

            # Dispatch click
            try:
                if cfg.location_mode == "window" and cfg.target_hwnd:
                    if IS_WINDOWS:
                        _win_bg_click(cfg.target_hwnd, cx, cy, cfg.click_type, double)
                    else:
                        _linux_bg_click(cfg.target_hwnd, cx, cy, cfg.click_type, double)
                else:
                    if IS_WINDOWS:
                        _win_normal_click(cx, cy, cfg.click_type, double)
                    else:
                        _linux_normal_click(cx, cy, cfg.click_type, double)
            except Exception as exc:
                self.error.emit(str(exc))
                break

            count += 1
            self.click_done.emit(count)

            # Check repeat limit
            if limit > 0 and count >= limit:
                break

            # Wait for next click — humanize interval
            interval_s = cfg.interval_ms / 1000.0
            if cfg.humanize:
                jitter = random.uniform(0.10, 0.20)
                sign   = random.choice([-1, 1])
                interval_s = max(0.001, interval_s + sign * jitter * interval_s)

            # Sleep in small chunks so stop() is responsive
            end_time = time.monotonic() + interval_s
            while not self._stop_flag and time.monotonic() < end_time:
                time.sleep(0.01)

        self.finished_all.emit()
