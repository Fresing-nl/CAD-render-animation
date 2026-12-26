"""What stands on and behind the real quay (task 0815; no Blender): the broken edge of its concrete, a fence with a
gate, light poles, a gatehouse, parked vehicles, pallets, a ditch with trees along it.

Metres, in the surroundings' frame (the machine's middle at 0, the water at +y, the land at -y). ``Place`` holds the
numbers the shapes and the ground's own look (``blender/outdoor_looks``) share: where the road runs, where the ditch
and the drain lie. ``amount`` (0 … 1, the row "Things on the quay") says how much of it there is; every group of things
is put with ``Layout.put``, which leaves out what stands in the machine's space or before the camera.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass

import numpy as np

ROAD_WIDE = 6.2
SLAB = (7.5, 6.0)            # the quay's slabs (its material draws the same joints)
WANDER = (20.0, 105.0)       # the road's bends: metres to the side, metres of road per radian
DITCH_DEEP = 1.3


@dataclass
class Place:
    qx: float                # half the quay's length
    edge: float              # y of the water's side
    land: float              # -y of the quay's back edge
    road_x: float            # the road through the gate
    ditch_y: float           # the ditch behind the fence
    drain_y: float           # the drain channel across the quay

    @property
    def fence_y(self) -> float:
        return -self.land - 9.0

    def road_at(self, y):
        """The road's middle at ``y``: straight through the gate, then in long bends into the land."""
        t = np.maximum(0.0, self.fence_y - 10.0 - np.asarray(y, float))
        k = np.clip(t / 80.0, 0.0, 1.0)
        return self.road_x + WANDER[0] * np.sin(t / WANDER[1]) * k * k * (3.0 - 2.0 * k)


def place_for(kx: float, ky: float, edge: float, qx: float, land: float) -> Place:
    return Place(qx, edge, land, -(kx + 33.0), -land - 34.0, -(ky + 3.2))


# ---- where the concrete ends -------------------------------------------------------------------------------------

def broken_edge(p: Place, coast: float, seed: int = 815, rect: tuple | None = None, z: float = 0.0) -> list:
    """The strips outside the quay's rectangle: whole slabs that go on, slabs that are gone, a chipped line between.
    ``[(points, quads)]`` facing up, at height ``z``, with a small face down to the ground. ``rect``: another slab
    (x0, y0, x1, y1) with its back and its left side broken (the yard beside the quay)."""
    rng = random.Random(seed)
    if rect is None:
        runs = [((-p.qx, -p.land), (1.0, 0.0), 2 * p.qx, SLAB[0], SLAB[1]),                  # start, along, length, slab
                ((-p.qx, coast - 2.0), (0.0, -1.0), p.land + coast - 2.0, SLAB[1], SLAB[0]),
                ((p.qx, -p.land), (0.0, 1.0), p.land + coast - 2.0, SLAB[1], SLAB[0])]
    else:
        x0, y0, x1, y1 = rect
        runs = [((x0, y0), (1.0, 0.0), x1 - x0, SLAB[0], 0.6 * SLAB[1]), ((x0, y1), (0.0, -1.0), y1 - y0, SLAB[1], 0.6 * SLAB[0])]
    out = []
    for (x0, y0), (ux, uy), length, pitch, deep in runs:
        nx, ny = uy, -ux                                             # away from the quay
        n = max(1, int(round(length / pitch)))
        rows = []
        level = [rng.choice((0.0, 0.0, 0.5, 1.0, 1.0, 1.25)) for _ in range(n)]
        for i in range(n):
            chip = rng.uniform(0.15, 0.7)
            for k in range(9):
                t = (i + k / 8.0) * length / n
                corner = min(k, 8 - k) / 4.0                          # corners break off first
                d = level[i] * deep + 0.25 + chip * (rng.uniform(-0.5, 0.5) - 0.7 * (1.0 - corner) ** 2)
                road = abs(x0 + ux * t - p.road_x) < ROAD_WIDE / 2 + 1.0 and uy == 0.0
                rows.append((t, max(0.05, 2.0 + 0.3 * rng.uniform(-1, 1) if road else d)))
        pts, quads = [], []
        for t, d in rows:
            x, y = x0 + ux * t, y0 + uy * t
            pts += [(x, y, z), (x + nx * d, y + ny * d, z), (x + nx * d, y + ny * d, -0.08)]
        for i in range(len(rows) - 1):
            if rows[i + 1][0] - rows[i][0] < 1e-6 and abs(rows[i + 1][1] - rows[i][1]) < 1e-6:
                continue
            a, b = 3 * i, 3 * (i + 1)
            quads += [(a, a + 1, b + 1, b), (a + 1, a + 2, b + 2, b + 1)]
        out.append((np.array(pts), np.array(quads)))
    return out


