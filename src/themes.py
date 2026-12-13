"""
themes.py — Dark (Catppuccin Mocha-inspired) and Light QSS stylesheets.
"""
from __future__ import annotations

import sys
from typing import Optional

_IS_DARK: bool = True

DARK_QSS = """
/* ======================================================
   SenClicker — Dark Theme (Catppuccin Mocha palette)
   ====================================================== */

QWidget {
    background-color: #1e1e2e;
    color: #cdd6f4;
    font-family: 'Segoe UI', 'Noto Sans', 'Ubuntu', sans-serif;
    font-size: 13px;
}

QMainWindow {
    background-color: transparent;
}

QDialog {
    background-color: #1e1e2e;
}

/* ── Frameless window container (Kairos-style integrated chrome) ── */
QFrame#windowFrame {
    background-color: #1e1e2e;
    border: 1px solid #313244;
    border-radius: 10px;
}
QFrame#windowFrame[maximized="true"] {
    border: none;
    border-radius: 0px;
}

QWidget#titleBar {
    background-color: #181825;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
    border-bottom: 1px solid #313244;
}
QFrame#windowFrame[maximized="true"] QWidget#titleBar {
    border-top-left-radius: 0px;
    border-top-right-radius: 0px;
}
QWidget#titleBar QLabel {
    background-color: transparent;
}
QLabel#appTitle {
    color: #cdd6f4;
    font-size: 14px;
    font-weight: 700;
}

/* Integrated navigation tab pills */
QPushButton#navTab {
    background-color: transparent;
    color: #a6adc8;
    border: none;
    border-radius: 7px;
    padding: 5px 14px;
    min-height: 24px;
    font-weight: 600;
    font-size: 12.5px;
}
QPushButton#navTab:hover {
    background-color: #25253a;
    color: #cdd6f4;
}
QPushButton#navTab:checked {
    background-color: #cba6f7;
    color: #1e1e2e;
    font-weight: 700;
}

/* Frameless window control buttons (—, □, ×) */
QPushButton#winCtrlBtn, QPushButton#winCloseBtn {
    background-color: transparent;
    color: #a6adc8;
    border: none;
    border-radius: 6px;
    padding: 0px;
    min-height: 28px;
    min-width: 34px;
    max-width: 34px;
    font-size: 13px;
    font-weight: 500;
}
QPushButton#winCtrlBtn:hover {
    background-color: #313244;
    color: #cdd6f4;
}
QPushButton#winCloseBtn:hover {
    background-color: #f38ba8;
    color: #1e1e2e;
}

/* Integrated bottom status bar */
QWidget#bottomBar {
    background-color: #181825;
    border-bottom-left-radius: 9px;
    border-bottom-right-radius: 9px;
    border-top: 1px solid #313244;
}
QFrame#windowFrame[maximized="true"] QWidget#bottomBar {
    border-bottom-left-radius: 0px;
    border-bottom-right-radius: 0px;
}
QWidget#bottomBar QLabel {
    background-color: transparent;
}

/* ── Tab widget ── */
QTabWidget::pane {
    border: 1px solid #313244;
    border-radius: 8px;
    background-color: #1e1e2e;
    top: -1px;
}
QTabBar::tab {
    background-color: #181825;
    color: #a6adc8;
    padding: 9px 22px;
    border: none;
    border-bottom: 2px solid transparent;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 2px;
    font-weight: 500;
}
QTabBar::tab:selected {
    background-color: #1e1e2e;
    color: #cba6f7;
    border-bottom: 2px solid #cba6f7;
}
QTabBar::tab:hover:!selected {
    background-color: #2a2a3c;
    color: #cdd6f4;
}

/* ── Buttons ── */
QPushButton {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 7px;
    padding: 5px 14px;
    font-weight: 500;
    min-height: 24px;
}
QPushButton#toolBtn {
    padding: 5px 10px;
    min-height: 24px;
    font-size: 12.5px;
}
QPushButton:hover {
    background-color: #45475a;
    border-color: #585b70;
}
QPushButton:pressed {
    background-color: #1e1e2e;
}
QPushButton:checked {
    background-color: #cba6f7;
    color: #1e1e2e;
    border-color: #cba6f7;
    font-weight: 700;
}
QPushButton:disabled {
    background-color: #25253a;
    color: #585b70;
    border-color: #313244;
}

/* Status bar & Always-on-Top pill button */
QStatusBar {
    background-color: #181825;
    border-top: 1px solid #313244;
    padding: 2px 6px;
}
QStatusBar::item {
    border: none;
}
QStatusBar QLabel {
    background-color: transparent;
}
QPushButton#pinButton {
    background-color: #25253a;
    border: 1px solid #45475a;
    border-radius: 5px;
    padding: 2px 10px;
    min-height: 20px;
    font-size: 12px;
    margin: 2px 4px;
}
QPushButton#pinButton:hover {
    background-color: #313244;
    border-color: #cba6f7;
}
QPushButton#pinButton:checked {
    background-color: #cba6f7;
    color: #1e1e2e;
    border-color: #cba6f7;
}

/* Start button */
QPushButton#startButton {
    background-color: #a6e3a1;
    color: #1e1e2e;
    font-weight: 700;
    border: none;
    font-size: 14px;
    border-radius: 8px;
    padding: 10px 24px;
}
QPushButton#startButton:hover   { background-color: #94e2d5; }
QPushButton#startButton:pressed { background-color: #74c7ec; }
QPushButton#startButton:disabled {
    background-color: #313244;
    color: #585b70;
}

/* Stop button */
QPushButton#stopButton {
    background-color: #f38ba8;
    color: #1e1e2e;
    font-weight: 700;
    border: none;
    font-size: 14px;
    border-radius: 8px;
    padding: 10px 24px;
}
QPushButton#stopButton:hover   { background-color: #eba0ac; }
QPushButton#stopButton:pressed { background-color: #fab387; }
QPushButton#stopButton:disabled {
    background-color: #313244;
    color: #585b70;
}

/* ── Group boxes ── */
QGroupBox {
    border: 1px solid #313244;
    border-radius: 9px;
    margin-top: 10px;
    padding: 10px 10px 8px 10px;
    font-weight: 600;
    color: #a6adc8;
    font-size: 12px;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 5px;
    color: #a6adc8;
}
QGroupBox QLabel, QGroupBox QRadioButton, QGroupBox QCheckBox {
    background-color: transparent;
}

/* ── Input fields ── */
QSpinBox, QDoubleSpinBox, QTimeEdit, QLineEdit {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 5px 8px;
    selection-background-color: #cba6f7;
    selection-color: #1e1e2e;
}
QSpinBox:focus, QDoubleSpinBox:focus, QTimeEdit:focus, QLineEdit:focus {
    border-color: #cba6f7;
    background-color: #1a1a28;
}
QSpinBox:disabled, QDoubleSpinBox:disabled, QTimeEdit:disabled, QLineEdit:disabled {
    background-color: #232334;
    color: #585b70;
    border-color: #313244;
}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
QTimeEdit::up-button, QTimeEdit::down-button {
    background-color: #313244;
    border: none;
    width: 18px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover,
QTimeEdit::up-button:hover, QTimeEdit::down-button:hover {
    background-color: #45475a;
}
QSpinBox::up-arrow, QTimeEdit::up-arrow      { image: none; }
QSpinBox::down-arrow, QTimeEdit::down-arrow  { image: none; }

/* ── Radio / Check boxes ── */
QRadioButton {
    color: #cdd6f4;
    spacing: 8px;
}
QRadioButton::indicator {
    width: 15px; height: 15px;
    border: 2px solid #45475a;
    border-radius: 8px;
    background-color: #181825;
}
QRadioButton::indicator:checked {
    background-color: #cba6f7;
    border-color: #cba6f7;
}
QRadioButton::indicator:hover { border-color: #cba6f7; }

QCheckBox {
    color: #cdd6f4;
    spacing: 8px;
}
QCheckBox::indicator {
    width: 15px; height: 15px;
    border: 2px solid #45475a;
    border-radius: 4px;
    background-color: #181825;
}
QCheckBox::indicator:checked {
    background-color: #cba6f7;
    border-color: #cba6f7;
}
QCheckBox::indicator:hover { border-color: #cba6f7; }

/* ── Labels ── */
QLabel { color: #cdd6f4; }
QLabel#statusLabel  { color: #a6e3a1; font-weight: 700; font-size: 13px; }
QLabel#counterLabel { color: #89dceb; font-size: 12px; }
QLabel#sectionLabel { color: #a6adc8; font-weight: 600; font-size: 12px; }

/* ── Table ── */
QTableWidget {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 7px;
    gridline-color: #2a2a3e;
    outline: none;
}
QTableWidget::item { padding: 5px 8px; }
QTableWidget::item:selected {
    background-color: #45475a;
    color: #cdd6f4;
}
QHeaderView::section {
    background-color: #313244;
    color: #a6adc8;
    padding: 7px 8px;
    border: none;
    border-right: 1px solid #1e1e2e;
    font-weight: 600;
    font-size: 12px;
}

/* ── Scrollbars ── */
QScrollBar:vertical {
    background-color: #181825;
    width: 8px;
    border-radius: 4px;
    margin: 0;
}
QScrollBar::handle:vertical {
    background-color: #45475a;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover { background-color: #585b70; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal {
    background-color: #181825;
    height: 8px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background-color: #45475a;
    border-radius: 4px;
    min-width: 24px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

/* ── ComboBox ── */
QComboBox {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 5px 8px;
    min-height: 26px;
}
QComboBox:focus { border-color: #cba6f7; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    background-color: #181825;
    color: #cdd6f4;
    selection-background-color: #cba6f7;
    selection-color: #1e1e2e;
    border: 1px solid #45475a;
    border-radius: 4px;
    outline: none;
}

/* ── List widget ── */
QListWidget {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #313244;
    border-radius: 7px;
    outline: none;
}
QListWidget::item { padding: 6px 10px; }
QListWidget::item:selected {
    background-color: #cba6f7;
    color: #1e1e2e;
    border-radius: 5px;
}
QListWidget::item:hover { background-color: #313244; }

/* ── Menus ── */
QMenuBar { background-color: #181825; color: #cdd6f4; }
QMenuBar::item:selected { background-color: #313244; }
QMenu {
    background-color: #1e1e2e;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 7px;
    padding: 4px;
}
QMenu::item:selected {
    background-color: #313244;
    border-radius: 4px;
}
QMenu::separator {
    height: 1px;
    background-color: #313244;
    margin: 4px 8px;
}

/* ── Tooltip ── */
QToolTip {
    background-color: #313244;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 5px;
    padding: 5px 9px;
}

/* ── Splitter ── */
QSplitter::handle { background-color: #313244; }

/* ── Frame ── */
QFrame[frameShape="4"], QFrame[frameShape="5"] {
    color: #313244;
}
"""

