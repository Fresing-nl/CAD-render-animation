"""Seats for passengers (task 0887g). One seat: its middle at x = y = 0, looking along +x, z = 0 the floor it stands on; ``HIGH`` to the top of
the head rest. Where the roof is low a seat stands lower (task 0887a)."""
from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from ..kit import bar, rbox, tube

HIGH = 1.24                                                      # the head rest above the floor
WIDE = .43                                                       # metres across for one
CUSHION = .46                                                    # what one sits on
FRONT, BACK = .28, -.47                                          # how far a seat reaches ahead and behind of its middle
LEAN = .20                                                       # the back, in radians
STYLES = (("van", "Cloth, as in the van"), ("coach", "High backs with arm rests"), ("bench", "Plain bench"), ("blue", "Cloth in two blues"))


def leant(p, at=(-.20, 0, .42), a=LEAN):
    """``p``, drawn upright, leant back round the foot of the back rest."""
    c, s = math.cos(a), math.sin(a)
    R = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
    return p.moved(t=[-q for q in at]).moved(R, at)


def _hollow(w, deep, axis):
    """Bolsters: a cushion a little lower in its middle, its edges stay."""
    def f(V):
        V = V.copy()
        up = V[:, axis] > 0
        V[up, axis] -= deep * (1 - np.minimum(1, np.abs(V[up, 1]) / (w * .42)) ** 2)
        return V
    return f


@lru_cache(64)
def one(style="van", near=True, close=False, w=WIDE, low=0.0, arm=0, belt=True, legs="floor") -> tuple:
    """One seat. ``low`` = how much lower it stands, ``arm`` = 1 / -1 an arm rest on its left / right side, ``legs`` = floor | wall1 | wall-1 (one leg,
    the other end on the wall at the left / right)."""
    W, g, d, few = w - .02, 3 if close else 1, low, 1 if close else 0              # (``few``: small pieces are plain boxes from a distance)
    soft, inlay = {"coach": ("seat", "cloth_blue"), "bench": ("cloth", ""), "blue": ("cloth_navy", "cloth_blue")}.get(style, ("seat", "cloth"))
    top = {"coach": .76, "bench": .52}.get(style, .62)
    out = [rbox("SEAT", soft, (.50, W, .14), (.02, 0, .40 - d), .045, g, taper=_hollow(W, .022, 2) if close else None)]
    B = [rbox("SEAT", soft, (.11, W, top), (-.245, 0, .44 + top / 2), .045, g, taper=_hollow(W, .022, 0) if close else None)]
    if inlay:
        out.append(rbox("SEAT INLAY", inlay, (.40, W * .56, .03), (.02, 0, .452 - d if close else .460 - d), .012, few))
        B.append(rbox("SEAT INLAY", inlay, (.03, W * .56, top * .80), (-.205 if close else -.197, 0, .45 + top * .47), .012, few))
    if style == "coach":
        B.append(rbox("SEAT HEAD REST", "cloth_navy", (.035, W * .72, .19), (-.188, 0, .44 + top - .12), .015, g if close else 0))
        B.append(rbox("SEAT GRIP", "black", (.03, .10, .022), (-.30, 0, .44 + top + .012), .008, few))
    elif style != "bench":
        B.append(rbox("SEAT HEAD REST", soft, (.085, W * .60, .16), (-.245, 0, .44 + top + .095), .035, g))
        if close:
            B += [tube("SEAT HEAD REST ROD", "chrome", [(-.245, y, .44 + top - .02), (-.245, y, .44 + top + .05)], .006, 8) for y in (.055, -.055)]
    B.append(rbox("SEAT SHELL", "black", (.018, W - .02, top - .06), (-.305, 0, .43 + top / 2), .008, few))
    if close and style != "bench":                                 # a net for a magazine on its back
        B.append(rbox("SEAT POCKET", "grey", (.012, W * .66, .20), (-.319, 0, .66), .005, 1))
        B.append(tube("SEAT POCKET", "black", [(-.327, W * .33, .765), (-.332, 0, .762), (-.327, -W * .33, .765)], .006, 6))
    if arm:
        B.append(rbox("SEAT ARM REST", "black", (.32, .045, .045), (-.08, arm * (W / 2 + .004), .655), .018, 2 if close else 0))
    out += [leant(p).moved(t=(0, 0, -d)) for p in B]
    if belt:
        s = 1 if arm == 0 else -arm                                # from the shoulder on the far side of the arm rest
        a, m, e = (-.33 - .10, s * W * .36, 1.00), (-.10, -s * .02, .72), (-.17, -s * W * .47, .47)
        P = [np.array(a) - [0, 0, d], np.array(m) - [.05, 0, d], np.array(e) - [0, 0, d]]
        if style == "bench":
            P[0][2] -= .10
        sec = [(-.0015, -.023), (.0015, -.023), (.0015, .023), (-.0015, .023)]
        if close:
            t = np.linspace(0, 1, 9)[:, None]
            Q = (1 - t) ** 2 * P[0] + 2 * t * (1 - t) * (P[1] - [.06, 0, 0]) + t ** 2 * P[2]
        else:
            Q = np.array([P[0], P[2]])
        out.append(bar("SEAT BELT", "belt", Q, sec, [1.0, 0, .3]))
        out.append(rbox("SEAT BUCKLE", "belt_red" if close else "black", (.035, .022, .07), (-.14, -s * (W / 2 - .025), .485 - d), .006, few))
    z = .34 - d
    if z > .04:
        feet = {"wall1": (-W * .30,), "wall-1": (W * .30,)}.get(legs, (W * .34, -W * .34))
        out += [rbox("SEAT FRAME", "dark", (.42, W * .9, .035), (0, 0, z), .008, few)]
        for y in feet:
            if close:
                out += [bar("SEAT LEG", "alu_paint", [(.17, y, z), (.12, y, .03)], [(-.02, -.02), (.02, -.02), (.02, .02), (-.02, .02)], [0, 1.0, 0]),
                        bar("SEAT LEG", "alu_paint", [(-.17, y, z), (-.12, y, .03)], [(-.02, -.02), (.02, -.02), (.02, .02), (-.02, .02)], [0, 1.0, 0])]
                out.append(rbox("SEAT RAIL", "alu", (.44, .04, .018), (0, y, .009), .004, 1))
            else:
                out.append(rbox("SEAT LEG", "alu_paint", (.30, .035, z), (0, y, z / 2), .004, 0))
        if legs != "floor":
            out.append(rbox("SEAT RAIL", "alu", (.40, .03, .04), (0, (1 if legs == "wall1" else -1) * (W / 2 + .003), z), .006, few))
    return tuple(out)


