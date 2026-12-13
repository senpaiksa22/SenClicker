@echo off
setlocal
REM ============================================================
REM  SenClicker — Windows Portable Build (PyInstaller --onefile)
REM  Run from the project root:  build_windows.bat
REM ============================================================

echo [SenClicker] Installing / upgrading build dependencies...
python -m pip install --upgrade pyinstaller pywin32 keyboard PyQt6
if errorlevel 1 goto :error

echo [SenClicker] Generating multi-size Lavender Gloss icon.ico...
python -c "from src.app import export_icon_ico; print('Saved:', export_icon_ico('icon.ico'))"
if errorlevel 1 goto :error

echo [SenClicker] Cleaning previous build...
if exist build rmdir /s /q build
if exist dist\SenClicker.exe del /f /q dist\SenClicker.exe

echo [SenClicker] Building portable executable...
python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onefile ^
  --windowed ^
  --name SenClicker ^
  --icon icon.ico ^
  --add-data "icon.ico;." ^
  --hidden-import win32api ^
  --hidden-import win32gui ^
  --hidden-import win32con ^
  --hidden-import win32process ^
  --hidden-import PyQt6.QtNetwork ^
  --hidden-import keyboard ^
  main.py
if errorlevel 1 goto :error

echo.
echo [SenClicker] Done! Portable executable is ready at:  dist\SenClicker.exe
pause
exit /b 0

:error
echo.
echo [SenClicker] Build failed! Check the error output above.
pause
exit /b 1
