"""
tab_macro.py — "Macro / Sequential Clicker" tab.

Features & fixes:
  - Fixed Add Step button signal (no longer passes QPushButton.clicked bool into x).
  - Supports Button (Left/Right) AND Click Mode (Single/Double) per step via a
    reusable, localized, properly-sized _ChoiceDelegate (zero text clipping).
  - Integer-only validation via _IntDelegate on X, Y, and Delay columns.
  - Explicit QButtonGroup for repeat mode + full worker lifecycle cleanup.
  - Scheduled Start anchored to concrete QDateTime (immune to 1s CPU lag).
  - Dynamic Start/Stop hotkey labels + complete English/Arabic retranslation.
"""
from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, QSize, pyqtSignal, QTime, QDate, QDateTime, QTimer
from PyQt6.QtGui import QIntValidator
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
    QTableWidget, QTableWidgetItem, QHeaderView,
    QPushButton, QLabel, QSpinBox, QRadioButton,
    QCheckBox, QFileDialog, QMessageBox, QComboBox,
    QAbstractItemView, QStyledItemDelegate, QButtonGroup,
    QStyleOptionViewItem, QLineEdit, QApplication, QStyle,
    QTimeEdit,
)

from src.i18n import tr
from src.macro_engine import MacroStep, MacroWorker, steps_to_json, steps_from_json
from src.coord_picker import pick_coordinate


# ══════════════════════════════════════════════════════════════════════
# Column indices
# ══════════════════════════════════════════════════════════════════════

COL_X     = 0
COL_Y     = 1
COL_BTN   = 2
COL_MODE  = 3
COL_DELAY = 4
COL_DESC  = 5
NUM_COLS  = 6


# ══════════════════════════════════════════════════════════════════════
# Integer-only delegate
# ══════════════════════════════════════════════════════════════════════

class _IntDelegate(QStyledItemDelegate):
    """Restricts a table cell to integer input via QIntValidator."""

    def __init__(self, min_val: int, max_val: int, parent=None) -> None:
        super().__init__(parent)
        self._min = min_val
        self._max = max_val

    def createEditor(self, parent, option, index):  # type: ignore[override]
        editor = QLineEdit(parent)
        editor.setAlignment(Qt.AlignmentFlag.AlignCenter)
        editor.setValidator(QIntValidator(self._min, self._max, editor))
        return editor

    def setEditorData(self, editor, index) -> None:  # type: ignore[override]
        val = index.data(Qt.ItemDataRole.EditRole)
        editor.setText(str(val) if val is not None else "0")

    def setModelData(self, editor, model, index) -> None:  # type: ignore[override]
        text = editor.text().strip()
        if not text or text == "-":
            text = "0"
        model.setData(index, text, Qt.ItemDataRole.EditRole)

    def updateEditorGeometry(self, editor, option, index) -> None:  # type: ignore[override]
        editor.setGeometry(option.rect)


# ══════════════════════════════════════════════════════════════════════
# Localized choice delegate (Button & Mode columns)
# ══════════════════════════════════════════════════════════════════════

class _ChoiceDelegate(QStyledItemDelegate):
    """
    Stores canonical lowercase values (e.g. 'left'/'right' or 'single'/'double')
    while rendering localized labels with a '▾' drop indicator and reserving
    enough horizontal width so text never clips in English or Arabic.
    """

    def __init__(self, options: list[str], parent=None) -> None:
        super().__init__(parent)
        self._options = options

    def _display_label(self, raw: str) -> str:
        val = (raw or self._options[0]).lower()
        if val not in self._options:
            val = self._options[0]
        return f"{tr(val.capitalize())}  ▾"

    def sizeHint(self, option, index) -> QSize:  # type: ignore[override]
        base = super().sizeHint(option, index)
        fm = option.fontMetrics
        max_w = max(
            fm.horizontalAdvance(self._display_label(opt))
            for opt in self._options
        )
        return QSize(max(base.width(), max_w + 26), max(base.height(), 30))

    def paint(self, painter, option, index) -> None:  # type: ignore[override]
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        raw = str(index.data(Qt.ItemDataRole.DisplayRole) or self._options[0])
        opt.text = self._display_label(raw)
        QApplication.style().drawControl(
            QStyle.ControlElement.CE_ItemViewItem, opt, painter
        )

    def createEditor(self, parent, option, index):  # type: ignore[override]
        combo = QComboBox(parent)
        for opt_val in self._options:
            combo.addItem(tr(opt_val.capitalize()), opt_val)
        combo.setFrame(False)
        return combo

    def setEditorData(self, editor, index) -> None:  # type: ignore[override]
        value = str(index.data(Qt.ItemDataRole.EditRole) or self._options[0]).lower()
        idx = editor.findData(value)
        editor.setCurrentIndex(max(0, idx))

    def setModelData(self, editor, model, index) -> None:  # type: ignore[override]
        val = editor.currentData() or self._options[0]
        model.setData(index, str(val).lower(), Qt.ItemDataRole.EditRole)

    def updateEditorGeometry(self, editor, option, index) -> None:  # type: ignore[override]
        editor.setGeometry(option.rect)


