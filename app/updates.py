"""
Update check: asks GitHub whether a newer release exists.

This only NOTIFIES. The app is not code-signed or notarized, so it can't
safely replace itself; instead the banner opens the release page and the
user installs the new DMG as usual.

Privacy: one HTTPS request to api.github.com per launch, no identifiers
sent. Set EZPY2STL_NO_UPDATE_CHECK=1 to turn it off.
"""

import json
import logging
import os
import plistlib
import re
import ssl
import sys
import urllib.request
from pathlib import Path

from .paths import resource_path

REPO = "whatder1/EZPy2STL"
LATEST_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PREFIX = f"https://github.com/{REPO}/releases/"

log = logging.getLogger("ezpy2stl.updates")


def current_version() -> str | None:
    """Packaged macOS app: the bundle's Info.plist (the release workflow
    already checks it against the tag). Other packaged builds: the VERSION
    file the spec bundles. Dev checkout: pyproject.toml."""
    if getattr(sys, "frozen", False):
        if sys.platform == "darwin":
            plist = Path(sys.executable).resolve().parents[1] / "Info.plist"
            try:
                with open(plist, "rb") as fh:
                    return plistlib.load(fh).get("CFBundleShortVersionString")
            except (OSError, ValueError):
                return None
        try:
            return resource_path("VERSION").read_text(encoding="utf-8").strip() or None
        except OSError:
            return None
    pyproject = Path(__file__).resolve().parent.parent / "pyproject.toml"
    try:
        match = re.search(r'^version\s*=\s*"([^"]+)"', pyproject.read_text(encoding="utf-8"), re.M)
    except OSError:
        return None
    return match.group(1) if match else None


def parse_version(text: str | None) -> tuple[int, ...] | None:
    """'v0.7.2' / '0.7.2' -> (0, 7, 2). Anything odd (e.g. '0.8.0-rc1') -> None,
    so a pre-release string is never offered as an update."""
    if not text:
        return None
    match = re.fullmatch(r"v?(\d+(?:\.\d+){1,3})", text.strip())
    return tuple(int(p) for p in match.group(1).split(".")) if match else None


def _ssl_context() -> ssl.SSLContext:
    """A packaged Python often has no usable system CA list, which would make
    every HTTPS request fail certificate verification. Start from the system's
    trust (so company proxies keep working) and add certifi's bundle, which
    ships inside the app."""
    context = ssl.create_default_context()
    try:
        import certifi
        context.load_verify_locations(cafile=certifi.where())
    except Exception:
        pass
    return context


def fetch_latest_release() -> dict | None:
    request = urllib.request.Request(
        LATEST_URL,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "EZPy2STL-update-check"},
    )
    with urllib.request.urlopen(request, timeout=5, context=_ssl_context()) as response:
        return json.load(response)


def check_for_update(fetch=fetch_latest_release, current=None) -> dict:
    """Never raises. Result keys:
      checked          True if GitHub was reached and its answer understood
      update_available True only if a newer stable release exists
      current / latest the two versions (when known)
      url              the release page (only when an update is available)
      error            short reason when checked is False
    """
    if os.environ.get("EZPY2STL_NO_UPDATE_CHECK"):
        return {"update_available": False, "checked": False,
                "error": "update check is turned off (EZPY2STL_NO_UPDATE_CHECK)"}
    current = current if current is not None else current_version()
    have = parse_version(current)
    if have is None:
        return {"update_available": False, "checked": False,
                "error": "couldn't read this app's own version"}
    try:
        release = fetch()
    except Exception as exc:
        log.warning("Update check failed: %r", exc)
        return {"update_available": False, "checked": False,
                "error": f"couldn't reach GitHub ({type(exc).__name__}: {exc})"[:200]}
    if not isinstance(release, dict):
        return {"update_available": False, "checked": False,
                "error": "unexpected answer from GitHub"}
    latest = release.get("tag_name")
    want = parse_version(latest)
    url = release.get("html_url", "")
    if release.get("draft") or release.get("prerelease") or want is None:
        return {"update_available": False, "checked": True, "current": current}
    result = {"update_available": False, "checked": True,
              "current": current, "latest": latest.lstrip("v")}
    if want > have and url.startswith(RELEASES_PREFIX):
        result.update(update_available=True, url=url)
    return result
