"""What one sees through the glass of a ship's bridge (task 0890b; no Blender), for every type: consoles with sloping desks and lit screens, the wheel on its stand, chairs, a chart
table with its lamp, gauges over the panes, lamps in the ceiling, blinds, cupboards along the back wall, two people on watch; ``wing_desk`` = the desk out on an open wing. Metres.
"""
from __future__ import annotations

import math

import manifold3d as m3
import numpy as np

from . import fit as F, plain as PL, ship_kit as K
from ..vehicles.kit import part
from .cabin import ccw
from .hull import arrays

E = np.array
DISPLAY, LAMP, LINING = "display", "ceiling_lamp", "lining"


def _along(name, mat, side, y0, y1):
    """An outline [(x, z)] drawn out from y0 to y1."""
    V, T = arrays(m3.CrossSection([ccw(side)]).extrude(y1 - y0).rotate([90, 0, 0]).translate([0, y1, 0]))
    return part(name, mat, V, T, 25)


def _slope(x, z, a, y0, y1, deep, mat, name, lift=.012):
    """A flat piece on the slope that starts at (x, z) and rises aft to front by ``a`` rad."""
    d, n = E([math.cos(a), 0, math.sin(a)]), E([-math.sin(a), 0, math.cos(a)])
    o = E([x, 0, z]) + n * lift
    V = E([o + [0, y0, 0], o + d * deep + [0, y0, 0], o + d * deep + [0, y1, 0], o + [0, y1, 0]])
    return part(name, mat, V, E([(0, 1, 2), (0, 2, 3)]), 30)


def console(x, y0, y1, z, screens=None) -> list:
    """A desk before the panes, seen from behind: a plinth, a sloping desk with switches, a row of screens that stand up behind it. ``x`` = its front (forward) face."""
    a = math.radians(14)
    out = [_along("CONSOLE", "upper", [(x - .92, z + .12), (x - .06, z + .12), (x - .06, z + 1.02), (x - .30, z + 1.02), (x - .95, z + .86)], y0, y1), PL.slab("CONSOLE FOOT", "dark", x - .82, x - .10, y0 + .04, y1 - .04, z, z + .13, 0)]
    out.append(_slope(x - .94, z + .865, a, y0 + .04, y1 - .04, .60, "dark", "CONSOLE DESK", .006))
    n = screens or max(1, int((y1 - y0 - .1) / .72))
    w = (y1 - y0 - .10) / n
    for i in range(n):
        y = y0 + .05 + (i + .5) * w
        d, up = E([.0, 0, 0]), math.radians(72)
        out.append(_along("SCREEN CASE", "black", [(x - .34, z + 1.0), (x - .24, z + 1.0), (x - .12, z + 1.38), (x - .20, z + 1.40)], y - .28, y + .28))
        q = _slope(x - .345, z + 1.02, up, y - .25, y + .25, .37, DISPLAY, "SCREEN", .004)
        q.V = q.V + d
        out.append(q)
        if not PL.plain():
            out += [_slope(x - .90, z + .875, a, y - .22, y + .22, .20, "gear", "KEYBOARD", .012), _slope(x - .60, z + .945, a, y - .20, y + .02, .16, DISPLAY, "SCREEN", .018)]
            out += [PL.cyl("KNOB", "steel", (x - .56 + .07 * k, y + .10, z + .955 + .017 * k), (x - .57 + .07 * k, y + .10, z + .985 + .017 * k), .014, 4) for k in range(3)]
    return out


def chair(x, y, z) -> list:
    """The chair of whoever is on watch: on a rail, with arms."""
    out = [PL.rbox("CHAIR", "seat", (.52, .54, .13), (x, y, z + .74), .05, 2), PL.rbox("CHAIR", "seat", (.13, .52, .70), (x - .29, y, z + 1.14), .05, 2), PL.cyl("CHAIR FOOT", "steel", (x, y, z + .02), (x, y, z + .68), .055, 12), PL.slab("CHAIR RAIL", "steel", x - .8, x + .5, y - .06, y + .06, z, z + .03, 0)]
    if not PL.plain():
        out += [PL.rbox("CHAIR HEAD", "seat", (.10, .30, .20), (x - .33, y, z + 1.62), .04, 2), PL.rbox("CHAIR HEAD", "dark", (.02, .14, .14), (x - .33, y, z + 1.50), 0, 0)] + [PL.rbox("CHAIR ARM", "dark", (.42, .08, .06), (x - .02, y + s * .33, z + 1.0), .02, 1) for s in (-1, 1)] + [PL.rbox("CHAIR ARM", "steel", (.05, .05, .26), (x - .16, y + s * .33, z + .87), 0, 0) for s in (-1, 1)]
    return out


