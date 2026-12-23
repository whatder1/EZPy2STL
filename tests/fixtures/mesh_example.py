# =====================================================================
#  Scalloped dish - an example of a numpy + manifold3d (mesh) script
#
#  Not every model suits build123d's solid-CAD kernel. Faceted shapes
#  (knurling, helical threads, lattices, anything with tens of thousands
#  of tiny planar faces) are far faster as mesh booleans, which is what
#  OpenSCAD does. This script shows the pattern EZPy2STL supports:
#  build with manifold3d, write a binary STL yourself into the working
#  folder, and the app picks the file up like any other output.
#
#  Needs numpy and manifold3d (both bundled with the app; for a plain
#  Python run:  pip install numpy manifold3d).
# =====================================================================
import struct

import numpy as np
import manifold3d as m3d

# ---- SETTINGS --------------------------------------------------------
DIAMETER  = 60.0   # mm, outside diameter
HEIGHT    = 20.0   # mm, overall height
WALL      = 2.0    # mm, wall and floor thickness
SCALLOPS  = 12     # number of thumb scallops cut into the rim (0 = none)
SMOOTHNESS = 96    # segments around circles and spheres (higher = smoother)


def write_stl(manifold, path):
    """Write a manifold as a binary STL (no extra libraries needed)."""
    mesh = manifold.to_mesh()
    verts = np.asarray(mesh.vert_properties, dtype=np.float32)[:, :3]
    tris = np.asarray(mesh.tri_verts, dtype=np.int64)
    corners = verts[tris]                                   # (n, 3, 3)
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    normals = np.divide(normals, length, out=np.zeros_like(normals), where=length > 0)
    record = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    out = np.zeros(len(tris), dtype=record)
    out["n"], out["v"] = normals, corners
    with open(path, "wb") as f:
        f.write(b"EZPy2STL mesh example".ljust(80, b"\0"))
        f.write(struct.pack("<I", len(tris)))
        f.write(out.tobytes())


radius = DIAMETER / 2
outer = m3d.Manifold.cylinder(HEIGHT, radius, radius, SMOOTHNESS)
inner = m3d.Manifold.cylinder(HEIGHT, radius - WALL, radius - WALL, SMOOTHNESS).translate((0, 0, WALL))
dish = outer - inner

for i in range(SCALLOPS):
    angle = 2 * np.pi * i / SCALLOPS
    cut = m3d.Manifold.sphere(WALL * 2.5, 24).translate(
        (radius * np.cos(angle), radius * np.sin(angle), HEIGHT))
    dish = dish - cut

assert dish.status() == m3d.Error.NoError and not dish.is_empty()
write_stl(dish, "ScallopedDish.stl")