def outline(p: Place, coast: float) -> list:
    """Points along the broken edge (x, y) with the way outwards: where stones and weeds gather."""
    out = []
    for pts, _q in broken_edge(p, coast):
        rim, base = pts[1::3], pts[0::3]
        for a, b in zip(rim, base):
            d = math.hypot(a[0] - b[0], a[1] - b[1]) or 1.0
            out.append((float(a[0]), float(a[1]), float(a[0] - b[0]) / d, float(a[1] - b[1]) / d))
    return out


def rubble(p: Place, coast: float, count: int, seed: int = 816) -> list:
    """Broken pieces of concrete beside the edge."""
    from .surroundings import Box
    rng = random.Random(seed)
    rim = outline(p, coast)
    out = []
    for _ in range(count):
        x, y, nx, ny = rng.choice(rim)
        d, s = rng.uniform(-0.1, 1.6), rng.uniform(0.08, 0.34)
        out.append(Box("plinth", x + nx * d + rng.uniform(-0.5, 0.5), y + ny * d + rng.uniform(-0.5, 0.5), -0.06, s * rng.uniform(0.8, 1.7), s,
                       0.04 + s * rng.uniform(0.3, 0.6), rng.uniform(0, 3.1)))
    return out


def tuft(x: float, y: float, z: float, size: float, rng) -> list:
    """A clump of weeds: leaning blades."""
    from .surroundings import Quad
    out = []
    for _ in range(6):
        a, lean, h = rng.uniform(0, 2 * math.pi), rng.uniform(0.15, 0.7) * size, size * rng.uniform(0.6, 1.1)
        c, s = math.cos(a), math.sin(a)
        w = 0.09 * size
        x0, y0 = x + rng.uniform(-0.25, 0.25) * size, y + rng.uniform(-0.25, 0.25) * size
        tip = (x0 + c * lean, y0 + s * lean, z + h)
        out.append(Quad("weeds", ((x0 - s * w, y0 + c * w, z), (x0 + s * w, y0 - c * w, z),
                                  (tip[0] + s * w * 0.3, tip[1] - c * w * 0.3, tip[2]), (tip[0] - s * w * 0.3, tip[1] + c * w * 0.3, tip[2]))))
    return out


def weeds(p: Place, coast: float, count: int, seed: int = 817) -> list:
    """Weeds in groups along the broken edge and in the joints near it."""
    rng = random.Random(seed)
    rim = outline(p, coast)
    out = []
    while len(out) < 6 * count:
        x, y, nx, ny = rng.choice(rim)
        if abs(x - p.road_x) < 5.0:
            continue
        for _ in range(rng.randint(2, 6)):
            d = rng.uniform(-0.1, 1.3)
            out += tuft(x + nx * d + rng.uniform(-0.9, 0.9), y + ny * d + rng.uniform(-0.9, 0.9), -0.04, rng.uniform(0.16, 0.5), rng)
    return out


# ---- the fence, the gate, the gatehouse ---------------------------------------------------------------------------

