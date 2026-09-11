"""
window_picker.py — Dialog that lists all visible top-level windows.  (FIXED)

Root cause of the crash (Bug 4):
  setSortingEnabled(True) was set on the table *before* population.
  Every call to setItem() triggers an automatic sort, which changes the
  internal row indices mid-insertion.  By the time setItem(row, 2, handle_item)
  is called, the row has moved; the handle item ends up in the wrong cell or
  is discarded, so item(row, 2) later returns None → AttributeError.

Fix:
  Disable sorting before populating the table; re-enable it afterwards.
  Also added null-guard checks in _accept() as defensive belt-and-braces.
"""
from __future__ import annotations

import sys
from typing import Optional, Tuple

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QLabel,
)

from src.i18n import tr

WindowEntry = Tuple[int, str, str]   # (handle, title, pid_str)


# ======================================================================
# Platform-specific window enumeration
# ======================================================================

def _enum_windows_win32() -> list[WindowEntry]:
    try:
        import win32gui      # type: ignore
        import win32process  # type: ignore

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
            results.append((hwnd, title, str(pid)))
            return True

        win32gui.EnumWindows(callback, None)
        return results
    except ImportError:
        return []


def _enum_windows_xlib() -> list[WindowEntry]:
    try:
        from Xlib import display as xdisplay, X  # type: ignore

        disp = xdisplay.Display()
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
                if title:
                    results.append((wid, title, pid))
            except Exception:
                continue
        return results
    except Exception:
        return []


def enumerate_windows() -> list[WindowEntry]:
    return _enum_windows_win32() if sys.platform == "win32" else _enum_windows_xlib()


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
        self.setMinimumSize(580, 420)
        self.selected: Optional[Tuple[int, str]] = None
        self._build_ui()
        self._refresh()

    # ------------------------------------------------------------------
    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(12, 12, 12, 12)

        info = QLabel(tr("Select Target Window"))
        info.setObjectName("sectionLabel")
        layout.addWidget(info)

        self._table = QTableWidget(0, 3)
        self._table.setHorizontalHeaderLabels(
            [tr("Window Title"), tr("PID"), "Handle"]
        )
        hdr = self._table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self._table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self._table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        # ⚠️  Do NOT enable sorting here — it is toggled around insertions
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
        # ── FIX: disable sorting during population ──────────────────
        # setSortingEnabled(True) triggers an auto-sort on every setItem()
        # call, scrambling row indices mid-insertion and leaving some cells
        # as None.  We disable it, populate fully, then re-enable.
        self._table.setSortingEnabled(False)
        self._table.setRowCount(0)

        entries = enumerate_windows()
        for hwnd, title, pid in entries:
            row = self._table.rowCount()
            self._table.insertRow(row)
            self._table.setItem(row, 0, QTableWidgetItem(title))
            self._table.setItem(row, 1, QTableWidgetItem(pid))

            item_h = QTableWidgetItem(str(hwnd))
            item_h.setData(Qt.ItemDataRole.UserRole, hwnd)   # store int handle
            self._table.setItem(row, 2, item_h)

        # Re-enable sorting now that all rows are fully populated
        self._table.setSortingEnabled(True)

    # ------------------------------------------------------------------
    def _accept(self) -> None:
        row = self._table.currentRow()
        if row < 0:
            return

        # ── FIX: null-guard every item before access ─────────────────
        title_item  = self._table.item(row, 0)
        handle_item = self._table.item(row, 2)

        if title_item is None or handle_item is None:
            return

        handle_data = handle_item.data(Qt.ItemDataRole.UserRole)
        if handle_data is None:
            return

        self.selected = (int(handle_data), title_item.text())
        self.accept()
