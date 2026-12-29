"""What the train that builds track is drawn with (task 0907c): the numbers its vehicles share, and the pieces every working machine has – rolled beams, railings, grating, striped corners,
clamps that run along a rail, sleepers as ``core/rail_shapes`` makes them, a bogie that hangs lifted. Sizes: ``tasks/0907/REF-looks.md``. Metres, z from the top of the rail."""
from __future__ import annotations

import math
from functools import lru_cache
from types import SimpleNamespace

import manifold3d as m3
import numpy as np

from .. import machine_kit as M
from ... import rail_profiles, rail_shapes
from ..kit import FRONT, SIDE, TOP, Part, bar, circle, cross, join, part, rbox, rect, revolve, rounded, tube

C = "body"                          # what the user paints
YELLOW = "tap_yellow"               # railings, handles
TRACK_Z, TRACK_Y = 1.30, 1.435      # the rails the gantries run on, along every wagon: top, middle
BELT = 2.45                         # what the sleepers travel on: its top
TAIL = 2.0                          # so far the laying machine's arms reach over the wagon it rests on
PITCH = .31                         # sleepers side by side on a belt, in a stack, in the gantry's jaws
LAYER = .335                        # from one layer of a stack to the next, with the timbers between
KINDS = {"concrete": "de_main", "two_block": "france_main", "timber": "de_side", "steel": "de_steel"}
KIND_WORDS = (("concrete", "Concrete"), ("two_block", "Two blocks and a bar"), ("timber", "Timber"), ("steel", "Steel troughs"))
TONNES = {"concrete": .29, "two_block": .25, "timber": .09, "steel": .08}


# ------------------------------------------------------------------------------------------------- rolled steel
def sect(kind, h, w, web=.010, fl=.014):
    """A rolled section as (up, across): I, U (open to +), box, L."""
    a, b = h / 2, w / 2
    if kind == "I":
        return [(-a, -b), (-a, b), (-a + fl, b), (-a + fl, web / 2), (a - fl, web / 2), (a - fl, b), (a, b), (a, -b), (a - fl, -b), (a - fl, -web / 2), (-a + fl, -web / 2), (-a + fl, -b)]
    if kind == "U":
        return [(-a, -b), (-a, b), (-a + fl, b), (-a + fl, -b + web), (a - fl, -b + web), (a - fl, b), (a, b), (a, -b)]
    if kind == "L":
        return [(-a, -b), (-a, b), (-a + fl, b), (-a + fl, -b + fl), (a, -b + fl), (a, -b)]
    return [(-a, -b), (-a, b), (a, b), (a, -b)]


def beam(name, mat, a, b, kind, h, w, up=(0, 0, 1), plain=False, **kw):
    """A straight piece of steel from ``a`` to ``b``; ``up`` = where its height goes. ``plain`` (Traffic): a box."""
    return bar(name, mat, [a, b], sect("box" if plain and kind in "IUL" else kind, h, w, **kw), np.asarray(up, float))


def box_beam(name, mat, a, b, h, w, r=.012, up=(0, 0, 1), seg=2):
    """A welded box beam with rounded edges, its ends closed."""
    s = rounded([(-h / 2, -w / 2), (h / 2, -w / 2), (h / 2, w / 2), (-h / 2, w / 2)], r, seg) if not M.light() else sect("box", h, w)
    return bar(name, mat, [a, b], s, np.asarray(up, float))


def ribs(s, name, mat, xs, y0, y1, low, high, t=.010):
    """Upright stiffeners on a web, both sides of the vehicle; ``low`` / ``high`` = functions of x or numbers."""
    f = lambda q, x: q(x) if callable(q) else q                                                                   # noqa: E731
    for x in xs:
        s.both(M.slab(name, mat, rect(x - t / 2, f(low, x), x + t / 2, f(high, x), 0), SIDE, y0, y1, 0))


