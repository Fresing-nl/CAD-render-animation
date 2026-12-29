"""More of what stands on an open bed (task 0893c; no Blender): bricks, blocks, boards, big bags, concrete rings, sawn timber, bales, scaffolding.

``GOODS[id]`` = (its name, how high it is, draw(s, d0, d1, w, z)). Places as in ``_open.Bed``; every one is drawn from the front wall to the rear, as many
as fit. ``OPTIONS`` / ``high`` / ``laid`` are for a body's own choice ``cargo``.
"""
from __future__ import annotations

import math

import numpy as np

from ..kit import part
from ..trailer_parts import revolve
from ..truck_frame import Option
from . import _loads as G, _logs as T
from ._open import Bed


def rows(d0, d1, deep, gap=.04):
    n = max(0, int((d1 - d0 + gap) / (deep + gap) + 1e-6))
    return [d0 + (deep + gap) * k for k in range(n)]


def heaped(s: Bed, name, mat, d, y, z, n, gap=.004, r=.004):
    """Equal blocks in a stack ``n`` = (along, across, up): the outer ones, one block far off."""
    (d0, d1), (y0, y1), (z0, z1) = d, y, z
    if not s.near:
        return s.box(name, mat, d, y, z, 0)
    if not s.close:
        n = (max(1, n[0] // 3), max(1, n[1] // 3), max(1, min(n[2], 5)))
    a, b, c = (d1 - d0) / n[0], (y1 - y0) / n[1], (z1 - z0) / n[2]
    for k in range(n[2]):
        for i in range(n[0]):
            for j in range(n[1]):
                if 0 < i < n[0] - 1 and 0 < j < n[1] - 1 and k < n[2] - 1:
                    continue
                s.box(name, mat, (d0 + a * i + gap / 2, d0 + a * (i + 1) - gap / 2), (y0 + b * j + gap / 2, y0 + b * (j + 1) - gap / 2), (z0 + c * k, z0 + c * (k + 1) - gap), r if n[0] * n[1] * n[2] < 70 else 0)


def pallet(s: Bed, d0, d1, y0, y1, z):
    """A pallet of any size -> its deck."""
    if not s.near:
        s.box("PALLET", "pallet", (d0, d1), (y0, y1), (z, z + .144), 0)
        return z + .144
    n = 7 if s.close else 3
    w = (d1 - d0 - .03 * (n - 1)) / n
    for k in range(n):
        s.box("PALLET BOARD", "pallet", (d0 + (w + .03) * k, d0 + (w + .03) * k + w), (y0, y1), (z + .122, z + .144), 0)
    for y in (y0 + .05, (y0 + y1) / 2, y1 - .05):
        s.box("PALLET BLOCK", "pallet", (d0, d1), (y - .05, y + .05), (z, z + .121), 0)
    return z + .144


def bands(s: Bed, d0, d1, y0, y1, z0, z1, n=2, mat="black"):
    """Bands round a stack, over its long way."""
    if s.near:
        for d in np.linspace(d0, d1, n + 2)[1:-1]:
            s.box("PACK BAND", mat, (d - .010, d + .010), (y0 - .003, y1 + .003), (z0, z1 + .003), 0)


def bricks(s, d0, d1, w, z):
    for d in rows(d0, d1, 1.0):
        for y in (-.62, .62):
            t = pallet(s, d, d + 1.0, y - .57, y + .57, z)
            heaped(s, "BRICK", "brick", (d + .02, d + .98), (y - .55, y + .55), (t, t + .92), (4, 5, 12))
            bands(s, d, d + 1.0, y - .55, y + .55, t, t + .92)


def blocks(s, d0, d1, w, z):
    for d in rows(d0, d1, 1.0):
        for y in (-.62, .62):
            t = pallet(s, d, d + 1.0, y - .57, y + .57, z)
            heaped(s, "BLOCK", "concrete", (d + .0, d + 1.0), (y - .56, y + .56), (t, t + 1.0), (2, 4, 5), .006)
            bands(s, d, d + 1.0, y - .56, y + .56, t, t + 1.0)


def boards(s, d0, d1, w, z):
    """Plasterboard: packs of boards 2.50 x 1.20 m on bearers, two across and two high."""
    for d in rows(d0, d1, 2.5, .05):
        for y in (-.62, .62):
            for k in range(2):
                b = z + .64 * k
                for q in (.25, .95, 1.55, 2.25) if s.near else ():
                    s.box("BOARD BEARER", "gypsum", (d + q - .05, d + q + .05), (y - .60, y + .60), (b, b + .078), 0)
                n = 20 if s.close else 5 if s.near else 1
                for i in range(n):
                    h, e = .55 / n, .004 * ((i * 7 + k) % 3)
                    s.box("PLASTERBOARD", "gypsum", (d + e, d + 2.5 - e), (y - .60 + e / 2, y + .60 - e / 2), (b + .08 + h * i, b + .08 + h * (i + 1) - (.0035 if s.near else 0)), 0)
                bands(s, d, d + 2.5, y - .60, y + .60, b + .08, b + .63, 2, "film")


def big_bags(s, d0, d1, w, z):
    """Bags of a cubic metre, bulging, with four loops."""
    g = np.random.default_rng(41)
    n, m = (20, 9) if s.close else (12, 5) if s.near else (4, 2)
    for d in rows(d0, d1, 1.02, .06):
        for y in (-.60, .60):
            h = .92 + .10 * g.random()
            a = np.linspace(0, 2 * np.pi, n, endpoint=False) + np.pi / n
            sq = np.maximum(np.abs(np.cos(a)), np.abs(np.sin(a))) ** -.72                              # between round and square
            V = []
            for f in np.linspace(0, 1, m):
                r = .455 * (.93 + .115 * math.sin(math.pi * min(1, f * 1.02)) ** .7) * (1 + .012 * math.sin(9 * f + d))
                V += [(s.x(d + .51) + r * q * math.cos(b), y + r * q * math.sin(b), z + h * f) for q, b in zip(sq, a)]
            V += [(s.x(d + .51) + .30 * q * math.cos(b), y + .30 * q * math.sin(b), z + h + .055) for q, b in zip(sq, a)] + [(s.x(d + .51), y, z + h + .075)]
            i = np.arange(n)
            j = (i + 1) % n
            F = [np.concatenate([np.stack([k * n + i, k * n + j, (k + 1) * n + j], 1), np.stack([k * n + i, (k + 1) * n + j, (k + 1) * n + i], 1)]) for k in range(m)]
            F.append(np.stack([m * n + i, m * n + j, np.full(n, (m + 1) * n)], 1))
            s.add(part("BIG BAG", "bag", np.array(V), np.concatenate(F), 60))
            if s.near:
                for p in (-.36, .36):
                    for q in (-.36, .36):
                        s.tube("BAG LOOP", "mark_blue", [(d + .51 + p - .06, y + q, z + h - .10), (d + .51 + p - .03, y + q * .9, z + h + .13), (d + .51 + p + .03, y + q * .9, z + h + .13), (d + .51 + p + .06, y + q, z + h - .10)], .012, 5, flat=.4)


def rings(s, d0, d1, w, z):
    """Concrete rings for a manhole, 1.24 m outside, standing two high; cones on some."""
    n = 40 if s.close else 18 if s.near else 8
    for i, d in enumerate(rows(d0, d1, 1.24, .02)):
        for j, y in enumerate((-.63, .63)):
            c = (s.x(d + .62), y, 0)
            s.box("DUNNAGE", "wood", (d + .05, d + 1.19), (y - .36, y - .28), (z, z + .06), 0), s.box("DUNNAGE", "wood", (d + .05, d + 1.19), (y + .28, y + .36), (z, z + .06), 0)
            for k in range(2):
                b = z + .06 + k * .51
                cone = k == 1 and (i + j) % 2
                top = [(.33, .56), (.44, .56), (.44, .50), (.62, .08)] if cone else [(.50, .50), (.555, .50), (.56, .465), (.62, .465)]
                low = [(.62, 0), (.565, 0), (.56, .03), (.50, .03)]
                s.add(revolve("CONCRETE RING", "concrete", [(r, h + b) for r, h in (top + low)][::1], n, "z", 35, closed=True).moved(t=c))


def timber(s, d0, d1, w, z):
    """Packs of boards, as long as the bed takes (up to 5 m)."""
    long = min(5.0, d1 - d0 - .05)
    for d in rows(d0, d1, long, .1)[:2]:
        parts, _h = T.packs(s.x(d + long), s.x(d), 1.10, .95, s.v.level)
        s.add([p.moved(t=(0, 0, z)) for p in parts])


def roll(s, name, mat, d, y, z, r, wide):
    """A round bale lying: its axle across the truck. Its straw stands out in rings at both ends."""
    n = 36 if s.close else 14 if s.near else 6
    h = wide / 2
    turns = 7
    if not s.close:
        prof = [(0, -h), (r - .06, -h), (r, -h + .07), (r, h - .07), (r - .06, h), (0, h)] if s.near else [(0, -h), (r, -h), (r, h), (0, h)]
        return s.add(revolve(name, mat, prof, n, angle=40).moved(t=(s.x(d), y, z + r)))
    end = [(r * (k + .5) / (turns + 1), h - .012 * (k % 2)) for k in range(turns + 1)]
    prof = [(0, -h)] + [(a, -b) for a, b in end] + [(r - .05, -h), (r - .008, -h + .06), (r, -h * .5), (r - .004, 0), (r, h * .5), (r - .008, h - .06), (r - .05, h)] + end[::-1] + [(0, h)]
    s.add(revolve(name, mat, prof, n, angle=40).moved(t=(s.x(d), y, z + r)))
    if s.close:
        for q in np.linspace(-h + .12, h - .12, 5):                                          # its net: dark lines round it
            s.add(revolve("BALE NET", "film", [(r - .004, q - .006), (r + .003, q - .006), (r + .003, q + .006), (r - .004, q + .006)], n, closed=True).moved(t=(s.x(d), y, z + r)))


def bale(s, mat, d0, d1, y0, y1, z0, z1):
    """A square bale: pressed in slices, six strings round it."""
    n = 9 if s.close else 3 if s.near else 1
    for k in range(n):
        a, b, e = d0 + (d1 - d0) * k / n, d0 + (d1 - d0) * (k + 1) / n, .008 * ((k * 5) % 3)
        s.box("SQUARE BALE", mat, (a + .002, b - .002), (y0 + e, y1 - e), (z0 + .002, z1 - e), .018)
    if s.near:
        for y in np.linspace(y0 + .14, y1 - .14, 6 if s.close else 3):
            s.box("BALE STRING", "mark_blue", (d0 - .003, d1 + .003), (y - .004, y + .004), (z0, z1 + .003), 0)


def scaffold(s, d0, d1, w, z, high=1.0):
    """Scaffolding: frames standing on edge, stacks of boards, tubes, boxes of couplers."""
    n = 6 if s.close else 5
    long = min(max((3.07, 2.57, 2.07), key=lambda q: q * len(rows(d0, d1, q, .05))), d1 - d0)      # the lengths it is made in: what fills the bed best
    k = 0
    for b in rows(d0, d1, long, .05) or [d0]:
        for i in range(12 if s.close else 6 if s.near else 1):                                   # the frames: 2.00 x 0.73 m, lying on their sides
            y = -1.12 + (.075 if s.near and s.close else .15) * i
            if not s.near:
                s.box("SCAFFOLD FRAME", "galv", (b + .05, b + 2.02), (-1.15, -.25), (z, z + .73), 0)
                continue
            for h in (.05, .70):
                s.tube("SCAFFOLD FRAME", "galv", [(b + .05, y, z + h), (b + 2.02, y, z + h)], .024, n)
            for d in (.12, .60, 1.95):
                s.tube("SCAFFOLD FRAME", "galv", [(b + d, y, z + .05), (b + d, y, z + .70)], .019, n - 1)
        for i in range(8 if s.close else 5 if s.near else 1):                                      # boards of steel, hooks at both ends
            t = .076 if s.close else .12 if s.near else .60
            for y in (.02, .37):
                s.box("SCAFFOLD BOARD", "galv" if k % 2 == 0 else "alu", (b + .03, b + long - .03), (y, y + .32), (z + .02 + t * i, z + .02 + t * i + min(t, .60) - .010), 0)
        if s.near:
            for h in (.02, .30):
                for d in (b + .25, b + long - .25):
                    s.box("SCAFFOLD PIN", "steel", (d - .02, d + .02), (.70, .72), (z, z + .80), 0) if h < .1 else None
            for a, h, r in G.packed(.20, .55, .0245 if s.close else .05, 3):                          # tubes for the rails
                s.tube("SCAFFOLD TUBE", "galv", [(b + .06, .96 + a, z + h), (b + long - .10, .96 + a, z + h)], r, n)
        k += 1


def cages(s, d0, d1, w, z):
    """Mesh boxes of 1.20 x 0.80 m with small parts."""
    for i, d in enumerate(rows(d0, d1, .82)):
        for y in (-.61, .61):
            a, b, c, e = d + .01, d + .79, y - .59, y + .59
            s.box("MESH BOX", "galv", (a, b), (c, e), (z + .10, z + .13), 0)
            s.box("SMALL PARTS", "steel" if i % 2 else "galv", (a + .03, b - .03), (c + .03, e - .03), (z + .13, z + .55 + .07 * (i % 3)), .02)
            for q in (a + .02, b - .02):
                for u in (c + .02, e - .02):
                    s.box("MESH BOX POST", "galv", (q - .02, q + .02), (u - .02, u + .02), (z, z + .97), 0)
            for h in (.34, .56, .78, .96) if s.near else (.96,):
                s.box("MESH BOX WIRE", "galv", (a, b), (c, c + .010), (z + h - .006, z + h + .006), 0), s.box("MESH BOX WIRE", "galv", (a, b), (e - .010, e), (z + h - .006, z + h + .006), 0)
                s.box("MESH BOX WIRE", "galv", (a, a + .010), (c, e), (z + h - .006, z + h + .006), 0), s.box("MESH BOX WIRE", "galv", (b - .010, b), (c, e), (z + h - .006, z + h + .006), 0)


GOODS = {"bricks": ("Bricks", 1.07, bricks), "blocks": ("Concrete blocks", 1.15, blocks), "plasterboard": ("Plasterboard", 1.28, boards), "big_bags": ("Big bags", 1.12, big_bags),
         "rings": ("Concrete rings", 1.14, rings), "packs": ("Packs of boards", 1.00, timber), "scaffolding": ("Scaffolding", .85, scaffold), "cages": ("Mesh boxes", .98, cages)}
OPTIONS = tuple(Option(i, g[0], .4) for i, g in GOODS.items())
STRAPPED = ("plasterboard", "packs", "scaffolding", "rings")


def laid(s: Bed, what, d0, d1, w, z):
    n0 = s.count
    GOODS[what][2](s, d0, d1, w, z)
    if what in STRAPPED:
        d1 = max((-float(q.V[:, 0].min()) for q in s.m.parts[n0:]), default=d1)                # (no strap where nothing lies)
        top = z + GOODS[what][1] - (0.02 if what == "rings" else .0)
        G.over(s, [float(d) for d in np.linspace(d0, d1, max(2, round((d1 - d0) / 1.6)) + 2)[1:-1]], w / 2, z, top, 1.24 if what in ("rings", "plasterboard") else 1.14)
