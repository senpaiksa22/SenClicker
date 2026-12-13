"""
single_instance.py — Bulletproof Single-Instance guard for SenClicker.

Windows architecture (pure RAM kernel objects — zero files written to disk):
  1. `acquire()` runs BEFORE QApplication, MainWindow, or QSystemTrayIcon exist:
       - Calls `CreateMutexW(None, False, "Local\\SenClicker_SingleInstance_Mutex")`
         with `ctypes.WinDLL("kernel32", use_last_error=True)`.
       - If `GetLastError() == ERROR_ALREADY_EXISTS (183)`:
           a) Calls `AllowSetForegroundWindow(ASFW_ANY)` so the primary instance
              is permitted by Windows 11 to take foreground focus.
           b) Sends `"SHOW\n"` to the primary instance's Windows Named Pipe
              (`\\\\.\\pipe\\SenClicker_SingleInstance_IPC`) using pure Win32 API
              (zero Qt initialization needed in the exiting 2nd process).
           c) Also reads the primary MainWindow's `HWND` from named shared memory
              (`Local\\SenClicker_SingleInstance_HWND`) and forces it visible &
              foreground (`ShowWindow` + `AttachThreadInput` + `BringWindowToTop`
              + `SetForegroundWindow`) as a guaranteed fallback.
           d) Returns False so the duplicate process exits immediately (exit 0).
  2. Inside the primary instance (after MainWindow is created):
       - `register_window(hwnd)` writes the native HWND into named shared memory
         (and is re-called in `showEvent` so toggling Always on Top keeps it fresh).
       - `start_ipc_server(callback)` starts a Qt `QLocalServer` listening on
         `SenClicker_SingleInstance_IPC` and calls `callback()` on the GUI thread
         to restore the window from hidden-in-tray / minimized state and focus it.
  3. On Linux, probes / listens via `QLocalSocket` + `QLocalServer`.
"""
from __future__ import annotations

import atexit
import ctypes
import struct
import sys
from typing import Callable, Optional

IS_WINDOWS = sys.platform == "win32"

MUTEX_NAME           = r"Local\SenClicker_SingleInstance_Mutex"
SHMEM_NAME           = r"Local\SenClicker_SingleInstance_HWND"
IPC_NAME             = "SenClicker_SingleInstance_IPC"
WIN_PIPE_PATH        = rf"\\.\pipe\{IPC_NAME}"
ERROR_ALREADY_EXISTS = 183


# ======================================================================
# Win32 API bindings (64-bit safe explicit argtypes / restype)
# ======================================================================

if IS_WINDOWS:
    from ctypes import wintypes

    _kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    _user32   = ctypes.WinDLL("user32",   use_last_error=True)

    _kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
    _kernel32.CreateMutexW.restype  = wintypes.HANDLE

    _kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    _kernel32.CloseHandle.restype  = wintypes.BOOL

    _kernel32.CreateFileMappingW.argtypes = [
        wintypes.HANDLE, wintypes.LPVOID, wintypes.DWORD,
        wintypes.DWORD, wintypes.DWORD, wintypes.LPCWSTR,
    ]
    _kernel32.CreateFileMappingW.restype = wintypes.HANDLE

    _kernel32.OpenFileMappingW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
    _kernel32.OpenFileMappingW.restype  = wintypes.HANDLE

    _kernel32.MapViewOfFile.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t
    ]
    _kernel32.MapViewOfFile.restype = wintypes.LPVOID

    _kernel32.UnmapViewOfFile.argtypes = [wintypes.LPCVOID]
    _kernel32.UnmapViewOfFile.restype  = wintypes.BOOL

    _kernel32.CreateFileW.argtypes = [
        wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
        wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
    ]
    _kernel32.CreateFileW.restype = wintypes.HANDLE

    _kernel32.WriteFile.argtypes = [
        wintypes.HANDLE, wintypes.LPCVOID, wintypes.DWORD,
        ctypes.POINTER(wintypes.DWORD), wintypes.LPVOID,
    ]
    _kernel32.WriteFile.restype = wintypes.BOOL

    _kernel32.WaitNamedPipeW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD]
    _kernel32.WaitNamedPipeW.restype  = wintypes.BOOL

    _kernel32.GetCurrentThreadId.argtypes = []
    _kernel32.GetCurrentThreadId.restype  = wintypes.DWORD

    _user32.IsWindow.argtypes = [wintypes.HWND]
    _user32.IsWindow.restype  = wintypes.BOOL

    _user32.IsIconic.argtypes = [wintypes.HWND]
    _user32.IsIconic.restype  = wintypes.BOOL

    _user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
    _user32.ShowWindow.restype  = wintypes.BOOL

    _user32.BringWindowToTop.argtypes = [wintypes.HWND]
    _user32.BringWindowToTop.restype  = wintypes.BOOL

    _user32.SetForegroundWindow.argtypes = [wintypes.HWND]
    _user32.SetForegroundWindow.restype  = wintypes.BOOL

    _user32.GetForegroundWindow.argtypes = []
    _user32.GetForegroundWindow.restype  = wintypes.HWND

    _user32.GetWindowThreadProcessId.argtypes = [
        wintypes.HWND, ctypes.POINTER(wintypes.DWORD)
    ]
    _user32.GetWindowThreadProcessId.restype = wintypes.DWORD

    _user32.AttachThreadInput.argtypes = [wintypes.DWORD, wintypes.DWORD, wintypes.BOOL]
    _user32.AttachThreadInput.restype  = wintypes.BOOL

    _user32.AllowSetForegroundWindow.argtypes = [wintypes.DWORD]
    _user32.AllowSetForegroundWindow.restype  = wintypes.BOOL

    _INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
    _PAGE_READWRITE       = 0x04
    _FILE_MAP_ALL_ACCESS  = 0x000F001F
    _FILE_MAP_READ        = 0x0004
    _GENERIC_WRITE        = 0x40000000
    _OPEN_EXISTING        = 3
    _ASFW_ANY             = 0xFFFFFFFF
    _SW_SHOW              = 5
    _SW_RESTORE           = 9


