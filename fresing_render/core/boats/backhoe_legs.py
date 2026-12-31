"""0890e4 · A walking carriage and opposed hydraulic climbing locks."""

import itertools
from functools import lru_cache

import manifold3d as m3
import numpy as np

from . import fit as F
from . import plain as P
from . import ship_kit as K
from .dredge_gear import beam


@lru_cache(maxsize=48)
def _number(text):
    """Unite stencil strokes before painting. Overlapping coplanar corners
    otherwise turn black when a camera looks along a pole."""
    # Leave room for the wide cap of a leading 1 next to the tens mark.
    if len(text) > 1 and text.startswith("1"):
        text = "1 " + text[1:]
    strokes, width = F.strokes(text, 1.0)
    quads = []
    for path in strokes:
        for a, b in itertools.pairwise(path):
            d = np.subtract(b, a)
            u = 0.062 * d / np.linalg.norm(d)
            v = np.array([-u[1], u[0]])
            quads.append([a - u - v, b + u - v, b + u + v, a - u + v])
    polygons = m3.CrossSection(quads, m3.FillRule.Positive).to_polygons()
    return np.concatenate(polygons) - [width / 2, 0], m3.triangulate(polygons)


def _scale(value, x, y, z, s, g):
    coords, faces = _number(str(value))
    a, b = coords.T * min(0.28, 0.29 * g)
    vertices = np.column_stack((x + 0.06 * g - s * a, np.full_like(a, y), z + 0.27 + b))
    return F.Part("SCALE", "white", vertices, faces, np.tile([0.0, s, 0.0], (len(a), 1)))


def _frame(out, name, x, y, z, outer, inner, h, mat="casing"):
    for s in (-1, 1):
        a = (outer + inner) * s / 2
        out.extend(
            [P.rbox(name, mat, (outer - inner, 2 * outer, h), (x + a, y, z)), P.rbox(name, mat, (2 * inner, outer - inner, h), (x, y + a, z))]
        )


def _walk(p, v, out, many):
    x, g, a, b = p.carrier, p.g, p.rail, p.rail + p.travel
    for s in (-1, 1):
        y = s * 1.28 * g
        out += [
            P.slab("TRACK", "casing", a - 2 * g, b + 2 * g, y - 0.2 * g, y + 0.2 * g, 0, 0.4),
            P.slab("SKID", "steel", a - 2 * g, b + 2 * g, y - 0.25 * g, y + 0.25 * g, 0.4, 0.45),
        ]
        for t in (-1, 1):
            out.append(P.rbox("SLIDE STOP", "yellow", (0.3 * g, 0.56 * g, 0.36), ((a if t < 0 else b) + t * 1.82 * g, y, 0.63)))
            out.append(P.rbox("SHOE", "bronze", (0.43 * g, 0.59 * g, 0.1), (x + t * 1.18 * g, y, 0.50)))
            if v.near:
                xx = x + t * 1.18 * g
                out.append(P.cyl("SIDE ROLLER", "steel", (xx, y + s * 0.36 * g, 0.27), (xx, y + s * 0.36 * g, 0.56), 0.11 * g))
        if v.near:
            z = 0.35 if x == a or x == b else 0.45
            out.append(P.cyl("RAIL DOG", "signal", (x, y, z), (x, y, 0.75), 0.06))
    _frame(out, "CARRIER", x, 0, 0.8, 1.58 * g, 0.8 * g, 0.5)
    y = 2.15 * g
    anchor = b + 4.5 * g
    out.extend(
        [
            P.rbox("SLIDE STOOL", "casing", (0.52 * g, 0.52 * g, 0.95), (anchor, y, 0.475)),
            P.rbox("SLIDE LUG", "casing", (0.5 * g, 0.84 * g, 0.26), (x, 1.93 * g, 0.85)),
            P.cyl("WALK BARREL", "workgear", (anchor, y, 0.95), (anchor - 4 * g, y, 0.95), 0.175 * g),
            P.cyl("WALK ROD", "chrome", (anchor - 4 * g, y, 0.95), (x, y, 0.95), 0.105 * g),
        ]
    )
    if v.near:
        for xx in (anchor, x):
            out.append(P.cyl("SLIDE PIN", "steel", (xx, y, 0.72), (xx, y, 1.18), 0.09 * g))
        # Two straight runs share the payout, a rolling half circle connects them.
        y = -2.04 * g
        fold = a - 1.08 * g + (x - a) / 2
        chain = [(b, y, 0.17)] + [(fold - 0.5 * np.sin(t), y, 0.67 - 0.5 * np.cos(t)) for t in np.linspace(0, np.pi, 13)] + [(x, y, 1.17)]
        for yy in (-0.11, 0, 0.11):
            out.append(P.tube("FOLDING FEED", "rubber", [(xx, y + yy, z) for xx, y, z in chain], 0.055, 8))
        for xx, z in ((x, 1.17), (b, 0.17)):
            out.append(P.rbox("CARRIER MANIFOLD", "steel", (0.28, 0.46, 0.31), (xx, y, z)))
        out.append(P.rbox("FEED TRAY", "casing", (5 * g, 0.52, 0.085), (a + 0.95 * g, y, 0.07)))
        many += K.guard([(b + 2.35 * g, -2.62 * g, 0), (a - 2.42 * g, -2.62 * g, 0), (a - 2.42 * g, 2.64 * g, 0), (b + 2.35 * g, 2.64 * g, 0)])


