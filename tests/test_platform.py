"""
Per-OS behavior: data/log folders, opening a URL, launching the slicer, and
reading the packaged version. Everything here fakes the platform, so it runs
the same on macOS, Windows and Linux.
"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import paths, system, updates  # noqa: E402


@pytest.fixture()
def fake_home(tmp_path, monkeypatch):
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: tmp_path))
    for var in ("LOCALAPPDATA", "XDG_DATA_HOME", "XDG_STATE_HOME"):
        monkeypatch.delenv(var, raising=False)
    return tmp_path


def use_platform(monkeypatch, kind):
    monkeypatch.setattr(paths, "_platform", lambda: kind)
    monkeypatch.setattr(system, "_platform", lambda: kind)


# ---- data and log folders -----------------------------------------------

def test_mac_folders_are_unchanged(fake_home, monkeypatch):
    use_platform(monkeypatch, "mac")
    assert paths.app_support_dir() == fake_home / "Library" / "Application Support" / "EZPy2STL"
    assert paths.log_dir() == fake_home / "Library" / "Logs" / "EZPy2STL"


def test_windows_folders_use_localappdata(fake_home, monkeypatch):
    use_platform(monkeypatch, "windows")
    base = fake_home / "Local"
    monkeypatch.setenv("LOCALAPPDATA", str(base))
    assert paths.app_support_dir() == base / "EZPy2STL"
    assert paths.log_dir() == base / "EZPy2STL" / "Logs"


def test_windows_falls_back_without_localappdata(fake_home, monkeypatch):
    use_platform(monkeypatch, "windows")
    assert paths.app_support_dir() == fake_home / "AppData" / "Local" / "EZPy2STL"


def test_linux_folders_follow_xdg(fake_home, monkeypatch):
    use_platform(monkeypatch, "linux")
    assert paths.app_support_dir() == fake_home / ".local" / "share" / "EZPy2STL"
    assert paths.log_dir() == fake_home / ".local" / "state" / "EZPy2STL"
    monkeypatch.setenv("XDG_DATA_HOME", str(fake_home / "d"))
    monkeypatch.setenv("XDG_STATE_HOME", str(fake_home / "s"))
    assert paths.app_support_dir() == fake_home / "d" / "EZPy2STL"
    assert paths.log_dir() == fake_home / "s" / "EZPy2STL"


# ---- slicer ---------------------------------------------------------------

class Recorder:
    def __init__(self):
        self.calls = []

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        return self


def test_slicer_override_env_is_used(fake_home, monkeypatch, tmp_path):
    exe = tmp_path / "myslicer"
    exe.write_text("x")
    monkeypatch.setenv(system.SLICER_ENV, str(exe))
    use_platform(monkeypatch, "linux")
    popen = Recorder()
    monkeypatch.setattr(system.subprocess, "Popen", popen)

    system.open_in_slicer(tmp_path / "box.stl")

    assert popen.calls[0][0] == [str(exe), str(tmp_path / "box.stl")]
    assert popen.calls[0][1]["start_new_session"] is True


def test_slicer_not_found_gives_a_helpful_message(fake_home, monkeypatch, tmp_path):
    monkeypatch.delenv(system.SLICER_ENV, raising=False)
    monkeypatch.setattr(system.shutil, "which", lambda name: None)
    use_platform(monkeypatch, "linux")

    with pytest.raises(system.SlicerError, match=system.SLICER_ENV):
        system.open_in_slicer(tmp_path / "box.stl")


def test_windows_finds_slicer_in_program_files(fake_home, monkeypatch, tmp_path):
    monkeypatch.delenv(system.SLICER_ENV, raising=False)
    monkeypatch.setattr(system.shutil, "which", lambda name: None)
    pf = tmp_path / "Program Files"
    exe = pf / "OrcaSlicer" / "orca-slicer.exe"
    exe.parent.mkdir(parents=True)
    exe.write_text("x")
    monkeypatch.setenv("ProgramFiles", str(pf))
    use_platform(monkeypatch, "windows")

    assert system.find_slicer() == exe


def test_a_wrong_override_path_is_not_silently_ignored(fake_home, monkeypatch, tmp_path):
    monkeypatch.setenv(system.SLICER_ENV, str(tmp_path / "nope"))
    use_platform(monkeypatch, "linux")
    assert system.find_slicer() is None


# ---- opening a URL --------------------------------------------------------

def test_open_url_uses_open_on_mac(monkeypatch):
    use_platform(monkeypatch, "mac")
    run = Recorder()
    monkeypatch.setattr(system.subprocess, "run", run)
    system.open_url("https://example.com")
    assert run.calls[0][0] == ["open", "https://example.com"]


def test_open_url_uses_the_default_browser_elsewhere(monkeypatch):
    use_platform(monkeypatch, "windows")
    opened = []
    monkeypatch.setattr(system.webbrowser, "open", lambda url: opened.append(url) or True)
    system.open_url("https://example.com")
    assert opened == ["https://example.com"]


def test_open_url_failure_is_a_runtime_error(monkeypatch):
    use_platform(monkeypatch, "linux")
    monkeypatch.setattr(system.webbrowser, "open", lambda url: False)
    with pytest.raises(RuntimeError):
        system.open_url("https://example.com")


# ---- packaged version -----------------------------------------------------

def test_packaged_non_mac_build_reads_the_bundled_version_file(monkeypatch, tmp_path):
    (tmp_path / "VERSION").write_text("1.2.3\n", encoding="utf-8")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(updates, "resource_path", lambda rel: tmp_path / rel)
    assert updates.current_version() == "1.2.3"


def test_packaged_build_without_a_version_file_says_unknown(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setattr(updates, "resource_path", lambda rel: tmp_path / rel)
    assert updates.current_version() is None