def force_bring_hwnd_to_front(hwnd: int) -> bool:
    """
    Unhide, un-minimize, and bring a Windows HWND to the foreground using
    ShowWindow + AttachThreadInput + BringWindowToTop + SetForegroundWindow.
    """
    if not IS_WINDOWS or not hwnd:
        return False
    try:
        if not _user32.IsWindow(hwnd):
            return False

        cmd = _SW_RESTORE if _user32.IsIconic(hwnd) else _SW_SHOW
        _user32.ShowWindow(hwnd, cmd)

        fg_hwnd = _user32.GetForegroundWindow()
        cur_tid = _kernel32.GetCurrentThreadId()
        fg_tid  = _user32.GetWindowThreadProcessId(fg_hwnd, None) if fg_hwnd else 0
        tgt_tid = _user32.GetWindowThreadProcessId(hwnd, None)

        attached_fg  = False
        attached_tgt = False
        try:
            if fg_tid and fg_tid != cur_tid:
                attached_fg = bool(_user32.AttachThreadInput(cur_tid, fg_tid, True))
            if tgt_tid and tgt_tid != cur_tid:
                attached_tgt = bool(_user32.AttachThreadInput(cur_tid, tgt_tid, True))

            _user32.ShowWindow(hwnd, _SW_SHOW)
            if _user32.IsIconic(hwnd):
                _user32.ShowWindow(hwnd, _SW_RESTORE)
            _user32.BringWindowToTop(hwnd)
            _user32.SetForegroundWindow(hwnd)
        finally:
            if attached_tgt:
                _user32.AttachThreadInput(cur_tid, tgt_tid, False)
            if attached_fg:
                _user32.AttachThreadInput(cur_tid, fg_tid, False)
        return True
    except Exception:
        return False


def _read_shared_hwnd() -> int:
    """Read the primary MainWindow's HWND from OS named shared memory."""
    if not IS_WINDOWS:
        return 0
    mapping = _kernel32.OpenFileMappingW(_FILE_MAP_READ, False, SHMEM_NAME)
    if not mapping:
        return 0
    try:
        view = _kernel32.MapViewOfFile(mapping, _FILE_MAP_READ, 0, 0, 8)
        if not view:
            return 0
        try:
            return struct.unpack("<Q", ctypes.string_at(view, 8))[0]
        finally:
            _kernel32.UnmapViewOfFile(view)
    finally:
        _kernel32.CloseHandle(mapping)


def _send_win32_pipe_show(timeout_ms: int = 500) -> bool:
    """Send 'SHOW\\n' to the primary instance's QLocalServer named pipe without Qt."""
    if not IS_WINDOWS:
        return False
    try:
        _kernel32.WaitNamedPipeW(WIN_PIPE_PATH, timeout_ms)
        pipe = _kernel32.CreateFileW(
            WIN_PIPE_PATH, _GENERIC_WRITE, 0, None, _OPEN_EXISTING, 0, None
        )
        if not pipe or pipe == _INVALID_HANDLE_VALUE:
            return False
        try:
            payload = b"SHOW\n"
            written = wintypes.DWORD(0)
            ok = bool(_kernel32.WriteFile(
                pipe, payload, len(payload), ctypes.byref(written), None
            ))
            return ok and written.value > 0
        finally:
            _kernel32.CloseHandle(pipe)
    except Exception:
        return False


def _send_qt_ipc_show(timeout_ms: int = 400) -> bool:
    """Cross-platform QLocalSocket wake-up helper (used on Linux)."""
    try:
        from PyQt6.QtNetwork import QLocalSocket
        sock = QLocalSocket()
        sock.connectToServer(IPC_NAME)
        if not sock.waitForConnected(timeout_ms):
            return False
        sock.write(b"SHOW\n")
        sock.flush()
        sock.waitForBytesWritten(timeout_ms)
        sock.disconnectFromServer()
        return True
    except Exception:
        return False


