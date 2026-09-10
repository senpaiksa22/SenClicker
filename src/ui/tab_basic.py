"""
tab_basic.py — "Basic Clicker" tab.

Controls:
  - Click type:  Left / Right
  - Click mode:  Single / Double
  - Interval:    Hours + Minutes + Seconds + Milliseconds spinboxes
  - Repeat:      Continuous OR N times
  - Location:    Current cursor / Fixed XY / Background window
  - Humanize:    checkbox
  - Start / Stop buttons
  - Status label + click counter
"""
from __future__ import annotations

from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QGroupBox, QRadioButton, QCheckBox, QSpinBox,
    QPushButton, QLabel, QFrame, QSizePolicy,
    QMessageBox,
)

from src.i18n import tr
from src.clicker_engine import ClickConfig, ClickerWorker
from src.coord_picker import pick_coordinate
from src.window_picker import WindowPickerDialog


class BasicTab(QWidget):
    """Main 'Basic Clicker' tab widget."""

    # Emitted so MainWindow can propagate to hotkey manager etc.
    started = pyqtSignal()
    stopped = pyqtSignal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._worker: Optional[ClickerWorker] = None
        self._target_hwnd:  int = 0
        self._target_title: str = ""
        self._build_ui()

    # ==================================================================
    # UI construction
    # ==================================================================

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setSpacing(10)
        root.setContentsMargins(14, 14, 14, 14)

        # ── Row 1: Click Type & Click Mode ────────────────────────────
        row1 = QHBoxLayout()
        row1.setSpacing(10)

        # Click Type
        grp_type = QGroupBox(tr("Click Type"))
        type_layout = QHBoxLayout(grp_type)
        self._rb_left  = QRadioButton(tr("Left Click"))
        self._rb_right = QRadioButton(tr("Right Click"))
        self._rb_left.setChecked(True)
        type_layout.addWidget(self._rb_left)
        type_layout.addWidget(self._rb_right)
        row1.addWidget(grp_type)

        # Click Mode
        grp_mode = QGroupBox(tr("Click Mode"))
        mode_layout = QHBoxLayout(grp_mode)
        self._rb_single = QRadioButton(tr("Single Click"))
        self._rb_double = QRadioButton(tr("Double Click"))
        self._rb_single.setChecked(True)
        mode_layout.addWidget(self._rb_single)
        mode_layout.addWidget(self._rb_double)
        row1.addWidget(grp_mode)

        root.addLayout(row1)

        # ── Interval ──────────────────────────────────────────────────
        grp_interval = QGroupBox(tr("Click Interval"))
        int_layout = QHBoxLayout(grp_interval)
        int_layout.setSpacing(8)

        def _spin(max_val: int) -> QSpinBox:
            s = QSpinBox()
            s.setRange(0, max_val)
            s.setFixedWidth(72)
            s.setAlignment(Qt.AlignmentFlag.AlignCenter)
            return s

        self._spin_h   = _spin(99)
        self._spin_m   = _spin(59)
        self._spin_s   = _spin(59)
        self._spin_ms  = _spin(99999)
        self._spin_ms.setValue(100)

        for spin, label in [
            (self._spin_h,  tr("Hours")),
            (self._spin_m,  tr("Minutes")),
            (self._spin_s,  tr("Seconds")),
            (self._spin_ms, tr("Milliseconds")),
        ]:
            col = QVBoxLayout()
            col.setSpacing(2)
            lbl = QLabel(label)
            lbl.setObjectName("sectionLabel")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            col.addWidget(spin)
            col.addWidget(lbl)
            int_layout.addLayout(col)
            if label != tr("Milliseconds"):
                sep = QLabel(":")
                sep.setObjectName("sectionLabel")
                sep.setAlignment(Qt.AlignmentFlag.AlignCenter)
                int_layout.addWidget(sep)

        int_layout.addStretch()
        root.addWidget(grp_interval)

        # ── Repeat ────────────────────────────────────────────────────
        grp_repeat = QGroupBox(tr("Repeat"))
        rep_layout = QVBoxLayout(grp_repeat)
        rep_layout.setSpacing(6)

        self._rb_continuous = QRadioButton(tr("Repeat continuously until stopped"))
        self._rb_continuous.setChecked(True)

        row_count = QHBoxLayout()
        self._rb_count = QRadioButton(tr("Repeat"))
        self._spin_repeat = QSpinBox()
        self._spin_repeat.setRange(1, 999999)
        self._spin_repeat.setValue(10)
        self._spin_repeat.setFixedWidth(90)
        self._spin_repeat.setEnabled(False)
        lbl_times = QLabel(tr("times"))
        row_count.addWidget(self._rb_count)
        row_count.addWidget(self._spin_repeat)
        row_count.addWidget(lbl_times)
        row_count.addStretch()

        self._rb_continuous.toggled.connect(
            lambda chk: self._spin_repeat.setEnabled(not chk)
        )

        rep_layout.addWidget(self._rb_continuous)
        rep_layout.addLayout(row_count)
        root.addWidget(grp_repeat)

        # ── Click Location ────────────────────────────────────────────
        grp_loc = QGroupBox(tr("Click Location"))
        loc_layout = QVBoxLayout(grp_loc)
        loc_layout.setSpacing(6)

        self._rb_current = QRadioButton(tr("Current mouse location"))
        self._rb_current.setChecked(True)

        row_fixed = QHBoxLayout()
        self._rb_fixed = QRadioButton(tr("Specific Coordinates"))
        self._spin_x = QSpinBox()
        self._spin_x.setRange(-9999, 99999)
        self._spin_x.setFixedWidth(80)
        self._spin_x.setEnabled(False)
        self._spin_y = QSpinBox()
        self._spin_y.setRange(-9999, 99999)
        self._spin_y.setFixedWidth(80)
        self._spin_y.setEnabled(False)
        lbl_x = QLabel(tr("X:"))
        lbl_y = QLabel(tr("Y:"))
        self._btn_pick = QPushButton(tr("Pick from screen"))
        self._btn_pick.setEnabled(False)
        self._btn_pick.clicked.connect(self._pick_coords)
        row_fixed.addWidget(self._rb_fixed)
        row_fixed.addWidget(lbl_x)
        row_fixed.addWidget(self._spin_x)
        row_fixed.addWidget(lbl_y)
        row_fixed.addWidget(self._spin_y)
        row_fixed.addWidget(self._btn_pick)
        row_fixed.addStretch()

        row_window = QHBoxLayout()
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

        # Wire radio buttons
        def _loc_toggled() -> None:
            fixed = self._rb_fixed.isChecked()
            win   = self._rb_window.isChecked()
            self._spin_x.setEnabled(fixed)
            self._spin_y.setEnabled(fixed)
            self._btn_pick.setEnabled(fixed)
            self._lbl_window.setEnabled(win)
            self._btn_window.setEnabled(win)

        self._rb_current.toggled.connect(_loc_toggled)
        self._rb_fixed.toggled.connect(_loc_toggled)
        self._rb_window.toggled.connect(_loc_toggled)

        loc_layout.addWidget(self._rb_current)
        loc_layout.addLayout(row_fixed)
        loc_layout.addLayout(row_window)
        root.addWidget(grp_loc)

        # ── Humanize ──────────────────────────────────────────────────
        grp_human = QGroupBox(tr("Humanize Clicks"))
        hum_layout = QVBoxLayout(grp_human)
        self._chk_humanize = QCheckBox(
            tr("Add ±10-20% interval jitter and ±3px position noise")
        )
        hum_layout.addWidget(self._chk_humanize)
        root.addWidget(grp_human)

        # ── Start / Stop buttons ──────────────────────────────────────
        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)
        self._btn_start = QPushButton(tr("▶  Start  (F5)"))
        self._btn_start.setObjectName("startButton")
        self._btn_start.setMinimumHeight(44)
        self._btn_stop  = QPushButton(tr("■  Stop  (F6)"))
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
        result = pick_coordinate()
        if result:
            self._spin_x.setValue(result[0])
            self._spin_y.setValue(result[1])

    def _pick_window(self) -> None:
        dlg = WindowPickerDialog(self)
        if dlg.exec() == WindowPickerDialog.DialogCode.Accepted and dlg.selected:
            self._target_hwnd, self._target_title = dlg.selected
            # Truncate long titles
            title = self._target_title[:40] + ("…" if len(self._target_title) > 40 else "")
            self._lbl_window.setText(title)

    def _build_config(self) -> ClickConfig:
        h  = self._spin_h.value()
        m  = self._spin_m.value()
        s  = self._spin_s.value()
        ms = self._spin_ms.value()
        total_ms = ((h * 3600) + (m * 60) + s) * 1000 + ms
        if total_ms == 0:
            total_ms = 1  # safety floor

        if self._rb_window.isChecked():
            loc_mode = "window"
        elif self._rb_fixed.isChecked():
            loc_mode = "fixed"
        else:
            loc_mode = "current"

        return ClickConfig(
            click_type    = "left" if self._rb_left.isChecked() else "right",
            click_mode    = "single" if self._rb_single.isChecked() else "double",
            interval_ms   = total_ms,
            repeat_mode   = "continuous" if self._rb_continuous.isChecked() else "count",
            repeat_count  = self._spin_repeat.value(),
            location_mode = loc_mode,
            fixed_x       = self._spin_x.value(),
            fixed_y       = self._spin_y.value(),
            target_hwnd   = self._target_hwnd,
            target_title  = self._target_title,
            humanize      = self._chk_humanize.isChecked(),
        )

    # ==================================================================
    # Public API — called by MainWindow hotkey signals too
    # ==================================================================

    def start_clicking(self) -> None:
        if self._worker and self._worker.isRunning():
            return

        cfg = self._build_config()
        self._worker = ClickerWorker(cfg, parent=self)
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
        if self._worker:
            self._worker.stop()
        self._btn_start.setEnabled(True)
        self._btn_stop.setEnabled(False)
        self._lbl_status.setText(tr("Status: Stopped"))
        self.stopped.emit()

    # ==================================================================
    # Worker signals
    # ==================================================================

    def _on_click_done(self, count: int) -> None:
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
    # Language refresh (called by MainWindow after lang change)
    # ==================================================================

    def retranslate(self) -> None:
        self._rb_left.setText(tr("Left Click"))
        self._rb_right.setText(tr("Right Click"))
        self._rb_single.setText(tr("Single Click"))
        self._rb_double.setText(tr("Double Click"))
        self._rb_continuous.setText(tr("Repeat continuously until stopped"))
        self._rb_count.setText(tr("Repeat"))
        self._rb_current.setText(tr("Current mouse location"))
        self._rb_fixed.setText(tr("Specific Coordinates"))
        self._rb_window.setText(tr("Target Window (Background)"))
        self._btn_pick.setText(tr("Pick from screen"))
        self._btn_window.setText(tr("Select Window"))
        self._chk_humanize.setText(
            tr("Add ±10-20% interval jitter and ±3px position noise")
        )
        self._btn_start.setText(tr("▶  Start  (F5)"))
        self._btn_stop.setText(tr("■  Stop  (F6)"))

        running = self._worker and self._worker.isRunning()
        self._lbl_status.setText(
            tr("Status: Running") if running else tr("Status: Idle")
        )
