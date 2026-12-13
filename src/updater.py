"""
updater.py — Velopack integration + lightweight GitHub Releases fallback.

How it works:
  1. `bootstrap_velopack()` MUST run as the very first line in `main.py` before
     QApplication is instantiated. When installed via Velopack (`SenClicker-win-Setup.exe`),
     this handles install/uninstall/shortcut/restart hooks automatically.
     When running from source without `velopack` installed, it is a safe no-op.
  2. `UpdateCheckWorker` checks `UPDATE_FEED_URL` via `velopack.UpdateManager`.
     If the app is running from source or as a portable `.exe` (outside a Velopack
     install) and the user manually clicked "Check for Updates", it falls back to
     the GitHub Releases API using Python's standard library (`urllib.request`).
  3. `UpdateApplyWorker` downloads the Velopack package and restarts the app.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from PyQt6.QtCore import QThread, pyqtSignal

from src import APP_NAME, APP_VERSION, GITHUB_REPO, UPDATE_FEED_URL


def bootstrap_velopack() -> None:
    """
    Initialize Velopack startup hooks (install, uninstall, shortcuts, restart).
    Safe no-op when running from source or when `velopack` is not installed.
    """
    try:
        import velopack  # type: ignore
        velopack.App().run()
    except Exception:
        pass


def _parse_version(ver: str) -> tuple[int, ...]:
    """Convert 'v1.2.3' or '1.2.3' into (1, 2, 3) for reliable comparison."""
    cleaned = ver.strip().lstrip("vV").split("-", 1)[0]
    parts: list[int] = []
    for part in cleaned.split("."):
        try:
            parts.append(int(part))
        except ValueError:
            parts.append(0)
    return tuple(parts) or (0,)


def _extract_velopack_version(update_info: Any) -> str:
    """Defensively read target release version across Velopack SDK bindings."""
    target = (
        getattr(update_info, "target_full_release", None)
        or getattr(update_info, "TargetFullRelease", None)
    )
    if target is not None:
        ver = getattr(target, "version", None) or getattr(target, "Version", None)
        if ver:
            return str(ver)
    return "new"


def _github_api_latest_url() -> str:
    repo_path = GITHUB_REPO.rstrip("/").replace("https://github.com/", "")
    return f"https://api.github.com/repos/{repo_path}/releases/latest"


class UpdateCheckWorker(QThread):
    """
    Background worker that checks for a newer SenClicker release.

    Signals:
      update_available(version, payload, is_velopack):
        - If is_velopack=True:  payload is `(manager, update_info)`
        - If is_velopack=False: payload is the GitHub release URL string
      up_to_date():  already on latest version
      failed(msg):   only emitted when `silent=False`
    """

    update_available = pyqtSignal(str, object, bool)
    up_to_date       = pyqtSignal()
    failed           = pyqtSignal(str)

    def __init__(self, silent: bool = True, parent=None) -> None:
        super().__init__(parent)
        self._silent = silent

    def run(self) -> None:
        # 1. Try native Velopack updater first (works when installed via Setup.exe)
        try:
            import velopack  # type: ignore
            manager = velopack.UpdateManager(UPDATE_FEED_URL)
            info = manager.check_for_updates()
            if info is not None:
                ver = _extract_velopack_version(info)
                self.update_available.emit(ver, (manager, info), True)
            else:
                self.up_to_date.emit()
            return
        except Exception:
            # Not installed via Velopack, or feed unavailable yet.
            if self._silent:
                return

        # 2. Manual check fallback (source / portable exe): query GitHub Releases API
        try:
            req = urllib.request.Request(
                _github_api_latest_url(),
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": f"{APP_NAME}/{APP_VERSION}",
                },
            )
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            tag = str(data.get("tag_name") or "").strip()
            html_url = str(data.get("html_url") or f"{GITHUB_REPO}/releases")
            if tag and _parse_version(tag) > _parse_version(APP_VERSION):
                self.update_available.emit(tag.lstrip("vV"), html_url, False)
            else:
                self.up_to_date.emit()
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                # Repository exists but no release published yet
                self.up_to_date.emit()
            else:
                self.failed.emit(f"HTTP {exc.code}")
        except Exception as exc:
            self.failed.emit(str(exc))


class UpdateApplyWorker(QThread):
    """Downloads a Velopack update in the background and restarts into it."""

    failed = pyqtSignal(str)

    def __init__(self, manager: Any, update_info: Any, parent=None) -> None:
        super().__init__(parent)
        self._manager = manager
        self._update_info = update_info

    def run(self) -> None:
        try:
            self._manager.download_updates(self._update_info)
            self._manager.apply_updates_and_restart(self._update_info)
        except Exception as exc:
            self.failed.emit(str(exc))
