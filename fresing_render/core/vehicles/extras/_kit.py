"""What the things on a truck are drawn with (task 0883f; no Blender): lamps in four shapes, bent tubes with clamps and stays, letters.

Everything is a piece with a thickness that stands on another one: a lamp on its stirrup, a stirrup on a tube, a tube in clamps on a stay.
Coordinates are the mount's own (``truck_frame.Mount``): x out of the cab's front (on the roof forward), y to the left, z up.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from ..chassis import _steel as S
from ..chassis._kit import Bench                                                       # noqa: F401
from ..kit import FRONT, SIDE, TOP, bar, plate, rbox, rect, revolve, rounded, tube       # noqa: F401
from ..parts import tagged
from ..spec import Field, Number, Option
from ...lamps import Lamp

# ---- choices several things have
FINISH = Field("finish", "Finish", (Option("polished", "Polished", 6), Option("black", "Black", 3), Option("body", "In the truck's colour", 1)))
SHAPE = Field("shape", "Lamps' shape", (Option("round", "Round", 5), Option("led", "LED, flat", 4), Option("square", "Square", 2)))
STEEL = {"polished": "stainless", "black": "black", "body": "body"}


def how_many(least=0, most=6, step=2, usual=None):
    return Number("lamps", "Lamps", least, most, step, "")


# ---- who a thing is seen on: cabs, and what trucks do (``truck_uses.USES``)
LONG, TOWN, WORK, OLD = ("long_round", "long_square"), ("town", "electric"), ("site",), ("old_bonnet",)
FAR = ("curtain", "cold", "container", "steel", "powder", "animals", "fuel", "cars")
BUILD = ("builder", "sand", "skips", "concrete", "steel", "roadworks")
DUTY = ("roadworks", "recovery", "council", "refuse", "gritting")
SLOW = ("heavy", "wind_parts", "cable", "machines")


# ---- turning
def ry(a):
    """Nose down by ``a`` degrees (+x towards −z)."""
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, 0, s], [0, 1.0, 0], [-s, 0, c]])


def rz(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


# ---- how the front falls back
def back(bend, y) -> float:
    """How far the surface at ``y`` lies behind its middle (a negative number)."""
    if not bend:
        return 0.0
    a = np.asarray(bend, float)
    return float(np.interp(abs(y), a[:, 0], a[:, 1]))


# ---- tubes
def bends(pts, r=.08, n=6):
    """A line with its corners bent round, as a tube bender leaves them."""
    P, out = np.asarray(pts, float), []
    for k, p in enumerate(P):
        if k in (0, len(P) - 1):
            out.append(p)
            continue
        a, b = P[k - 1] - p, P[k + 1] - p
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        half = math.acos(float(np.clip(a @ b, -1, 1))) / 2
        if half > math.radians(88):
            out.append(p)
            continue
        d = min(r / math.tan(half), la * .48, lb * .48)
        q, w = p + a * d, p + b * d
        for t in np.linspace(0, 1, n + 1):
            out.append((1 - t) ** 2 * q + 2 * t * (1 - t) * p + t * t * w)
    return np.array(out)


def pipe(b, name, mat, pts, r, bend=.08, ends=True):
    """A bent tube with domed ends."""
    v = b.v
    P = bends(pts, bend, v.pick(7, 3, 1)) if len(pts) > 2 else np.asarray(pts, float)
    b.add(tube(name, mat, P, r, v.pick(16, 7, 3)))
    if v.close and ends:
        for p, q in ((P[0], P[1]), (P[-1], P[-2])):
            d = (p - q) / np.linalg.norm(p - q)
            b.add(S.turned(name + " END", mat, [(r + .0015, -.012), (r + .0015, 0), (r * .8, r * .35), (r * .4, r * .55), (0, r * .6)], p, p + d, 16))
    return P


def bent(name, mat, pts, r, bend, n, k=3):
    """A bent round bar without ends of its own."""
    return tube(name, mat, bends(pts, bend, k), r, n)


def clamp(b, at, along, r, mat="stainless", w=.034, out=(1.0, 0, 0)):
    """A clamp round a tube: two halves, their ears and a bolt."""
    if not b.v.close:
        return
    at, along, out = (np.asarray(q, float) for q in (at, along, out))
    along = along / np.linalg.norm(along)
    b.add(S.turned("CLAMP", mat, [(r, -w / 2), (r + .006, -w / 2), (r + .006, w / 2), (r, w / 2)], at, at + along, 18))
    side = np.cross(along, out)
    side /= np.linalg.norm(side)
    for s in (1, -1):
        p = at + side * s * (r + .012)
        M = np.stack([out, side, along], 1)
        b.add(rbox("CLAMP EAR", mat, (.020, .020, w), (0, 0, 0), .002, 1).moved(M, p), S.bolts("CLAMP BOLT", "steel", [p + out * .010], out, .012, .008))


def stay(b, name, mat, y, line, t=.010, holes=()):
    """An upright plate lengthwise at ``y``: its outline (x, z)."""
    o = rounded(line, .010, b.v.pick(3, 1, 1)) if b.v.near else line
    b.pair([plate(name, mat, o, SIDE, y - t / 2, y + t / 2, .0015 if b.v.close else 0, holes=holes if b.v.close else ())])


def spin(name, mat, prof, n=16, axis="x", angle=40, open_to=None, closed=False):
    """A turned shape with its skin facing out; ``open_to`` = the direction an open bowl or a cover faces."""
    p = revolve(name, mat, prof, n, axis, angle, closed=closed)
    c = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
    out = (c @ np.asarray(open_to, float)).sum() if open_to is not None else np.einsum("ij,ij->", p.V[p.T].mean(1) - p.V.mean(0), c)
    return replace(p, T=p.T[:, ::-1], N=-p.N) if out < 0 else p


# ---- lamps


def lamp(b, name, at, style="round", kind="work", r=.095, aim=0.0, turn=0.0, housing="black", foot=.0, wide=0.0, high=0.0, foot_mat="stainless", **kw):
    """One lamp: its housing with ribs, the ring, the bowl, the glass; it stands on a stirrup ``foot`` metres below its middle.

    ``aim`` = degrees nose down, ``turn`` = degrees to the left; ``style`` round | square | led | slab (a long flat bar ``wide`` x ``high``).
    """
    v, parts = b.v, []
    P = parts.append
    if style == "round":
        w = h = 2 * r
        look = (1.0, 0, 0)
        if not v.near:
            P(tagged(spin(name, "reflector", [(0, 0), (r, 0)], 6, open_to=look), name, "face"))
        else:
            n = v.pick(28, 12, 6)
            P(spin("LAMP HOUSING", housing, [(r * .98, 0), (r * .97, -.012), (r * .80, -r * .72), (r * .52, -r * 1.02), (0, -r * 1.08)] if v.close else [(r * .98, 0), (r * .75, -r * .8), (0, -r * 1.05)], n))
            P(spin("LAMP RING", "chrome" if housing != "black" or foot_mat != "black" else "black", [(r * .90, 0), (r * .93, .012), (r * 1.02, .010), (r * 1.05, -.004), (r * 1.02, -.018), (r * .95, -.018)] if v.close else [(r * .90, 0), (r * .98, .012), (r * 1.05, -.006)], n, open_to=look, closed=v.close))
            t = np.linspace(0, 1, v.pick(7, 3, 2))
            P(tagged(spin("LAMP REFLECTOR", "reflector", [(r * .93 * q, -r * .62 * (1 - q * q) - .004) for q in t], n, angle=60, open_to=look), name, "reflector"))
            P(tagged(spin("LAMP SOURCE", "white_lamp", [(0, -r * .30), (r * .20, -r * .34), (r * .22, -r * .60)], v.pick(12, 6, 6), angle=50, open_to=look), name, "source"))
            if v.close:
                P(tagged(spin("LAMP GLASS", "lens_glass", [(r * .92, .001), (r * .60, .009), (0, .013)], n, angle=70, open_to=look), name, "lens"))
                P(S.bolts("LAMP SCREW", "steel", [(-r * 1.04, 0, 0)], (-1, 0, 0), .009, .006))
    elif style == "square":
        w, h = wide or 2.0 * r, high or 1.62 * r
        d = .085
        if not v.near:
            P(tagged(rbox(name, "reflector", (.05, w, h), (-.03, 0, 0), 0, 0), name, "face"))
        else:
            e = .014
            P(rbox("LAMP HOUSING", housing, (d, w, h), (-d / 2 - .012, 0, 0), .020, v.pick(3, 1, 1)))
            o = rounded([(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], .022, v.pick(4, 1, 1))
            i = rounded([(-w / 2 + e, -h / 2 + e), (w / 2 - e, -h / 2 + e), (w / 2 - e, h / 2 - e), (-w / 2 + e, h / 2 - e)], .012, v.pick(3, 1, 1))
            P(plate("LAMP FRAME", housing, o, FRONT, -.018, .006, .003 if v.close else 0, holes=(i,)))
            m = v.pick(7, 1, 1)
            for k in range(m):                                        # a reflector of upright facets
                y0, y1 = -w / 2 + e + (w - 2 * e) * k / m, -w / 2 + e + (w - 2 * e) * (k + 1) / m
                P(tagged(bar("LAMP REFLECTOR", "reflector", [(-.010, 0, -h / 2 + e), (-.010, 0, h / 2 - e)], [(-.0, y0), (-.012, (y0 + y1) / 2), (-.0, y1), (-.016, y1), (-.016, y0)], (1.0, 0, 0)), name, "reflector"))
            P(tagged(rbox("LAMP SOURCE", "white_lamp", (.006, w * .20, h * .26), (-.006, 0, 0), .002, 1), name, "source"))
            if v.close:
                P(tagged(plate("LAMP GLASS", "lens_glass", i, FRONT, -.002, .001), name, "lens"))
                P(join_ribs("LAMP RIB", housing, w * .8, h, -d - .012))
    else:                                                              # led: rows of small lenses in a flat housing with cooling fins
        slab = style == "slab"
        w, h = (wide or .60, high or .075) if slab else (wide or 1.9 * r, high or 1.25 * r)
        d = .055
        if not v.near:
            P(tagged(rbox(name, "white_lamp", (.05, w, h), (-.03, 0, 0), 0, 0), name, "face"))
        else:
            P(rbox("LAMP HOUSING", housing, (d * .55, w, h), (-d * .275, 0, 0), .008, v.pick(2, 1, 1)))
            P(tagged(rbox("LAMP TRAY", "reflector", (.004, w - .022, h - .020), (.001, 0, 0), .001, 1), name, "reflector"))
            rows = max(1, round((h - .02) / .040))
            cols = max(2, round((w - .03) / .046))
            q = min((w - .026) / cols, (h - .022) / rows) * .40
            ball = [(q * math.cos(a), .003 + q * .7 * math.sin(a)) for a in np.linspace(0, math.pi / 2, v.pick(4, 2, 2))]
            one = spin("LAMP SOURCE", "white_lamp", ball, v.pick(10, 5, 5), angle=60, open_to=(1.0, 0, 0))
            for a in range(cols):
                for c in range(rows):
                    P(tagged(one.moved(t=(0, ((a + .5) / cols - .5) * (w - .026), ((c + .5) / rows - .5) * (h - .022))), name, "source"))
            if v.close:
                nf = max(4, round(w / .022))
                for k in range(nf):                                    # the fins at its back
                    P(rbox("LAMP FIN", housing, (d * .62, .0035, h * .86), (-d * .82, ((k + .5) / nf - .5) * (w - .02), 0), 0, 0))
                for y in ((-1, 1) if not slab else (-1, 1)):
                    P(rbox("LAMP END", housing, (d * .75, .012, h + .006), (-d * .33, y * (w / 2 + .004), 0), .003, 1))
    R = rz(turn) @ ry(aim)
    if foot and v.near:                                                # the stirrup: two arms from the lamp's middle down to a foot, a bolt through each
        xm = -.045 if style == "round" else -.030
        arm = w / 2 + .010
        f = foot
        if slab_like(style, w):
            for y in (-w * .36, w * .36):
                b.add(rbox("LAMP FOOT", foot_mat, (.036, .040, f - h / 2 + .012), (at[0] + xm, at[1] + y, at[2] - (f + h / 2) / 2), .003, 1))
                if v.close:
                    b.add(S.bolts("LAMP BOLT", "steel", [(at[0] + xm + .018, at[1] + y, at[2] - f + .016)], (1, 0, 0), .014, .008))
        else:
            z0 = -f
            path = [(xm, -arm, 0.0), (xm, -arm, z0 + .02), (xm, -arm + .02, z0), (xm, arm - .02, z0), (xm, arm, z0 + .02), (xm, arm, 0.0)]
            sec = [(-.0025, -.016), (.0025, -.016), (.0025, .016), (-.0025, .016)]
            out = [(0, -1.0, 0), (0, -1.0, 0), (0, -.5, -1), (0, .5, -1), (0, 1.0, 0), (0, 1.0, 0)]
            b.add(bar("LAMP STIRRUP", foot_mat, path, sec, out).moved(rz(turn), at))
            if v.close:
                b.add(*(S.bolts("LAMP BOLT", "steel", [(xm, s * (arm + .002), 0)], (0, s, 0), .017, .010).moved(rz(turn), at) for s in (1, -1)))
                b.add(S.bolts("LAMP BOLT", "steel", [(at[0] + xm, at[1], at[2] + z0 + .003)], (0, 0, 1), .017, .010))
    parts = [p if p.lamp or p.name != name else tagged(p, name, "face") for p in parts]
    b.add(*(p.moved(R, at) for p in parts))
    d = R @ [1.0, 0, 0]
    if kind == "work" and turn == 0.0 and aim < 10:                      # a work lamp that looks ahead shines with the main beam: all lamps of one bar go on together
        kw.setdefault("function", "high")
    b.lamps.append(Lamp(name, kind, tuple(float(q) for q in at), tuple(float(q) for q in d), w, h, round=style == "round", **kw))


def slab_like(style, w) -> bool:
    return style == "slab" or w > .30


def join_ribs(name, mat, w, h, x):
    from ..kit import join
    return join([rbox(name, mat, (.012, w, .004), (x, 0, z), 0, 0) for z in np.linspace(-h * .32, h * .32, 6)])


def marker(b, name, at, look, colour="amber", size=(.085, .026), kind="", bend_r=.0):
    """A flat marker lamp: its foot, a dome of coloured glass, two screws. ``look`` = the way it faces."""
    v, (w, h) = b.v, size
    look = np.asarray(look, float) / np.linalg.norm(look)
    kind = kind or {"amber": "side_marker", "white": "outline_front", "red": "outline_rear"}[colour]
    mat = {"amber": "lens_amber", "white": "lens_white", "red": "lens_red"}[colour]
    y = np.cross([0, 0, 1.0], look) if abs(look[2]) < .9 else np.array([0, 1.0, 0])
    y /= np.linalg.norm(y)
    R = np.stack([look, y, np.cross(look, y)], 1)
    if not v.near:
        b.add(tagged(rbox(name, mat, (.02, w, h), (.012, 0, 0), 0, 0), name, "face").moved(R, at))
    else:
        b.add(rbox("MARKER FOOT", "black", (.010, w + .012, h + .010), (.004, 0, 0), .003, v.pick(2, 0, 0)).moved(R, at),
              tagged(rbox("MARKER LENS", mat, (.018, w, h), (.014, 0, 0), .007, v.pick(3, 1, 0)), name, "lens" if v.close else "face").moved(R, at))
        if v.close:
            b.add(tagged(rbox("MARKER SOURCE", "white_lamp", (.004, w * .7, h * .35), (.0095, 0, 0), .001, 0), name, "source").moved(R, at))
    p = np.asarray(at, float) + look * .023
    b.lamps.append(Lamp(name, kind, tuple(p.tolist()), tuple(look.tolist()), w, h, round=False, colour=None if colour != "blue" else (.02, .10, 1.0)))


# ---- letters: straight strokes and arcs, as flat bars laid on a board
def _arc(cx, cz, rx, rz_, a0, a1, n=8):
    a = np.radians(np.linspace(a0, a1, n))
    return [(cx + rx * math.cos(t), cz + rz_ * math.sin(t)) for t in a]


GLYPHS = {
    "A": (.66, [[(0, 0), (.33, 1), (.66, 0)], [(.13, .36), (.53, .36)]]), "B": (.58, [[(0, 0), (0, 1), (.30, 1), *_arc(.30, .77, .24, .23, 90, -90), (0, .54)], [(.30, .54), *_arc(.30, .27, .28, .27, 90, -90), (0, 0)]]),
    "D": (.60, [[(0, 0), (0, 1), (.26, 1), *_arc(.26, .5, .34, .5, 90, -90), (0, 0)]]), "E": (.50, [[(.50, 1), (0, 1), (0, 0), (.50, 0)], [(0, .52), (.42, .52)]]),
    "F": (.50, [[(.50, 1), (0, 1), (0, 0)], [(0, .52), (.42, .52)]]), "G": (.62, [[*_arc(.31, .66, .31, .34, 30, 180), *_arc(.31, .34, .31, .34, 180, 350), (.62, .46), (.36, .46)]]),
    "I": (.0, [[(0, 0), (0, 1)]]), "L": (.48, [[(0, 1), (0, 0), (.48, 0)]]), "N": (.60, [[(0, 0), (0, 1), (.60, 0), (.60, 1)]]),
    "O": (.62, [[*_arc(.31, .66, .31, .34, 0, 180), *_arc(.31, .34, .31, .34, 180, 360), (.62, .66)]]), "R": (.58, [[(0, 0), (0, 1), (.30, 1), *_arc(.30, .76, .26, .24, 90, -90), (0, .52)], [(.28, .52), (.58, 0)]]),
    "S": (.56, [[*_arc(.28, .76, .27, .24, 25, 180), *_arc(.28, .76, .27, .24, 180, 270, 4), *_arc(.28, .26, .28, .26, 90, 0, 4), *_arc(.28, .26, .28, .26, 0, -155)]]),
    "T": (.56, [[(0, 1), (.56, 1)], [(.28, 1), (.28, 0)]]), "U": (.60, [[(0, 1), *_arc(.30, .30, .30, .30, 180, 360), (.60, 1)]]), "W": (.90, [[(0, 1), (.22, 0), (.45, .8), (.68, 0), (.90, 1)]]),
    "V": (.64, [[(0, 1), (.32, 0), (.64, 1)]]), "K": (.58, [[(0, 0), (0, 1)], [(.56, 1), (0, .42)], [(.20, .62), (.58, 0)]]), " ": (.30, []),
    "C": (.60, [[*_arc(.31, .66, .31, .34, 25, 180), *_arc(.31, .34, .31, .34, 180, 335)]]), "H": (.60, [[(0, 0), (0, 1)], [(.60, 0), (.60, 1)], [(0, .52), (.60, .52)]]), "M": (.74, [[(0, 0), (0, 1), (.37, .30), (.74, 1), (.74, 0)]]),
    "P": (.58, [[(0, 0), (0, 1), (.30, 1), *_arc(.30, .74, .27, .26, 90, -90), (0, .48)]]), "X": (.62, [[(0, 0), (.62, 1)], [(0, 1), (.62, 0)]]), "Z": (.56, [[(0, 1), (.56, 1), (0, 0), (.56, 0)]]),
    "0": (.58, [[*_arc(.29, .66, .29, .34, 0, 180), *_arc(.29, .34, .29, .34, 180, 360), (.58, .66)]]), "1": (.24, [[(0, .80), (.24, 1), (.24, 0)]]),
    "2": (.56, [[*_arc(.28, .72, .28, .28, 170, -20, 8), (0, 0), (.56, 0)]]), "3": (.56, [[*_arc(.27, .75, .26, .25, 160, -90, 9)], [*_arc(.27, .26, .29, .26, 90, -160, 9)]]),
}


def text_width(text, h, gap=.24) -> float:
    return sum(GLYPHS[c][0] + gap for c in text) * h - gap * h


def letters(name, mat, text, h, at=(0, 0, 0), thick=.0025, stroke=.17, gap=.24, near=True) -> list:
    """Raised capitals ``h`` high, read from the front (+x), their middle at ``at``."""
    from ..kit import join
    y, out = -text_width(text, h, gap) / 2, []
    s = stroke * h / 2
    for c in text:
        w, lines = GLYPHS[c]
        for q in lines:
            q = q if near else q[::2] + ([q[-1]] if len(q) % 2 == 0 else [])
            P = np.array([(0.0, y + a * h, (z - .5) * (h - 2 * s)) for a, z in q])
            for k in range(len(P) - 1):                                # each stroke a flat bar with its ends half a stroke further: no gap at a corner
                d = (P[k + 1] - P[k]) / max(np.linalg.norm(P[k + 1] - P[k]), 1e-9)
                e = s * .92 if len(P) > 6 and 0 < k < len(P) - 2 else s
                n = np.array([0, -d[2], d[1]]) * s
                a, b_ = P[k] - d * min(e, s * .8), P[k + 1] + d * min(e, s * .8)
                o = [(a + n)[1:], (a - n)[1:], (b_ - n)[1:], (b_ + n)[1:]]
                out.append(plate(name, mat, o, FRONT, 0.0, thick * (1 + .012 * (k % 5))))
        y += (w + gap) * h
    return [join(out).moved(t=at)] if out else []


def same_on_the_right(b, k0, l0=None):
    """Everything put in the bench since part ``k0`` (and lamp ``l0``) once more on the other side."""
    new, lamps = b.out[k0:], b.lamps[len(b.lamps) if l0 is None else l0:]
    b.out += [p.mirrored() for p in new]
    b.lamps += [replace(q, name=q.name.replace(".L", ".R"), at=(q.at[0], -q.at[1], q.at[2]), aim=(q.aim[0], -q.aim[1], q.aim[2])) for q in lamps]
