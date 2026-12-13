"""
clicker_engine.py — QThread worker that performs clicking.

Supports:
  - Left / Right button
  - Single / Double click
  - Configurable interval (H:M:S:ms)
  - Repeat N times or continuously
  - Current cursor position OR fixed (x, y) across all monitors & DPI scales
  - Background window clicking (Windows: ScreenToClient + PostMessage, Linux: XSendEvent)
  - Humanize mode: ±10-20% interval jitter, ±3px position noise
"""
from __future__ import annotations

import random
import sys
import time
from dataclasses import dataclass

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
IS_MACOS   = sys.platform == "darwin"
IS_LINUX   = sys.platform.startswith("linux")


# ── Windows ────────────────────────────────────────────────────────────

def _win_normal_click(x: int, y: int, button: str, double: bool) -> None:
    """
    Move cursor using physical virtual-desktop coordinates (works across
    multi-monitor setups, negative coordinates, and High-DPI scaling) and
    dispatch click events via user32.
    """
    import ctypes

    MOUSEEVENTF_LEFTDOWN  = 0x0002
    MOUSEEVENTF_LEFTUP    = 0x0004
    MOUSEEVENTF_RIGHTDOWN = 0x0008
    MOUSEEVENTF_RIGHTUP   = 0x0010

    user32 = ctypes.windll.user32
    user32.SetCursorPos(int(x), int(y))

    if button == "left":
        down_f, up_f = MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP
    else:
        down_f, up_f = MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP

    user32.mouse_event(down_f, 0, 0, 0, 0)
    user32.mouse_event(up_f,   0, 0, 0, 0)
    if double:
        time.sleep(0.025)
        user32.mouse_event(down_f, 0, 0, 0, 0)
        user32.mouse_event(up_f,   0, 0, 0, 0)


def _win_bg_click(hwnd: int, x: int, y: int, button: str, double: bool) -> None:
    """
    Send WM_BUTTON* messages to a background window without focusing it.
    Converts physical screen coordinates (x, y) into window client coordinates.
    Raises RuntimeError if pywin32 is unavailable or the window no longer exists.
    """
    try:
        import win32api   # type: ignore
        import win32con   # type: ignore
        import win32gui   # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "pywin32 is required for background window clicking. "
            "Install it with: pip install pywin32"
        ) from exc

    if not win32gui.IsWindow(hwnd):
        raise RuntimeError(
            "Target window is no longer valid (it may have been closed)."
        )

    # Convert screen (x, y) -> target window client area (cx, cy)
    cx, cy = win32gui.ScreenToClient(hwnd, (int(x), int(y)))
    lp = ((cy & 0xFFFF) << 16) | (cx & 0xFFFF)

    if button == "left":
        wm_down   = win32con.WM_LBUTTONDOWN
        wm_up     = win32con.WM_LBUTTONUP
        wm_dblclk = win32con.WM_LBUTTONDBLCLK
        mk        = win32con.MK_LBUTTON
    else:
        wm_down   = win32con.WM_RBUTTONDOWN
        wm_up     = win32con.WM_RBUTTONUP
        wm_dblclk = win32con.WM_RBUTTONDBLCLK
        mk        = win32con.MK_RBUTTON

    win32api.PostMessage(hwnd, wm_down, mk, lp)
    win32api.PostMessage(hwnd, wm_up,   0,  lp)
    if double:
        time.sleep(0.025)
        win32api.PostMessage(hwnd, wm_dblclk, mk, lp)
        win32api.PostMessage(hwnd, wm_up,     0,  lp)


# ── macOS (Quartz / CoreGraphics) ─────────────────────────────────────

def _macos_normal_click(x: int, y: int, button: str, double: bool) -> None:
    """Simulate native macOS mouse click via Quartz CoreGraphics CGEvent."""
    try:
        import Quartz  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "pyobjc-framework-Quartz is required on macOS. "
            "Install it with: pip install pyobjc-framework-Quartz"
        ) from exc

    pos = (float(x), float(y))
    if button == "left":
        ev_down = Quartz.kCGEventLeftMouseDown
        ev_up   = Quartz.kCGEventLeftMouseUp
        mb      = Quartz.kCGMouseButtonLeft
    else:
        ev_down = Quartz.kCGEventRightMouseDown
        ev_up   = Quartz.kCGEventRightMouseUp
        mb      = Quartz.kCGMouseButtonRight

    move = Quartz.CGEventCreateMouseEvent(None, Quartz.kCGEventMouseMoved, pos, mb)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, move)

    clicks = 2 if double else 1
    for click_state in range(1, clicks + 1):
        if click_state > 1:
            time.sleep(0.025)
        down = Quartz.CGEventCreateMouseEvent(None, ev_down, pos, mb)
        up   = Quartz.CGEventCreateMouseEvent(None, ev_up,   pos, mb)
        Quartz.CGEventSetIntegerValueField(down, Quartz.kCGMouseEventClickState, click_state)
        Quartz.CGEventSetIntegerValueField(up,   Quartz.kCGMouseEventClickState, click_state)
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, down)
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, up)


