@echo off
setlocal
REM ============================================================
REM  SenClicker — Windows Dark Mode Bilingual Installer Build
REM  Uses PyInstaller (--onedir) + Inno Setup 6 (EN + AR RTL)
REM ============================================================

echo [SenClicker] Reading APP_VERSION from src/__init__.py...
for /f "delims=" %%v in ('python -c "import src; print(src.APP_VERSION)"') do set "APP_VERSION=%%v"
if "%APP_VERSION%"=="" (
    echo [ERROR] Failed to read APP_VERSION from src/__init__.py
    pause
    exit /b 1
)
echo [SenClicker] Building installer v%APP_VERSION% ...

echo [SenClicker] Locating Inno Setup 6 (ISCC.exe)...
set "ISCC="
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" if exist "C:\Program Files (x86)\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" if exist "C:\Program Files\Inno Setup 6\ISCC.exe" set "ISCC=C:\Program Files\Inno Setup 6\ISCC.exe"
if "%ISCC%"=="" (
    echo [ERROR] Inno Setup 6 not found. Install it from https://jrsoftware.org/isinfo.php
    pause
    exit /b 1
)

echo [SenClicker] Generating icon.ico and branded dark wizard banners...
python installer\make_assets.py
if errorlevel 1 goto :error

echo [SenClicker] Building PyInstaller --onedir bundle...
if exist build rmdir /s /q build
if exist dist\SenClicker rmdir /s /q dist\SenClicker
python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --onedir ^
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
  --collect-all velopack ^
  main.py
if errorlevel 1 goto :error

echo [SenClicker] Compiling Inno Setup 6 Dark Wizard (11 Languages)...
"%ISCC%" /DAppVersion=%APP_VERSION% installer.iss
if errorlevel 1 goto :error

echo.
echo ============================================================
echo [SenClicker] Done! Installer ready at:
echo   installer_output\SenClicker-%APP_VERSION%-Setup.exe
echo ============================================================
pause
exit /b 0

:error
echo.
echo [SenClicker] Build failed! Check the error output above.
pause
exit /b 1