def wheel_stand(x, y, z) -> list:
    out = [PL.rbox("WHEEL STAND", "upper", (.42, .46, 1.02), (x, y, z + .51), .04, 1), _slope(x - .20, z + 1.03, math.radians(8), y - .18, y + .18, .30, DISPLAY, "SCREEN", .01)]
    if not PL.plain():
        a = np.linspace(0, 2 * math.pi, 19)[:-1]
        c = E([x - .34, y, z + 1.02])
        out += [PL.tube("WHEEL", "black", [c + [.02 * math.sin(t), .19 * math.cos(t), .19 * math.sin(t)] for t in a], .016, 7, closed=True), PL.cyl("WHEEL HUB", "steel", c - [.02, 0, 0], c + [.18, 0, 0], .035, 10)] + [PL.tube("WHEEL SPOKE", "steel", [c, c + [0, .19 * math.cos(t), .19 * math.sin(t)]], .010, 5) for t in (.5, 2.6, 4.7)]
    return out


def chart_table(x, y, z) -> list:
    out = [PL.slab("CHART TABLE", "timber", x - .55, x + .55, y - .85, y + .85, z + .06, z + .90, .02), PL.slab("CHART TABLE TOP", LINING, x - .60, x + .60, y - .90, y + .90, z + .90, z + .94, .01), PL.slab("CHART", "white", x - .45, x + .40, y - .70, y + .60, z + .94, z + .946, 0)]
    if not PL.plain():
        out += [PL.slab("CHART DRAWER", LINING, x - .57, x - .545, y - .80, y + .80, z + .14 + .15 * k, z + .26 + .15 * k, 0) for k in range(5)]
        out += [PL.tube("CHART LAMP", "black", [(x + .5, y - .75, z + .94), (x + .45, y - .72, z + 1.35), (x + .10, y - .45, z + 1.50), (x + .08, y - .43, z + 1.465)], .012, 5), PL.cyl("CHART LAMP", LAMP, (x + .08, y - .43, z + 1.47), (x + .06, y - .42, z + 1.44), .06, 12), PL.cyl("CHART RULE", "steel", (x - .2, y - .2, z + .955), (x + .1, y + .2, z + .955), .012, 6)]
    return out