def _macos_bg_click(wid: int, x: int, y: int, button: str, double: bool) -> None:
    raise RuntimeError(
        "Background window clicking is restricted by macOS security. "
        "Please use Current Cursor or Fixed Coordinates mode on macOS."
    )


# ── Linux ──────────────────────────────────────────────────────────────

def _linux_normal_click(x: int, y: int, button: str, double: bool) -> None:
    """Simulate mouse click via python-xlib fake_input."""
    try:
        from Xlib import display as xdisplay, X  # type: ignore
        from Xlib.ext import xtest               # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "python-xlib is required on Linux. Install it with: pip install python-xlib"
        ) from exc

    disp = xdisplay.Display()
    try:
        btn_num = 1 if button == "left" else 3
        xtest.fake_input(disp, X.MotionNotify, False, X.CurrentTime, X.NONE, int(x), int(y), None)
        xtest.fake_input(disp, X.ButtonPress,  btn_num)
        xtest.fake_input(disp, X.ButtonRelease, btn_num)
        if double:
            time.sleep(0.025)
            xtest.fake_input(disp, X.ButtonPress,  btn_num)
            xtest.fake_input(disp, X.ButtonRelease, btn_num)
        disp.sync()
    finally:
        disp.close()


def _linux_bg_click(wid: int, x: int, y: int, button: str, double: bool) -> None:
    """Send ButtonPress / ButtonRelease events to an X11 window."""
    try:
        from Xlib import display as xdisplay, X  # type: ignore
        from Xlib.protocol import event as xevent  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "python-xlib is required on Linux. Install it with: pip install python-xlib"
        ) from exc

    disp = xdisplay.Display()
    try:
        win = disp.create_resource_object("window", wid)
        geom = win.translate_coords(disp.screen().root, int(x), int(y))
        ex, ey = geom.x, geom.y
        btn_num = 1 if button == "left" else 3
        state   = 0x100 if button == "left" else 0x400

        for idx in range(2 if double else 1):
            if idx == 1:
                time.sleep(0.025)
            press = xevent.ButtonPress(
                time=X.CurrentTime,
                root=disp.screen().root,
                window=win,
                same_screen=True,
                child=X.NONE,
                root_x=int(x), root_y=int(y),
                event_x=ex, event_y=ey,
                state=0,
                detail=btn_num,
            )
            release = xevent.ButtonRelease(
                time=X.CurrentTime,
                root=disp.screen().root,
                window=win,
                same_screen=True,
                child=X.NONE,
                root_x=int(x), root_y=int(y),
                event_x=ex, event_y=ey,
                state=state,
                detail=btn_num,
            )
            win.send_event(press,   event_mask=X.ButtonPressMask)
            win.send_event(release, event_mask=X.ButtonReleaseMask)
        disp.sync()
    finally:
        disp.close()


def _get_cursor_pos() -> tuple[int, int]:
    """Return current physical cursor position cross-platform."""
    if IS_WINDOWS:
        import ctypes

        class POINT(ctypes.Structure):
            _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

        pt = POINT()
        ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y
    elif IS_MACOS:
        try:
            import Quartz  # type: ignore
            loc = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
            return int(loc.x), int(loc.y)
        except Exception:
            return 0, 0
    else:
        try:
            from Xlib import display as xdisplay  # type: ignore
            disp = xdisplay.Display()
            try:
                data = disp.screen().root.query_pointer()
                return data.root_x, data.root_y
            finally:
                disp.close()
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
        had_error = False

        if cfg.location_mode == "window" and not cfg.target_hwnd:
            self.error.emit("No target window selected.")
            return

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
                    elif IS_MACOS:
                        _macos_bg_click(cfg.target_hwnd, cx, cy, cfg.click_type, double)
                    else:
                        _linux_bg_click(cfg.target_hwnd, cx, cy, cfg.click_type, double)
                else:
                    if IS_WINDOWS:
                        _win_normal_click(cx, cy, cfg.click_type, double)
                    elif IS_MACOS:
                        _macos_normal_click(cx, cy, cfg.click_type, double)
                    else:
                        _linux_normal_click(cx, cy, cfg.click_type, double)
            except Exception as exc:
                had_error = True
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

        if not had_error:
            self.finished_all.emit()
