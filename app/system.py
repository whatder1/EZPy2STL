"""
OS-specific helpers: open a URL in the browser, hand a file to a slicer.

macOS behavior is exactly what the app has always done (`open`,
`open -a OrcaSlicer`). Windows and Linux look for the slicer on disk,
since there is no equivalent of `open -a`.

Set EZPY2STL_SLICER to the full path of a slicer executable to override
the search on any platform.
"""

import os
import shutil
import subprocess
import sys
import webbrowser
from pathlib import Path

from .paths import _platform

SLICER_ENV = "EZPY2STL_SLICER"


class SlicerError(Exception):
    """Raised with a message that is safe to show to the user."""


def open_url(url: str) -> None:
    """Open a URL in the default browser. Raises OSError-like failures as
    RuntimeError so the caller has one thing to catch."""
    try:
        if _platform() == "mac":
            subprocess.run(["open", url], capture_output=True, timeout=10, check=True)
        elif not webbrowser.open(url):
            raise RuntimeError("no browser available")
    except (FileNotFoundError, subprocess.SubprocessError) as exc:
        raise RuntimeError(str(exc)) from exc


def _windows_candidates() -> list[Path]:
    roots = [os.environ.get(v) for v in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA")]
    names = [("OrcaSlicer", "orca-slicer.exe"), ("OrcaSlicer", "OrcaSlicer.exe")]
    found = []
    for root in filter(None, roots):
        for folder, exe in names:
            found.append(Path(root) / folder / exe)
            found.append(Path(root) / "Programs" / folder / exe)
    return found


def find_slicer() -> Path | None:
    """Locate OrcaSlicer on Windows/Linux (not used on macOS)."""
    override = os.environ.get(SLICER_ENV)
    if override:
        return Path(override) if Path(override).is_file() else None

    for name in ("orca-slicer", "OrcaSlicer"):
        hit = shutil.which(name)
        if hit:
            return Path(hit)

    if _platform() == "windows":
        for candidate in _windows_candidates():
            if candidate.is_file():
                return candidate
    else:
        home = Path.home()
        for folder in (home / "Applications", home / "Downloads", home / ".local" / "bin", Path("/opt")):
            if folder.is_dir():
                for hit in sorted(folder.glob("OrcaSlicer*")):
                    if hit.is_file() and os.access(hit, os.X_OK):
                        return hit
    return None


def open_in_slicer(path: Path) -> None:
    """Hand a built file to OrcaSlicer. Raises SlicerError on failure."""
    kind = _platform()

    if kind == "mac":
        args = ["open", "-a", "OrcaSlicer", str(path)]
        missing = "'open' command not found -- this only works on macOS."
        hint = "Make sure it's installed as an Application named 'OrcaSlicer'."
    else:
        slicer = find_slicer()
        if slicer is None:
            raise SlicerError(
                "Could not find OrcaSlicer. Install it, or set the "
                f"{SLICER_ENV} environment variable to the full path of its executable."
            )
        args = [str(slicer), str(path)]
        missing = f"Could not run {slicer}."
        hint = ""

    if kind == "mac":
        try:
            result = subprocess.run(args, capture_output=True, text=True, timeout=10)
        except FileNotFoundError:
            raise SlicerError(missing)
        if result.returncode != 0:
            raise SlicerError(
                f"Could not launch OrcaSlicer. {hint} ({result.stderr.strip()})"
            )
        return

    # Windows/Linux: the slicer runs until the user closes it, so start it
    # and don't wait (macOS `open` returns immediately).
    kwargs = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
    if kind == "windows":
        kwargs["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    try:
        subprocess.Popen(args, **kwargs)
    except OSError as exc:
        raise SlicerError(f"{missing} ({exc})")
