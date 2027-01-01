"""Small solid silhouettes, in local metres. One mesh per district, no camera-facing pieces."""
from __future__ import annotations

import math

import numpy as np

STEEL = (.19, .23, .26)
CHALK = (.69, .69, .63)
SLATE = (.055, .065, .072)
RUST = (.48, .09, .038)
BRICK = (.29, .145, .085)
CARGO = (RUST, (.055, .12, .17), (.35, .19, .07), (.12, .23, .22))


class Shape:
    """Faces of one object. Keep or omit the whole thing, including its top."""
    def __init__(self):
        self.xyz, self.faces, self.colours = [], [], []
        self.cost = 0

    def face(self, colour, *points):
        self.faces.append((*points, -1) if len(points) == 3 else points)
        self.colours.append(colour)
        self.cost += len(points) - 2

    def walls(self, ring, lo, hi, colour, scale=1.):
        i, n = len(self.xyz), len(ring)
        self.xyz.extend((x, y, lo) for x, y in ring)
        self.xyz.extend((x * scale, y * scale, hi) for x, y in ring)
        for k in range(n):
            a, b = i + k, i + (k + 1) % n
            self.face(colour, a, b, b + n, a + n)
        return i + n

    def box(self, x, y, lo, w, d, hi, colour, top=None, pitch=0.):
        a, b = w / 2, d / 2
        k = self.walls([(x-a, y-b), (x+a, y-b), (x+a, y+b), (x-a, y+b)], lo, hi, colour)
        if pitch:
            self.xyz.extend([(x-a, y, hi + pitch), (x+a, y, hi + pitch)])
            self.face(colour, k+1, k+2, k+5)
            self.face(colour, k+3, k, k+4)
            self.face(top, k, k+1, k+5, k+4)
            self.face(top, k+2, k+3, k+4, k+5)
        else:
            self.face(colour if top is None else top, k, k+1, k+2, k+3)
        if lo > 0:
            self.face(colour, k-1, k-2, k-3, k-4)

    def drum(self, radius, lo, hi, colour, sides=10, taper=1., peak=0.):
        ring = [(radius * math.cos(i * math.tau / sides), radius * math.sin(i * math.tau / sides)) for i in range(sides)]
        k = self.walls(ring, lo, hi, colour, taper)
        self.xyz.append((0., 0., hi + peak))
        for i in range(sides):
            self.face(colour, k+i, k+(i+1) % sides, k+sides)

    def beam(self, a, b, width, colour=STEEL, taper=1.):
        # A triangular section stays visible even when looking straight along the quay.
        v = np.subtract(b, a)
        u = np.cross(v, (0, 0, 1) if v[0] or v[1] else (1, 0, 0))
        u = u * (.58 * width / np.linalg.norm(u))
        w = np.cross(v, u) * (.866 / np.linalg.norm(v))
        ring = np.array([u, -.5 * u + w, -.5 * u - w])
        k = len(self.xyz)
        self.xyz.extend(a + ring)
        self.xyz.extend(b + taper * ring)
        for i in range(3):
            j = (i + 1) % 3
            self.face(colour, k+i, k+j, k+j+3, k+i+3)
        self.face(colour, k+2, k+1, k)
        self.face(colour, k+3, k+4, k+5)


def footprint(h, wall, roof):
    """Use the cleaned map outline, retaining courtyards and concavities."""
    import manifold3d
    m = Shape()
    rings = [h.ring]
    if h.yard is not None:
        rings.append(h.yard[::-1])
    ids = []
    for r in rings:
        k = m.walls(r - h.ring.mean(0), -2., h.height, wall)
        ids.extend(range(k, k + len(r)))
    for tri in manifold3d.triangulate(rings):
        m.face(roof, *(ids[i] for i in tri))
    return m


def landmark(kind, seed, height=None):
    """Local X follows the road or quay. A crane reaches to its right (negative Y)."""
    m = Shape()
    if kind == "hall":
        m.box(0, 0, -2, 94, 44, height or 13, (.46, .47, .45), STEEL, 2)
        for x in range(-39, 45, 13):
            m.box(x, -22, .1, 6, .6, 6, STEEL)
    elif kind in ("tank", "silo"):
        silo = kind == "silo"
        m.drum(5 if silo else 16, -2, height or (25 if silo else 16), CHALK, 8 if silo else 12, peak=3 if silo else .6)
    elif kind == "stack":
        h = height or 90
        for i in range(5):
            m.drum(3 - i * .23, -2 if i == 0 else h*i/5, h*(i+1)/5, CHALK if i % 2 else RUST, 6, .92)
    elif kind == "ship":
        k = m.walls([(-88,-12), (62,-15), (92,0), (62,15), (-88,12)], -4, 9, SLATE)
        m.face(STEEL, k, k+1, k+3, k+4)
        m.face(STEEL, k+1, k+2, k+3)
        m.box(-60, 0, 9, 20, 21, 28, CHALK)
        m.box(-60, 0, 27, 24, 28, 31, STEEL)
        m.box(-78, 0, 9, 8, 8, 25, RUST)
        for i in range(8):
            m.box(-40 + i * 13, 0, 9, 12, 24, 17 + 3 * ((seed >> i) % 3), CARGO[(seed >> i) % 4])
    elif kind == "crane":
        for x in (-9, 9):
            for y in (-10, 10):
                m.beam((x, y, -2), (.55*x, y, 48), 3)
            m.beam((x, -10, 18), (x, 10, 18), 2)
            m.beam((.55*x, 10, 48), (0, -6, 84), 2, RUST)
        m.box(0, -15, 47, 12, 96, 51, RUST)
        m.box(0, 24, 51, 14, 14, 60, CHALK)
        for y in (-61, -32, 31):
            m.beam((0,-6,84), (0,y,51), 1.1, RUST)
    elif kind == "spire":
        h = height or 42
        m.box(0, 0, -2, 9, 9, .65*h, BRICK)
        m.drum(6.6, .65*h, h, SLATE, 4, .04)
    elif kind == "turbine":
        h = height or 95
        m.drum(3, -2, h, CHALK, 6, .48)
        m.box(0, 0, h-2, 5, 11, h+2, CHALK)
        for i in range(3):
            a = math.radians(seed % 120 + 120*i)
            m.beam((0,-6,h), (.57*h*math.sin(a), -6, h+.57*h*math.cos(a)), 4, CHALK, .12)
    elif kind == "mast":
        h = height or 65
        m.drum(1.7, -2, h, STEEL, 4, .19)
        for z in (.82*h, .91*h):
            m.box(0, 0, z, 4, 3, z+2, CHALK)
    elif kind == "pylon":
        for x in (-4, 4):
            for y in (-3, 3):
                m.beam((x,y,-2), (0,0,42), 1.3, taper=.45)
        for z in (29, 36):
            m.box(0, 0, z, 2, 16, z+1, STEEL)
    elif kind == "tree":
        h = 12 + seed % 5
        m.drum(.42, -1, h*.46, BRICK, 3)
        green = (.034, .064 + .007*(seed % 4), .016)
        m.drum(3.35, h*.35, h*.72, green, 7, 1., h*.26)
        # Offset the crown rings so the avenue does not read as a row of cones.
        for j in range(14):
            x, y, z = m.xyz[7+j]
            t = math.sin(13*j + seed)
            m.xyz[7+j] = (x*(1+.17*t), y*(1+.17*t), z + 1.25*t)
    else:
        raise ValueError(kind)
    return m