def railing(v, pts, high=1.05, mat=YELLOW, toe=True, r=.0205, gap=1.15, knee=True, closed=False):
    """Posts, hand rail, knee rail and toe board along points on a floor."""
    P = [np.asarray(p, float) for p in pts]
    if closed:
        P.append(P[0])
    up = np.array([0, 0, 1.0])
    n = v.pick(10, 6, 4)
    out = [tube("HAND RAIL", mat, [P[0], *[p + up * high for p in P], P[-1]] if not v.close else _soft([P[0], *[p + up * high for p in P], P[-1]], .07), r, n)]
    for a, b in zip(P[:-1], P[1:]):
        L = np.linalg.norm(b - a)
        k = max(1, math.ceil(L / (gap if v.near else 3.0)))
        for i in range(0 if a is not P[0] else 1, k + (b is not P[-1])):
            q = a + (b - a) * i / k
            out.append(tube("RAIL POST", mat, [q, q + up * high], r * .92, v.pick(8, 5, 3)))
            if v.close:
                out.append(M.slab("RAIL FOOT", mat, rect(q[0] - .04, q[1] - .04, q[0] + .04, q[1] + .04, .006, 1), TOP, q[2], q[2] + .010, 0))
        if knee and v.near:
            out.append(tube("KNEE RAIL", mat, [a + up * high * .54, b + up * high * .54], r * .80, v.pick(8, 5, 3)))
        if toe and v.near:
            out.append(beam("TOE BOARD", mat, a + up * .055, b + up * .055, "box", .10, .005))
    return out


def _soft(P, r):
    from ..machines import bent
    return bent(P, r, 5)


def grating(v, x0, x1, y0, y1, z, mat="galv", frame=C):
    """Open steel floor: bearing bars with a frame round it; from further off a plate with its frame."""
    out = [beam("GRATING FRAME", frame, a, b, "box", .045, .006, plain=True) for a, b in (((x0, y0, z - .022), (x1, y0, z - .022)), ((x0, y1, z - .022), (x1, y1, z - .022)), ((x0, y0, z - .022), (x0, y1, z - .022)), ((x1, y0, z - .022), (x1, y1, z - .022)))]
    if not v.close:
        return out[:0 if not v.near else 4] + [M.slab("GRATING", "scuffed", rect(x0, y0, x1, y1, 0), TOP, z - .03, z, 0)]
    bars = [rbox("GRATING", mat, (.0035, y1 - y0, .030), (x, (y0 + y1) / 2, z - .016), 0, 0) for x in np.arange(x0 + .034, x1, .034)]
    ties_ = [rbox("GRATING", mat, (x1 - x0, .005, .005), ((x0 + x1) / 2, y, z - .004), 0, 0) for y in np.arange(y0 + .076, y1, .076)]
    return out + [join(bars), join(ties_)] if bars else out


def ladder(v, x, y, z0, z1, wide=.42, out_=1, mat=YELLOW, along=False, rise=.27):
    """Two side bars with treads, standing before a side (``along`` = seen from the front or rear)."""
    a = np.array([0, 1.0, 0]) if along else np.array([1.0, 0, 0])
    o = np.array([1.0, 0, 0]) if along else np.array([0, 1.0, 0])
    p = np.array([x, y, 0.0])
    ps = [beam("LADDER SIDE", mat, p + a * k * wide / 2 + [0, 0, z0], p + a * k * wide / 2 + [0, 0, z1], "box", .045, .010, up=o) for k in (1, -1)]
    n = max(2, round((z1 - z0) / (rise if v.near else .5)))
    for k in range(n):
        z = z0 + .03 + (z1 - z0 - .06) * k / max(1, n - 1)
        ps.append(beam("LADDER TREAD", "galv" if v.near else mat, p - a * wide / 2 + [0, 0, z], p + a * wide / 2 + [0, 0, z], "box", .022, .075 if v.near else .05))
    return ps


def hazard(at, u, w, long, high, name="WARNING STRIPES", stripe=.075, lift=.0012):
    """Black and yellow slanting stripes on a flat face: ``at`` = its middle, ``u`` / ``w`` = its axes (along, up)."""
    where = M.plane(at, u, w)
    if M.light():
        return [M.laid(M.slab(name, "signal", rect(-long / 2, -high / 2, long / 2, high / 2, 0), M.FLAT, 0, lift, 0), where)]
    face = cross(rect(-long / 2, -high / 2, long / 2, high / 2, 0))
    out = [M.laid(M.slab(name, "signal", rect(-long / 2, -high / 2, long / 2, high / 2, 0), M.FLAT, 0, lift, 0), where)]
    dark = m3.CrossSection()
    n = int((long + high) / (2 * stripe)) + 2
    for k in range(-1, n):
        x = -long / 2 - high + 2 * stripe * k
        dark = dark + (cross([(x, -high / 2), (x + stripe * 1.0, -high / 2), (x + stripe * 1.0 + high, high / 2), (x + high, high / 2)]) ^ face)
    qs = [M.slab(name, "ink", q, M.FLAT, lift, lift * 1.6, 0) for q in dark.to_polygons() if len(q) > 2 and abs(cross(q).area()) > 1e-5]
    return out + ([M.laid(join(qs), where)] if qs else [])


