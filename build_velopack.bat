@echo off
setlocal
REM ============================================================
REM  SenClicker — Velopack Installer & Auto-Update Release Build
REM  Produces one-click Setup.exe + GitHub Releases update feed
REM
REM  Prerequisites:
REM    1. Python 3.10+
REM    2. .NET SDK + Velopack CLI:  dotnet tool install -g vpk
REM ============================================================

echo [SenClicker] Reading APP_VERSION from src/__init__.py...
for /f "delims=" %%v in ('python -c "import src; print(src.APP_VERSION)"') do set "APP_VERSION=%%v"
if "%APP_VERSION%"=="" (
    echo [ERROR] Failed to read APP_VERSION from src/__init__.py
    pause
    exit /b 1
)
echo [SenClicker] Building version %APP_VERSION% ...

echo [SenClicker] Checking Velopack CLI (vpk)...
set "VPK_CMD=vpk"
where vpk >nul 2>&1
if errorlevel 1 (
    if exist "%USERPROFILE%\.dotnet\tools\vpk.exe" (
        set "VPK_CMD=%USERPROFILE%\.dotnet\tools\vpk.exe"
    ) else if exist "%USERPROFILE%\.dotnet\tools\vpk.cmd" (
        set "VPK_CMD=%USERPROFILE%\.dotnet\tools\vpk.cmd"
    ) else (
        echo [ERROR] 'vpk' CLI was not found.
        echo Install .NET SDK and run:  dotnet tool install -g vpk
        pause
        exit /b 1
    )
)

echo [SenClicker] Installing / upgrading build dependencies...
python -m pip install --upgrade pyinstaller velopack pywin32 keyboard PyQt6
if errorlevel 1 goto :error

echo [SenClicker] Generating multi-size Lavender Gloss icon.ico...
python -c "from src.app import export_icon_ico; print('Saved:', export_icon_ico('icon.ico'))"
if errorlevel 1 goto :error

echo [SenClicker] Cleaning previous PyInstaller build...
if exist build rmdir /s /q build
if exist dist\SenClicker rmdir /s /q dist\SenClicker

echo [SenClicker] Building PyInstaller --onedir bundle (required by Velopack)...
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

echo [SenClicker] Packing Velopack release into Releases\ ...
call "%VPK_CMD%" pack ^
  --packId SenClicker ^
  --packVersion %APP_VERSION% ^
  --runtime win-x64 ^
  --packDir dist\SenClicker ^
  --mainExe SenClicker.exe ^
  --icon icon.ico ^
  --packTitle "SenClicker" ^
  --packAuthors "senpaiksa22" ^
  --outputDir Releases
if errorlevel 1 goto :error

echo.
echo ============================================================
echo [SenClicker] Velopack release v%APP_VERSION% built in: Releases\
echo.
echo Upload ALL files inside Releases\ to GitHub Release v%APP_VERSION%:
echo   - SenClicker-win-Setup.exe     (One-click installer, no UAC)
echo   - SenClicker-win-Portable.zip  (Portable archive)
echo   - SenClicker-%APP_VERSION%-full.nupkg
echo   - releases.win.json            (Auto-update manifest)
echo ============================================================
pause
exit /b 0

:error
echo.
echo [SenClicker] Build failed! Check the error output above.
pause
exit /b 1