def room(x0, x1, hf, hb, z, h, many, sill=.92, lean=.6) -> list:
    """Everything inside: from its back wall x0 to its front panes x1 at the floor (they lean out by ``lean`` at the top), half as broad as hf in front, hb behind; h = floor to ceiling."""
    zc = z + h
    out = [PL.slab("BRIDGE FLOOR", "interior", x0, x1 - .05, -hf, hf, z - .06, z, 0), PL.slab("BRIDGE WALL", LINING, x0, x0 + .08, -hb, hb, z, zc, 0), PL.slab("BRIDGE CEILING", LINING, x0, x1 + .5 * lean, -hf, hf, zc, zc + .04, 0)]
    if hb - hf > .5:
        out += [PL.slab("BRIDGE FLOOR", "interior", x0, x1 - (hb - hf) * .85, *sorted((s * hf, s * (hb - .06))), z - .06, z, 0) for s in (-1, 1)] + [PL.slab("BRIDGE CEILING", LINING, x0, x1 - (hb - hf) * .85, *sorted((s * hf, s * (hb - .06))), zc, zc + .04, 0) for s in (-1, 1)]
    # desks: one broad in the middle, one to each side, a way through between them
    gap, wide = .95, min(4.4, .46 * 2 * hf)
    xf = x1 - .55
    blocks = [(-wide / 2, wide / 2)]
    y = wide / 2 + gap
    while y + 1.5 < hf - .3:
        e = min(hf - .3, y + 3.2)
        if hf < 9 or y < 5 or e > hf - 3.6:                             # (a bridge as broad as a big ship: in the middle and at both ends)
            blocks += [(y, e), (-e, -y)]
        y = e + gap
    for a, b in blocks:
        out += console(xf, a, b, z)
    # lamps in rows, blinds rolled down a little, gauges on the ceiling over the panes
    for x in np.arange(x0 + .9, x1 - .4, 1.7):
        for y in np.arange(-.86 * hf, .87 * hf, max(1.2, 1.72 * hf / max(1, round(1.72 * hf / 2.6)))):
            out.append(PL.slab("CEILING LAMP", LAMP, x - .12, x + .12, y - .45, y + .45, zc - .05, zc - .01, 0))
    out.append(_along("GAUGE BAR", "dark", [(x1 - .02, zc - .02), (x1 - .30, zc - .02), (x1 - .22, zc - .28), (x1 - .02, zc - .30)], -min(hf - .4, 3.2), min(hf - .4, 3.2)))
    if not PL.plain():
        for y in np.arange(-min(hf - .8, 2.8), min(hf - .8, 2.8) + .01, .7):
            q = _slope(x1 - .305, zc - .04, math.radians(-73), y - .13, y + .13, .20, DISPLAY, "GAUGE", -.006)
            q.T = q.T[:, ::-1]
            q.N = -q.N
            out.append(q)
        out += wheel_stand(xf - 1.95, 0, z) + chair(xf - 1.75, -min(1.35, .30 * wide + .1), z) + chair(xf - 1.75, min(1.35, .30 * wide + .1), z)
        out += [PL.tube("HAND RAIL", "steel", [(xf - 1.02, a + .1, z + .80), (xf - 1.02, b - .1, z + .80)], .018, 6) for a, b in blocks] + [PL.tube("HAND RAIL", "steel", [(xf - 1.02, q, z + .80), (xf - .93, q, z + .80)], .012, 5, caps=False) for a, b in blocks for q in (a + .2, b - .2)]
        rng = np.random.default_rng(7)
        for y in np.arange(-hf + .75, hf - .6, 1.5):                    # blinds, each as far down as the last man left it
            d = float(rng.choice([.08, .12, .30, .55]))
            out.append(PL.slab("BLIND", "canvas" if d > .2 else "alu", x1 + lean * .80 - .10 - d * .22, x1 + lean * .80 - .08 - d * .22, y - .66, y + .66, zc - .06 - d, zc + .04, 0))
    if hf > 3.4:
        out += chart_table(x0 + 1.5, -.62 * hf, z)
    # along the back wall: cupboards, a door, a couch, a kettle
    x = x0 + .10
    out += [PL.slab("CUPBOARD", "timber", x, x + .45, .30 * hb, .30 * hb + 2.4, z, z + 1.0, .01), PL.slab("CUPBOARD TOP", LINING, x, x + .48, .30 * hb - .02, .30 * hb + 2.42, z + 1.0, z + 1.04, 0), PL.slab("DOOR LEAF", "upper", x, x + .05, -.45, .45, z + .02, z + 2.05, .01)]
    if not PL.plain():
        out += [PL.slab("RACK", "gear", x, x + .55, -.45 * hb - .8, -.45 * hb + .8, z, z + 1.95, .02)] + [PL.slab("RACK SCREEN", DISPLAY, x + .555, x + .56, -.45 * hb - .65 + .7 * k, -.45 * hb - .05 + .7 * k, z + 1.05, z + 1.5, 0) for k in (0, 1)]
        out += [PL.slab("COUCH", "seat", x, x + .7, .30 * hb + 2.8, .30 * hb + 4.4, z + .1, z + .48, .05), PL.slab("COUCH", "seat", x, x + .18, .30 * hb + 2.8, .30 * hb + 4.4, z + .48, z + .95, .05)] if .30 * hb + 4.6 < hb else []
        out += [PL.slab("NOTICE", "white", x - .021, x + .01, y, y + .5, z + 1.3, z + 1.95, 0) for y in (.30 * hb + .3, .30 * hb + 1.2)] + [PL.slab("CLOCK", "white", x - .021, x + .03, .62, .88, z + 2.0, z + 2.26, .01)]
    if not PL.plain() and many is not None:
        w = min(1.35, .30 * wide + .1)
        many += [("person", {"pose": "PANEL", "look": 0}, [(xf - 1.42, min(hf - 1.4, wide / 2 + gap + .8), z, 0.0)]), ("person", {"pose": "STANDING", "look": 1}, [(xf - 1.45, -w - .85, z, -.35)])]
    return out


