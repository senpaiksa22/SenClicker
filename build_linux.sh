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
  --noconfirm \
  --clean \
  --onefile \
  --windowed \
  --name senclicker \
  --hidden-import Xlib \
  --hidden-import Xlib.display \
  --hidden-import Xlib.ext.xtest \
  --hidden-import Xlib.protocol.event \
  --hidden-import keyboard \
  main.py

echo ""
echo "[SenClicker] Done! Binary is in: dist/senclicker"
echo "Run with: ./dist/senclicker"