def lower(high: float) -> float:
    """How much lower a seat stands so that its head rest keeps under ``high``."""
    return max(0.0, min(.30, HIGH - high))


def seats(xs, ys, floor, high, near=True, style="van", close=False) -> list:
    """Seats in rows: their middles at x and y, on the floor, no higher than ``high`` above it."""
    d = lower(high)
    return [p.moved(t=(x, y, floor + .012)) for x in xs for y in ys for p in one(style, near, close, WIDE, d)]


def folding(close=False, down=False, low=0.0) -> list:
    """A tip-up seat for the entrance: it looks ahead as the others, on one post in the floor; its cushion stands up when nobody sits on it."""
    g, W, d = 2 if close else 1, WIDE - .03, low
    out = [rbox("SEAT", "black", (.035, W, .56), (-.245, 0, .74), .012, g if close else 0), rbox("SEAT", "seat", (.045, W - .06, .48), (-.215, 0, .75), .018, g)]
    pad = rbox("SEAT", "seat", (.38, W - .02, .055), (.0, 0, .42), .02, g)
    if not down:
        c, s = math.cos(1.32), math.sin(1.32)                     # up against its back
        pad = pad.moved(t=(.20, 0, -.42)).moved([[c, 0, -s], [0, 1, 0], [s, 0, c]], (-.17, 0, .43))
    out += [leant(p, a=.10) if k < 2 else p for k, p in enumerate((*out, pad))][-3:]
    del out[:2]
    out = [p.moved(t=(0, 0, -d)) for p in out]
    return out + [rbox("SEAT LEG", "alu_paint", (.05, .05, .42 - d), (-.20, 0, (.42 - d) / 2), .008, 1 if close else 0), rbox("SEAT LEG", "alu_paint", (.18, .18, .012), (-.20, 0, .006), .004, 0)]
