"""
tab_basic.py — "Basic Clicker" tab.

Features & fixes:
  - Explicit QButtonGroup for every radio-button group.
  - Proper ClickerWorker lifecycle cleanup before each run and on shutdown.
  - Target Window (Background) mode enables X/Y + Pick from screen and auto-fills
    the selected window's screen center so background clicking works out of the box.
  - Scheduled Start anchors a concrete QDateTime target (immune to 1s CPU lag).
  - Dynamic Start/Stop button labels reflecting custom hotkeys.
  - 100% English / Arabic (RTL) retranslation of all controls and group titles.
"""
from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal, QTime, QDate, QDateTime, QTimer
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QGroupBox, QRadioButton, QCheckBox, QSpinBox,
    QPushButton, QLabel, QButtonGroup,
    QMessageBox, QTimeEdit,
)

from src.i18n import tr
from src.clicker_engine import ClickConfig, ClickerWorker
from src.coord_picker import pick_coordinate
from src.window_picker import WindowPickerDialog, get_window_center


class BasicTab(QWidget):
    """Main 'Basic Clicker' tab widget."""

    started = pyqtSignal()
    stopped = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._worker: Optional[ClickerWorker] = None
        self._target_hwnd: int = 0
        self._target_title: str = ""
        self._schedule_timer: Optional[QTimer] = None
        self._is_waiting_schedule: bool = False
        self._target_dt: Optional[QDateTime] = None
        self._start_key: str = "F5"
        self._stop_key: str = "F6"
        self._last_click_count: int = 0
        self._build_ui()

    # ==================================================================
    # UI construction
    # ==================================================================

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(7)
        root.setContentsMargins(14, 10, 14, 10)

        # ── Row 1: Click Type & Click Mode ────────────────────────────
        row1 = QHBoxLayout()
        row1.setSpacing(10)

        # Click Type
        self._box_type = QGroupBox(tr("Click Type"))
        type_layout = QHBoxLayout(self._box_type)
        self._rb_left  = QRadioButton(tr("Left Click"))
        self._rb_right = QRadioButton(tr("Right Click"))
        self._rb_left.setChecked(True)
        type_layout.addWidget(self._rb_left)
        type_layout.addWidget(self._rb_right)
        self._grp_type = QButtonGroup(self)
        self._grp_type.addButton(self._rb_left)
        self._grp_type.addButton(self._rb_right)
        row1.addWidget(self._box_type)

        # Click Mode
        self._box_mode = QGroupBox(tr("Click Mode"))
        mode_layout = QHBoxLayout(self._box_mode)
        self._rb_single = QRadioButton(tr("Single Click"))
        self._rb_double = QRadioButton(tr("Double Click"))
        self._rb_single.setChecked(True)
        mode_layout.addWidget(self._rb_single)
        mode_layout.addWidget(self._rb_double)
        self._grp_mode = QButtonGroup(self)
        self._grp_mode.addButton(self._rb_single)
        self._grp_mode.addButton(self._rb_double)
        row1.addWidget(self._box_mode)

        root.addLayout(row1)

        # ── Interval ──────────────────────────────────────────────────
        self._box_interval = QGroupBox(tr("Click Interval"))
        int_layout = QHBoxLayout(self._box_interval)
        int_layout.setSpacing(8)

        def _spin(max_val: int) -> QSpinBox:
            s = QSpinBox()
            s.setRange(0, max_val)
            s.setFixedWidth(74)
            s.setAlignment(Qt.AlignmentFlag.AlignCenter)
            return s

        self._spin_h  = _spin(99)
        self._spin_m  = _spin(59)
        self._spin_s  = _spin(59)
        self._spin_ms = _spin(99999)
        self._spin_ms.setValue(100)

        self._lbl_h  = QLabel(tr("Hours"))
        self._lbl_m  = QLabel(tr("Minutes"))
        self._lbl_s  = QLabel(tr("Seconds"))
        self._lbl_ms = QLabel(tr("Milliseconds"))

        interval_items = [
            (self._spin_h,  self._lbl_h),
            (self._spin_m,  self._lbl_m),
            (self._spin_s,  self._lbl_s),
            (self._spin_ms, self._lbl_ms),
        ]
        for idx, (spin, lbl) in enumerate(interval_items):
            col = QVBoxLayout()
            col.setSpacing(2)
            lbl.setObjectName("sectionLabel")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            col.addWidget(spin)
            col.addWidget(lbl)
            int_layout.addLayout(col)
            if idx < len(interval_items) - 1:
                sep = QLabel(":")
                sep.setObjectName("sectionLabel")
                sep.setAlignment(Qt.AlignmentFlag.AlignCenter)
                int_layout.addWidget(sep)

        int_layout.addStretch()
        root.addWidget(self._box_interval)

        # ── Repeat & Humanize (side-by-side for generous vertical room) ─
        row_rep_hum = QHBoxLayout()
        row_rep_hum.setSpacing(10)

        self._box_repeat = QGroupBox(tr("Repeat"))
        rep_layout = QVBoxLayout(self._box_repeat)
        rep_layout.setSpacing(6)

        self._rb_continuous = QRadioButton(tr("Repeat continuously until stopped"))
        self._rb_continuous.setChecked(True)
        rep_layout.addWidget(self._rb_continuous)

        row_count = QHBoxLayout()
        self._rb_count = QRadioButton(tr("Repeat"))
        self._spin_repeat = QSpinBox()
        self._spin_repeat.setRange(1, 999999)
        self._spin_repeat.setValue(10)
        self._spin_repeat.setFixedWidth(90)
        self._spin_repeat.setEnabled(False)
        self._lbl_times = QLabel(tr("times"))
        row_count.addWidget(self._rb_count)
        row_count.addWidget(self._spin_repeat)
        row_count.addWidget(self._lbl_times)
        row_count.addStretch()
        rep_layout.addLayout(row_count)

        self._grp_repeat = QButtonGroup(self)
        self._grp_repeat.addButton(self._rb_continuous)
        self._grp_repeat.addButton(self._rb_count)
        self._rb_continuous.toggled.connect(
            lambda checked: self._spin_repeat.setEnabled(not checked)
        )
        row_rep_hum.addWidget(self._box_repeat, stretch=3)

        self._box_human = QGroupBox(tr("Humanize Clicks"))
        hum_layout = QVBoxLayout(self._box_human)
        self._chk_humanize = QCheckBox(
            tr("Add ±10-20% interval jitter\nand ±3px position noise")
        )
        hum_layout.addWidget(self._chk_humanize)
        hum_layout.addStretch()
        row_rep_hum.addWidget(self._box_human, stretch=2)

        root.addLayout(row_rep_hum)

        # ── Click Location ────────────────────────────────────────────
        self._box_loc = QGroupBox(tr("Click Location"))
        loc_layout = QVBoxLayout(self._box_loc)
        loc_layout.setSpacing(8)

        self._rb_current = QRadioButton(tr("Current mouse location"))
        self._rb_current.setChecked(True)
        loc_layout.addWidget(self._rb_current)

        row_fixed = QHBoxLayout()
        row_fixed.setSpacing(8)
        self._rb_fixed = QRadioButton(tr("Specific Coordinates"))
        self._spin_x = QSpinBox()
        self._spin_x.setRange(-99999, 99999)
        self._spin_x.setFixedWidth(86)
        self._spin_x.setMinimumHeight(28)
        self._spin_x.setEnabled(False)
        self._spin_y = QSpinBox()
        self._spin_y.setRange(-99999, 99999)
        self._spin_y.setFixedWidth(86)
        self._spin_y.setMinimumHeight(28)
        self._spin_y.setEnabled(False)
        self._lbl_x = QLabel(tr("X:"))
        self._lbl_y = QLabel(tr("Y:"))
        self._btn_pick = QPushButton(tr("Pick from screen"))
        self._btn_pick.setEnabled(False)
        self._btn_pick.clicked.connect(self._pick_coords)
        row_fixed.addWidget(self._rb_fixed)
        row_fixed.addWidget(self._lbl_x)
        row_fixed.addWidget(self._spin_x)
        row_fixed.addWidget(self._lbl_y)
        row_fixed.addWidget(self._spin_y)
        row_fixed.addWidget(self._btn_pick)
        row_fixed.addStretch()
        loc_layout.addLayout(row_fixed)

        row_window = QHBoxLayout()
        row_window.setSpacing(8)
        self._rb_window = QRadioButton(tr("Target Window (Background)"))
        self._lbl_window = QLabel(tr("No window selected"))
        self._lbl_window.setObjectName("sectionLabel")
        self._lbl_window.setEnabled(False)
        self._btn_window = QPushButton(tr("Select Window"))
        self._btn_window.setEnabled(False)
        self._btn_window.clicked.connect(self._pick_window)
        row_window.addWidget(self._rb_window)
        row_window.addWidget(self._lbl_window)
        row_window.addWidget(self._btn_window)
        row_window.addStretch()
        loc_layout.addLayout(row_window)

        self._grp_loc = QButtonGroup(self)
        self._grp_loc.addButton(self._rb_current)
        self._grp_loc.addButton(self._rb_fixed)
        self._grp_loc.addButton(self._rb_window)

        def _loc_toggled() -> None:
            fixed = self._rb_fixed.isChecked()
            win   = self._rb_window.isChecked()
            # Enable X/Y & Pick in BOTH fixed and background window modes so
            # users can click any exact coordinate inside the target window.
            use_coords = fixed or win
            self._spin_x.setEnabled(use_coords)
            self._spin_y.setEnabled(use_coords)
            self._btn_pick.setEnabled(use_coords)
            self._lbl_window.setEnabled(win)
            self._btn_window.setEnabled(win)

        self._rb_current.toggled.connect(_loc_toggled)
        self._rb_fixed.toggled.connect(_loc_toggled)
        self._rb_window.toggled.connect(_loc_toggled)

        root.addWidget(self._box_loc)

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

        # ── Start / Stop buttons ──────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        self._btn_start = QPushButton(tr("▶  Start  ({key})", key=self._start_key))
        self._btn_start.setObjectName("startButton")
        self._btn_start.setMinimumHeight(44)
        self._btn_stop  = QPushButton(tr("■  Stop  ({key})", key=self._stop_key))
        self._btn_stop.setObjectName("stopButton")
        self._btn_stop.setMinimumHeight(44)
        self._btn_stop.setEnabled(False)
        self._btn_start.clicked.connect(self.start_clicking)
        self._btn_stop.clicked.connect(self.stop_clicking)
        btn_row.addWidget(self._btn_start)
        btn_row.addWidget(self._btn_stop)
        root.addLayout(btn_row)

        # ── Status / counter ──────────────────────────────────────────
        status_row = QHBoxLayout()
        self._lbl_status  = QLabel(tr("Status: Idle"))
        self._lbl_status.setObjectName("statusLabel")
        self._lbl_counter = QLabel(tr("Clicks: {n}", n=0))
        self._lbl_counter.setObjectName("counterLabel")
        status_row.addWidget(self._lbl_status)
        status_row.addStretch()
        status_row.addWidget(self._lbl_counter)
        root.addLayout(status_row)

        root.addStretch()

    # ==================================================================
    # Private helpers
    # ==================================================================

    def _pick_coords(self) -> None:
        """Open the multi-monitor overlay and write captured X/Y into spinboxes."""
        result = pick_coordinate()
        if result is not None:
            self._spin_x.setValue(result[0])
            self._spin_y.setValue(result[1])

    def _pick_window(self) -> None:
        dlg = WindowPickerDialog(self)
        if dlg.exec() == WindowPickerDialog.DialogCode.Accepted and dlg.selected:
            self._target_hwnd, self._target_title = dlg.selected
            title = self._target_title[:42] + ("…" if len(self._target_title) > 42 else "")
            self._lbl_window.setText(title)
            # Pre-fill X/Y with the window's screen center so background clicking
            # immediately targets inside the window (user can still pick any point).
            center = get_window_center(self._target_hwnd)
            if center is not None:
                self._spin_x.setValue(center[0])
                self._spin_y.setValue(center[1])

    def _build_config(self) -> ClickConfig:
        h  = self._spin_h.value()
        m  = self._spin_m.value()
        s  = self._spin_s.value()
        ms = self._spin_ms.value()
        total_ms = ((h * 3600) + (m * 60) + s) * 1000 + ms
        if total_ms == 0:
            total_ms = 1

        if self._rb_window.isChecked():
            loc_mode = "window"
        elif self._rb_fixed.isChecked():
            loc_mode = "fixed"
        else:
            loc_mode = "current"

        repeat_mode = "continuous" if self._rb_continuous.isChecked() else "count"

        return ClickConfig(
            click_type    = "left" if self._rb_left.isChecked() else "right",
            click_mode    = "single" if self._rb_single.isChecked() else "double",
            interval_ms   = total_ms,
            repeat_mode   = repeat_mode,
            repeat_count  = self._spin_repeat.value(),
            location_mode = loc_mode,
            fixed_x       = self._spin_x.value(),
            fixed_y       = self._spin_y.value(),
            target_hwnd   = self._target_hwnd,
            target_title  = self._target_title,
            humanize      = self._chk_humanize.isChecked(),
        )

    def _cleanup_worker(self) -> None:
        """Disconnect and discard the previous worker to prevent signal leaks."""
        if self._worker is not None:
            if self._worker.isRunning():
                self._worker.stop()
                self._worker.wait(1000)
            try:
                self._worker.click_done.disconnect()
                self._worker.finished_all.disconnect()
                self._worker.error.disconnect()
            except TypeError:
                pass
            self._worker.deleteLater()
            self._worker = None

    # ==================================================================
    # Public API — also called by MainWindow hotkey signals
    # ==================================================================

    def is_active(self) -> bool:
        return bool(
            (self._worker and self._worker.isRunning()) or self._is_waiting_schedule
        )

    def set_hotkey_labels(self, start_key: str, stop_key: str) -> None:
        self._start_key = start_key.upper()
        self._stop_key  = stop_key.upper()
        self._btn_start.setText(tr("▶  Start  ({key})", key=self._start_key))
        self._btn_stop.setText(tr("■  Stop  ({key})", key=self._stop_key))

    def start_clicking(self) -> None:
        if self.is_active():
            return

        if self._rb_window.isChecked() and not self._target_hwnd:
            QMessageBox.warning(
                self, tr("Warning"), tr("Please select a target window first.")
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
        self._cleanup_worker()

        cfg = self._build_config()
        self._last_click_count = 0
        self._worker = ClickerWorker(cfg)
        self._worker.click_done.connect(self._on_click_done)
        self._worker.finished_all.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

        self._btn_start.setEnabled(False)
        self._btn_stop.setEnabled(True)
        self._lbl_status.setText(tr("Status: Running"))
        self._lbl_counter.setText(tr("Clicks: {n}", n=0))
        self.started.emit()

    def stop_clicking(self) -> None:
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

    def _on_click_done(self, count: int) -> None:
        self._last_click_count = count
        self._lbl_counter.setText(tr("Clicks: {n}", n=count))

    def _on_finished(self) -> None:
        self._btn_start.setEnabled(True)
        self._btn_stop.setEnabled(False)
        self._lbl_status.setText(tr("Status: Idle"))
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
        self._box_type.setTitle(tr("Click Type"))
        self._rb_left.setText(tr("Left Click"))
        self._rb_right.setText(tr("Right Click"))

        self._box_mode.setTitle(tr("Click Mode"))
        self._rb_single.setText(tr("Single Click"))
        self._rb_double.setText(tr("Double Click"))

        self._box_interval.setTitle(tr("Click Interval"))
        self._lbl_h.setText(tr("Hours"))
        self._lbl_m.setText(tr("Minutes"))
        self._lbl_s.setText(tr("Seconds"))
        self._lbl_ms.setText(tr("Milliseconds"))

        self._box_repeat.setTitle(tr("Repeat"))
        self._rb_continuous.setText(tr("Repeat continuously until stopped"))
        self._rb_count.setText(tr("Repeat"))
        self._lbl_times.setText(tr("times"))

        self._box_loc.setTitle(tr("Click Location"))
        self._rb_current.setText(tr("Current mouse location"))
        self._rb_fixed.setText(tr("Specific Coordinates"))
        self._lbl_x.setText(tr("X:"))
        self._lbl_y.setText(tr("Y:"))
        self._btn_pick.setText(tr("Pick from screen"))
        self._rb_window.setText(tr("Target Window (Background)"))
        if not self._target_hwnd:
            self._lbl_window.setText(tr("No window selected"))
        self._btn_window.setText(tr("Select Window"))

        self._box_human.setTitle(tr("Humanize Clicks"))
        self._chk_humanize.setText(
            tr("Add ±10-20% interval jitter\nand ±3px position noise")
        )

        self._grp_schedule.setTitle(tr("Scheduled Start"))
        self._chk_schedule.setText(tr("Enable Scheduled Start"))
        self._lbl_target_time.setText(tr("Target Time:"))

        self._btn_start.setText(tr("▶  Start  ({key})", key=self._start_key))
        self._btn_stop.setText(tr("■  Stop  ({key})", key=self._stop_key))
        self._lbl_counter.setText(tr("Clicks: {n}", n=self._last_click_count))

        if self._is_waiting_schedule and self._target_dt is not None:
            self._check_schedule_time()
        else:
            running = self._worker is not None and self._worker.isRunning()
            self._lbl_status.setText(
                tr("Status: Running") if running else tr("Status: Idle")
            )