LIGHT_QSS = """
/* ======================================================
   SenClicker — Light Theme (Fluent / Material-inspired)
   ====================================================== */

QWidget {
    background-color: #f4f4f8;
    color: #1a1a2e;
    font-family: 'Segoe UI', 'Noto Sans', 'Ubuntu', sans-serif;
    font-size: 13px;
}

QMainWindow {
    background-color: transparent;
}

QDialog {
    background-color: #f4f4f8;
}

/* ── Frameless window container (Kairos-style integrated chrome) ── */
QFrame#windowFrame {
    background-color: #f4f4f8;
    border: 1px solid #d5d5e0;
    border-radius: 10px;
}
QFrame#windowFrame[maximized="true"] {
    border: none;
    border-radius: 0px;
}

QWidget#titleBar {
    background-color: #ebebf0;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
    border-bottom: 1px solid #d5d5e0;
}
QFrame#windowFrame[maximized="true"] QWidget#titleBar {
    border-top-left-radius: 0px;
    border-top-right-radius: 0px;
}
QWidget#titleBar QLabel {
    background-color: transparent;
}
QLabel#appTitle {
    color: #1a1a2e;
    font-size: 14px;
    font-weight: 700;
}

/* Integrated navigation tab pills */
QPushButton#navTab {
    background-color: transparent;
    color: #555566;
    border: none;
    border-radius: 7px;
    padding: 5px 14px;
    min-height: 24px;
    font-weight: 600;
    font-size: 12.5px;
}
QPushButton#navTab:hover {
    background-color: #dddde8;
    color: #1a1a2e;
}
QPushButton#navTab:checked {
    background-color: #7c3aed;
    color: white;
    font-weight: 700;
}

/* Frameless window control buttons (—, □, ×) */
QPushButton#winCtrlBtn, QPushButton#winCloseBtn {
    background-color: transparent;
    color: #555566;
    border: none;
    border-radius: 6px;
    padding: 0px;
    min-height: 28px;
    min-width: 34px;
    max-width: 34px;
    font-size: 13px;
    font-weight: 500;
}
QPushButton#winCtrlBtn:hover {
    background-color: #d8d8e6;
    color: #1a1a2e;
}
QPushButton#winCloseBtn:hover {
    background-color: #dc2626;
    color: white;
}

/* Integrated bottom status bar */
QWidget#bottomBar {
    background-color: #ebebf0;
    border-bottom-left-radius: 9px;
    border-bottom-right-radius: 9px;
    border-top: 1px solid #d5d5e0;
}
QFrame#windowFrame[maximized="true"] QWidget#bottomBar {
    border-bottom-left-radius: 0px;
    border-bottom-right-radius: 0px;
}
QWidget#bottomBar QLabel {
    background-color: transparent;
}

/* ── Tab widget ── */
QTabWidget::pane {
    border: 1px solid #d5d5e0;
    border-radius: 8px;
    background-color: #f4f4f8;
    top: -1px;
}
QTabBar::tab {
    background-color: #ebebf0;
    color: #555566;
    padding: 9px 22px;
    border: none;
    border-bottom: 2px solid transparent;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    margin-right: 2px;
    font-weight: 500;
}
QTabBar::tab:selected {
    background-color: #f4f4f8;
    color: #7c3aed;
    border-bottom: 2px solid #7c3aed;
}
QTabBar::tab:hover:!selected {
    background-color: #dddde8;
    color: #1a1a2e;
}

/* ── Buttons ── */
QPushButton {
    background-color: #e5e5ed;
    color: #1a1a2e;
    border: 1px solid #c5c5d5;
    border-radius: 7px;
    padding: 5px 14px;
    font-weight: 500;
    min-height: 24px;
}
QPushButton#toolBtn {
    padding: 5px 10px;
    min-height: 24px;
    font-size: 12.5px;
}
QPushButton:hover {
    background-color: #d8d8e6;
    border-color: #aaaacc;
}
QPushButton:pressed { background-color: #cbcbdc; }
QPushButton:checked {
    background-color: #7c3aed;
    color: white;
    border-color: #7c3aed;
    font-weight: 700;
}
QPushButton:disabled { background-color: #ebebf0; color: #aaaabc; border-color: #d5d5e0; }

/* Status bar & Always-on-Top pill button */
QStatusBar {
    background-color: #ebebf0;
    border-top: 1px solid #d5d5e0;
    padding: 2px 6px;
}
QStatusBar::item {
    border: none;
}
QStatusBar QLabel {
    background-color: transparent;
}
QPushButton#pinButton {
    background-color: white;
    border: 1px solid #c5c5d5;
    border-radius: 5px;
    padding: 2px 10px;
    min-height: 20px;
    font-size: 12px;
    margin: 2px 4px;
}
QPushButton#pinButton:hover {
    background-color: #e5e5ed;
    border-color: #7c3aed;
}
QPushButton#pinButton:checked {
    background-color: #7c3aed;
    color: white;
    border-color: #7c3aed;
}

/* Start button */
QPushButton#startButton {
    background-color: #16a34a;
    color: white;
    font-weight: 700;
    border: none;
    font-size: 14px;
    border-radius: 8px;
    padding: 10px 24px;
}
QPushButton#startButton:hover   { background-color: #15803d; }
QPushButton#startButton:pressed { background-color: #166534; }
QPushButton#startButton:disabled { background-color: #d0d0d8; color: #888899; }

/* Stop button */
QPushButton#stopButton {
    background-color: #dc2626;
    color: white;
    font-weight: 700;
    border: none;
    font-size: 14px;
    border-radius: 8px;
    padding: 10px 24px;
}
QPushButton#stopButton:hover   { background-color: #b91c1c; }
QPushButton#stopButton:pressed { background-color: #991b1b; }
QPushButton#stopButton:disabled { background-color: #d0d0d8; color: #888899; }

/* ── Group boxes ── */
QGroupBox {
    border: 1px solid #d5d5e0;
    border-radius: 9px;
    margin-top: 10px;
    padding: 10px 10px 8px 10px;
    font-weight: 600;
    color: #555566;
    font-size: 12px;
    background-color: #fafafc;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 12px;
    padding: 0 5px;
    background-color: #fafafc;
    color: #555566;
}
QGroupBox QLabel, QGroupBox QRadioButton, QGroupBox QCheckBox {
    background-color: transparent;
}

/* ── Input fields ── */
QSpinBox, QDoubleSpinBox, QTimeEdit, QLineEdit {
    background-color: white;
    color: #1a1a2e;
    border: 1px solid #c5c5d5;
    border-radius: 6px;
    padding: 5px 8px;
    selection-background-color: #7c3aed;
    selection-color: white;
}
QSpinBox:focus, QDoubleSpinBox:focus, QTimeEdit:focus, QLineEdit:focus {
    border-color: #7c3aed;
}
QSpinBox:disabled, QDoubleSpinBox:disabled, QTimeEdit:disabled, QLineEdit:disabled {
    background-color: #ebebf0;
    color: #9999aa;
    border-color: #d5d5e0;
}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button,
QTimeEdit::up-button, QTimeEdit::down-button {
    background-color: #ebebf0;
    border: none;
    width: 18px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover,
QTimeEdit::up-button:hover, QTimeEdit::down-button:hover {
    background-color: #dddde8;
}

/* ── Radio / Check boxes ── */
QRadioButton { color: #1a1a2e; spacing: 8px; }
QRadioButton::indicator {
    width: 15px; height: 15px;
    border: 2px solid #c5c5d5;
    border-radius: 8px;
    background-color: white;
}
QRadioButton::indicator:checked {
    background-color: #7c3aed;
    border-color: #7c3aed;
}
QRadioButton::indicator:hover { border-color: #7c3aed; }

QCheckBox { color: #1a1a2e; spacing: 8px; }
QCheckBox::indicator {
    width: 15px; height: 15px;
    border: 2px solid #c5c5d5;
    border-radius: 4px;
    background-color: white;
}
QCheckBox::indicator:checked {
    background-color: #7c3aed;
    border-color: #7c3aed;
}
QCheckBox::indicator:hover { border-color: #7c3aed; }

/* ── Labels ── */
QLabel { color: #1a1a2e; }
QLabel#statusLabel  { color: #16a34a; font-weight: 700; font-size: 13px; }
QLabel#counterLabel { color: #0369a1; font-size: 12px; }
QLabel#sectionLabel { color: #555566; font-weight: 600; font-size: 12px; }

/* ── Table ── */
QTableWidget {
    background-color: white;
    color: #1a1a2e;
    border: 1px solid #d5d5e0;
    border-radius: 7px;
    gridline-color: #ebebf0;
    outline: none;
}
QTableWidget::item { padding: 5px 8px; }
QTableWidget::item:selected {
    background-color: #7c3aed;
    color: white;
}
QHeaderView::section {
    background-color: #f0f0f5;
    color: #555566;
    padding: 7px 8px;
    border: none;
    border-right: 1px solid #d5d5e0;
    border-bottom: 1px solid #d5d5e0;
    font-weight: 600;
    font-size: 12px;
}

/* ── Scrollbars ── */
QScrollBar:vertical {
    background-color: #f0f0f5;
    width: 8px;
    border-radius: 4px;
}
QScrollBar::handle:vertical {
    background-color: #c5c5d5;
    border-radius: 4px;
    min-height: 24px;
}
QScrollBar::handle:vertical:hover { background-color: #aaaacc; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal {
    background-color: #f0f0f5;
    height: 8px;
    border-radius: 4px;
}
QScrollBar::handle:horizontal {
    background-color: #c5c5d5;
    border-radius: 4px;
    min-width: 24px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

/* ── ComboBox ── */
QComboBox {
    background-color: white;
    color: #1a1a2e;
    border: 1px solid #c5c5d5;
    border-radius: 6px;
    padding: 5px 8px;
    min-height: 26px;
}
QComboBox:focus { border-color: #7c3aed; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    background-color: white;
    color: #1a1a2e;
    selection-background-color: #7c3aed;
    selection-color: white;
    border: 1px solid #c5c5d5;
    border-radius: 4px;
    outline: none;
}

/* ── List widget ── */
QListWidget {
    background-color: white;
    color: #1a1a2e;
    border: 1px solid #d5d5e0;
    border-radius: 7px;
    outline: none;
}
QListWidget::item { padding: 6px 10px; }
QListWidget::item:selected {
    background-color: #7c3aed;
    color: white;
    border-radius: 5px;
}
QListWidget::item:hover { background-color: #ebebf0; }

/* ── Menus ── */
QMenuBar { background-color: #ebebf0; color: #1a1a2e; }
QMenuBar::item:selected { background-color: #d5d5e0; }
QMenu {
    background-color: white;
    color: #1a1a2e;
    border: 1px solid #d5d5e0;
    border-radius: 7px;
    padding: 4px;
}
QMenu::item:selected { background-color: #ebebf0; border-radius: 4px; }
QMenu::separator { height: 1px; background-color: #ebebf0; margin: 4px 8px; }

/* ── Tooltip ── */
QToolTip {
    background-color: white;
    color: #1a1a2e;
    border: 1px solid #d5d5e0;
    border-radius: 5px;
    padding: 5px 9px;
}

/* ── Frame ── */
QFrame[frameShape="4"], QFrame[frameShape="5"] { color: #d5d5e0; }
"""


