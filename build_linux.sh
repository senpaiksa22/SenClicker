#!/usr/bin/env bash
# ============================================================
#  SenClicker — Linux build script (PyInstaller one-file binary)
#  Run from the project root:  chmod +x build_linux.sh && ./build_linux.sh
# ============================================================

set -e

echo "[SenClicker] Installing / upgrading build tools..."
pip install --upgrade pyinstaller python-xlib keyboard PyQt6

echo "[SenClicker] Building executable..."

pyinstaller \
  --onefile \
  --windowed \
  --name senclicker \
  --add-data "src:src" \
  --hidden-import PyQt6.QtCore \
  --hidden-import PyQt6.QtGui \
  --hidden-import PyQt6.QtWidgets \
  --hidden-import PyQt6.sip \
  --hidden-import Xlib \
  --hidden-import Xlib.display \
  --hidden-import Xlib.ext.xtest \
  --hidden-import Xlib.protocol.event \
  --hidden-import keyboard \
  --hidden-import ctypes \
  --collect-all PyQt6 \
  main.py

echo ""
echo "[SenClicker] Done!  Binary is in:  dist/senclicker"
echo "Run with:  ./dist/senclicker"