def wing_desk(x, y, s, z) -> list:
    """The desk out on an open wing, its lid up: two screens, levers, the compass beside it. (x, y) = its middle, ``s`` = the side."""
    out = console(x + .5, y - .62, y + .62, z, 2)
    out.append(_along("DESK LID", "upper", [(x + .44, z + 1.40), (x + .50, z + 1.36), (x + .02, z + 1.92), (x - .02, z + 1.88)], y - .66, y + .66))
    if not PL.plain():
        out += [PL.slab("DESK LID ARM", "steel", x + .30, x + .34, y + q - .015, y + q + .015, z + 1.02, z + 1.58, 0) for q in (-.63, .63)]
        out += [PL.tube("LEVER", "steel", [(x - .10, y + q, z + .95), (x - .06, y + q, z + 1.14)], .014, 6) for q in (-.12, .0, .12)] + [PL.cyl("LEVER KNOB", "black", (x - .06, y + q, z + 1.13), (x - .05, y + q, z + 1.19), .026, 10) for q in (-.12, .0, .12)]
        xc, yc = x - .05, y - s * 1.05
        out += [PL.cyl("COMPASS", "white", (xc, yc, z), (xc, yc, z + 1.14), .085, 14), PL.cyl("COMPASS", "white", (xc, yc, z + 1.14), (xc, yc, z + 1.32), .15, 18), PL.cyl("COMPASS", "glass", (xc, yc, z + 1.32), (xc, yc, z + 1.34), .13, 18), PL.tube("COMPASS", "bronze", [(xc - .13, yc, z + 1.35), (xc - .13, yc, z + 1.43), (xc + .13, yc, z + 1.43), (xc + .13, yc, z + 1.35)], .010, 5)]
    return out


# ------------------------------------------------------------------------------------------------- people
SKIN = {"skin": "skin", "hair": "hair", "eye": "hair", "lips": "skin", "belt": "black", "boots": "black", "sole": "black"}


def _look(mat, look):
    """The boat's own look for a person's: dark trousers, a light shirt or a dark blue jersey."""
    for k, v in SKIN.items():
        if mat.startswith(k):
            return v
    return "cloth" if "trouser" in mat or look % 2 and "dark" not in mat else "cloth" if "navy" in mat and "dark" in mat else "shirt"


OUTSIDE = {"cloth_orange": "orange", "reflective": "white", "hivis": "yellow", "helmet": "white", "glove": "orange", "boots": "black", "sole": "black"}


def person(pose, look, wears="", helmet=False) -> list:
    """Somebody of the crew, standing at (0, 0, 0) and looking along +x. ``wears`` = overalls with bright bands, for work on deck."""
    from ..props_detail import LIGHT, model
    out = []
    for q in model("PERSON", lod=LIGHT, pose=pose, look=look, outfit=wears or "WORKSHOP", helmet=helmet):
        if not wears and ("hivis" in q.mat or "reflect" in q.mat):
            continue
        R = E([[tuple(p) for p in r] for r in q.rings], float)
        m, n = R.shape[:2]
        i, j = (g.ravel() for g in np.meshgrid(np.arange(m - 1), np.arange(n if q.closed else n - 1), indexing="ij"))
        a, b = i * n + j, i * n + (j + 1) % n
        T = [np.stack([a, b, b + n], 1), np.stack([a, b + n, a + n], 1)]
        V = R.reshape(-1, 3)
        if q.caps and q.closed:
            k = np.arange(1, n - 1)
            T += [np.stack([0 * k, k + 1, k], 1), (m - 1) * n + np.stack([0 * k, k, k + 1], 1)]
        out_ = next((w for k, w in OUTSIDE.items() if q.mat.startswith(k)), None) if wears else None
        p = part("PERSON", out_ or ("cloth" if wears and "cloth" in q.mat else _look(q.mat, look)), V, np.concatenate(T), 60)
        out.append(F.outward(p) if q.closed else p)
    return out
