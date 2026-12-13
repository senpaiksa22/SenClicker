"""
window_picker.py — Dialog that lists all visible top-level windows.

Features & fixes:
  - Sorting disabled during table population to prevent index scrambling.
  - Filters out SenClicker's own PID so you can't accidentally target itself.
  - Live search box to quickly filter windows by title or PID.
  - Helper get_window_center(hwnd) returns screen center coordinates for the
    selected window so background clicking works immediately out of the box.
"""
from __future__ import annotations

import os
import sys
from typing import Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLabel, QLineEdit,
)

from src.i18n import tr
from src.themes import apply_win11_titlebar_theme

WindowEntry = Tuple[int, str, str]   # (handle, title, pid_str)


# ======================================================================
# Platform-specific window enumeration & geometry
# ======================================================================

def _enum_windows_win32() -> list[WindowEntry]:
    try:
        import win32gui      # type: ignore
        import win32process  # type: ignore

        own_pid = os.getpid()
        results: list[WindowEntry] = []

        def callback(hwnd: int, _: object) -> bool:
            if not win32gui.IsWindowVisible(hwnd):
                return True
            title = win32gui.GetWindowText(hwnd)
            if not title:
                return True
            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
            except Exception:
                pid = 0
            if pid == own_pid:
                return True
            results.append((hwnd, title, str(pid)))
            return True

        win32gui.EnumWindows(callback, None)
        return results
    except ImportError:
        return []


def _enum_windows_xlib() -> list[WindowEntry]:
    try:
        from Xlib import display as xdisplay, X  # type: ignore

        own_pid = str(os.getpid())
        disp = xdisplay.Display()
        try:
            root = disp.screen().root
            NET_CLIENT_LIST = disp.intern_atom("_NET_CLIENT_LIST")
            prop = root.get_full_property(NET_CLIENT_LIST, X.AnyPropertyType)
            if prop is None:
                return []

            NET_WM_NAME = disp.intern_atom("_NET_WM_NAME")
            NET_WM_PID  = disp.intern_atom("_NET_WM_PID")
            results: list[WindowEntry] = []

            for wid in prop.value:
                try:
                    w = disp.create_resource_object("window", wid)
                    name_prop = w.get_full_property(NET_WM_NAME, 0)
                    title = (
                        name_prop.value.decode("utf-8", errors="replace")
                        if name_prop
                        else (w.get_wm_name() or "")
                    )
                    pid_prop = w.get_full_property(NET_WM_PID, X.AnyPropertyType)
                    pid = str(pid_prop.value[0]) if pid_prop else "?"
                    if title and pid != own_pid:
                        results.append((wid, title, pid))
                except Exception:
                    continue
            return results
        finally:
            disp.close()
    except Exception:
        return []


def enumerate_windows() -> list[WindowEntry]:
    if sys.platform == "win32":
        return _enum_windows_win32()
    if sys.platform == "darwin":
        return []
    return _enum_windows_xlib()


def get_window_center(hwnd: int) -> Optional[Tuple[int, int]]:
    """Return physical screen (x, y) center of the given window, or None."""
    if sys.platform == "win32":
        try:
            import win32gui  # type: ignore
            if not win32gui.IsWindow(hwnd):
                return None
            left, top, right, bottom = win32gui.GetWindowRect(hwnd)
            return (left + right) // 2, (top + bottom) // 2
        except Exception:
            return None
    if sys.platform == "darwin":
        return None
    else:
        try:
            from Xlib import display as xdisplay  # type: ignore
            disp = xdisplay.Display()
            try:
                w = disp.create_resource_object("window", hwnd)
                geom = w.get_geometry()
                coords = w.translate_coords(disp.screen().root, 0, 0)
                return -coords.x + geom.width // 2, -coords.y + geom.height // 2
            finally:
                disp.close()
        except Exception:
            return None


# ======================================================================
# Dialog
# ======================================================================

class WindowPickerDialog(QDialog):
    """
    Modal dialog listing all visible windows.
    After exec(), check `.selected` for (hwnd, title) or None.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Select Target Window"))
        self.setMinimumSize(600, 440)
        self.selected: Optional[Tuple[int, str]] = None
        self._all_entries: list[WindowEntry] = []
        self._build_ui()
        self._refresh()

    def showEvent(self, event) -> None:  # type: ignore[override]
        apply_win11_titlebar_theme(self)
        super().showEvent(event)

    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(12, 12, 12, 12)

        info = QLabel(tr("Select Target Window"))
        info.setObjectName("sectionLabel")
        layout.addWidget(info)

        self._search = QLineEdit()
        self._search.setPlaceholderText(tr("Filter windows by title or PID..."))
        self._search.setClearButtonEnabled(True)
        self._search.textChanged.connect(self._apply_filter)
        layout.addWidget(self._search)

        self._table = QTableWidget(0, 3)
        self._table.setHorizontalHeaderLabels(
            [tr("Window Title"), tr("PID"), tr("Handle")]
        )
        hdr = self._table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self._table.setSortingEnabled(False)
        self._table.doubleClicked.connect(self._accept)
        layout.addWidget(self._table)

        btn_row = QHBoxLayout()
        self._btn_refresh = QPushButton(tr("Refresh"))
        self._btn_select  = QPushButton(tr("Select"))
        self._btn_cancel  = QPushButton(tr("Cancel"))
        self._btn_refresh.clicked.connect(self._refresh)
        self._btn_select.clicked.connect(self._accept)
        self._btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(self._btn_refresh)
        btn_row.addStretch()
        btn_row.addWidget(self._btn_cancel)
        btn_row.addWidget(self._btn_select)
        layout.addLayout(btn_row)

    # ------------------------------------------------------------------
    def _refresh(self) -> None:
        self._all_entries = enumerate_windows()
        self._apply_filter(self._search.text())

    def _apply_filter(self, query: str) -> None:
        q = query.strip().lower()
        filtered = [
            entry for entry in self._all_entries
            if not q or q in entry[1].lower() or q in entry[2].lower()
        ]

        # Disable sorting during population to preserve row indices
        self._table.setSortingEnabled(False)
        self._table.setRowCount(0)

        for hwnd, title, pid in filtered:
            row = self._table.rowCount()
            self._table.insertRow(row)
            self._table.setItem(row, 0, QTableWidgetItem(title))
            self._table.setItem(row, 1, QTableWidgetItem(pid))

            item_h = QTableWidgetItem(str(hwnd))
            item_h.setData(Qt.ItemDataRole.UserRole, hwnd)
            self._table.setItem(row, 2, item_h)

        self._table.setSortingEnabled(True)

    # ------------------------------------------------------------------
    def _accept(self) -> None:
        row = self._table.currentRow()
        if row < 0:
            return

        title_item  = self._table.item(row, 0)
        handle_item = self._table.item(row, 2)
        if title_item is None or handle_item is None:
            return

        handle_data = handle_item.data(Qt.ItemDataRole.UserRole)
        if handle_data is None:
            return

        self.selected = (int(handle_data), title_item.text())
        self.accept()
