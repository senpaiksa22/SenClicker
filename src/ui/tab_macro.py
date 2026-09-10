"""
tab_macro.py — "Macro / Sequential Clicker" tab.

Features:
  - QTableWidget for defining a sequence of click steps
  - Add / Remove / Move Up / Move Down / Clear All buttons
  - Each step: X, Y, Button (L/R), Delay (ms), Description
  - "Pick from screen" for X,Y per step
  - Repeat: Continuous OR N times
  - Humanize checkbox
  - Export to / Import from JSON
  - Start / Stop playback
  - Status: current step index + loop count
"""
from __future__ import annotations

import json
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QPushButton, QLabel, QSpinBox, QRadioButton,
    QCheckBox, QFileDialog, QMessageBox, QComboBox,
    QAbstractItemView,
)

from src.i18n import tr
from src.macro_engine import MacroStep, MacroWorker, steps_to_json, steps_from_json
from src.coord_picker import pick_coordinate


# Column indices
COL_X     = 0
COL_Y     = 1
COL_BTN   = 2
COL_DELAY = 3
COL_DESC  = 4
NUM_COLS  = 5


class MacroTab(QWidget):
    """Macro / Sequential Clicker tab."""

    started = pyqtSignal()
    stopped = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._worker: Optional[MacroWorker] = None
        self._build_ui()

    # ==================================================================
    # UI construction
    # ==================================================================

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(10)
        root.setContentsMargins(14, 14, 14, 14)

        # ── Step table ────────────────────────────────────────────────
        grp_steps = QGroupBox(tr("Steps"))
        steps_layout = QVBoxLayout(grp_steps)

        self._table = QTableWidget(0, NUM_COLS)
        self._table.setHorizontalHeaderLabels([
            tr("X"), tr("Y"), tr("Button"), tr("Delay (ms)"), tr("Description")
        ])
        hdr = self._table.horizontalHeader()
        hdr.setSectionResizeMode(COL_X,     QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(COL_Y,     QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(COL_BTN,   QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(COL_DELAY, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(COL_DESC,  QHeaderView.ResizeMode.Stretch)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setAlternatingRowColors(False)
        self._table.verticalHeader().setDefaultSectionSize(30)
        steps_layout.addWidget(self._table)

        # Table action buttons
        btn_bar = QHBoxLayout()
        btn_bar.setSpacing(6)
        self._btn_add    = QPushButton("➕  " + tr("Add Step"))
        self._btn_remove = QPushButton("➖  " + tr("Remove Step"))
        self._btn_up     = QPushButton("↑  " + tr("Move Up"))
        self._btn_down   = QPushButton("↓  " + tr("Move Down"))
        self._btn_clear  = QPushButton("🗑  " + tr("Clear All"))
        self._btn_pick_step = QPushButton("🎯  " + tr("Pick coordinate from screen"))

        for btn in (self._btn_add, self._btn_remove, self._btn_up,
                    self._btn_down, self._btn_clear, self._btn_pick_step):
            btn_bar.addWidget(btn)
        btn_bar.addStretch()
        steps_layout.addLayout(btn_bar)
        root.addWidget(grp_steps)

        # ── Import / Export ───────────────────────────────────────────
        io_bar = QHBoxLayout()
        self._btn_export = QPushButton("💾  " + tr("Export JSON"))
        self._btn_import = QPushButton("📂  " + tr("Import JSON"))
        io_bar.addWidget(self._btn_export)
        io_bar.addWidget(self._btn_import)
        io_bar.addStretch()
        root.addLayout(io_bar)

        # ── Repeat & Humanize ─────────────────────────────────────────
        row_options = QHBoxLayout()
        row_options.setSpacing(16)

        grp_rep = QGroupBox(tr("Repeat macro"))
        rep_layout = QHBoxLayout(grp_rep)
        self._rb_cont_macro = QRadioButton(tr("Continuously"))
        self._rb_cont_macro.setChecked(True)
        self._rb_count_macro = QRadioButton(tr("Count:"))
        self._spin_loops = QSpinBox()
        self._spin_loops.setRange(1, 999999)
        self._spin_loops.setValue(1)
        self._spin_loops.setFixedWidth(80)
        self._spin_loops.setEnabled(False)
        self._rb_cont_macro.toggled.connect(
            lambda chk: self._spin_loops.setEnabled(not chk)
        )
        rep_layout.addWidget(self._rb_cont_macro)
        rep_layout.addWidget(self._rb_count_macro)
        rep_layout.addWidget(self._spin_loops)
        row_options.addWidget(grp_rep)

        grp_hum = QGroupBox(tr("Humanize Clicks"))
        hum_layout = QHBoxLayout(grp_hum)
        self._chk_humanize = QCheckBox(
            tr("Add ±10-20% interval jitter and ±3px position noise")
        )
        hum_layout.addWidget(self._chk_humanize)
        row_options.addWidget(grp_hum, stretch=2)

        root.addLayout(row_options)

        # ── Start / Stop ──────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        self._btn_start = QPushButton(tr("▶  Start  (F5)"))
        self._btn_start.setObjectName("startButton")
        self._btn_start.setMinimumHeight(44)
        self._btn_stop  = QPushButton(tr("■  Stop  (F6)"))
        self._btn_stop.setObjectName("stopButton")
        self._btn_stop.setMinimumHeight(44)
        self._btn_stop.setEnabled(False)
        btn_row.addWidget(self._btn_start)
        btn_row.addWidget(self._btn_stop)
        root.addLayout(btn_row)

        # ── Status bar ────────────────────────────────────────────────
        status_row = QHBoxLayout()
        self._lbl_status = QLabel(tr("Status: Idle"))
        self._lbl_status.setObjectName("statusLabel")
        self._lbl_progress = QLabel("")
        self._lbl_progress.setObjectName("counterLabel")
        status_row.addWidget(self._lbl_status)
        status_row.addStretch()
        status_row.addWidget(self._lbl_progress)
        root.addLayout(status_row)

        root.addStretch()

        # ── Connect signals ───────────────────────────────────────────
        self._btn_add.clicked.connect(self._add_step)
        self._btn_remove.clicked.connect(self._remove_step)
        self._btn_up.clicked.connect(self._move_up)
        self._btn_down.clicked.connect(self._move_down)
        self._btn_clear.clicked.connect(self._clear_all)
        self._btn_pick_step.clicked.connect(self._pick_step_coord)
        self._btn_export.clicked.connect(self._export_json)
        self._btn_import.clicked.connect(self._import_json)
        self._btn_start.clicked.connect(self.start_macro)
        self._btn_stop.clicked.connect(self.stop_macro)

    # ==================================================================
    # Table helpers
    # ==================================================================

    def _make_item(self, text: str, editable: bool = True) -> QTableWidgetItem:
        item = QTableWidgetItem(str(text))
        if not editable:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        return item

    def _add_step(self, x: int = 0, y: int = 0, button: str = "left",
                  delay: int = 500, desc: str = "") -> None:
        row = self._table.rowCount()
        self._table.insertRow(row)
        self._table.setItem(row, COL_X,     self._make_item(str(x)))
        self._table.setItem(row, COL_Y,     self._make_item(str(y)))

        # Button combo cell
        combo = QComboBox()
        combo.addItems([tr("left"), tr("right")])
        if button == "right":
            combo.setCurrentIndex(1)
        self._table.setCellWidget(row, COL_BTN, combo)

        self._table.setItem(row, COL_DELAY, self._make_item(str(delay)))
        self._table.setItem(row, COL_DESC,  self._make_item(desc))
        self._table.scrollToBottom()

    def _remove_step(self) -> None:
        row = self._table.currentRow()
        if row >= 0:
            self._table.removeRow(row)

    def _move_up(self) -> None:
        row = self._table.currentRow()
        if row <= 0:
            return
        self._swap_rows(row, row - 1)
        self._table.selectRow(row - 1)

    def _move_down(self) -> None:
        row = self._table.currentRow()
        if row < 0 or row >= self._table.rowCount() - 1:
            return
        self._swap_rows(row, row + 1)
        self._table.selectRow(row + 1)

    def _swap_rows(self, a: int, b: int) -> None:
        for col in range(NUM_COLS):
            if col == COL_BTN:
                # Swap combo selections
                ca = self._table.cellWidget(a, col)
                cb = self._table.cellWidget(b, col)
                if ca and cb:
                    idx_a = ca.currentIndex()
                    idx_b = cb.currentIndex()
                    ca.setCurrentIndex(idx_b)
                    cb.setCurrentIndex(idx_a)
            else:
                item_a = self._table.takeItem(a, col)
                item_b = self._table.takeItem(b, col)
                self._table.setItem(a, col, item_b)
                self._table.setItem(b, col, item_a)

    def _clear_all(self) -> None:
        self._table.setRowCount(0)

    def _pick_step_coord(self) -> None:
        """Pick a coordinate and insert it into the selected row, or add a new row."""
        result = pick_coordinate()
        if result is None:
            return
        x, y = result
        row = self._table.currentRow()
        if row < 0:
            self._add_step(x=x, y=y)
        else:
            self._table.setItem(row, COL_X, self._make_item(str(x)))
            self._table.setItem(row, COL_Y, self._make_item(str(y)))

    def _get_steps(self) -> list[MacroStep]:
        steps: list[MacroStep] = []
        for row in range(self._table.rowCount()):
            try:
                x_item = self._table.item(row, COL_X)
                y_item = self._table.item(row, COL_Y)
                d_item = self._table.item(row, COL_DELAY)
                desc_item = self._table.item(row, COL_DESC)
                combo = self._table.cellWidget(row, COL_BTN)

                x   = int(x_item.text()) if x_item else 0
                y   = int(y_item.text()) if y_item else 0
                btn = "left" if (not combo or combo.currentIndex() == 0) else "right"
                delay = int(d_item.text()) if d_item else 500
                desc = desc_item.text() if desc_item else ""
            except (ValueError, AttributeError):
                x, y, btn, delay, desc = 0, 0, "left", 500, ""

            steps.append(MacroStep(x=x, y=y, button=btn,
                                   delay_after_ms=delay, description=desc))
        return steps

    # ==================================================================
    # Import / Export
    # ==================================================================

    def _export_json(self) -> None:
        steps = self._get_steps()
        if not steps:
            QMessageBox.information(self, tr("Info"), tr("No steps to export."))
            return
        path, _ = QFileDialog.getSaveFileName(
            self, tr("Export Macro"), "macro.json",
            tr("Macro files (*.json)") + ";;All files (*)",
        )
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(steps_to_json(steps))
            QMessageBox.information(self, tr("Info"), tr("Macro saved successfully."))
        except Exception as exc:
            QMessageBox.critical(self, tr("Error"), str(exc))

    def _import_json(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Import Macro"), "",
            tr("Macro files (*.json)") + ";;All files (*)",
        )
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
            steps = steps_from_json(text)
        except Exception as exc:
            QMessageBox.critical(self, tr("Error"), tr("Invalid or corrupt macro file.") + f"\n{exc}")
            return

        self._table.setRowCount(0)
        for s in steps:
            self._add_step(
                x=s.x, y=s.y,
                button=s.button,
                delay=s.delay_after_ms,
                desc=s.description,
            )
        QMessageBox.information(self, tr("Info"), tr("Macro loaded successfully."))

    # ==================================================================
    # Playback control (public — also called by hotkey signals)
    # ==================================================================

    def start_macro(self) -> None:
        if self._worker and self._worker.isRunning():
            return
        steps = self._get_steps()
        if not steps:
            QMessageBox.information(self, tr("Info"), "Add at least one step before starting.")
            return

        repeat_mode  = "continuous" if self._rb_cont_macro.isChecked() else "count"
        repeat_count = self._spin_loops.value()
        humanize     = self._chk_humanize.isChecked()

        self._worker = MacroWorker(
            steps=steps,
            repeat_mode=repeat_mode,
            repeat_count=repeat_count,
            humanize=humanize,
            parent=self,
        )
        self._worker.step_done.connect(self._on_step_done)
        self._worker.loop_done.connect(self._on_loop_done)
        self._worker.finished_all.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

        self._btn_start.setEnabled(False)
        self._btn_stop.setEnabled(True)
        self._lbl_status.setText(tr("Status: Running"))
        self._lbl_progress.setText("")
        self.started.emit()

    def stop_macro(self) -> None:
        if self._worker:
            self._worker.stop()
        self._btn_start.setEnabled(True)
        self._btn_stop.setEnabled(False)
        self._lbl_status.setText(tr("Status: Stopped"))
        self.stopped.emit()

    # ==================================================================
    # Worker signals
    # ==================================================================

    def _on_step_done(self, step_idx: int, loop: int) -> None:
        total = self._table.rowCount()
        self._lbl_progress.setText(f"Loop {loop}  |  Step {step_idx + 1}/{total}")
        # Highlight the active row
        self._table.selectRow(step_idx)

    def _on_loop_done(self, loop: int) -> None:
        self._lbl_progress.setText(f"Loop {loop} complete")

    def _on_finished(self) -> None:
        self._btn_start.setEnabled(True)
        self._btn_stop.setEnabled(False)
        self._lbl_status.setText(tr("Status: Idle"))
        self._lbl_progress.setText("")
        self._table.clearSelection()
        self.stopped.emit()

    def _on_error(self, msg: str) -> None:
        self._btn_start.setEnabled(True)
        self._btn_stop.setEnabled(False)
        self._lbl_status.setText(tr("Status: Stopped"))
        QMessageBox.critical(self, tr("Error"), msg)

    # ==================================================================
    # Language refresh
    # ==================================================================

    def retranslate(self) -> None:
        self._table.setHorizontalHeaderLabels([
            tr("X"), tr("Y"), tr("Button"), tr("Delay (ms)"), tr("Description")
        ])
        self._btn_add.setText("➕  " + tr("Add Step"))
        self._btn_remove.setText("➖  " + tr("Remove Step"))
        self._btn_up.setText("↑  " + tr("Move Up"))
        self._btn_down.setText("↓  " + tr("Move Down"))
        self._btn_clear.setText("🗑  " + tr("Clear All"))
        self._btn_pick_step.setText("🎯  " + tr("Pick coordinate from screen"))
        self._btn_export.setText("💾  " + tr("Export JSON"))
        self._btn_import.setText("📂  " + tr("Import JSON"))
        self._rb_cont_macro.setText(tr("Continuously"))
        self._rb_count_macro.setText(tr("Count:"))
        self._chk_humanize.setText(
            tr("Add ±10-20% interval jitter and ±3px position noise")
        )
        self._btn_start.setText(tr("▶  Start  (F5)"))
        self._btn_stop.setText(tr("■  Stop  (F6)"))
