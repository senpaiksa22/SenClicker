@echo off
REM ============================================================
REM  SenClicker — Windows build script (PyInstaller one-file exe)
REM  Run from the project root:  build_windows.bat
REM ============================================================

echo [SenClicker] Installing / upgrading build tools...
pip install --upgrade pyinstaller pywin32 keyboard PyQt6

echo [SenClicker] Building executable...

pyinstaller ^
  --onefile ^
  --windowed ^
  --name SenClicker ^
  --icon NONE ^
  --add-data "src;src" ^
  --hidden-import PyQt6.QtCore ^
  --hidden-import PyQt6.QtGui ^
  --hidden-import PyQt6.QtWidgets ^
  --hidden-import PyQt6.sip ^
  --hidden-import win32api ^
  --hidden-import win32gui ^
  --hidden-import win32con ^
  --hidden-import win32process ^
  --hidden-import keyboard ^
  --hidden-import ctypes ^
  --hidden-import ctypes.wintypes ^
  --collect-all PyQt6 ^
  main.py

echo.
echo [SenClicker] Done!  Executable is in:  dist\SenClicker.exe
pause
