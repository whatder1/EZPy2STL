"""
Path resolution that works both when running from source (uv run ...)
and when frozen into a PyInstaller app (a macOS .app bundle or a Windows folder). Relative paths like
"frontend" assume cwd == project root, which is true in dev but NOT
guaranteed once launched from Finder as a double-clickable app -- and
writable data (build output) must never live inside the bundle itself,
since a signed .app is effectively read-only in normal use.
"""

import os
import sys
from pathlib import Path


def is_frozen() -> bool:
    return getattr(sys, "frozen", False)


def resource_path(relative: str) -> Path:
    """Read-only bundled resources (e.g. the frontend/ static files)."""

    if is_frozen():
        # PyInstaller --onefile extracts to sys._MEIPASS at runtime.
        # --onedir / .app bundles instead place bundled data alongside
        # the frozen executable.
        base = Path(getattr(sys, "_MEIPASS", None) or Path(sys.executable).resolve().parent)
    else:
        base = Path(__file__).resolve().parent.parent

    return base / relative


def _platform() -> str:
    """'mac', 'windows' or 'linux' (a function so tests can fake it)."""
    if sys.platform == "darwin":
        return "mac"
    if sys.platform.startswith("win"):
        return "windows"
    return "linux"


def _dir_from_env(var: str, fallback: Path) -> Path:
    value = os.environ.get(var)
    return Path(value) if value else fallback


def _data_root() -> Path:
    """The per-user folder for this app's writable data."""
    home = Path.home()
    kind = _platform()
    if kind == "mac":
        return home / "Library" / "Application Support" / "EZPy2STL"
    if kind == "windows":
        return _dir_from_env("LOCALAPPDATA", home / "AppData" / "Local") / "EZPy2STL"
    return _dir_from_env("XDG_DATA_HOME", home / ".local" / "share") / "EZPy2STL"


def _log_root() -> Path:
    home = Path.home()
    kind = _platform()
    if kind == "mac":
        return home / "Library" / "Logs" / "EZPy2STL"
    if kind == "windows":
        return _data_root() / "Logs"
    return _dir_from_env("XDG_STATE_HOME", home / ".local" / "state") / "EZPy2STL"


def app_support_dir() -> Path:
    """Writable, per-user location for build output. Only used when
    frozen -- dev mode keeps writing next to the project like before,
    since that's the workflow you're already used to.

    macOS: ~/Library/Application Support/EZPy2STL
    Windows: %LOCALAPPDATA%\\EZPy2STL
    Linux: $XDG_DATA_HOME/EZPy2STL (default ~/.local/share/EZPy2STL)"""

    path = _data_root()
    path.mkdir(parents=True, exist_ok=True)
    return path


def log_dir() -> Path:
    """Where startup/crash logs go. Used regardless of frozen state --
    console=False in the packaged app means a launch failure is
    otherwise completely silent (no Terminal, no error, just nothing),
    so this is the only way to see what happened.

    macOS: ~/Library/Logs/EZPy2STL
    Windows: %LOCALAPPDATA%\\EZPy2STL\\Logs
    Linux: $XDG_STATE_HOME/EZPy2STL (default ~/.local/state/EZPy2STL)"""

    path = _log_root()
    path.mkdir(parents=True, exist_ok=True)
    return path