# ══════════════════════════════════════════════════════════════════════
# Main tab widget
# ══════════════════════════════════════════════════════════════════════

class MacroTab(QWidget):
    """Macro / Sequential Clicker tab."""

    started = pyqtSignal()
    stopped = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._worker: Optional[MacroWorker] = None
        self._schedule_timer: Optional[QTimer] = None
        self._is_waiting_schedule: bool = False
        self._target_dt: Optional[QDateTime] = None
        self._start_key: str = "F5"
        self._stop_key: str = "F6"
        self._build_ui()

    # ==================================================================
    # UI construction
    # ==================================================================

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(10)
        root.setContentsMargins(14, 14, 14, 14)

        # ── Step table ────────────────────────────────────────────────
        self._box_steps = QGroupBox(tr("Steps"))
        steps_layout = QVBoxLayout(self._box_steps)

        self._table = QTableWidget(0, NUM_COLS)
        self._table.setHorizontalHeaderLabels([
            tr("X"), tr("Y"), tr("Button"), tr("Mode"),
            tr("Delay (ms)"), tr("Description"),
        ])
        hdr = self._table.horizontalHeader()
        hdr.setSectionResizeMode(COL_X,     QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(COL_Y,     QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(COL_BTN,   QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(COL_MODE,  QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(COL_DELAY, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(COL_DESC,  QHeaderView.ResizeMode.Stretch)
        hdr.setMinimumSectionSize(64)
        self._table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self._table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self._table.setEditTriggers(
            QAbstractItemView.EditTrigger.DoubleClicked
            | QAbstractItemView.EditTrigger.SelectedClicked
            | QAbstractItemView.EditTrigger.EditKeyPressed
        )
        self._table.verticalHeader().setDefaultSectionSize(32)

        # Delegates
        self._table.setItemDelegateForColumn(
            COL_X,     _IntDelegate(-99999, 99999, self._table)
        )
        self._table.setItemDelegateForColumn(
            COL_Y,     _IntDelegate(-99999, 99999, self._table)
        )
        self._table.setItemDelegateForColumn(
            COL_BTN,   _ChoiceDelegate(["left", "right"], self._table)
        )
        self._table.setItemDelegateForColumn(
            COL_MODE,  _ChoiceDelegate(["single", "double"], self._table)
        )
        self._table.setItemDelegateForColumn(
            COL_DELAY, _IntDelegate(0, 999999, self._table)
        )

        steps_layout.addWidget(self._table)

        # Table action buttons
        btn_bar = QHBoxLayout()
        btn_bar.setSpacing(6)
        self._btn_add       = QPushButton("➕  " + tr("Add Step"))
        self._btn_remove    = QPushButton("➖  " + tr("Remove Step"))
        self._btn_up        = QPushButton("↑  "  + tr("Move Up"))
        self._btn_down      = QPushButton("↓  "  + tr("Move Down"))
        self._btn_clear     = QPushButton("🗑  "  + tr("Clear All"))
        self._btn_pick_step = QPushButton("🎯  "  + tr("Pick from screen"))

        for btn in (self._btn_add, self._btn_remove, self._btn_up,
                    self._btn_down, self._btn_clear, self._btn_pick_step):
            btn.setObjectName("toolBtn")
            btn_bar.addWidget(btn)
        btn_bar.addStretch()
        steps_layout.addLayout(btn_bar)
        root.addWidget(self._box_steps)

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

        self._box_rep = QGroupBox(tr("Repeat macro"))
        rep_layout = QHBoxLayout(self._box_rep)
        self._rb_cont_macro  = QRadioButton(tr("Continuously"))
        self._rb_count_macro = QRadioButton(tr("Count:"))
        self._rb_cont_macro.setChecked(True)
        self._grp_rep_macro = QButtonGroup(self)
        self._grp_rep_macro.addButton(self._rb_cont_macro)
        self._grp_rep_macro.addButton(self._rb_count_macro)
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
        row_options.addWidget(self._box_rep)

        self._box_hum = QGroupBox(tr("Humanize Clicks"))
        hum_layout = QHBoxLayout(self._box_hum)
        self._chk_humanize = QCheckBox(
            tr("Add ±10-20% interval jitter and ±3px position noise")
        )
        hum_layout.addWidget(self._chk_humanize)
        row_options.addWidget(self._box_hum, stretch=2)

        root.addLayout(row_options)

        # ── Scheduled Start (Clock Timer) ─────────────────────────────
        self._grp_schedule = QGroupBox(tr("Scheduled Start"))
        sch_layout = QHBoxLayout(self._grp_schedule)
        self._chk_schedule = QCheckBox(tr("Enable Scheduled Start"))
        self._lbl_target_time = QLabel(tr("Target Time:"))
        self._time_edit = QTimeEdit()
        self._time_edit.setDisplayFormat("HH:mm:ss")
        self._time_edit.setTime(QTime.currentTime().addSecs(60))
        self._time_edit.setFixedWidth(104)
        self._time_edit.setEnabled(False)
        self._lbl_sched_countdown = QLabel("")
        self._lbl_sched_countdown.setObjectName("counterLabel")

        self._chk_schedule.toggled.connect(
            lambda chk: self._time_edit.setEnabled(chk)
        )

        sch_layout.addWidget(self._chk_schedule)
        sch_layout.addWidget(self._lbl_target_time)
        sch_layout.addWidget(self._time_edit)
        sch_layout.addWidget(self._lbl_sched_countdown)
        sch_layout.addStretch()
        root.addWidget(self._grp_schedule)

        # ── Start / Stop ──────────────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        self._btn_start = QPushButton(tr("▶  Start  ({key})", key=self._start_key))
        self._btn_start.setObjectName("startButton")
        self._btn_start.setMinimumHeight(44)
        self._btn_stop  = QPushButton(tr("■  Stop  ({key})", key=self._stop_key))
        self._btn_stop.setObjectName("stopButton")
        self._btn_stop.setMinimumHeight(44)
        self._btn_stop.setEnabled(False)
        btn_row.addWidget(self._btn_start)
        btn_row.addWidget(self._btn_stop)
        root.addLayout(btn_row)

        # ── Status bar ────────────────────────────────────────────────
        status_row = QHBoxLayout()
        self._lbl_status   = QLabel(tr("Status: Idle"))
        self._lbl_status.setObjectName("statusLabel")
        self._lbl_progress = QLabel("")
        self._lbl_progress.setObjectName("counterLabel")
        status_row.addWidget(self._lbl_status)
        status_row.addStretch()
        status_row.addWidget(self._lbl_progress)
        root.addLayout(status_row)

        # ── Connect signals ───────────────────────────────────────────
        # Wrap _add_step in lambda so Qt's clicked(bool) arg is not passed as x
        self._btn_add.clicked.connect(lambda: self._add_step())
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

    def _make_item(self, text: str) -> QTableWidgetItem:
        item = QTableWidgetItem(str(text))
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        return item

    def _add_step(
        self,
        x: int = 0,
        y: int = 0,
        button: str = "left",
        mode: str = "single",
        delay: int = 500,
        desc: str = "",
    ) -> None:
        """Append a new step row cleanly using plain QTableWidgetItems."""
        self._table.setSortingEnabled(False)

        btn_val  = button.lower() if button.lower() in ("left", "right") else "left"
        mode_val = mode.lower()   if mode.lower() in ("single", "double") else "single"

        row = self._table.rowCount()
        self._table.insertRow(row)
        self._table.setItem(row, COL_X,     self._make_item(str(int(x))))
        self._table.setItem(row, COL_Y,     self._make_item(str(int(y))))
        self._table.setItem(row, COL_BTN,   self._make_item(btn_val))
        self._table.setItem(row, COL_MODE,  self._make_item(mode_val))
        self._table.setItem(row, COL_DELAY, self._make_item(str(int(delay))))
        self._table.setItem(row, COL_DESC,  QTableWidgetItem(desc))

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
            item_a = self._table.takeItem(a, col)
            item_b = self._table.takeItem(b, col)
            self._table.setItem(a, col, item_b)
            self._table.setItem(b, col, item_a)

    def _clear_all(self) -> None:
        self._table.setRowCount(0)

    def _pick_step_coord(self) -> None:
        """Capture a screen coordinate and always append a new step row."""
        result = pick_coordinate()
        if result is None:
            return
        x, y = result
        self._add_step(x=x, y=y)

    def _get_steps(self) -> list[MacroStep]:
        steps: list[MacroStep] = []
        for row in range(self._table.rowCount()):
            def _int(col: int, default: int = 0) -> int:
                item = self._table.item(row, col)
                try:
                    return int(item.text()) if item else default
                except (ValueError, AttributeError):
                    return default

            x     = _int(COL_X)
            y     = _int(COL_Y)
            delay = _int(COL_DELAY, 500)

            btn_item = self._table.item(row, COL_BTN)
            btn = (btn_item.text().lower() if btn_item else "left")
            if btn not in ("left", "right"):
                btn = "left"

            mode_item = self._table.item(row, COL_MODE)
            mode = (mode_item.text().lower() if mode_item else "single")
            if mode not in ("single", "double"):
                mode = "single"

            desc_item = self._table.item(row, COL_DESC)
            desc = desc_item.text() if desc_item else ""

            steps.append(MacroStep(
                x=x, y=y, button=btn, mode=mode,
                delay_after_ms=delay, description=desc,
            ))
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
            QMessageBox.critical(
                self, tr("Error"),
                tr("Invalid or corrupt macro file.") + f"\n{exc}",
            )
            return

        self._table.setRowCount(0)
        for s in steps:
            self._add_step(
                x=s.x, y=s.y,
                button=s.button,
                mode=s.mode,
                delay=s.delay_after_ms,
                desc=s.description,
            )
        QMessageBox.information(self, tr("Info"), tr("Macro loaded successfully."))

    # ==================================================================
    # Worker cleanup & Playback control
    # ==================================================================

    def _cleanup_worker(self) -> None:
        if self._worker is not None:
            if self._worker.isRunning():
                self._worker.stop()
                self._worker.wait(1000)
            try:
                self._worker.step_done.disconnect()
                self._worker.loop_done.disconnect()
                self._worker.finished_all.disconnect()
                self._worker.error.disconnect()
            except TypeError:
                pass
            self._worker.deleteLater()
            self._worker = None

    def is_active(self) -> bool:
        return bool(
            (self._worker and self._worker.isRunning()) or self._is_waiting_schedule
        )

    def set_hotkey_labels(self, start_key: str, stop_key: str) -> None:
        self._start_key = start_key.upper()
        self._stop_key  = stop_key.upper()
        self._btn_start.setText(tr("▶  Start  ({key})", key=self._start_key))
        self._btn_stop.setText(tr("■  Stop  ({key})", key=self._stop_key))

    def start_macro(self) -> None:
        if self.is_active():
            return
        steps = self._get_steps()
        if not steps:
            QMessageBox.information(
                self, tr("Info"),
                tr("Add at least one step before starting."),
            )
            return

        if self._chk_schedule.isChecked():
            self._start_scheduled_wait()
            return

        self._launch_worker()

    def _start_scheduled_wait(self) -> None:
        now_dt = QDateTime.currentDateTime()
        target_dt = QDateTime(QDate.currentDate(), self._time_edit.time())
        if target_dt <= now_dt:
            target_dt = target_dt.addDays(1)
        self._target_dt = target_dt

        self._is_waiting_schedule = True
        self._btn_start.setEnabled(False)
        self._btn_stop.setEnabled(True)
        self._chk_schedule.setEnabled(False)
        self._time_edit.setEnabled(False)

        if self._schedule_timer is None:
            self._schedule_timer = QTimer(self)
            self._schedule_timer.timeout.connect(self._check_schedule_time)

        self._check_schedule_time()
        self._schedule_timer.start(200)
        self.started.emit()

    def _check_schedule_time(self) -> None:
        if not self._is_waiting_schedule or self._target_dt is None:
            return

        now_dt = QDateTime.currentDateTime()
        if now_dt >= self._target_dt:
            self._stop_schedule_timer()
            self._lbl_sched_countdown.setText(tr("Scheduled time reached! Starting..."))
            self._launch_worker()
            return

        secs_diff = max(0, int(now_dt.secsTo(self._target_dt)))
        rem_h = secs_diff // 3600
        rem_m = (secs_diff % 3600) // 60
        rem_s = secs_diff % 60
        rem_str = f"{rem_h:02d}:{rem_m:02d}:{rem_s:02d}"
        target_str = self._target_dt.time().toString("HH:mm:ss")
        self._lbl_status.setText(
            tr("Waiting for {time} (Remaining: {rem})", time=target_str, rem=rem_str)
        )
        self._lbl_sched_countdown.setText(f"⏳ -{rem_str}")

    def _stop_schedule_timer(self) -> None:
        if self._schedule_timer and self._schedule_timer.isActive():
            self._schedule_timer.stop()
        self._is_waiting_schedule = False
        self._target_dt = None
        self._chk_schedule.setEnabled(True)
        self._time_edit.setEnabled(self._chk_schedule.isChecked())
        self._lbl_sched_countdown.setText("")

    def _launch_worker(self) -> None:
        steps = self._get_steps()
        if not steps:
            self._btn_start.setEnabled(True)
            self._btn_stop.setEnabled(False)
            self._lbl_status.setText(tr("Status: Idle"))
            return

        self._cleanup_worker()

        repeat_mode  = "continuous" if self._rb_cont_macro.isChecked() else "count"
        repeat_count = self._spin_loops.value()
        humanize     = self._chk_humanize.isChecked()

        self._worker = MacroWorker(
            steps=steps,
            repeat_mode=repeat_mode,
            repeat_count=repeat_count,
            humanize=humanize,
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
        if not self.is_active():
            return
        if self._is_waiting_schedule:
            self._stop_schedule_timer()
        if self._worker:
            self._worker.stop()

        self._btn_start.setEnabled(True)
        self._btn_stop.setEnabled(False)
        self._lbl_status.setText(tr("Status: Stopped"))
        self.stopped.emit()

    def shutdown(self) -> None:
        """Stop all timers and wait for background worker before app exit."""
        self._stop_schedule_timer()
        self._cleanup_worker()

    # ==================================================================
    # Worker signals
    # ==================================================================

    def _on_step_done(self, step_idx: int, loop: int) -> None:
        total = self._table.rowCount()
        self._lbl_progress.setText(
            tr("Loop {loop}  |  Step {cur}/{total}", loop=loop, cur=step_idx + 1, total=total)
        )
        self._table.selectRow(step_idx)

    def _on_loop_done(self, loop: int) -> None:
        self._lbl_progress.setText(tr("Loop {loop} complete", loop=loop))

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
        self._box_steps.setTitle(tr("Steps"))
        self._table.setHorizontalHeaderLabels([
            tr("X"), tr("Y"), tr("Button"), tr("Mode"),
            tr("Delay (ms)"), tr("Description"),
        ])
        self._table.viewport().update()
        self._table.resizeColumnsToContents()

        self._btn_add.setText("➕  " + tr("Add Step"))
        self._btn_remove.setText("➖  " + tr("Remove Step"))
        self._btn_up.setText("↑  "  + tr("Move Up"))
        self._btn_down.setText("↓  " + tr("Move Down"))
        self._btn_clear.setText("🗑  " + tr("Clear All"))
        self._btn_pick_step.setText("🎯  " + tr("Pick from screen"))
        self._btn_export.setText("💾  " + tr("Export JSON"))
        self._btn_import.setText("📂  " + tr("Import JSON"))

        self._box_rep.setTitle(tr("Repeat macro"))
        self._rb_cont_macro.setText(tr("Continuously"))
        self._rb_count_macro.setText(tr("Count:"))

        self._box_hum.setTitle(tr("Humanize Clicks"))
        self._chk_humanize.setText(
            tr("Add ±10-20% interval jitter and ±3px position noise")
        )

        self._grp_schedule.setTitle(tr("Scheduled Start"))
        self._chk_schedule.setText(tr("Enable Scheduled Start"))
        self._lbl_target_time.setText(tr("Target Time:"))

        self._btn_start.setText(tr("▶  Start  ({key})", key=self._start_key))
        self._btn_stop.setText(tr("■  Stop  ({key})", key=self._stop_key))

        if self._is_waiting_schedule and self._target_dt is not None:
            self._check_schedule_time()
        else:
            running = self._worker is not None and self._worker.isRunning()
            self._lbl_status.setText(
                tr("Status: Running") if running else tr("Status: Idle")
            )
