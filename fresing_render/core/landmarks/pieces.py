"""Roadless members for 1035n. z up, profile radii and full beam widths in metres.
The section, fastener and cable builders also serve the railway and 1035e.
"""

import numpy as np

from .. import bridge_members as B
from .. import rail_work_mesh as R
from ..bridge_members import X, Y, Z

# sRGB, roughness, metallic. Material keys also serve as edit values.
LOOKS = {
    "stone": ("ceb892", 0.76, 0),
    "light": ("e7d8bd", 0.66, 0),
    "ochre": ("b39472", 0.83, 0),
    "marble": ("eee7db", 0.45, 0),
    "ashlar": ("998e82", 0.78, 0),
    "brick": ("ac7355", 0.79, 0),
    "slate": ("414953", 0.55, 0.1),
    "copper": ("497e71", 0.48, 0.53),
    "iron": ("705444", 0.46, 0.5),
    "steel": ("545961", 0.42, 0.55),
    "orange": ("c34026", 0.47, 0.28),
    "red": ("a43e32", 0.46, 0.4),
    "blue": ("468dac", 0.4, 0.4),
    "white": ("e2e8e8", 0.38, 0.32),
    "zinc": ("aeb6ba", 0.42, 0.8),
    "mirror": ("e2e5e8", 0.16, 0.95),
    "glass": ("405667", 0.19, 0.45),
    "lamp": ("f1dfab", 0.27, 0.1),
    "asphalt": ("515050", 0.84, 0),
    "dark": ("302c2a", 0.66, 0.23),
    "gold": ("bc9052", 0.29, 0.72),
}


def rotation(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def pitch(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])


def line(x, y, z):
    return np.column_stack(np.broadcast_arrays(x, y, z))


