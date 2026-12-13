# SenClicker

> A fast, modern, native desktop **Auto Clicker & Macro Sequencer** built with **Python + PyQt6** for **Windows 11 & Linux** — featuring a sleek frameless integrated title bar, background window clicking, scheduled execution, anti-detection humanization, **Single-Instance** tray restoration, bilingual **English / Arabic (RTL)** UI, Dark & Light themes, and a modern **11-language Dark Mode Windows installer**.

<p align="center">
  <a href="README.ar.md"><b>🇸🇦 اقرأ التوثيق الكامل بالعربية (Arabic README)</b></a>
</p>

---

## Features

- **Core Clicking Engine**
  - Left / Right click and Single / Double click modes.
  - Flexible interval builder (`Hours : Minutes : Seconds : Milliseconds`).
  - Repeat continuously or an exact number of times.
  - Customizable global Start / Stop hotkeys (default `F5` / `F6`), with `Stop` acting as a universal emergency kill-switch across all tabs.
- **Click Locations & Background Window Mode**
  - Click at live cursor position or specific physical coordinates across **multi-monitor & High-DPI (125%–200%)** displays.
  - Multi-monitor crosshair coordinate picker + live `X / Y` readout in the status bar.
  - **Target Window (Background Clicking):** send clicks directly to a specific running window (`ScreenToClient` + `PostMessage` on Windows, `XSendEvent` on Linux X11) while you continue using your PC normally.
- **Macro / Sequential Clicker**
  - Build multi-step click sequences with per-step `X`, `Y`, `Button (Left/Right)`, `Mode (Single/Double)`, `Delay (ms)`, and `Description`.
  - Loop continuously or `N` times.
  - Export and Import portable `.json` macro files across Windows and Linux.
- **Scheduled Start (System Clock Trigger)**
  - Arm Basic Clicker or Macros to launch automatically at an exact `HH:mm:ss` system clock time with a live countdown timer.
- **Humanize Clicks**
  - Optional ±10–20% interval jitter and ±3 px position noise.
- **Clean Native UX**
  - Native **PyQt6** desktop GUI with a frameless integrated title bar, Windows 11 rounded corners, and DWM-themed dialogs (no Electron, no browser wrapper).
  - **Dark Mode** (Catppuccin Mocha) & **Light Mode** with custom **Lavender Gloss** icon.
  - Full **English (LTR)** & **Arabic (RTL)** interface switching.
  - **Single-Instance Guard:** prevents duplicate instances/tray icons via Windows Named Mutex and instantly restores & focuses the running window even when hidden in the System Tray.
  - **Always on Top** pin toggle and clean **System Tray** minimization.
  - **Zero auto-saved config files** — every launch starts completely clean.
- **Professional Installer & Update Checks**
  - Modern **Inno Setup 6 Dark Mode Installer** (`SenClicker-1.1.0-Setup.exe`) supporting **11 languages** (including Arabic RTL), UAC-free per-user installation, and optional Desktop shortcut.
  - Built-in **Check for Updates** from GitHub Releases (plus optional **Velopack** packaging script).

---

## Download & Install (Windows, macOS & Linux)

