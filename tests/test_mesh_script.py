"""
Smoke test for the numpy + manifold3d example script (tests/fixtures/mesh_example.py).

It is not a build123d script: it builds a mesh with manifold3d and writes
binary STL itself. The test guards what would break quietly: a manifold3d or
numpy upgrade, or the STL writer.
"""

import math
import re
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

SCRIPT = Path(__file__).resolve().parent / "fixtures" / "mesh_example.py"


def run_script(tmp_path, overrides):
    text = SCRIPT.read_text()
    for name, value in overrides.items():
        text, n = re.subn(
            rf"^{name}(\s*)=\s*[^#\n]*?(\s*#.*)?$",
            lambda m: f"{name}{m.group(1)}= {value}{m.group(2) or ''}",
            text, count=1, flags=re.M)
        assert n == 1, f"setting {name} not found in the fixture"
    script = tmp_path / "model.py"
    script.write_text(text)
    return subprocess.run([sys.executable, "-W", "error", str(script)],
                          cwd=tmp_path, capture_output=True, text=True, timeout=120)


def stl_volume(path):
    """Signed volume (mm^3) of a binary STL; positive means outward normals."""
    data = path.read_bytes()
    n = struct.unpack("<I", data[80:84])[0]
    assert len(data) == 84 + 50 * n, "not a well-formed binary STL"
    record = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    tri = np.frombuffer(data, dtype=record, count=n, offset=84)["v"].astype(float)
    return float(np.einsum("ij,ij->", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])) / 6.0)


def test_plain_dish_volume(tmp_path):
    result = run_script(tmp_path, {"SCALLOPS": "0"})
    assert result.returncode == 0, result.stderr[-1500:]
    # Ring wall + floor of a 60 x 20 dish with 2 mm walls (96-sided polygons,
    # so slightly under the exact circle: factor sin(2pi/n) / (2pi/n)).
    n = 96
    k = math.sin(2 * math.pi / n) / (2 * math.pi / n)
    expected = math.pi * (30 ** 2 * 20 - 28 ** 2 * 18) * k
    assert stl_volume(tmp_path / "ScallopedDish.stl") == pytest.approx(expected, rel=0.002)


def test_scallops_remove_material(tmp_path):
    plain = run_script(tmp_path, {"SCALLOPS": "0"})
    assert plain.returncode == 0, plain.stderr[-1500:]
    plain_volume = stl_volume(tmp_path / "ScallopedDish.stl")
    result = run_script(tmp_path, {"SCALLOPS": "12"})
    assert result.returncode == 0, result.stderr[-1500:]
    assert 0 < stl_volume(tmp_path / "ScallopedDish.stl") < plain_volume
