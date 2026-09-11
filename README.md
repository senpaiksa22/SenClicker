# SenClicker 🖱️

A professional, standalone, and cross-platform Auto Clicker application equipped with advanced macro capabilities, background window targeting, and a modern GUI. Designed to provide a "clean slate" experience on every launch while fully supporting user-exported macro sequences.

## ✨ Key Features

* **Dual Operation Modes:** 
  * **Basic Clicker:** Rapid, standard automated clicking with customizable intervals and limits.
  * **Sequential Macros:** Build, record, and execute complex multi-step click sequences with custom delays and coordinates.
* **Background Targeting:** Seamlessly send clicks to specific background or unfocused windows without hijacking your main cursor.
* **Humanization Engine:** Introduce configurable jitter and randomized delays to simulate natural human inputs.
* **Smart Coordinate Picker:** An intuitive screen-overlay tool to capture exact X and Y coordinates instantly.
* **Global Hotkeys:** Control the application globally using dedicated hotkeys (Default: `F5` to Start, `F6` to Stop).
* **Modern UI/UX:** Built with PyQt6, featuring Dark/Light themes and full RTL (Right-to-Left) layout support.

## 🛠️ Tech Stack

* **Language:** Python 3
* **GUI Framework:** PyQt6
* **System Integration:** `keyboard`, `pywin32` (Windows), `python-xlib` (Linux)

## 🚀 Getting Started

### Option 1: Standalone Executable (Windows)
1. Navigate to the **Releases** tab on this repository.
2. Download the `SenClicker.exe` file.
3. Run it directly—no installation or Python environment required.

### Option 2: Run from Source
If you prefer to run the application from the source code:

```bash
# Clone the repository
git clone [https://github.com/senpaiksa22/SenClicker.git](https://github.com/senpaiksa22/SenClicker.git)

# Navigate into the directory
cd SenClicker

# Install dependencies (ensure you have pywin32 on Windows)
pip install -r requirements.txt

# Run the application
python main.py