def fence(p: Place, x_from: float, x_to: float, y_to: float) -> list:
    """The fence as groups (a bay each: post, wire, rails), from the shore on the left, along the back, round to the right."""
    from .surroundings import Box, Quad
    y = p.fence_y
    gap = ROAD_WIDE / 2 + 1.2
    runs = [((x_from, y_to), (x_from, y)), ((x_from, y), (p.road_x - gap, y)), ((p.road_x + gap, y), (x_to, y)), ((x_to, y), (x_to, y_to))]
    out = []
    for a, b in runs:
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        n = max(1, int(round(L / 4.0)))
        for i in range(n):
            q0 = (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            q1 = (a[0] + (b[0] - a[0]) * (i + 1) / n, a[1] + (b[1] - a[1]) * (i + 1) / n)
            out.append([Box("container_frame", q0[0], q0[1], -0.04, 0.07, 0.07, 2.35),
                        Quad("fence_wire", ((*q0, 0.02), (*q1, 0.02), (*q1, 2.1), (*q0, 2.1))),
                        Quad("container_frame", ((*q0, 2.10), (*q1, 2.10), (*q1, 2.15), (*q0, 2.15)))])
    return out


def gate(p: Place) -> list:
    """A sliding gate, half open, its posts and a lifting bar."""
    from .surroundings import Beam, Box
    y, h, w = p.fence_y, 1.9, ROAD_WIDE + 0.6
    x0 = p.road_x - ROAD_WIDE / 2 - 0.4
    out = [Box("gate", x0 - 0.35, y, 0.0, 0.3, 0.3, 2.5), Box("gate", p.road_x + ROAD_WIDE / 2 + 0.9, y, 0.0, 0.3, 0.3, 2.5)]
    left = x0 - 0.62 * w
    for z in (0.2, h):
        out.append(Beam("gate", (left, y + 0.25, z), (left + w, y + 0.25, z), 0.09, 0.11))
    for i in range(27):
        x = left + w * i / 26
        out.append(Beam("gate", (x, y + 0.25, 0.2), (x, y + 0.25, h), 0.03, 0.03))
    return out


def gatehouse(p: Place) -> list:
    """The gatehouse on its own concrete base, beside the road inside the gate."""
    from .surroundings import Box
    x, y = p.road_x + ROAD_WIDE / 2 + 4.2, p.fence_y + 4.6
    out = [Box("plinth", x, y, -0.05, 5.0, 3.6, 0.25), Box("deckhouse", x, y, 0.2, 4.2, 2.6, 2.6),
           Box("roof_out", x, y, 2.8, 4.9, 3.3, 0.18), Box("ship_glass", x - 0.4, y, 1.15, 2.7, 2.64, 1.05),
           Box("ship_glass", x, y, 1.15, 4.24, 1.7, 1.05), Box("lamp_head", x + 1.55, y + 1.31, 0.2, 0.9, 0.06, 2.05),
           Box("plinth", x + 1.55, y + 2.0, -0.05, 1.2, 0.6, 0.16)]
    return out


# ---- vehicles -----------------------------------------------------------------------------------------------------

def _wheels(xs, half: float, r: float, wide: float = 0.24) -> list:
    from .surroundings import Tube
    out = []
    for x in xs:
        for s in (-1, 1):
            out.append(Tube("rubber", (x, s * (half - wide), r), (x, s * half, r), r, 14))
            out.append(Tube("lamp_head", (x, s * (half - 0.02), r), (x, s * (half + 0.015), r), 0.55 * r, 10))
    return out


def _body(mat: str, profile, half: float, tuck: float = 0.10, waist: float = 1.0) -> list:
    """A body from its side view (x, z going round): the sides lean in above the waist and round off at the edge."""
    from .surroundings import Loft
    rings = []
    for y, k in ((-half, 0.93), (-half + 0.05, 1.0), (half - 0.05, 1.0), (half, 0.93)):
        cx = sum(q[0] for q in profile) / len(profile)
        ring = []
        for x, z in profile:
            lean = tuck * max(0.0, z - waist)
            ring.append((cx + (x - cx) * (0.5 + 0.5 * k), y - math.copysign(lean, y), waist + (z - waist) * (0.4 + 0.6 * k)))
        rings.append(ring)
    return [Loft(mat, rings, closed=True, caps=True, smooth=False)]


def van(mat: str = "deckhouse") -> list:
    """A panel van, 5.4 m, its front at +x."""
    from .surroundings import Box, Quad
    prof = [(-2.65, 0.38), (2.55, 0.38), (2.68, 0.62), (2.62, 1.02), (1.85, 1.28), (1.05, 2.2), (0.7, 2.34), (-2.5, 2.36), (-2.68, 2.2)]
    out = _body(mat, prof, 0.98) + _wheels((-1.65, 1.75), 0.96, 0.35)
    for s in (-1, 1):                                                 # side window, lamps
        y = s * 0.985
        out.append(Quad("ship_glass", ((0.72, y * 0.985, 1.32), (1.68, y * 0.985, 1.34), (1.12, y * 0.915, 2.04), (0.72, y * 0.915, 2.06))))
        out.append(Box("light_housing", 2.62, s * 0.72, 0.78, 0.12, 0.32, 0.18))
        out.append(Box("cabinet_red", -2.68, s * 0.86, 1.0, 0.05, 0.14, 0.42))
    out.append(Quad("ship_glass", ((1.80, -0.84, 1.37), (1.80, 0.84, 1.37), (1.12, 0.76, 2.16), (1.12, -0.76, 2.16))))
    out += [Box("rubber", 2.66, 0.0, 0.42, 0.14, 1.8, 0.22), Box("rubber", -2.7, 0.0, 0.42, 0.12, 1.8, 0.2)]
    return out


def pickup(mat: str = "machine_blue") -> list:
    """A crew-cab pick-up, 5.3 m, its front at +x."""
    from .surroundings import Box, Quad
    low = [(-2.6, 0.5), (2.45, 0.45), (2.62, 0.7), (2.55, 1.05), (1.25, 1.14), (-2.62, 1.12)]
    cab = [(-0.95, 1.05), (1.35, 1.05), (0.62, 1.74), (-0.62, 1.78)]
    out = _body(mat, low, 0.94, 0.0) + _body(mat, cab, 0.86, 0.22, 1.05) + _wheels((-1.6, 1.62), 0.95, 0.39)
    out.append(Box("rubber", -1.8, 0.0, 1.10, 1.5, 1.62, 0.035))
    out.append(Quad("ship_glass", ((1.24, -0.74, 1.13), (1.24, 0.74, 1.13), (0.70, 0.66, 1.70), (0.70, -0.66, 1.70))))
    for s in (-1, 1):
        for x0, x1, x2, x3 in ((0.12, 1.02, 0.55, 0.12), (-0.78, 0.02, 0.02, -0.58)):
            out.append(Quad("ship_glass", ((x0, s * 0.855, 1.16), (x1, s * 0.855, 1.16), (x2, s * 0.745, 1.66), (x3, s * 0.745, 1.66))))
        out.append(Box("light_housing", 2.52, s * 0.72, 0.82, 0.12, 0.3, 0.16))
        out.append(Box("cabinet_red", -2.61, s * 0.84, 0.75, 0.04, 0.12, 0.3))
    return out + [Box("rubber", 2.6, 0.0, 0.42, 0.14, 1.75, 0.24)]


def flatbed(mat: str = "crane_yellow") -> list:
    """A lorry with an open bed and a drop side, 9 m, its front at +x."""
    from .surroundings import Beam, Box, Quad
    cab = [(2.55, 0.75), (4.45, 0.7), (4.52, 1.5), (4.30, 2.75), (4.05, 2.9), (2.55, 2.9)]
    out = _body(mat, cab, 1.2, 0.03, 1.5) + _wheels((-2.9, -1.55, 3.5), 1.2, 0.5, 0.32)
    out += [Beam("container_frame", (-4.4, y, 0.92), (3.0, y, 0.92), 0.12, 0.28) for y in (-0.45, 0.45)]
    out += [Box("wood", -1.05, 0.0, 1.08, 6.9, 2.45, 0.12), Box("lamp_head", 2.35, 0.0, 1.2, 0.08, 2.45, 1.0)]
    out += [Box("lamp_head", -1.05, s * 1.21, 1.12, 6.9, 0.05, 0.42) for s in (-1, 1)]
    out.append(Quad("ship_glass", ((4.54, -1.02, 1.62), (4.54, 1.02, 1.62), (4.34, 0.98, 2.6), (4.34, -0.98, 2.6))))
    for s in (-1, 1):
        out.append(Quad("ship_glass", ((3.15, s * 1.205, 1.65), (4.2, s * 1.205, 1.65), (4.08, s * 1.18, 2.5), (3.15, s * 1.18, 2.5))))
        out.append(Box("light_housing", 4.50, s * 0.9, 0.95, 0.08, 0.35, 0.2))
    return out


def forklift(mat: str = "crane_yellow") -> list:
    """A counterbalance forklift, its forks at +x."""
    from .surroundings import Beam, Box
    out = [Box(mat, -0.35, 0.0, 0.3, 1.9, 1.05, 0.75), Box("container_frame", -1.2, 0.0, 0.35, 0.45, 1.1, 0.95),
           Box("rubber", -0.45, 0.0, 1.05, 0.55, 0.5, 0.12), Box("rubber", -0.72, 0.0, 1.1, 0.1, 0.5, 0.5),
           Box("container_frame", -0.35, 0.0, 2.12, 1.25, 1.0, 0.06)]
    out += _wheels((0.55,), 0.58, 0.34, 0.22) + _wheels((-0.95,), 0.5, 0.27, 0.18)
    for s in (-1, 1):
        out += [Beam("container_frame", (0.2, s * 0.46, 1.0), (0.05, s * 0.46, 2.14), 0.06, 0.06),
                Beam("container_frame", (-0.95, s * 0.46, 1.2), (-0.9, s * 0.46, 2.14), 0.06, 0.06),
                Beam("container_frame", (0.85, s * 0.32, 0.1), (0.85, s * 0.32, 2.25), 0.09, 0.12),
                Beam("galvanized", (0.95, s * 0.27, 0.12), (2.0, s * 0.27, 0.1), 0.11, 0.04)]
    return out + [Box("container_frame", 0.95, 0.0, 0.35, 0.06, 0.95, 0.42)]


# ---- the land ------------------------------------------------------------------------------------------------------

def tree(x: float, y: float, z: float, h: float, rng) -> list:
    """One tree of a row, seen from a hundred metres: a trunk and an uneven crown."""
    from .surroundings import Loft, Tube
    r = 0.26 * h * rng.uniform(0.85, 1.15)
    lean = rng.uniform(-0.3, 0.3)
    rings = []
    for k, (q, w) in enumerate(((0.20, 0.10), (0.30, 0.72), (0.48, 1.0), (0.68, 0.84), (0.86, 0.50), (1.0, 0.08))):
        rings.append([(x + lean * q + r * w * rng.uniform(0.78, 1.18) * math.cos(a), y + r * w * rng.uniform(0.78, 1.18) * math.sin(a),
                       z + h * (q + rng.uniform(-0.03, 0.03))) for a in (2 * math.pi * i / 9 + k for i in range(9))])
    return [Tube("container_frame", (x, y, z - 0.3), (x + 0.2 * lean, y, z + 0.32 * h), 0.022 * h, 6), Loft("far_trees", rings, closed=True, caps=True, smooth=True)]


def tree_line(p: Place, count: int, seed: int = 818) -> list:
    """Trees along the road and along the far bank of the ditch: groups with gaps, a list of trees."""
    rng = random.Random(seed)
    out = []
    for i in range(count):                                            # along the road, on one side
        y = p.ditch_y - 14.0 - 11.0 * i
        if rng.random() < 0.82:
            out.append(tree(float(p.road_at(y)) - 8.0 + rng.uniform(-0.6, 0.6), y, 0.0, rng.uniform(8.0, 12.5), rng))
    for i in range(count):                                            # along the ditch, to both sides
        x = p.road_x + (18.0 + 9.5 * (i // 2)) * (1 if i % 2 else -1)
        if rng.random() < 0.7:
            out.append(tree(x + rng.uniform(-1.5, 1.5), p.ditch_y - 6.5 + rng.uniform(-0.8, 0.8), 0.0, rng.uniform(6.0, 10.5), rng))
    return out