def turned(name, mat, prof, n):
    """``M.turned`` about the upright: [(radius, z)]; ``M._turn(d)`` then lays it along ``d``."""
    return M.turned(name, mat, prof, n).moved(np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]]))


def roller(name, at, axis, r, w, n=20, mat="worn_steel", cap="tap_red", caps=(1,)):
    """A steel roller on its pin: the tread, a rim on each side, a painted cap at the side ``axis`` looks to (``caps`` = (1, -1): at both)."""
    d = M.unit(*axis) if hasattr(M, "unit") else np.asarray(axis, float) / np.linalg.norm(axis)
    if M.light():
        return [tube(name, mat, [np.asarray(at) - d * w / 2, np.asarray(at) + d * w / 2], r, 6)]
    prof = [(0, -w / 2), (r * .86, -w / 2), (r, -w / 2 + r * .14), (r, w / 2 - r * .14), (r * .86, w / 2), (0, w / 2)]
    R = M._turn(d)
    out = [turned(name, mat, prof, n).moved(R, at)]
    if M.close():
        for k in caps:
            out.append(turned(name + " CAP", cap, [(0, 0), (r * .52, 0), (r * .52, .010), (r * .46, .014), (0, .014)], max(8, n * 2 // 3)).moved(M._turn(d * k), np.asarray(at) + d * k * (w / 2 - .003)))
    return out


def chain(pts, link=.052, r=.0055, mat="tap_red", name="SAFETY CHAIN"):
    """A painted chain hanging through points: every link turned a quarter from the last."""
    P = np.asarray(pts, float)
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = max(2, int(d[-1] / (link - 2 * r)))
    at = [np.array([np.interp(q, d, P[:, i]) for i in range(3)]) for q in np.linspace(0, d[-1], n + 1)]
    o = [(link / 2 * c, .30 * link * e) for c, e in ((1, .5), (.8, 1), (-.8, 1), (-1, .5), (-1, -.5), (-.8, -1), (.8, -1), (1, -.5), (1, .5))]
    out = []
    for k, (a, b) in enumerate(zip(at[:-1], at[1:])):
        t = M.unit(*(b - a))
        u = M.unit(*np.cross(t, [0, 1.0, 0] if abs(t[1]) < .8 else [1.0, 0, 0]))
        w = np.cross(t, u) if k % 2 else u
        out.append(tube(name, mat, [(a + b) / 2 + t * x + w * y for x, y in o], r, 4))
    return [join(out)]


def ram(name, a, b, r, stroke, way=(0, 0, 1), across=(0, 1, 0), **kw):
    """``M.ram`` with eyes of a few faces: this machine has some forty of them, small and half hidden."""
    ps = M.ram(name, a, b, r, stroke, way=way, across=across, **kw)
    if M.light():
        return ps
    a, b, y = np.asarray(a, float), np.asarray(b, float), M.unit(*across)
    t = (b - a) / np.linalg.norm(b - a)
    y = M.unit(*(y - (y @ t) * t))
    R = np.stack([t, np.cross(y, t) * -1, y], 1)
    out = [p for p in ps if not p.name.endswith(" EYE") and (M.close() or not p.name.endswith(" GLAND"))]
    n = 9 if M.close() else 5
    for at, k, q in ((a, 1, 1), (b, -1, .9)):
        e = r * 1.25 * q
        o = [(k * e * math.cos(w), e * math.sin(w)) for w in np.radians(np.linspace(70, 290, n))] + [(k * r, -r * .7), (k * r, r * .7)]
        out.append(M.slab(name + " EYE", kw.get("mat", "blackpaint"), o, M.FLAT, -r, r, 0).moved(R, at))
    return out


def work_lamp(m, name, at, to, size=(.13, .105, .055), **kw):
    """``M.work_lamp``; at Normal its box, glass and light alone."""
    k = len(m.parts)
    M.work_lamp(m, name, at, to, size, **kw)
    if M.close() or M.light():
        return
    w, h, d = size
    to = M.unit(*to)
    y = M.unit(*np.cross([0, 0, 1.0], to))
    R = np.stack([to, y, np.cross(to, y)], 1)
    m.parts[k:] = [p.moved(R, at) for p in (rbox("WORK LAMP", "blackpaint", (d, w, h), (-d / 2, 0, 0), 0, 0), M.slab("WORK LAMP", "reflector", rect(-w * .42, -h * .40, w * .42, h * .40, 0), FRONT, .0002, .0010, 0),
                                            M.tagged(M.slab("WORK LAMP", "led", rect(-w * .34, -h * .16, w * .34, h * .16, 0), FRONT, .0010, .0018, 0), name, "source"),
                                            M.tagged(M.slab("WORK LAMP GLASS", "clear", rect(-w * .42, -h * .40, w * .42, h * .40, 0), FRONT, .003, .004, 0), name, "lens"))]


def rail_clamp(v, at, side=1, way=0.0, tilt=0.0):
    """What holds and leads a rail while it bends: two steel rollers on its head that hang from a bracket on the inner side, before them a bent plate that reaches round to the outer side
    with a flat roller under the head, on top the eye the arm holds. ``at`` = the top of the rail's head, ``side`` = 1 the left rail, ``way`` = its turn seen from above, radians."""
    x, y, z = at
    ps = []
    n = v.pick(24, 12, 6)
    o = float(side)
    for k in (1, -1):
        ps += roller("CLAMP ROLLER", (k * .108, o * .004, .086), (0, o, 0), .086, .100, n)
    for q in (1, -1):                                               # lying flat under the head, one from each side
        ps += roller("CLAMP ROLLER", (-.215 if q > 0 else .0, o * q * .086, -.078), (0, 0, 1), .066, .052, v.pick(18, 9, 5), caps=())
    pair = lambda p, q: (min(o * p, o * q), max(o * p, o * q))                                                    # noqa: E731
    if v.near:
        r, k = v.pick(.005, .003, 0), v.pick(3, 1, 1)
        ps.append(M.slab("CLAMP BRACKET", C, rounded([(-.30, .10), (-.27, .235), (.21, .235), (.21, .10), (.10, -.02), (-.10, -.02)], .03, k), SIDE, *pair(-.088, -.062), r, seg=1))
        ps.append(M.slab("CLAMP TOP", C, [(-.30, pair(-.075, .056)[0]), (.205, pair(-.075, .056)[0]), (.205, pair(-.075, .056)[1]), (-.30, pair(-.075, .056)[1])], TOP, .186, .228, r, seg=1))
        # the plate round to the outer side: down in front of the rollers, then a shelf over its flat roller
        ps.append(M.slab("CLAMP HOOK", C, rounded([(-.302, .222), (-.215, .222), (-.215, .10), (-.13, -.012), (-.13, -.046), (-.302, -.046)], [.02, .01, .04, .02, .01, .03], k), SIDE, *pair(.052, .076), r, seg=1))
        ps.append(M.slab("CLAMP HOOK", C, [(-.300, pair(.054, .148)[0]), (-.135, pair(.054, .148)[0]), (-.150, pair(.054, .148)[1]), (-.285, pair(.054, .148)[1])], TOP, -.050, -.028, r, seg=1))
        ps.append(M.slab("CLAMP SHELF", C, [(-.075, pair(-.150, -.070)[0]), (.075, pair(-.150, -.070)[0]), (.075, pair(-.150, -.070)[1]), (-.075, pair(-.150, -.070)[1])], TOP, -.050, -.028, 0))
        for q in (.034, -.034):                                     # the eye on top, its pin across
            ps.append(M.slab("CLAMP EYE", C, rounded([(-.062, .22), (.062, .22), (.040, .352), (-.040, .352)], [0, 0, .038, .038], v.pick(5, 2, 1)), SIDE, q * 1.0 - .010, q + .010, 0))
        ps.append(tube("CLAMP PIN", "zinc", [(0, -.062, .305), (0, .062, .305)], .021, v.pick(14, 7, 4)))
        if v.close:
            ps += [q for x0 in (-.255, .165) for q in M.bolt((x0, 0, .228), (0, 0, 1), .018)]
    else:
        ps.append(rbox("CLAMP BRACKET", C, (.48, .17, .20), (-.04, 0, .13), 0, 0))
    c, s_ = math.cos(way), math.sin(way)
    ct, st = math.cos(tilt), math.sin(tilt)
    R = np.array([[c, -s_, 0], [s_, c, 0], [0, 0, 1.0]]) @ np.array([[ct, 0, -st], [0, 1, 0], [st, 0, ct]])
    return [p.moved(R, (x, y, z)) for p in ps]


# ------------------------------------------------------------------------------------------------- what is laid: 0904's own sleepers and rails
LOOK = {"rail": "rust", "concrete": "concrete", "timber": "tarwood", "steel": "castiron", "pad": "rubber", "steel_sleeper": "rust", "bed": "concrete"}


@lru_cache(64)
def _tie(kind, variant, level):
    """The sleeper as (material, points, triangles) with its middle at 0 and its underside at z = 0."""
    a = rail_shapes.tie(KINDS[kind], variant, level, "NEW").arrays()
    V = a["co"].copy()
    V[:, 2] -= V[:, 2].min()
    V[:, 0] -= (V[:, 0].max() + V[:, 0].min()) / 2
    first = np.concatenate([[0], np.cumsum(a["counts"])[:-1]])
    out = []
    for m in np.unique(a["mat"]):
        T = [(a["loops"][f], a["loops"][f + i], a["loops"][f + i + 1]) for f, c in zip(first[a["mat"] == m], a["counts"][a["mat"] == m]) for i in range(1, c - 1)]
        T = np.array(T)
        used, back = np.unique(T, return_inverse=True)
        out.append(part("SLEEPER", LOOK.get(rail_shapes.MATS[m], "castiron"), V[used], back.reshape(-1, 3), 38))
    return out


def tie_high(kind) -> float:
    """From a sleeper's underside to the highest point of its clips."""
    return float(max(p.V[:, 2].max() for p in _tie(kind, 0, "mid")))


def ties(kind, places, level, name="SLEEPER"):
    """Sleepers at ``places`` = (x, z of the underside, how far it is tipped about y in radians, m to the left); one piece per material."""
    got = {}
    rng = np.random.default_rng(5)
    for k, (x, z, tip, y) in enumerate(places):
        c, s = math.cos(tip), math.sin(tip)
        R = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
        dy = y + rng.uniform(-.012, .012)
        for p in _tie(kind, k % 3, level):
            got.setdefault(p.mat, []).append(p.moved(R, (x, dy, z)))
    out = [join(ps, name, m) for m, ps in got.items()]
    for p in out:
        p.even = True                                               # never bent by thinning: ``_look.within``
    return out


def rail_bar(x0, x1, y, foot, level="close", mat="rust", name="RAIL ON THE WAGON"):
    """A straight piece of rail lying on its foot at the height ``foot``."""
    o = rail_profiles.outline("60E1", "close" if level == "close" else "near" if level == "near" else "far").p
    o = np.asarray(o, float)
    return M.slab(name, mat, [(y + a, foot + .172 + b) for a, b in o], FRONT, x0, x1, 0)


# ------------------------------------------------------------------------------------------------- a bogie that hangs lifted
def hung_bogie(v, x, up, turn=False):
    """The goods bogie with its wheels, ``up`` metres above the rail; drawn one level plainer than the piece it is in."""
    from .. import modular, train_frame as T
    facts = {"axles_x": (.9, -.9), "wheel_r": .46, "gauge": 1.435, "gear_high": .925, "driven": False}
    lv = {"close": "near", "near": "light", "light": "light"}[v.level]
    out = []
    for role, i, places in (("gear", "goods", ((0.0, 0.0),)), ("shape", "wheelset", ((.9, .46), (-.9, .46)))):
        m = T.module(role, i)
        got = m.make(modular.values(m, {}, facts).at(lv, False)).parts
        for px, pz in places:
            out += [p.moved(t=(x + px, 0, up + pz)) for p in got]
    return out


def say(text, high, at, out_, mat="ink", weight=.17):
    """Raised letters painted on a side: ``at`` = their middle, ``out_`` = the way they look."""
    n = np.asarray(out_, float)
    r = np.cross([0, 0, 1.0], n)
    return [p.moved(np.stack([r, [0, 0, 1.0], n], 1), at) for p in M.letters(text, high, mat, weight=weight)]


def sign(kind, size, at, out_):
    n = np.asarray(out_, float)
    r = np.cross([0, 0, 1.0], n)
    return [p.moved(np.stack([r, [0, 0, 1.0], n], 1), at) for p in M.sticker(kind, size)]


def kit_model():
    """A bag for what the machine kit fills by itself (``M.work_lamp``, ``machines.beacon``): parts and lamps."""
    return SimpleNamespace(parts=[], lamps=[])


__all__ = [n for n in dir() if not n.startswith("__")]