def is_dark_theme() -> bool:
    """Return True if dark mode is currently active."""
    return _IS_DARK


def apply_win11_rounded_corners(widget) -> None:
    """Enable native Windows 11 rounded corners on a frameless top-level window."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        hwnd = int(widget.winId())
        DWMWA_WINDOW_CORNER_PREFERENCE = 33
        DWMWCP_ROUND = 2
        val = ctypes.c_int(DWMWCP_ROUND)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, ctypes.byref(val), ctypes.sizeof(val)
        )
    except Exception:
        pass


def apply_win11_titlebar_theme(widget, dark: Optional[bool] = None) -> None:
    """
    Paint a dialog's native Windows 11 title bar with SenClicker's exact Dark or
    Light theme colors so popups never flash a white title bar in Dark Mode.
    """
    if sys.platform != "win32":
        return
    use_dark = _IS_DARK if dark is None else dark
    try:
        import ctypes
        hwnd = int(widget.winId())
        dwmapi = ctypes.windll.dwmapi

        # 20 = DWMWA_USE_IMMERSIVE_DARK_MODE
        dark_val = ctypes.c_int(1 if use_dark else 0)
        dwmapi.DwmSetWindowAttribute(
            hwnd, 20, ctypes.byref(dark_val), ctypes.sizeof(dark_val)
        )
        # 35 = DWMWA_CAPTION_COLOR (COLORREF = 0x00BBGGRR)
        caption_color = ctypes.c_int(0x00251818 if use_dark else 0x00F0EBEB)
        dwmapi.DwmSetWindowAttribute(
            hwnd, 35, ctypes.byref(caption_color), ctypes.sizeof(caption_color)
        )
        # 36 = DWMWA_TEXT_COLOR (COLORREF = 0x00BBGGRR)
        text_color = ctypes.c_int(0x00F4D6CD if use_dark else 0x002E1A1A)
        dwmapi.DwmSetWindowAttribute(
            hwnd, 36, ctypes.byref(text_color), ctypes.sizeof(text_color)
        )
    except Exception:
        pass


def apply_theme(app, dark: bool = True, rtl: bool = False) -> None:
    """Apply dark or light QSS to the QApplication (Qt handles RTL mirroring natively)."""
    global _IS_DARK
    _IS_DARK = dark
    app.setStyleSheet(DARK_QSS if dark else LIGHT_QSS)
