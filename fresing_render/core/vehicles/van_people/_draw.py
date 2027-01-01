"""Small shapes the people parts share (task 0887g)."""
from __future__ import annotations

import math

from ..kit import bar, rbox, tube

# letters as strokes on a field 1 high; (width, strokes)
STROKES = {"T": (.62, (((0, 1), (.62, 1)), ((.31, 1), (.31, 0)))), "A": (.70, (((0, 0), (.35, 1), (.70, 0)), ((.13, .34), (.57, .34)))), "X": (.66, (((0, 0), (.66, 1)), ((0, 1), (.66, 0)))),
           "I": (.06, (((.03, 0), (.03, 1)),)), "S": (.56, (((.56, .86), (.42, 1), (.14, 1), (0, .86), (0, .64), (.14, .52), (.42, .48), (.56, .36), (.56, .14), (.42, 0), (.14, 0), (0, .14)),)),
           "C": (.58, (((.58, .84), (.42, 1), (.16, 1), (0, .84), (0, .16), (.16, 0), (.42, 0), (.58, .16)),)), "H": (.58, (((0, 0), (0, 1)), ((.58, 0), (.58, 1)), ((0, .5), (.58, .5)))),
           "O": (.62, (((.16, 0), (0, .16), (0, .84), (.16, 1), (.46, 1), (.62, .84), (.62, .16), (.46, 0), (.16, 0)),)), "L": (.50, (((0, 1), (0, 0), (.50, 0)),)),
           "B": (.56, (((0, 0), (0, 1), (.40, 1), (.54, .88), (.54, .64), (.40, .52), (0, .52)), ((.40, .52), (.56, .38), (.56, .14), (.42, 0), (0, 0)))),
           "U": (.58, (((0, 1), (0, .16), (.16, 0), (.42, 0), (.58, .16), (.58, 1)),))}


def words(text, high, at, look=1, mat="black", name="SIGN LETTERS", thick=.17, deep=.004) -> list:
    """Letters ``high`` metres on an upright face at x, read from ahead (``look`` 1) or from behind (-1), their middle at ``at``."""
    gap, wide = .22, sum((STROKES[c][0] if c != " " else .30) + .22 for c in text) - .22
    x, out, w = -wide / 2, [], thick / 2
    for c in text:
        if c == " ":
            x += .30 + gap
            continue
        width, strokes = STROKES[c]
        for q in strokes:
            P = [(at[0], at[1] + look * (x + a) * high, at[2] + (z - .5) * high) for a, z in q]
            if len(P) == 2 or True:
                out += [bar(name, mat, [_past(a, b, w * high * .5), _past(b, a, w * high * .5)], [(-w * high, 0), (w * high, 0), (w * high, look * deep), (-w * high, look * deep)][::look], _across(a, b, look)) for a, b in zip(P, P[1:])]
        x += width + gap
    return out


def _past(a, b, d):
    """``a`` moved ``d`` further away from ``b``: strokes meet without a gap."""
    L = math.dist(a, b)
    return tuple(p + (p - q) / L * d for p, q in zip(a, b))


def _across(a, b, look):
    d = [q - p for p, q in zip(a, b)]
    return [0.0, -d[2], d[1]]


def hoop(name, mat, c, r, thick, n, axis="y"):
    """A ring round ``c``: a wheel chair's tyre."""
    a = [2 * math.pi * k / n for k in range(n)]
    P = [(c[0] + r * math.cos(t), c[1], c[2] + r * math.sin(t)) if axis == "y" else (c[0], c[1] + r * math.cos(t), c[2] + r * math.sin(t)) for t in a]
    return tube(name, mat, P, thick, 6, closed=True)


def cupboard(b, name, mat, x0, x1, deep, z0, z1, doors=1, front="", drawers=0, r=.006):
    """A cupboard on the left wall from x0 back to x1: its box, fronts with a gap between them, small pulls."""
    L, H = x0 - x1, z1 - z0
    b.block(name, mat, (L, deep - .02, H), ((x0 + x1) / 2, -(deep - .02) / 2, (z0 + z1) / 2), .004, 0)
    rows = drawers or 1
    w, h = L / doors, H / rows
    for k in range(doors):
        for q in range(rows):
            x, z = x0 - (k + .5) * w, z0 + (q + .5) * h
            b.block(name + " FRONT", front or mat, (w - .008, .018, h - .008), (x, -deep + .010, z), r, 1 if b.v.close else 0)
            if b.v.close:
                b.block(name + " PULL", "alu", (min(.10, w * .4), .012, .012), (x, -deep - .004, z + h / 2 - .035), .004, 1)


def strap(name, a, c, wide=.03, mat="signal_yellow"):
    return bar(name, mat, [a, c], [(-.002, -wide / 2), (.002, -wide / 2), (.002, wide / 2), (-.002, wide / 2)], [0, 0, 1.0] if abs(a[2] - c[2]) < .9 * math.dist(a, c) else [1.0, 0, 0])


def box(name, mat, size, at, r=.01, seg=1):
    return rbox(name, mat, size, at, r, seg)
