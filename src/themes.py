"""
themes.py — Dark (Catppuccin Mocha-inspired) and Light QSS stylesheets.
"""
from __future__ import annotations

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

QMainWindow, QDialog {
    background-color: #1e1e2e;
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
    padding: 6px 18px;
    font-weight: 500;
    min-height: 26px;
}
QPushButton:hover {
    background-color: #45475a;
    border-color: #585b70;
}
QPushButton:pressed {
    background-color: #1e1e2e;
}
QPushButton:disabled {
    background-color: #25253a;
    color: #585b70;
    border-color: #313244;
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
    margin-top: 14px;
    padding: 10px 8px 8px 8px;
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

/* ── Input fields ── */
QSpinBox, QDoubleSpinBox, QLineEdit {
    background-color: #181825;
    color: #cdd6f4;
    border: 1px solid #45475a;
    border-radius: 6px;
    padding: 5px 8px;
    selection-background-color: #cba6f7;
    selection-color: #1e1e2e;
}
QSpinBox:focus, QDoubleSpinBox:focus, QLineEdit:focus {
    border-color: #cba6f7;
    background-color: #1a1a28;
}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
    background-color: #313244;
    border: none;
    width: 18px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover {
    background-color: #45475a;
}
QSpinBox::up-arrow    { image: none; }
QSpinBox::down-arrow  { image: none; }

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

QMainWindow, QDialog {
    background-color: #f4f4f8;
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
    padding: 6px 18px;
    font-weight: 500;
    min-height: 26px;
}
QPushButton:hover {
    background-color: #d8d8e6;
    border-color: #aaaacc;
}
QPushButton:pressed { background-color: #cbcbdc; }
QPushButton:disabled { background-color: #ebebf0; color: #aaaabc; border-color: #d5d5e0; }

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
    margin-top: 14px;
    padding: 10px 8px 8px 8px;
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

/* ── Input fields ── */
QSpinBox, QDoubleSpinBox, QLineEdit {
    background-color: white;
    color: #1a1a2e;
    border: 1px solid #c5c5d5;
    border-radius: 6px;
    padding: 5px 8px;
    selection-background-color: #7c3aed;
    selection-color: white;
}
QSpinBox:focus, QDoubleSpinBox:focus, QLineEdit:focus {
    border-color: #7c3aed;
}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {
    background-color: #ebebf0;
    border: none;
    width: 18px;
}
QSpinBox::up-button:hover, QSpinBox::down-button:hover,
QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover {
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


def apply_theme(app, dark: bool = True) -> None:
    """Apply dark or light QSS to the QApplication."""
    app.setStyleSheet(DARK_QSS if dark else LIGHT_QSS)
