"""Straw and hay (task 0893c): a flat bed with hay ladders at both ends; round bales, square ones, or wrapped ones."""
import numpy as np

from ..truck_frame import Body, Field, Number, Option
from . import _goods as W
from ._open import EMPTY, FILL, GUARDED, HALF, RINGS, Bed, bed, flat_floor, full

TOP = .28
ROUND = .62                                 # a round bale's radius; 1.22 m wide
SQUARE = (1.20, .90)                        # width and height of a big square one, 2.40 m long
MAT = {"straw": "straw_bale", "hay": "hay", "wrapped": "bale_wrap"}


def high_of(v):
    """How high the ladders are."""
    return v.ladder_high or 1.90


def layers(v):
    return int(v.layers or 2)


def ladder(s, d, z, h, k):
    """An open frame of tubes, leaning out a little (``k`` = which way)."""
    y, o = HALF - .10, .10
    at = lambda f: d + k * o * f                                                          # noqa: E731
    for q in (y, .40):
        s.tube("HAY LADDER", "body", [(at(0), q, z - .10), (at(1), q, z + h)], .030, 10 if s.close else 5, both=True)
    for f in np.linspace(.18, 1, max(3, round(h / .32))):
        s.tube("HAY LADDER", "body", [(at(f), -y, z + h * f), (at(f), y, z + h * f)], .022, 8 if s.close else 4)


def make(v):
    s, L, w = Bed(v), v.length, 2 * HALF
    h = high_of(v)
    bed(s, 0.0, L, w, TOP, "body" if v.look == "paint" else "chassis", "wood", rings=True if v.rings_side is None else v.rings_side)
    ladder(s, .09, TOP, h, 0)
    if v.rear_ladder == "yes":
        ladder(s, L - .06, TOP, h, 1)
    top = 0
    if v.cargo != "empty":
        top, over = lay_bales(s, v, .16, L - .12, TOP + .002)
        front = (.05, TOP + min(h, top) - .05)
        for q in (-.70, .70) if s.near and top else ():                                   # two long straps over the load, from the front ladder to the floor behind it
            s.tube("LOAD STRAP", "strap", [(d, q, z) for d, z in (front, *over)], .012, 6, flat=.35)
    boxes = [(0, L, HALF, .10, TOP), (0, .12, HALF, TOP, TOP + h)] + ([(.2, .2 + (L - .35) * full(v), 1.22, TOP, TOP + top)] if top else [])
    return s.finish(boxes)


def lay_bales(s, v, d0, d1, z):
    """-> how high they reach above the floor, and the line of a strap over them: [(d, z)]."""
    mat, n = MAT[v.cargo], layers(v)
    end = d0 + max(1.3, (d1 - d0) * full(v))
    if v.bale == "round":
        r, step, top = ROUND, 2 * ROUND + .01, 0
        m = max(1, int((end - d0) / step))
        pad = (d1 - d0 - m * step) / 2 if full(v) > .95 else 0
        for k in range(n):
            up = k * r * 1.70
            for i in range(m - k):
                for y in (-.62, .62) if s.near else (0,):
                    W.roll(s, "ROUND BALE", mat, d0 + pad + r + step * (i + k / 2), y, z + up, r, 1.20 if s.near else 2.44)
                    top = up + 2 * r
        k = min(n, m) - 1                                                                  # over the top row, down the slope behind it
        c0, c1, cb, q = d0 + pad + r + step * k / 2, d0 + pad + r + step * (m - 1 - k / 2), d0 + pad + r + step * (m - 1), r * .72
        line = [(c0 - q, z + top - r + q), (c0, z + top + .015), (c1, z + top + .015), (c1 + q + .01, z + top - r + q + .01)]
        return top, line + ([(cb + q + .01, z + r + q + .01)] if k else []) + [(cb + r + .015, z + r), (cb + r * .9, z)]
    a, h = SQUARE
    m = max(1, int((end - d0) / (a + .02)))
    pad = (d1 - d0 - m * (a + .02)) / 2 if full(v) > .95 else 0
    if v.bale == "small" and not s.near:
        a = (end - d0 - .02) / max(1, int((end - d0) / 1.2)) - .02
        m, n, h = max(1, int((end - d0) / 1.2)), 1, max(1, round(n * .9 / .36)) * .36
    elif v.bale == "small":                                                                # the old small ones: 1.21 x 0.46 x 0.36 m, a wall of them, every second layer half a bale on
        a, h, b = .46, .36, 1.21
        m, up = max(1, int((end - d0) / (a + .01))), max(1, round(n * .9 / h))
        for k in range(up):
            on = k % 2 * (a + .01) / 2
            for i in range(m - k % 2):
                for y0 in (-1.215, .005):
                    small(s, mat, d0 + .02 + on + (a + .01) * i, y0, z + h * k, a, b, h)
        return up * h, square(d0, d0 + .03 + (a + .01) * m, z, up * h)
    for k in range(n):
        for i in range(m):
            for y0, y1 in ((-1.215, -.005), (.005, 1.215)) if s.near else ((-1.215, 1.215),):
                W.bale(s, mat, d0 + pad + (a + .02) * i, d0 + pad + (a + .02) * i + a, y0, y1, z + h * k, z + h * (k + 1))
    return n * h, square(d0 + pad, d0 + pad + (a + .02) * m, z, n * h)


def square(a, b, z, top):
    return [(a, z + top + .012), ((a + b) / 2, z + top + .012), (b, z + top + .012), (b + .012, z + top - .03), (b + .012, z)]


def small(s, mat, d, y, z, a, b, h):
    s.box("SMALL BALE", mat, (d, d + a), (y + .003, y + b - .003), (z + .002, z + h - .002), .012 if s.close else 0)
    if s.close:
        for q in (d + .13, d + a - .13):
            s.box("BALE STRING", "mark_blue", (q - .003, q + .003), (y, y + b), (z + .001, z + h + .001), 0)


def tall(v):
    n = layers(v)
    if v.cargo == "empty":
        return 0
    return {"round": (n - 1) * ROUND * 1.70 + 2 * ROUND, "small": max(1, round(n * .9 / .36)) * .36}.get(v.bale, n * SQUARE[1]) + .04


MODULE = Body("bales", "Straw and hay", make, weight=.3, length=(4.0, 9.6, .05, 7.4), asks=("bed",), usual=GUARDED, gives=("floor", "open"),
              fields=(Field("look", "Look", (Option("wood", "Wooden floor", 3), Option("paint", "Painted", 1))), Field("cargo", "On it", (EMPTY, Option("straw", "Straw", 2), Option("hay", "Hay", 2), Option("wrapped", "Wrapped in film", 1))),
                      Field("bale", "Bales", (Option("round", "Round", 2), Option("square", "Large, square", 2), Option("small", "Small, square", .5))), Number("layers", "Layers", 1, 3, 1, ""), FILL,
                      Field("rear_ladder", "Ladder at the rear", (Option("yes", "Yes", 3), Option("none", "None", 1))), Number("ladder_high", "Height of the ladders", 1.00, 2.60, .10), RINGS),
              says=lambda v: {"fill": 100, "layers": 2, "ladder_high": 1.90}, floor=flat_floor(TOP), reach=lambda v: .08,
              high=lambda v: TOP + max(high_of(v) + .03, tall(v)), mass=lambda v: .5 + .17 * v.bed)
