"""The classic pick-up's bed (task 0887i): three low drop sides round the flat floor over the engine, wooden runners on it; with a canvas over hoops as well. x = 0 its front, z = 0 the van's own deck."""
from __future__ import annotations

import math

import numpy as np

from ..chassis._kit import Bench
from ..kit import bar, part, rbox, tube
from ..spec import Field, Option
from ..van_frame import Body

HIGH, WIDE = .370, 1.650                                         # the drop sides, over all
TILT = 1.02                                                      # the canvas above the sides' foot


def side(b, L, at, turn=False):
    """A drop side: a frame with three flat fields pressed in, its hinges below and a lever at each end."""
    h, t = HIGH, .032
    out = [rbox("DROP SIDE", "body", (L, t, h), (0, 0, h / 2), .008, 2 if b.v.near else 0)]
    if b.v.near:
        n = 3 if L > 2 else 2
        w = (L - .10) / n
        for k in range(n):
            x = -L / 2 + .05 + w * (k + .5)
            for z in (.10, h - .07):                                                             # two long beads round each field
                out.append(rbox("DROP SIDE BEAD", "body", (w - .05, .014, .022), (x, t / 2, z), .006, 1))
            out += [rbox("DROP SIDE BEAD", "body", (.022, .014, h - .16), (x + s * (w / 2 - .035), t / 2, h / 2 + .015), .006, 1) for s in (1, -1)]
        for x in np.linspace(-L / 2 + .22, L / 2 - .22, n + 1):
            out.append(tube("DROP SIDE HINGE", "body", [(x - .045, t / 2 + .004, .006), (x + .045, t / 2 + .004, .006)], .011, 10))
        for s in (1, -1):
            out += [rbox("DROP SIDE LEVER", "body", (.030, .018, .13), (s * (L / 2 - .040), t / 2 + .010, h - .10), .006, 1), rbox("DROP SIDE LEVER", "body", (.075, .014, .030), (s * (L / 2 - .030), t / 2 + .010, h - .045), .005, 1)]
    if turn:
        R = np.array([[0, -1.0, 0], [1.0, 0, 0], [0, 0, 1.0]])
        out = [p.moved(R) for p in out]
    return [p.moved(t=at) for p in out]


def make(v):
    b, L = Bench(v), v.length
    b.v = v
    w = WIDE / 2 - .016
    b.pair(side(b, L - .02, (-L / 2, w, 0)))
    b.add(*side(b, WIDE - .07, (-L + .016, 0, 0), True))
    b.block("BED FLOOR", "plywood" if not v.near else "body", (L - .05, WIDE - .07, .012), (-L / 2, 0, .006), .002, 0)
    if v.near:
        for y in np.linspace(-.68, .68, 9):
            b.block("BED RUNNER", "wood", (L - .10, .050, .022), (-L / 2, float(y), .022), .004, 1)
    if v.tilt == "canvas":
        canvas(b, v, L)
    b.boxes = [((L, WIDE, HIGH), (-L / 2, 0, HIGH / 2))] + ([((L, WIDE - .1, TILT - HIGH), (-L / 2, 0, (TILT + HIGH) / 2))] if v.tilt == "canvas" else [])
    b.logo = [(s, -L / 2, HIGH + .30, min(1.4, .6 * L), .30, WIDE / 2 - .008) for s in (1, -1)] if v.tilt == "canvas" else []
    return b.done(0)


def canvas(b, v, L):
    """The tilt: canvas pulled over hoops, sagging a little between them."""
    n = 5
    hoops = np.linspace(-.05, -L + .05, n)
    xs = np.unique(np.concatenate([np.linspace(a, c, 7 if v.near else 2) for a, c in zip(hoops[:-1], hoops[1:])]))[::-1]
    a = np.linspace(0, 1, 27 if v.near else 7)
    w = WIDE / 2 - .012
    rows = []
    for x in xs:
        sag = .014 * math.sin(math.pi * float(np.interp(-x, -hoops, range(n))) % math.pi) if v.near else 0.0
        o = []
        for q in a:                                                                               # from the left foot over the top to the right foot
            t = (q - .5) * 2
            e = abs(t)
            y = -w * np.sign(t) * (1 - max(0, 1 - e / .52) ** 2.4 * 1.0) if e < .52 else -w * np.sign(t)
            z = TILT - .10 * (e / .52) ** 3.2 if e < .52 else TILT - .10 - (TILT - .10 - HIGH + .06) * (e - .52) / .48
            o.append((x, y * (1 - sag * .8), z - sag))
        rows.append(o)
    V = np.array(rows)
    k, m = len(a), len(xs)
    V = V.reshape(-1, 3)
    i, r = np.meshgrid(np.arange(k - 1), np.arange(m - 1))
    q = (r * k + i).ravel()
    T = np.concatenate([np.stack([q, q + 1, q + k + 1], 1), np.stack([q, q + k + 1, q + k], 1)])
    b.add(part("TILT", "canvas", np.concatenate([V, V - [0, 0, .003]]), np.concatenate([T, T[:, ::-1] + len(V)]), 55))
    for at, flip in ((0, 1), (m - 1, -1)):                                                         # front and rear
        o = V[at * k:(at + 1) * k]
        c = np.concatenate([o, [o.mean(0)]])
        f = np.stack([np.arange(k), (np.arange(k) + 1) % k, np.full(k, k)], 1)
        b.add(part("TILT", "canvas", np.concatenate([c, c - [.003 * flip, 0, 0]]), np.concatenate([f[:, ::flip], f[:, ::-flip] + k + 1]), 55))
    if v.near:
        for x in hoops[1:-1]:                                                                     # the hoops draw through
            o = V[np.abs(xs - x).argmin() * k:][:k]
            b.add(bar("TILT SEAM", "canvas", o + [0, 0, .002], [(-.002, -.02), (.003, -.012), (.003, .012), (-.002, .02)], np.array([1.0, 0, 0])))


MODULE = Body("classic_bed", "Its own flat bed", make, weight=30, fields=(Field("tilt", "Cover", (Option("none", "Open", 3), Option("canvas", "Canvas over hoops", 1)), True, "Body"),), length=(1.60, 2.85, .05, 2.65),
              high=lambda v: TILT if v.tilt == "canvas" else HIGH, width=lambda v: WIDE, gives=("floor", "open"), mass=lambda v: .05, least=lambda v: .2, asks=("bed",),
              needs=(("classic", "This bed is part of the classic pick-up"),), close=False)