def draw(p, v, out, many, lamps):
    _walk(p, v, out, many)
    g = p.g
    for index, (x, y, z) in enumerate(p.legs):
        rear = index == 2
        foot = 1.0 if rear else 0
        head = z + p.pole
        r = 0.6 * g
        out.append(beam("SPUD POINT", "worn", (x, y, z), (x, y, z + 1.2 * g), 0.35 * g, 0.35 * g, w1=2 * r, h1=2 * r))
        out.append(P.rbox("SPUD", "workpipe", (2 * r, 2 * r, p.pole - 1.2 * g), (x, y, (z + 1.2 * g + head) / 2)))
        out.append(P.rbox("CROWN", "upper", (2 * r, 2 * r, 0.36), (x, y, head + 0.18)))
        _frame(out, "GUIDE BASE", x, y, foot + 0.15, 1.61 * g, 0.80 * g, 0.30)
        _, lower, locked = p.jack(rear)
        for h, title in ((3.5, "UPPER LOCK"), (lower, "CLIMBING LOCK")):
            _frame(out, title, x, y, foot + h, 1.08 * g, 0.8 * g, 0.35)
        for s in (-1, 1):
            for t in (-1, 1):
                out.append(
                    beam(
                        "GUIDE KNEE",
                        "casing",
                        (x + s * 1.4 * g, y + t * 1.4 * g, foot + 0.28),
                        (x + s * 0.94 * g, y + t * 0.94 * g, foot + 3.68),
                        0.35 * g,
                        0.35 * g,
                        w1=0.17 * g,
                        h1=0.17 * g,
                    )
                )
            yy = y + s * 1.19 * g
            out.extend(
                [
                    P.cyl("JACK BARREL", "workgear", (x, yy, foot + 3.5), (x, yy, foot + 1.94), 0.17 * g),
                    P.cyl("JACK ROD", "chrome", (x, yy, foot + 1.94), (x, yy, foot + lower), 0.105 * g),
                ]
            )
            for h in (lower, 3.5):
                out.append(P.cyl("JACK PIN", "steel", (x, y + s * 0.9 * g, foot + h), (x, y + s * 1.39 * g, foot + h), 0.095 * g))
            if not v.near:
                continue
            for h, engaged in ((lower, not locked), (3.5, locked)):
                ht = foot + h
                out.extend(
                    [
                        P.cyl("LOCK CAN", "yellow", (x + s * 1.08 * g, y, ht), (x + s * 1.57 * g, y, ht), 0.116 * g),
                        P.cyl("DOG", "steel", (x + s * (0.54 if engaged else 0.78) * g, y, ht), (x + s * 1.08 * g, y, ht), 0.06),
                        P.rbox("LOCK SWITCH", "lit_green" if engaged else "red", (0.12, 0.12, 0.064), (x + s * 1.35 * g, y, ht + 0.15 * g)),
                    ]
                )
                for i, j in ((s, 0), (0, s)):
                    out.append(
                        P.rbox(
                            "GUIDE PAD",
                            "bronze",
                            ((0.18 if i else 0.45) * g, (0.45 if i else 0.18) * g, 0.3),
                            (x + i * 0.71 * g, y + j * 0.71 * g, ht),
                        )
                    )
            out.append(P.rbox("JACK VALVE", "steel", (0.29, 0.26, 0.45), (x + 0.43 * g, yy, foot + 3.18)))
            for i, port in enumerate((3.29, 2.1)):
                out.append(
                    P.tube(
                        "JACK LINE",
                        "rubber",
                        [
                            (x + 0.43 * g, yy, foot + 3.25 - 0.18 * i),
                            (x + 0.32 * g, yy + 0.23 * s, foot + 3.24 - 0.24 * i),
                            (x + 0.26 * g, yy + 0.24 * s, foot + port),
                            (x, yy, foot + port),
                        ],
                        0.037,
                        8,
                        spline=3,
                    )
                )
                out.append(
                    P.cyl(
                        "JACK FEED",
                        "steel",
                        (x + (0.41 + i * 0.13) * g, yy, foot + 0.29),
                        (x + (0.41 + i * 0.13) * g, yy, foot + 3.11),
                        0.031,
                        8,
                    )
                )
            out.append(P.rbox("RUB STRIP", "steel", (0.09, 0.014, p.pole - 2), (x + 0.34 * g, y + s * r, (head + z) / 2 + 0.53)))
            out.append(
                P.cyl("CROWN EYE", "steel", (x + s * 0.31 * g - 0.05, y, head + 0.46), (x + s * 0.31 * g + 0.05, y, head + 0.46), 0.17 * g)
            )
            for h in np.arange(z + 2, head - 0.35, 1):
                out.append(P.rbox("METRE BAND", "white", (0.56 * g, 0.015, 0.07), (x, y + s * (r + 0.003), h)))
                if v.close:
                    out.append(_scale(round(h - z), x, y + s * (r + 0.009), h, s, g))
                    for tick in range(1, 10):
                        out.append(P.rbox("DECIMETRE", "white", (0.14 * g, 0.015, 0.024), (x - 0.37 * g, y + s * r, h + tick * 0.1)))
            if v.close:
                out.append(P.rbox("PIN STRIP", "steel", (0.012, 0.22, p.pole - 3), (x + s * r, y, z + p.pole / 2)))
                datum = 9 * p.k + 0.5
                first = datum - 0.25 * np.floor((datum - 1.5) / 0.25)
                for h in np.arange(z + first, head - 1.49, 0.25):
                    out.append(P.cyl("PIN BORE", "dark", (x + s * r, y, h), (x + s * (r + 0.009), y, h), 0.065, 10))
        if not rear and v.near:
            inside = -np.sign(y)
            yy = y + inside * 1.87 * g
            out.append(P.rbox("SERVICE WALK", "grating", (3.65 * g, 0.68, 0.09), (x, yy, 3.09)))
            many += K.guard([(x - 1.82 * g, yy + 0.31 * inside, 3.14), (x + 1.82 * g, yy + 0.31 * inside, 3.14)])
            out.extend(F.ladder((x - 1.9 * g, yy, 0), (x - 1.9 * g, yy, 3.14)))
            for sign in (-1, 1):
                out.append(beam("WALK BRACKET", "casing", (x + sign * g, y + inside * 1.04 * g, 2.23), (x + sign * g, yy, 3.07), 0.13, 0.14))
                at = (x + sign * 0.4 * g, yy, 4.35)
                lamps.append(F.flood(out, f"guide{index}_{sign}", at, (1, 0, -0.55)))
                out.append(P.cyl("FLOOD POST", "steel", (at[0], yy, 3.12), at, 0.04))