class Mesh(R.Mesh):
    def __init__(self, seed, fine):
        super().__init__(seed)
        self.fine = fine
        self.nround = (12, 24, 48)[fine]

    def add(self, V, faces, mat, *args, **kwargs):
        start = len(self.M)
        super().add(V, faces, "steel", *args, **kwargs)
        index = tuple(LOOKS).index(mat)
        for group in self.M[start:]:
            group.fill(index)

    def repeat(self, unit, centres, turns, stretch=1):
        """One topology for all bays, even around an ellipse."""
        p = unit.data()
        axes = np.array([rotation(a) for a in turns])
        n = len(axes)
        axes[:, :, 0] *= np.broadcast_to(stretch, (n,))[:, None]
        v = (p["co"] @ axes.transpose(0, 2, 1) + np.asarray(centres)[:, None, :]).reshape(-1, 3)
        self.V.append(v)
        self.A.append(np.tile(p["at"], (n, 1)))
        self.L.append(np.tile(p["low"], n))
        starts = p["counts"].cumsum() - p["counts"]
        for k in (3, 4):
            keep = p["counts"] == k
            if keep.any():
                f = p["loops"][starts[keep, None] + np.arange(k)]
                self.F.append((self.n + f + len(p["co"]) * np.arange(n)[:, None, None]).reshape(-1, k).astype(np.int32))
                self.M.append(np.tile(p["mat"][keep], n))
                self.S.append(np.tile(p["smooth"][keep], n))
        self.n += len(v)

    def box(self, c, size, mat="stone", edge=0.035):
        x, y, z = np.asarray(size) * 0.5
        self.boxes(c, X * x, Y * y, Z * z, mat, min(edge, x * 0.3, y * 0.3, z * 0.3) if self.fine == 2 else 0)

    def beam(self, a, b, width, mat="steel", *, round=False, depth=None):
        a, b = np.broadcast_arrays(np.asarray(a, float), np.asarray(b, float))
        a, b = a.reshape(-1, 3), b.reshape(-1, 3)
        d = b - a
        up = np.where(np.abs(d[:, 2:]) > 0.95 * np.linalg.norm(d, axis=1)[:, None], Y, Z)
        sec = R.tube(width / 2, (6, 10, 16)[self.fine]) if round else R.rect(width, depth or width)
        self.bars(a, b, sec, up, mat, smooth=round)

    def tower(self, x, y, profile, mat, cut=0.15):
        B.loft(self, [B.ring(x, y, z, w / 2, d / 2, cut=cut) for z, w, d in profile], mat)

    def drum(self, x, y, zr, mat="stone", k=None):
        B.loft(self, [B.ring(x, y, z, r, r, k or self.nround) for z, r in zr], mat, smooth=True)

    def column(self, x, y, base, height, radius, mat="light", flutes=False):
        r, h = radius, height
        self.drum(x, y, [(base, r * 1.12), (base + 0.08 * h, r), (base + 0.9 * h, 0.84 * r), (base + 0.94 * h, r)], mat)
        self.box((x, y, base + 0.97 * h), (2.55 * r, 2.55 * r, 0.06 * h), mat)
        if self.fine:
            for z in (base, base + 0.88 * h):
                self.drum(x, y, [(z, r), (z + 0.02 * h, 1.22 * r), (z + 0.045 * h, 1.22 * r), (z + 0.06 * h, r)], mat)
        if flutes and self.fine == 2:
            a = np.arange(20) * np.pi / 10
            self.beam(
                line(x + r * np.cos(a), y + r * np.sin(a), base + 0.08 * h),
                line(x + 0.84 * r * np.cos(a), y + 0.84 * r * np.sin(a), base + 0.9 * h),
                r * 0.09,
                mat,
                round=True,
            )

    def dome(self, c, radius, height, mat, start=0):
        """Meridian from latitude start to the crown. Close the poles with small flat discs."""
        x, y, z = c
        t = np.linspace(start + 0.002, np.pi / 2 - 0.002, self.nround // 2 + 1)
        self.drum(x, y, zip(z + height * np.sin(t), radius * np.cos(t)), mat, self.nround * 2)

    def arch(self, x, y, spring, r, depth, mat="stone", *, top=None, band=0.4):
        """Voussoirs with an open intrados. Either fill to a flat lintel or leave a free rib."""
        t = np.linspace(0, np.pi, (10, 20, 36)[self.fine] + 1)
        inside = line(x + r * np.cos(t), y, spring + r * np.sin(t))
        if top is None:
            outside = line(x + (r + band) * np.cos(t), y, spring + (r + band) * np.sin(t))
        else:
            outside = line(inside[:, 0], y, top)
        h = depth * 0.5 * Y
        B.loft(self, np.stack((inside - h, inside + h, outside + h, outside - h), axis=1), mat)
        if self.fine == 2:
            self.beam(inside[1:-1] - h, inside[1:-1] + h, min(0.025, r * 0.02), "ochre")

    def truss(self, lo, hi, width, mat, cross=False, tubes=False):
        for row in (lo, hi):
            self.beam(row[:-1], row[1:], width, mat, round=tubes)
        self.beam(lo, hi, width * 0.42, mat, round=tubes)
        self.beam(lo[:-1:2], hi[1::2], width * 0.56, mat, round=tubes)
        self.beam(hi[1:-1:2], lo[2::2], width * 0.56, mat, round=tubes)
        if cross:
            self.beam(hi[:-1:2], lo[1::2], width * 0.56, mat, round=tubes)
            self.beam(lo[1:-1:2], hi[2::2], width * 0.56, mat, round=tubes)
        if self.fine == 2:
            for row in (lo, hi):
                self.box(row, (width * 1.42, width * 1.08, width * 1.48), mat)
                for side in (-1, 1):
                    for z in (-0.43, 0.43):
                        self.bolts(
                            row + width * (side * 0.54 * Y + z * Z), side * Y, min(0.045, width * 0.12), 0.026, mat
                        )

    def rail(self, points, mat="steel"):
        self.beam(points[:-1] + Z, points[1:] + Z, 0.094, mat, round=True)
        if self.fine:
            self.beam(points, points + Z, 0.085, mat)
            self.beam(points[:-1] + Z * 0.53, points[1:] + Z * 0.53, 0.055, mat)

    def spire(self, x, y, z, r, h, mat="slate"):
        self.drum(x, y, [(z, r), (z + 0.09 * h, r * 0.83), (z + 0.94 * h, 0.06 * r)], mat, 8)
        self.drum(x, y, [(z + 0.9 * h, r * 0.07), (z + h, r * 0.02)], "gold", 8)

    def windows(self, centres, w, h, frame="light"):
        self.box(centres, (w, 0.16, h), frame)
        self.box(centres, (w * 0.78, 0.21, h * 0.84), "glass")
        if self.fine:
            self.box(centres, (w * 0.075, 0.24, h * 0.84), frame)
            self.box(centres, (w * 0.82, 0.24, h * 0.06), frame)