Download the build matching your operating system from the [**Latest Release**](https://github.com/senpaiksa22/SenClicker/releases/latest):

| Platform | Architecture | Format | File |
| :--- | :---: | :--- | :--- |
| **🪟 Windows 10 / 11** | `x64` (64-bit) | **Installer** *(Dark Mode · 11 Languages · Zero UAC)* | `SenClicker-v1.1.0-Windows-x64-Setup.exe` |
| **🪟 Windows 10 / 11** | `x64` (64-bit) | **Portable** *(No install · Extract & Run)* | `SenClicker-v1.1.0-Windows-x64-Portable.zip` |
| **🍎 macOS** | `arm64` *(Apple Silicon M1–M4)* | **Disk Image (`.dmg`)** | `SenClicker-v1.1.0-macOS-arm64.dmg` |
| **🍎 macOS** | `x64` *(Intel Mac)* | **Disk Image (`.dmg`)** | `SenClicker-v1.1.0-macOS-x64.dmg` |
| **🐧 Linux** | `x64` (64-bit) | **Tarball (`.tar.gz`)** *(includes `install-desktop.sh`)* | `SenClicker-v1.1.0-Linux-x64.tar.gz` |
| **🔐 Checksums** | All | **SHA-256 Verification** | `SHA256SUMS.txt` |

> **Windows Note:** If you want to automate clicks inside an app or game running *as Administrator*, launch SenClicker as Administrator as well (Windows UIPI security restriction). *(PyQt6 officially supports 64-bit Windows only.)*
>
> **macOS Note (First Launch):** Because this open-source app is unsigned, macOS Gatekeeper may show a warning on first open. Drag `SenClicker.app` to `Applications` and run:
> ```bash
> xattr -cr /Applications/SenClicker.app
> ```
> Then grant **Accessibility** permission in **System Settings → Privacy & Security → Accessibility** so macOS allows mouse automation. *(Note: macOS restricts silent background window clicking, so use Current Cursor or Fixed Coordinates mode on macOS.)*
>
> **Linux Note:** Extract the `.tar.gz` and run `./install-desktop.sh` to add SenClicker to your application menu, or run `./SenClicker` directly.

---

## Run from Source

### Requirements
- Python 3.10+

```bash
git clone https://github.com/senpaiksa22/SenClicker.git
cd SenClicker
pip install -r requirements.txt
python main.py
```

> **Linux (Wayland) Note:** Global hotkeys via the `keyboard` library require elevated privileges on Wayland (`sudo`) or an X11 session. The rest of the UI works without elevation.

---

## Building & Publishing Releases

### Option 1: Windows Dark Mode Installer Wizard (Inno Setup 6 — 11 Languages)

Requires [Inno Setup 6.6+](https://jrsoftware.org/isinfo.php):

```bat
build_installer.bat
```

Generates the branded dark 11-language wizard at `installer_output\SenClicker-<version>-Setup.exe` (~27 MB).

### Option 2: Velopack Installer + GitHub Auto-Updates

Requires the [.NET Runtime](https://dotnet.microsoft.com/) and Velopack CLI (`vpk`):

```bat
build_velopack.bat
```

This builds a fast `--onedir` PyInstaller bundle and packs it into `Releases/`:
- `SenClicker-win-Setup.exe`
- `SenClicker-win-Portable.zip`
- `SenClicker-<version>-full.nupkg`
- `releases.win.json`

Upload all files in `Releases/` as assets to your GitHub Release (e.g. tag `v1.1.0`) — Velopack-installed clients will automatically detect and install updates!

### Option 3: Standalone Portable Executable

- **Windows:** run `build_windows.bat` → outputs `dist\SenClicker.exe`
- **Linux:** run `chmod +x build_linux.sh && ./build_linux.sh` → outputs `dist/senclicker`

---

## Project Structure

```text
SenClicker/
├── main.py                      # Entry point, Velopack bootstrap & Single-Instance lock
├── icon.ico / icon.svg          # Lavender Gloss app & installer icon (multi-size + SVG)
├── requirements.txt             # Cross-platform Python dependencies
├── installer.iss                # Inno Setup 6 Dark Mode 11-language installer script
├── installer/
│   └── make_assets.py           # Generates branded Catppuccin Mocha wizard banners
├── build_installer.bat          # Full Windows Dark Mode Setup.exe build pipeline
├── build_velopack.bat           # Optional Velopack auto-update release script
├── build_windows.bat            # Windows standalone portable build script
├── build_linux.sh               # Linux standalone binary build script
└── src/
    ├── __init__.py              # App metadata (APP_VERSION, repo URL)
    ├── app.py                   # QApplication subclass, Lavender Gloss icon & tray cleanup
    ├── main_window.py           # Frameless MainWindow, integrated title bar, Always on Top, live X/Y
    ├── single_instance.py       # Windows Named Mutex + Named Pipe IPC + foreground restore
    ├── clicker_engine.py        # Win32 / X11 clicking (multi-monitor/DPI) & ClickerWorker
    ├── macro_engine.py          # MacroStep model, JSON I/O & MacroWorker
    ├── hotkey_manager.py        # Thread-safe global hotkey listener
    ├── coord_picker.py          # Multi-monitor High-DPI crosshair overlay
    ├── window_picker.py         # Searchable target window picker dialog
    ├── updater.py               # Velopack + GitHub Releases update checker
    ├── themes.py                # Dark & Light QSS stylesheets + Win11 DWM helpers
    ├── i18n.py                  # English (LTR) & Arabic (RTL) translations
    └── ui/
        ├── tab_basic.py         # Basic Clicker + Scheduled Start tab
        ├── tab_macro.py         # Macro / Sequential Clicker tab
        ├── tab_settings.py      # Settings, Hotkeys, Theme, Language & Updates tab
        └── dialogs.py           # Hotkey Capture & About dialogs
```

---

## License

Released under the [MIT License](LICENSE).