# ======================================================================
# Public Single-Instance Guard
# ======================================================================

class SingleInstanceGuard:
    """
    Ensures only one instance of SenClicker runs per user session.
    Safe to instantiate and call `acquire()` BEFORE QApplication exists.
    """

    def __init__(self) -> None:
        self._mutex_handle: Optional[int] = None
        self._shmem_handle: Optional[int] = None
        self._shmem_view: Optional[int] = None
        self._server = None
        self._ipc_bridge = None
        self._released = False
        atexit.register(self.release)

    def acquire(self) -> bool:
        """
        Acquire the single-instance lock before GUI/Tray creation.
        Returns True if this is the primary instance; False if another instance
        is already running (after signaling it to restore & focus).
        """
        if IS_WINDOWS:
            ctypes.set_last_error(0)
            handle = _kernel32.CreateMutexW(None, False, MUTEX_NAME)
            last_err = ctypes.get_last_error()

            if handle and last_err == ERROR_ALREADY_EXISTS:
                _kernel32.CloseHandle(handle)
                self._wake_existing_windows_instance()
                return False

            if handle:
                self._mutex_handle = handle
                return True

            return True

        # Non-Windows (Linux) fallback
        if _send_qt_ipc_show(timeout_ms=300):
            return False
        return True

    def _wake_existing_windows_instance(self) -> None:
        """Allow primary instance foreground focus, wake via IPC pipe, fallback via HWND."""
        try:
            _user32.AllowSetForegroundWindow(_ASFW_ANY)
        except Exception:
            pass

        # 1. Preferred: wake primary Qt GUI event loop via Windows Named Pipe
        pipe_ok = _send_win32_pipe_show(timeout_ms=500)

        # 2. Direct Win32 fallback if pipe was unavailable
        hwnd = _read_shared_hwnd()
        if hwnd and not pipe_ok:
            force_bring_hwnd_to_front(hwnd)

    def register_window(self, hwnd: int) -> None:
        """Write the primary MainWindow's native HWND into OS named shared memory."""
        if not IS_WINDOWS or not hwnd:
            return
        try:
            if not self._shmem_handle:
                self._shmem_handle = _kernel32.CreateFileMappingW(
                    _INVALID_HANDLE_VALUE, None, _PAGE_READWRITE, 0, 8, SHMEM_NAME
                )
            if self._shmem_handle and not self._shmem_view:
                self._shmem_view = _kernel32.MapViewOfFile(
                    self._shmem_handle, _FILE_MAP_ALL_ACCESS, 0, 0, 8
                )
            if self._shmem_view:
                ctypes.memmove(self._shmem_view, struct.pack("<Q", int(hwnd)), 8)
        except Exception:
            pass

    def start_ipc_server(self, on_show: Callable[[], None], parent=None) -> None:
        """
        Start QLocalServer inside the primary instance's Qt event loop so
        duplicate launch attempts immediately restore & focus this window.
        """
        from PyQt6.QtCore import QObject, pyqtSignal
        from PyQt6.QtNetwork import QLocalServer

        class _IpcBridge(QObject):
            wake = pyqtSignal()

            def __init__(self, srv: QLocalServer, p=None) -> None:
                super().__init__(p)
                self._srv = srv
                srv.newConnection.connect(self._on_conn)

            def _on_conn(self) -> None:
                while self._srv.hasPendingConnections():
                    sock = self._srv.nextPendingConnection()
                    if sock is None:
                        continue
                    sock.waitForReadyRead(200)
                    data = bytes(sock.readAll()).decode("utf-8", errors="ignore").strip()
                    sock.disconnectFromServer()
                    sock.deleteLater()
                    if "SHOW" in data or not data:
                        self.wake.emit()

        QLocalServer.removeServer(IPC_NAME)
        server = QLocalServer(parent)
        if server.listen(IPC_NAME):
            bridge = _IpcBridge(server, parent)
            bridge.wake.connect(on_show)
            self._server = server
            self._ipc_bridge = bridge

    def release(self) -> None:
        """Release IPC server, shared memory, and Windows Named Mutex cleanly."""
        if self._released:
            return
        self._released = True

        if self._server is not None:
            try:
                from PyQt6.QtNetwork import QLocalServer
                self._server.close()
                QLocalServer.removeServer(IPC_NAME)
            except Exception:
                pass
            self._server = None
            self._ipc_bridge = None

        if IS_WINDOWS:
            if self._shmem_view:
                try:
                    _kernel32.UnmapViewOfFile(self._shmem_view)
                except Exception:
                    pass
                self._shmem_view = None
            if self._shmem_handle:
                try:
                    _kernel32.CloseHandle(self._shmem_handle)
                except Exception:
                    pass
                self._shmem_handle = None
            if self._mutex_handle:
                try:
                    _kernel32.CloseHandle(self._mutex_handle)
                except Exception:
                    pass
                self._mutex_handle = None
