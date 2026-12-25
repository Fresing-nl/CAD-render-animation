"""The sliding cover (task 0884e): cloth on hoops that runs on wheels along the bed, pushed together at the front or the rear, between two end walls. x = 0 the
bed's front edge, z = 0 the bed."""
from __future__ import annotations

import numpy as np

from ..kit import rounded
from ..trailer_chassis._kit import FRONT, Bench, bar, plate
from ..trailer_frame import Body
from . import _closed as C

SHUT = .155                              # metres a hoop with its cloth takes when the cover is pushed together


def _arch(w, H, low, n):
    """Half round corners over upright sides: (y, z) from the left foot over the top to the right one, ``n`` points."""
    o = rounded([(-w / 2, low), (w / 2, low), (w / 2, H), (-w / 2, H)], [0, 0, .20, .20], 5)
    o = np.asarray(o, float)
    k = int(np.argmin(np.hypot(o[:, 0] - w / 2, o[:, 1] - low)))
    o = np.roll(o, -k, 0)
    if abs(o[1, 1] - low) < 1e-6:
        o = np.roll(o[::-1], 1, 0)
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(o, axis=0).T))])
    t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, o[:, 0]), np.interp(t, s, o[:, 1])], 1)


def make(v):
    s = Bench(v, zone=1)
    L, H, w = v.long, v.height, v.wide
    y = w / 2
    # two end walls with their own arch
    end = _arch(w - .03, H, 0.0, v.pick(40, 28, 10))
    for d0, d1, name, mat in ((.02, .07, "END WALL", "body"), (L - .07, L - .02, "END WALL", "body")):
        s.add(plate(name, mat, end, FRONT, s.x(d1), s.x(d0)))
    s.add(bar("END WALL RIM", "alu", [(s.x(.045), a, b) for a, b in end], [(-.022, -.045), (.012, -.045), (.012, .045), (-.022, .045)], [(0, a, b - H * .4) for a, b in end]))
    s.add(bar("END WALL RIM", "alu", [(s.x(L - .045), a, b) for a, b in end], [(-.022, -.045), (.012, -.045), (.012, .045), (-.022, .045)], [(0, a, b - H * .4) for a, b in end]))
    for g in (-.70, 0, .70):
        s.box("END WALL POST", "alu", (.068, .115), (g - .04, g + .04), (0, H - .10), .006)
        s.box("END WALL POST", "alu", (L - .022, L + .002), (g - .04, g + .04), (0, H - .10), .006)
    s.box("COVER RAIL", "alu", (.02, L - .02), (y - .034, y + .006), (-.055, .015), .006, both=True)
    # the hoops and the cloth between them
    n = max(4, round((L - .16) / .80))
    k, m = v.pick(8, 6, 2), v.pick(40, 26, 10)
    a, b = .09, L - .09
    if v.cover == "front":
        b = a + SHUT * n
    elif v.cover == "rear":
        a = b - SHUT * n
    A = _arch(w - .004, H - .006, .02, m)
    mid = np.array([0.0, H * .45])
    out = (A - mid) / np.linalg.norm(A - mid, axis=1, keepdims=True)
    u = np.linspace(0, n, n * k + 1)
    sag = np.abs(np.sin(np.pi * u))
    deep = sag[:, None] * (.030 if v.cover == "closed" else .16) * (1 - .35 * np.linspace(-1, 1, m)[None] ** 4)
    P = A[None] - out[None] * deep[..., None]
    C.sheet(s, "SLIDING COVER", np.stack([np.repeat((s.x(0) - (a + (b - a) * u / n))[:, None], m, 1), P[..., 0], P[..., 1]], 2), up=(0, 0, 1))
    for q in range(n + 1):
        d = a + (b - a) * q / n
        I = _arch(w - .030, H - .020, .03, v.pick(30, 20, 8))
        s.add(bar("HOOP", "galv", [(s.x(d), c, z) for c, z in I], [(-.012, -.014), (.012, -.014), (.012, .014), (-.012, .014)], [(0, c, z - H * .45) for c, z in I]))
        s.box("HOOP CARRIAGE", "steel", (d - .060, d + .060), (y - .040, y + .010), (.010, .055), .004, both=True)
    for d in (a, b):                                                   # the end hoops are stronger, with a lever
        s.add(bar("COVER END", "alu", [(s.x(d), c, z) for c, z in A], [(-.004, -.030), (.012, -.030), (.012, .030), (-.004, .030)], [(0, c, z - H * .45) for c, z in A]))
        s.box("COVER LEVER", "galv", (d - .014, d + .014), (y + .004, y + .022), (.35, .95), .005, both=True)
    if v.load == "coils":
        c, e, deep = v.trough or (.2, L - .2, 0.0)
        g = 2 if e - c < 6.8 else 3
        C.coils(s, [c + (e - c) * (i + .5) / g for i in range(g)], -deep, .92)
    elif v.load == "sheets":
        for i, d in enumerate((L * .20, L * .50, L * .78)):
            long = 3.0 - .4 * i
            for t in (-.9, 0, .9):
                s.box("PACK TIMBER", "wood", (d + t * long / 2.4 - .05, d + t * long / 2.4 + .05), (-.95, .95), (0, .10), 0, 0)
            for j in range(6 if s.near else 1):
                h = .055 if s.near else .33
                s.box("SHEET PACK", "steel", (d - long / 2 + .01 * (j % 2), d + long / 2), (-.85 + .008 * (j % 3), .85), (.10 + j * h + .003, .10 + (j + 1) * h), 0, 0)
            for t in (-.32, .32):
                s.box("PACK STRAP", "galv", (d + t * long - .016, d + t * long + .016), (-.853, .853), (.098, .433), 0, 0)
    elif v.load != "none":
        C.pallets(s, .14, L - .14, w - .06, H - .45, v.load)
    C.lamps(s, v, 1.02, .10, .10)
    s.zone = 0
    s.tape(.2, L - .2, -.085, y + .0025, (L + .001, 1.20, .06))
    return C.ready(s, v, y)


def _says(v):
    if v.load == "coils" and not v.trough:
        yield "Steel coils stand in an open well: this frame has none, or its lids are on", "body_load", "frame", "frame_lids"


MODULE = Body(
    "cover", "Cover that slides together", make, weight=.8, asks=("long", "height", "wide", "trough"), needs=C.LEVEL,
    fields=(C.choice("load", "Inside", ("none", "Empty", 2), ("sheets", "Steel sheets in packs", 1), ("coils", "Steel coils", .3), ("half", "Half full, pallets", .5), ("pallets", "Full, pallets", .5)),),
    states=(C.choice("cover", "Cover", ("closed", "Closed", 5), ("front", "Pushed to the front", 1), ("rear", "Pushed to the rear", 1)),), says=_says, high=lambda v: v.height, height=(1.6, 3.10, .01, 2.60), dense=2.0, edge="alu", mass=1.6,
    usual={**C.GUARDED, "under": ("air_tanks",)})
