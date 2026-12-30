"""What the yard is drawn with (task 0900a): the vehicles' shapes plus steelwork, ropes, rails, blocks, winches, houses, quays – and ``Bench``, on which
one kind is put together. A shared thing (a pile, a block, a winch) is a **piece**: drawn once at 0, put down many times."""
from __future__ import annotations

import contextlib
import math

import manifold3d as m3
import numpy as np

from ..vehicles import kit as K
from ..vehicles.kit import FRONT, SIDE, TOP, circle, cross, join, part, plate, prism, rbox, rect, revolve, rounded, solid, tube      # noqa: F401
from .spec import Control, Motion, Rest, Rope, place, rotation


def light() -> bool:
    return K.LEVEL[0] == "light"


class Bench:
    """Where a kind lays its pieces and says what moves."""

    def __init__(self, water, ground=True):
        self.pieces, self.places, self.controls, self.motions, self.ropes = {}, [], {}, [], []
        self.water, self.ground, self.rest = water, ground, Rest()
        self.notes, self.facts, self.own = [], {}, {}
        self.grown, self.inside, self.berths, self.wet = {}, [], [], True
        self.people, self.rides = [], []                            # who works here; vehicles that belong to it
        self.holds = []                                             # (x, y) in the boat's own numbers: what holds her from below
        self.loose, self.gear = False, set()                        # pieces put down as loose things (``detail.loose``)
        self.lanes = []                                             # (from, to) along a quay: she or a truck passes here, nothing may stand there
        self.dry = []                                               # outlines the sea leaves out
        self.frame = np.eye(4)

    @contextlib.contextmanager
    def tilted(self, M):
        """What is drawn inside stands in the frame ``M`` (a slope)."""
        was, self.frame = self.frame, self.frame @ M
        try:
            yield
        finally:
            self.frame = was

    def at(self, p):
        return (self.frame @ [*p, 1.0])[:3]

    def aside(self, v, room=.8):
        """``v`` along a quay, moved out of the lanes."""
        for a, e in self.lanes:
            if a - room < v < e + room:
                v = a - room if v < (a + e) / 2 else e + room
        return v

    def add(self, *parts, node="body"):
        F = self.frame
        for p in parts:
            if isinstance(p, (list, tuple)):
                self.add(*p, node=node)
            elif p is not None:
                self.own.setdefault(node, []).append(p.moved(F[:3, :3], F[:3, 3]))

    def piece(self, key, make):
        if key not in self.pieces:
            got = make()
            self.pieces[key] = list(got) if isinstance(got, (list, tuple)) else [got]
        return key

    def put(self, key, at=(0, 0, 0), turn=0.0, node="body", R=None, flip=False, stretch=(1, 1, 1)):
        self.places.append((key, node, self.frame @ place(at, turn, R, flip, stretch)))

    def small(self, key, make, at=(0, 0, 0), turn=0.0, node="ground", R=None, flip=False, stretch=(1, 1, 1)):
        """A thing one only sees close by: its shape once, put down many times; the light level leaves it out."""
        if not light():
            if self.loose:
                self.gear.add(key)
            self.put(self.piece(key, make), at, turn, node, R, flip, stretch)

    def person(self, pose, at, turn=0.0, node="ground", outfit="WORKSHOP", look=0):
        """Somebody at work: ``pose`` = STANDING, WALKING, POINTING, PANEL (hands on a panel), KNEELING, OPERATOR; ``turn`` = where they look, 0 = +x."""
        self.people.append((pose, node, self.frame @ place(at, turn + 90), outfit, look))

    def ride(self, choices, at, turn=0.0, node="ground"):
        """A vehicle of the app (``core/vehicles``) that belongs to it: its choices, where its x = 0 stands."""
        self.rides.append((dict(choices), node, self.frame @ place(at, turn)))

    def control(self, *a, **k):
        c = Control(*(float(q) if isinstance(q, (int, float)) else q for q in a), **k)
        self.controls[c.id] = c
        return c

    def move(self, node, control, how="slide", axis=(0, 0, 1), at=(0, 0, 0), per=1.0, on="", table=(), share=()):
        self.motions.append(Motion(node, control, how, axis, at, per, on, tuple(table), tuple(share)))

    def rope(self, name, a, b, on_a="", on_b="", r=.008, mat="rope_wire", long=0.0):
        """Between two parts, straight; with ``long`` it is a hose or slack line of that length that hangs between them."""
        n = (6 if light() else 14) if long else 1
        self.ropes += [Rope(name, tuple(map(float, self.at(a))), tuple(map(float, self.at(b))), on_a, on_b, r, mat, float(long), (k, n)) for k in range(n)]

    def done(self):
        for node, parts in self.own.items():
            self.pieces["own " + node] = parts
            self.places.append(("own " + node, node, np.eye(4)))
        self.own = {}


# ------------------------------------------------------------------------------------------------ simple things
def box(name, mat, size, at=(0, 0, 0), r=0.0):
    """A box with its middle at ``at``; ``r`` = its round edge."""
    return rbox(name, mat, size, at, r or min(.006, min(size) * .2), 1 if r else 0)


def on(name, mat, x0, x1, y0, y1, z0, z1, r=0.0):
    return box(name, mat, (x1 - x0, y1 - y0, z1 - z0), ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), r)


def bar(name, mat, a, b, w, h, up=(0, 0, 1), wall=None):
    """A square tube or beam from a to b, ``w`` across and ``h`` high (its middle on the line)."""
    s = K.rounded([(-h / 2, -w / 2), (h / 2, -w / 2), (h / 2, w / 2), (-h / 2, w / 2)], min(w, h) * .09, 1)
    return K.bar(name, mat, [a, b], s, up=_up(a, b, up), angle=25)


def _up(a, b, up):
    d = np.asarray(b, float) - np.asarray(a, float)
    d /= np.linalg.norm(d)
    return up if abs(np.dot(d, up)) < .95 else (1, 0, 0) if abs(d[0]) < .9 else (0, 1, 0)


def beam(name, mat, a, b, h, w, web=None, flange=None, up=(0, 0, 1), ribs=0.0):
    """An I-beam from a to b, its middle on the line; ``ribs`` = every so many metres a stiffener on both sides."""
    t, f = web or max(.008, h * .035), flange or max(.010, h * .055)
    s = [(-h / 2, -w / 2), (-h / 2, w / 2), (-h / 2 + f, w / 2), (-h / 2 + f, t / 2), (h / 2 - f, t / 2), (h / 2 - f, w / 2), (h / 2, w / 2), (h / 2, -w / 2),
         (h / 2 - f, -w / 2), (h / 2 - f, -t / 2), (-h / 2 + f, -t / 2), (-h / 2 + f, -w / 2)]
    u = _up(a, b, up)
    out = [K.bar(name, mat, [a, b], s, up=u, angle=25)]
    if ribs and not light():
        a, b = np.asarray(a, float), np.asarray(b, float)
        L = np.linalg.norm(b - a)
        x = (b - a) / L
        z = np.asarray(u, float) - np.dot(u, x) * x
        z /= np.linalg.norm(z)
        R = np.stack([x, np.cross(z, x), z], 1)
        one = box(name + " RIB", mat, (max(.008, t), w * .94, h - 2 * f))
        out += [one.moved(R, a + x * d) for d in np.arange(ribs / 2, L, ribs)]
    return join(out, name)


def rod(name, mat, a, b, r, n=14):
    """A round bar or pipe between two points."""
    return tube(name, mat, [a, b], r, n)


def disc(name, mat, at, r, w, axis="y", n=36, rim=0.0):
    """A wheel or drum: radius, width; ``rim`` = its flanges stand out by this."""
    e = min(.012, w * .1)
    prof = [(0, -w / 2), (r - e, -w / 2), (r, -w / 2 + e), (r, w / 2 - e), (r - e, w / 2), (0, w / 2)]
    if rim:
        f = w * .12
        prof = [(0, -w / 2), (r + rim, -w / 2), (r + rim, -w / 2 + f), (r, -w / 2 + f), (r, w / 2 - f), (r + rim, w / 2 - f), (r + rim, w / 2), (0, w / 2)]
    return revolve(name, mat, prof, n, axis).moved(t=at)


def hexes(name, places, look=(0, 0, 1), r=.018, h=.014, mat="steel"):
    """Bolt heads."""
    if light() or not len(places):
        return []
    a = np.arange(6) * math.pi / 3
    one = plate(name, mat, np.stack([np.cos(a), np.sin(a)], 1) * r, TOP, 0, h)
    k = np.asarray(look, float)
    u = np.cross((0, 0, 1) if abs(k[2]) < .9 else (1, 0, 0), k)
    u /= np.linalg.norm(u)
    R = np.stack([u, np.cross(k, u), k], 1)
    return [join([one.moved(R, p) for p in places], name)]


def flange_plate(name, mat, at, a, b, t=.025, look=(0, 0, 1), bolts=4, r=.018):
    """A foot plate with bolts, ``at`` = under its middle."""
    out = [box(name, mat, (a, b, t), (at[0], at[1], at[2] + t / 2), .004)]
    p = [(at[0] + sx * a * .38, at[1] + sy * b * .38, at[2] + t) for sx in (-1, 1) for sy in (-1, 1)]
    return out + hexes(name + " BOLTS", p, r=r)


# ------------------------------------------------------------------------------------------------ rails to hold, ladders, stairs
def handrail(path, h=1.05, step=1.5, mat="yellow", r=.021, foot=.10, closed=False):
    """A railing along points on the floor: posts, a hand rail, a knee rail, a kick strip."""
    P = [np.asarray(p, float) for p in path]
    if closed:
        P.append(P[0])
    if sum(np.linalg.norm(b - a) for a, b in zip(P, P[1:])) > 90:                    # along a whole dock: posts further apart
        step = max(step, 3.2)
    out, up = [], np.array([0, 0, 1.0])
    for a, b in zip(P, P[1:]):
        L = np.linalg.norm(b - a)
        if L < .05:
            continue
        for z in (h, h * .52):
            out.append(rod("HAND RAIL", mat, a + up * z, b + up * z, r, 8))
        if foot and not light():
            out.append(bar("KICK STRIP", mat, a + up * foot / 2, b + up * foot / 2, .006, foot))
        n = max(1, round(L / step))
        out += [rod("RAIL POST", mat, a + (b - a) * k / n, a + (b - a) * k / n + up * h, r, 6) for k in range(n + 1)]
    return join(out, "RAILING") if out else []


def ladder(foot, top, w=.42, mat="yellow", face=(1, 0), step=.29, cage=None):
    """A ladder from ``foot`` up to ``top``; ``face`` = the way one looks when climbing. A long one has a cage round one's back."""
    a, b = np.asarray(foot, float), np.asarray(top, float)
    s = np.array([-face[1], face[0], 0]) * w / 2
    out = [bar("LADDER SIDE", mat, a + q, b + q, .05, .012) for q in (s, -s)]
    n = max(2, int(np.linalg.norm(b - a) / step))
    out += [rod("RUNG", mat, a + (b - a) * (k + .5) / n + s, a + (b - a) * (k + .5) / n - s, .011, 4 if n > 24 else 6) for k in range(n)]
    L = np.linalg.norm(b - a)
    if not light():
        f = np.array([face[0], face[1], 0.0]) / math.hypot(*face[:2])
        d = (b - a) / L
        for t in np.arange(.6, L - .3, 2.4):                                        # brackets to the wall
            out += [bar("LADDER BRACKET", mat, a + d * t + q, a + d * t + q + f * .15, .05, .010) for q in (s, -s)]
        if cage or cage is None and L > 3.4:
            hoop = lambda t, v: a + d * t + s * (math.cos(v) * .36 / (w / 2)) - f * (.05 + .62 * math.sin(v))      # noqa: E731
            V = np.linspace(0, math.pi, 7)
            T = np.linspace(2.3, L - .05, max(2, round((L - 2.3) / 1.6) + 1))
            for t in T:
                out.append(K.bar("CAGE HOOP", mat, [a + d * t + s, *(hoop(t, v) for v in V), a + d * t - s], [(-.004, -.025), (.004, -.025), (.004, .025), (-.004, .025)], up=np.array([s, *(hoop(t, v) - a - d * t for v in V), -s]), angle=40))
            out += [bar("CAGE STRAP", mat, hoop(T[0], v), hoop(T[-1], v), .035, .006, up=tuple(hoop(T[0], v) - a - d * T[0] + f * .2)) for v in V[1:-1:2]]
    return join(out, "LADDER")


def stairs(foot, top, w=.8, mat="grey", rail="yellow"):
    """Straight steps from ``foot`` up to ``top`` with rails."""
    a, b = np.asarray(foot, float), np.asarray(top, float)
    d = b - a
    f = np.array([d[0], d[1], 0]) / max(1e-9, math.hypot(d[0], d[1]))
    s = np.array([-f[1], f[0], 0]) * w / 2
    out = [bar("STRINGER", mat, a + q, b + q, .012, .22) for q in (s, -s)]
    n = max(2, round(d[2] / .19))
    turn = math.degrees(math.atan2(f[1], f[0]))
    tread = box("STEP", mat, (.26, w - .02, .03))
    out += [tread.moved(rotation((0, 0, 1), turn), a + d * (k + .5) / n) for k in range(n)]
    got = [join(out, "STAIRS")]
    up = np.array([0, 0, 1.0])
    hr = []
    for q in (s, -s):
        hr += [rod("HAND RAIL", rail, a + q + up * z, b + q + up * z, .02, 8) for z in (1.0, .55)]
        m = max(1, round(np.linalg.norm(d) / 1.5))
        hr += [rod("RAIL POST", rail, a + q + d * k / m, a + q + d * k / m + up * 1.0, .02, 8) for k in range(m + 1)]
    return got + [join(hr, "STAIR RAIL")]


# ------------------------------------------------------------------------------------------------ rails to run on
def crane_rail(a, b, h=.12, pad=.35, chair=.75):
    """A crane rail with its worn bright top, from a to b (its underside on the line): sole plates with bolted clips, fish plates over its ends (each
    length brings half of them, so that two lengths make a whole joint)."""
    k = h / .12
    foot = [(0, -.065 * k), (.022 * k, -.065 * k), (.034 * k, -.018 * k), (.075 * k, -.018 * k), (.088 * k, -.036 * k), (.114 * k, -.036 * k), (.114 * k, .036 * k), (.088 * k, .036 * k),
            (.075 * k, .018 * k), (.034 * k, .018 * k), (.022 * k, .065 * k), (0, .065 * k)]
    A, B = np.asarray(a, float), np.asarray(b, float)
    d = (B - A) / np.linalg.norm(B - A)
    up = np.array([0, 0, 1.0]) - d[2] * d
    up /= np.linalg.norm(up)
    out = [K.bar("CRANE RAIL", "rail_steel", [A, B], foot, up=up, angle=30), bar("WORN TOP", "rail_top", A + up * .116 * k, B + up * .116 * k, .050 * k, .008 * k)]
    if pad and not light():
        L, w = np.linalg.norm(B - A), np.cross(up, d)
        R = np.stack([d, w, up], 1)
        n = max(1, int(L / chair))
        q = [box("CHAIR", "rail_steel", (.18, pad, .016), (0, 0, .0)), box("GROUT", "precast", (.26, pad + .10, .012), (0, 0, -.009))]
        for e in (1, -1):
            y = e * .092 * k
            q += [plate("RAIL CLIP", "rail_steel", [(y - e * .050, .034 * k), (y + e * .030, .034 * k), (y + e * .030, .006), (y - e * .022, .006), (y - e * .022, .024 * k), (y - e * .050, .024 * k)][::e], FRONT, -.035, .035)]
            q += [disc("CLIP WASHER", "rail_steel", (0, y + e * .006, .034 * k + .003), .020, .006, "z", 12), *hexes("CLIP BOLT", [(0, y + e * .006, .034 * k + .006)], r=.015, h=.014, mat="rail_steel"),
                  rod("CLIP STUD", "rail_steel", (0, y + e * .006, .034 * k), (0, y + e * .006, .034 * k + .034), .009, 8)]
            if pad > .3:
                q += hexes("SOLE BOLT", [(s * .055, e * (pad / 2 - .035), .008) for s in (1, -1)], r=.014, h=.016, mat="rail_steel")
        for m in dict.fromkeys(p.mat for p in q):
            one = join([p for p in q if p.mat == m], "RAIL CHAIR")
            out.append(join([one.moved(R, A + d * (g + .5) * L / n) for g in range(n)], "RAIL CHAIRS"))
        web, f = .013 * k, []
        for e in (1, -1):                                                           # fish plates, half here and half on the next length
            f += [bar("FISH PLATE", "rail_steel", (x0, e * web, .050 * k), (x1, e * web, .050 * k), .016, .052 * k) for x0, x1 in ((0, .30), (L - .30, L))]
            f += [disc("FISH BOLT", "rail_steel", (x, e * (web + .013), .050 * k), .013, .016, "y", 6) for x in (.07, .20, L - .20, L - .07)]
        out.append(join(f, "FISH PLATES").moved(R, A))
        out.append(box("RAIL GAP", "dark", (.008, .066 * k, .034 * k), (0, 0, .106 * k)).moved(R, A))
    return out


def rail_wheel(r=.25, w=.10):
    """A flanged wheel, its axis along y."""
    return [revolve("RAIL WHEEL", "rail_top", [(0, -w * .5), (r * .3, -w * .5), (r * .3, -w * .34), (r * .82, -w * .34), (r * .82, -w * .5), (r * 1.12, -w * .5), (r * 1.10, -w * .32), (r, -w * .22),
                                               (r, w * .5), (r * .82, w * .5), (r * .82, w * .34), (r * .3, w * .34), (r * .3, w * .62), (0, w * .62)], 32)]


# ------------------------------------------------------------------------------------------------ winches and ropes
def drum(r=.3, w=.8, rope=.012, mat="blue", layers=1):
    """A rope drum with its wound rope, axis along y, middle at 0."""
    f = r * 1.55
    e = .025 + r * .04
    parts = [disc("DRUM", mat, (0, 0, 0), r * .86, w, n=32), *(disc("DRUM FLANGE", mat, (0, s * w / 2, 0), f, e, n=40) for s in (1, -1))]
    n = 1 if light() else min(34, max(6, int(w / (2.2 * rope))))
    p = (w - 2 * e) / n
    prof = [(r * .8, -n * p / 2)]
    for k in range(n):                                                              # the last layer is wound over a part of the drum only
        y = (k + .5 - n / 2) * p
        up = p * .80 if n > 8 and k > n * .42 else 0.0
        prof += [(r + up + p * .12, y - p * .40), (r + up + p * .5, y), (r + up + p * .12, y + p * .40)]
    prof += [(r * .8, n * p / 2)]
    parts.append(revolve("WOUND ROPE", "rope_wire", prof, 36, angle=50))
    if not light():
        parts += [disc("HOLE", "dark", (math.cos(a) * r * 1.2, s * (w / 2 + e * .5), math.sin(a) * r * 1.2), r * .12, .004, n=12) for a in np.arange(5) * 2 * math.pi / 5 for s in (1, -1)]
        parts += [box("ROPE CLAMP", "steel", (r * .30, .02, r * .16), (r * 1.18 * math.cos(a), w / 2 + e * .8, r * 1.18 * math.sin(a))) for a in (.7, 1.0)]
        if r > .22:                                                                 # an open gear ring on one side, black with grease
            q, m = f * 1.02, 44
            a = np.arange(m) * 2 * math.pi / m
            o = [(math.cos(v + d) * (q + g), math.sin(v + d) * (q + g)) for v in a for d, g in ((0, 0), (.022, .045 * q), (.066, .045 * q), (.088, 0))]
            parts.append(plate("GEAR RING", "grease", o, SIDE, -w / 2 - e * .5 - .05 * f - e, -w / 2 - e * .5))
    return parts


def winch_frame(r=.3, w=.8, mat="blue", motor=True):
    """What the drum turns in: a bed, two cheeks, gearbox, motor with its cooling ribs, brake. Drum's axis along y at height ``winch_high(r)``."""
    z, e = winch_high(r), .05 + r * .1
    out = []
    for s in (1, -1):
        y = s * (w / 2 + e)
        o = [(-r * 1.5, .10), (r * 1.5, .10), (r * .45, z + r * .42), (-r * .45, z + r * .42)]
        out += [plate("CHEEK", mat, rounded(o, r * .15, 3), SIDE, y - .012, y + .012, .003), disc("BEARING", mat, (0, y + s * .03, z), r * .36, .09)]
    out += [*(bar("BED", mat, (x, -w / 2 - e - .15, .05), (x, w / 2 + e + (r * 3.2 if motor else .15), .05), .14, .10) for x in (-r * 1.4, r * 1.4))]
    if motor:
        y = w / 2 + e + .06
        out += [rbox("GEARBOX", mat, (r * 1.7, r * .8, r * 2.1), (0, y + r * .5, z - r * .15), r * .12, 2)]
        x0, my, mr = r * .35, y + r * 1.0, r * .42
        out += [revolve("MOTOR", mat, [(0, 0), (mr, 0), (mr, r * 1.5), (mr * .8, r * 1.62), (0, r * 1.62)], 24).moved(t=(-x0, my, z - r * .3))]
        if not light():
            fins = [box("MOTOR FIN", mat, (.005, r * 1.2, mr * .16), (0, r * .7, mr * 1.05)).moved(rotation((0, 1, 0), a)) for a in range(0, 360, 15)]
            g0, gz = y + r * .5, z - r * .15
            out += [box("GEARBOX SPLIT", mat, (r * 1.86, r * .92, r * .07), (0, g0, gz + r * .15), .004), *(box("GEARBOX RIB", mat, (.012, r * .92, r * .95), (d * r, g0, gz - r * .4)) for d in (-.55, 0, .55)),
                    *hexes("SPLIT BOLTS", [(d * r * .84, g0 + q * r * .40, gz + r * .185) for d in (-1, -.35, .35, 1) for q in (1, -1)], r=r * .045, h=r * .05),
                    disc("OIL GLASS", "glass", (-r * .86, g0, gz - r * .25), r * .09, .02, "x", 16), disc("FILLER", "yellow", (r * .3, g0, gz + r * 1.10), r * .10, r * .12, "z", 12), box("NAME PLATE", "alu", (.006, r * .5, r * .28), (-r * .853, g0, gz + r * .60)),
                    disc("SHAFT END", "steel", (0, g0 + r * .43, z), r * .16, .06), disc("COUPLING", "red", (-x0, my - r * .05, z - r * .3), r * .27, r * .34, n=20), box("COUPLING GUARD", "yellow", (r * .74, r * .30, .012), (-x0, my - r * .05, z - r * .3 + r * .36), .004),
                    tube("MOTOR CABLE", "black", [(-x0, my + r * .75, z - r * .3 + mr * 1.2), (-x0 - r * .7, my + r * .95, z - r * .5), (-x0 - r * .9, my + r * .9, .10), (-x0 - r * 1.7, my + r * .7, .02)], .014, 7, spline=4)]
            yb = -w / 2 - e - .12                                                       # the band brake: its band, lever, spring pot and lifter
            A = np.linspace(-.5, math.pi + 1.4, 18)
            out += [K.bar("BRAKE BAND", "dark", [(r * .84 * math.cos(v), yb, z + r * .84 * math.sin(v)) for v in A], [(-.006, -.03), (.006, -.03), (.006, .03), (-.006, .03)], up=np.array([(math.cos(v), 0, math.sin(v)) for v in A]), angle=40),
                    bar("BRAKE LEVER", "red", (r * .80, yb, z - r * .45), (r * 1.55, yb, z - r * .55), .05, .06), rod("BRAKE LIFTER", "grey", (r * 1.45, yb, .12), (r * 1.45, yb, z - r * .75), r * .16, 14), rod("LIFTER ROD", "chrome", (r * 1.45, yb, z - r * .75), (r * 1.45, yb, z - r * .56), .014, 8),
                    disc("BRAKE HUB", "steel", (0, yb - .04, z), r * .18, .06, n=16)]
            out += [join(fins, "MOTOR FINS").moved(t=(-x0, my, z - r * .3)), box("JUNCTION BOX", mat, (r * .4, r * .4, r * .25), (-x0, my + r * .6, z - r * .3 + mr * 1.2), .004),
                        disc("BRAKE", "red", (0, -w / 2 - e - .12, z), r * .8, .05), *hexes("BED BOLTS", [(x, yy, .10) for x in (-r * 1.4, r * 1.4) for yy in np.linspace(-w / 2, w / 2 + r * 2, 4)])]
    return out


def winch_high(r):
    return .16 + r * 1.62


def sheave(r=.2, w=.06, mat="yellow"):
    """A rope wheel, axis along y."""
    g = r * .10
    if not light() and r > .12:                                                     # its web has holes and a hub, the pin a keeper plate and a grease nipple
        a = np.arange(5) * 2 * math.pi / 5
        rim = revolve("SHEAVE", mat, [(r * .74, -w / 2), (r, -w / 2), (r, -w * .35), (r - g, -w * .08), (r - g, w * .08), (r, w * .35), (r, w / 2), (r * .74, w / 2)], 36, closed=True)
        web = plate("SHEAVE WEB", mat, circle(0, 0, r * .76, 36), SIDE, -w * .12, w * .12, holes=[circle(math.cos(v) * r * .50, math.sin(v) * r * .50, r * .15, 14) for v in a])
        return [join([rim, web, disc("HUB", mat, (0, 0, 0), r * .27, w * 1.1, n=24)], "SHEAVE"), disc("SHEAVE PIN", "steel", (0, 0, 0), r * .16, w * 1.9, n=16),
                *(disc("GROOVE GREASE", "grease", (0, 0, 0), r - g * .72, w * .20, n=36),), box("KEEPER PLATE", "steel", (r * .34, .008, r * .10), (0, w * .96, r * .10)), *hexes("KEEPER BOLT", [(d * r * .12, w * .96 + .004, r * .10) for d in (1, -1)], (0, 1, 0), r * .035, .010)]
    return [revolve("SHEAVE", mat, [(0, -w / 2), (r, -w / 2), (r, -w * .35), (r - g, -w * .08), (r - g, w * .08), (r, w * .35), (r, w / 2), (0, w / 2)], 32),
            disc("SHEAVE PIN", "steel", (0, 0, 0), r * .16, w * 1.9, n=16)]


def tackle(r=.2, n=3, mat="yellow"):
    """A block of ``n`` rope wheels between plates, hanging from / standing on 0; axis along y."""
    w = .055 + r * .12
    out = [part_ for k in range(n) for part_ in (revolve("SHEAVE", "steel", [(0, -w * .45), (r, -w * .45), (r, -w * .31), (r * .9, -w * .07), (r * .9, w * .07), (r, w * .31), (r, w * .45), (0, w * .45)], 32).moved(t=(0, (k - (n - 1) / 2) * w * 1.35, 0)),)]
    o = rounded([(-r * .62, -r * 1.05), (r * .62, -r * 1.05), (r * .62, r * 1.05), (-r * .62, r * 1.05)], r * .3, 4)
    out += [plate("BLOCK CHEEK", mat, o, SIDE, y - .008, y + .008, .002) for y in (np.arange(n + 1) - n / 2) * w * 1.35]
    out.append(disc("BLOCK PIN", "steel", (0, 0, 0), r * .17, n * w * 1.35 + .07, n=16))
    if not light():
        y = n / 2 * w * 1.35 + .008
        out += [q for s in (1, -1) for q in (disc("PIN COLLAR", mat, (0, s * (y + .006), 0), r * .34, .014, n=20), box("KEEPER PLATE", "steel", (r * .5, .010, r * .13), (0, s * (y + .022), r * .20)), *hexes("BLOCK BOLT", [(d * r * .44, s * y, e * r * .84) for d in (1, -1) for e in (1, -1)] + [(d * r * .18, s * (y + .027), r * .20) for d in (1, -1)], (0, s, 0), r * .055, .012))]
        out += [rod("SPACER", "steel", (d * r * .44, -y, e * r * .84), (d * r * .44, y, e * r * .84), r * .05, 8) for d in (1, -1) for e in (1, -1)]
    return out


# ------------------------------------------------------------------------------------------------ quay things
def pile(r, z0, z1, mat="old_timber", cap="galvanised"):
    """A round pile with a cap, its middle at (0, 0)."""
    n = 18 if mat == "old_timber" else 28
    out = [revolve("PILE", mat, [(0, z0), (r, z0), (r * 1.0, z1 - .02), (r - .02, z1), (0, z1)], n, "z")]
    if cap:
        out.append(revolve("PILE CAP", cap, [(0, z1 + .10), (.03, z1 + .10), (r + .015, z1 + .005), (r + .015, z1 - .06), (r, z1 - .06), (0, z1 - .05)][::-1], n, "z"))
    return out


def bollard(k=1.0, mat="yellow"):
    return [revolve("BOLLARD", mat, [(0, 0), (.30 * k, 0), (.30 * k, .05 * k), (.17 * k, .09 * k), (.14 * k, .30 * k), (.25 * k, .42 * k), (.25 * k, .50 * k), (.12 * k, .56 * k), (0, .57 * k)], 28, "z"),
            *([] if light() else [revolve("WORN BY ROPES", "rail_top", [(.10 * k, .16 * k), (.1475 * k, .16 * k), (.1435 * k, .30 * k), (.10 * k, .30 * k)], 28, "z", closed=True), *hexes("BOLLARD BOLTS", [(.245 * k * math.cos(a), .245 * k * math.sin(a), .052 * k) for a in np.arange(6) * math.pi / 3], r=.024 * k, h=.022 * k)])]


def tyre(r=.52, w=.28):
    """An old tyre hung flat against a wall: its axis along x, looking to −x."""
    c = [(r * .56, -w * .30), (r * .60, -w * .5), (r * .88, -w * .5), (r, -w * .36), (r, w * .36), (r * .88, w * .5), (r * .60, w * .5), (r * .56, w * .30)]
    return [revolve("TYRE FENDER", "rubber", c, 32, "x", closed=True), rod("TYRE CHAIN", "rust", (0, 0, r * .6), (w * .2, 0, r + .7), .014, 6)]


def cylinder_fender(r=.4, long=1.8):
    return [revolve("CYLINDER FENDER", "rubber", [(r * .45, -long / 2), (r, -long / 2), (r, long / 2), (r * .45, long / 2)], 32, "z", closed=True),
            rod("FENDER CHAIN", "rust", (0, 0, long / 2), (r * .8, 0, long / 2 + .8), .016, 6)]


def lamp_post(h=9.0):
    return [box("LAMP BASE", "precast", (.6, .6, .16), (0, 0, .03), .02), *flange_plate("LAMP FOOT", "galvanised", (0, 0, .11), .34, .34, .02), box("LAMP DOOR", "grey", (.012, .10, .32), (-.103, 0, .8)), revolve("LAMP POST", "galvanised", [(0, 0), (.11, 0), (.055, h), (0, h)], 14, "z"), bar("LAMP ARM", "galvanised", (0, 0, h), (-1.1, 0, h + .12), .05, .05),
            box("LAMP HEAD", "grey", (.55, .28, .10), (-1.3, 0, h + .13), .02), box("LAMP GLASS", "lamp", (.45, .22, .01), (-1.3, 0, h + .078))]


def cabinet(w=.8, d=.45, h=1.5, mat="yellow"):
    """A control cabinet on feet, its door to −x."""
    out = [rbox("CABINET", mat, (d, w, h - .15), (0, 0, .15 + (h - .15) / 2), .015, 1), box("CABINET ROOF", mat, (d + .10, w + .10, .03), (-.02, 0, h + .02)),
           *(box("FOOT", "grey", (d * .8, .06, .15), (0, s * w * .4, .075)) for s in (1, -1))]
    if not light():
        out += [box("CABINET DOOR", mat, (.012, w - .08, h - .28), (-d / 2 - .008, 0, .15 + (h - .15) / 2), .003), box("HANDLE", "black", (.03, .025, .14), (-d / 2 - .025, w * .36, h * .55), .005),
                box("PANEL", "black", (.008, w * .55, .22), (-d / 2 - .016, -w * .05, h * .74)), *(disc("BUTTON", m, (-d / 2 - .026, -w * .22 + k * w * .12, h * .74), .016, .014, "x", 12) for k, m in enumerate(("green", "red", "amber", "white")))]
    return out


def house(w, d, h, mat="cladding", door=(0, -1), windows=2, roof="roof"):
    """A small house of profiled sheet: x −d/2 … d/2, y −w/2 … w/2, its front (door, windows) to −x."""
    M = prism(cross([(-d / 2, -w / 2), (d / 2, -w / 2), (d / 2, w / 2), (-d / 2, w / 2)]), TOP, 0, h)
    t = .10
    hole, extra = [], []
    dw, dh = .95, 2.08
    y0 = -w / 2 + .45
    hole.append((y0, y0 + dw, .05, dh))
    if windows:
        a, b = y0 + dw + .5, w / 2 - .45
        n = max(1, windows)
        ww = (b - a - (n - 1) * .3) / n
        hole += [(a + k * (ww + .3), a + k * (ww + .3) + ww, 1.0, min(h - .35, 2.05)) for k in range(n) if ww > .3]
    for a, b, z0, z1 in hole:
        M = M - prism(cross([(a, z0), (b, z0), (b, z1), (a, z1)]), FRONT, -d / 2 - 1, -d / 2 + t)
        fr = rect(a, z0, b, z1, 0.0)
        extra.append(plate("FRAME", "white", [(a - .05, z0 - .05), (b + .05, z0 - .05), (b + .05, z1 + .05), (a - .05, z1 + .05)], FRONT, -d / 2 - .025, -d / 2 + .02, holes=[fr]))
    extra += [box("DOOR", "grey", (.04, dw - .02, dh - .07), (-d / 2 + .06, y0 + dw / 2, dh / 2 + .02), .004), box("DOOR HANDLE", "steel", (.05, .12, .02), (-d / 2 + .02, y0 + dw - .12, 1.05), .004)]
    extra += [box("WINDOW", "glass", (.012, b - a, z1 - z0), (-d / 2 + .06, (a + b) / 2, (z0 + z1) / 2)) for a, b, z0, z1 in hole[1:]]
    out = [solid("WALLS", mat, M, 25), *extra, box("ROOF SLAB", roof, (d + .5, w + .4, .14), (0, 0, h + .07), .02)]
    if not light():                                                            # the sheet's ribs, not over door and windows
        ribs = []
        rib = box("SHEET RIB", mat, (.03, .05, 1.0))
        for y in np.arange(-w / 2 + .12, w / 2 - .05, .25):
            spans = [(0, h)]
            for a, b, z0, z1 in hole:
                if a - .08 < y < b + .08:
                    spans = [q for s0, s1 in spans for q in ((s0, min(s1, z0 - .06)), (max(s0, z1 + .06), s1)) if q[1] - q[0] > .05]
            ribs += [rib.moved(np.diag([1, 1, s1 - s0]), (-d / 2 - .012, y, (s0 + s1) / 2)) for s0, s1 in spans]
            ribs.append(rib.moved(np.diag([1, 1, h]), (d / 2 + .012, y, h / 2)))
        for x in np.arange(-d / 2 + .12, d / 2 - .05, .25):
            ribs += [rib.moved(np.array([[0, 1, 0], [1, 0, 0], [0, 0, h]]), (x, s * (w / 2 + .012), h / 2)) for s in (1, -1)]
        out += [join(ribs, "SHEET RIBS"), rod("GUTTER", "grey", (-d / 2 - .27, -w / 2 - .2, h + .02), (-d / 2 - .27, w / 2 + .2, h + .02), .05, 8),
                rod("DOWN PIPE", "grey", (-d / 2 - .055, w / 2 - .10, h), (-d / 2 - .055, w / 2 - .10, .0), .04, 8), box("DOOR LAMP", "lamp", (.10, .22, .12), (-d / 2 - .035, y0 + dw / 2, dh + .22), .02)]
    return out


def lattice(name, mat, a, b, w0, w1, chord=.05, brace=.028, bays=None):
    """A square lattice boom from a to b, ``w0`` wide at a and ``w1`` at b."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    L = np.linalg.norm(b - a)
    x = (b - a) / L
    y = np.cross((0, 0, 1) if abs(x[2]) < .95 else (1, 0, 0), x)
    y /= np.linalg.norm(y)
    z = np.cross(x, y)
    n = bays or max(2, round(L / ((w0 + w1) / 2 * 1.1)))

    def p(k, i):
        t = k / n
        w = (w0 + (w1 - w0) * t) / 2
        sy, sz = ((1, 1), (-1, 1), (-1, -1), (1, -1))[i % 4]
        return a + x * L * t + y * sy * w + z * sz * w
    m = 5 if light() else 7
    out = [rod(name, mat, p(0, i), p(n, i), chord, m) for i in range(4)]
    for k in range(n):
        for i in range(4):
            out.append(rod(name, mat, p(k, i if k % 2 else i + 1), p(k + 1, i + 1 if k % 2 else i), brace, 5))
            if not light() or k % 2:
                out.append(rod(name, mat, p(k, i), p(k, i + 1), brace, 5))
    return join(out, name)


# ------------------------------------------------------------------------------------------------ blocks under her
def capped(name, boat, at, lx, ly, top_boat, z0, mat="softwood", soft=.03):
    """A timber cap whose top follows her bottom: from ``z0`` up to her at the four corners. ``at`` = (x, y) in the yard, ``top_boat`` = a function
    (x, y in the yard) -> the height of her underside there or None. None when she is not over it."""
    n = 3
    xs, ys = np.linspace(-lx / 2, lx / 2, n), np.linspace(-ly / 2, ly / 2, n)
    H = np.array([[np.nan if (h := top_boat(at[0] + x, at[1] + y)) is None else h for y in ys] for x in xs])
    if np.isnan(H).all():
        return None
    H = np.where(np.isnan(H), np.nanmax(H), H)
    fx, fy = (np.linspace(q[0], q[-1], 13) for q in (xs, ys))               # where she bulges between two corners the cap gives way
    fine = np.array([[np.nan if (h := top_boat(at[0] + x, at[1] + y)) is None else h for y in fy] for x in fx])

    def lies(i, j):                                                                 # the cap's top there: two flat faces between four corners
        u, v = min(i / 6, n - 1 - 1e-9), min(j / 6, n - 1 - 1e-9)
        p, q = int(u), int(v)
        u, v, (a, d), (e, c) = u - p, v - q, H[p, q:q + 2], H[p + 1, q:q + 2]
        return a + (e - a) * u + (c - e) * v if u >= v else a + (c - d) * u + (d - a) * v
    half_ = np.array([[lies(i, j) for j in range(13)] for i in range(13)])
    H -= max(0.0, float(np.nanmax(half_ - fine)) - .004)
    H = np.minimum(H, np.nanmin(H) + max(lx, ly))
    H = np.maximum(H, z0 + .02)
    V = [(at[0] + x, at[1] + y, z0) for x in xs for y in ys] + [(at[0] + x, at[1] + y, H[i, j]) for i, x in enumerate(xs) for j, y in enumerate(ys)]
    T, m = [], n * n
    for i in range(n - 1):
        for j in range(n - 1):
            a, b, c, d = i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1
            T += [(m + a, m + b, m + c), (m + a, m + c, m + d), (a, c, b), (a, d, c)]
    ring = [i * n for i in range(n)] + [(n - 1) * n + j for j in range(1, n)] + [i * n + n - 1 for i in range(n - 2, -1, -1)] + [j for j in range(n - 2, 0, -1)]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        T += [(a, b, m + b), (a, m + b, m + a)]
    return part(name, mat, np.array(V), np.array(T), 25)


def block_stack(lx, ly, h, mats=("precast", "old_timber")):
    """A keel block without its cap: concrete foot, timber on top, steel straps. Its foot at 0, ``h`` high."""
    from . import detail as D
    f = max(.0, h * .56)
    big = lx > .5 and h > .45 and not light()
    out = [D.cast("BLOCK FOOT", mats[0], (lx, ly, f), (0, 0, f / 2), int(h * 100 + ly * 10), 4, .08) if mats[0] == "precast" and big else rbox("BLOCK FOOT", mats[0], (lx, ly, f), (0, 0, f / 2), .03, 1)]
    wood = "oak" if big else mats[1]
    wedge = .11 if big else 0.0
    n = max(1, round((h - f - wedge) / .25))
    t = (h - f - wedge) / n
    for k in range(n):                                                              # baulks side by side, their joints crossed
        z = f + wedge + t * (k + .5)
        if big:
            m = max(2, round((ly if k % 2 else lx) / .3))
            out += [box("OAK BAULK", wood, (lx * .97, ly * .96 / m - .008, t - .006) if k % 2 else (lx * .96 / m - .008, ly * .97, t - .006), (0, (i + .5) * ly * .96 / m - ly * .48, z) if k % 2 else ((i + .5) * lx * .96 / m - lx * .48, 0, z)) for i in range(m)]
        else:
            out.append(rbox("BLOCK TIMBER", mats[1], (lx * (.98 - .01 * (k % 2)), ly * (.98 - .015 * (k % 2)), t - .004), (0, 0, z), .008, 1))
    if big:                                                                         # driven wedges in pairs, dogs that hold the baulks, lifting eyes, a number
        for x in (-lx * .30, 0, lx * .30):
            for q in (1, -1):
                o = [(ly * .56, 0), (-ly * .40, 0), (-ly * .40, .0242), (ly * .56, .0982)]          # the pair's slopes lie on each other
                out.append(plate("OAK WEDGE", "oak", o if q > 0 else [(-y, wedge - z) for y, z in o], FRONT, x - lx * .11, x + lx * .11).moved(t=(0, 0, f)))
        for s in (1, -1):
            for x in (-lx * .22, lx * .26):
                y = s * (ly * .485 + .006)
                z0, z1 = f + wedge + t * .4, h - .04
                if z1 - z0 > .08:
                    out += [rod("TIMBER DOG", "rust", (x, y, z0), (x + .05, y, z1), .009, 6)]
            out += [tube("LIFTING EYE", "rust", [(s * lx * .28 - .05, 0, f * .95), (s * (lx * .5 + .02), -.05, f * .70), (s * (lx * .5 + .05), 0, f * .62), (s * (lx * .5 + .02), .05, f * .70)], .011, 6)]
            out += [disc("TIE BOLT", "rust", (e * lx * .36, s * (ly * .5 + .006), f * .30), .035, .02, n=6) for e in (1, -1)]
    elif not light():
        out += [box("STRAP", "rust", (.06, ly + .012, h * .99), (s * lx * .3, 0, h * .495)) for s in (1, -1)]
    return out


# ------------------------------------------------------------------------------------------------ the ground
def land(outline, holes=(), top=0.0, bottom=-4.0, mat="concrete"):
    """A yard's ground: an outline (x, y) with holes, from ``bottom`` up to ``top``."""
    return plate("GROUND", mat, outline, TOP, bottom, top, 0.0, holes=holes)


def paved(b, x0, x1, y0, y1, mat="concrete", z=0.0, deep=.4, node="ground"):
    """A flat piece of yard."""
    b.add(on("PAVING", mat, x0, x1, y0, y1, z - deep, z), node=node)


def rails(b, a, e, h=.12, node="ground", piece=6.0, pad=.35):
    """A crane rail from a to e along x or y in equal lengths; they share one shape."""
    a, e = np.asarray(a, float), np.asarray(e, float)
    L = np.linalg.norm(e - a)
    n = max(1, round(L / piece))
    l = L / n                                                                               # noqa: E741
    key = b.piece(f"rail {l:.3f} {h:.2f} {pad:.2f}", lambda: crane_rail((0, 0, 0), (l, 0, 0), h, pad))
    turn = 0 if abs(e[0] - a[0]) > abs(e[1] - a[1]) else 90
    if (e - a)[turn // 90] < 0:
        a, e = e, a
    for k in range(n):
        b.put(key, a + (e - a) * k / n, turn, node)


def quay_wall(b, x, y0, y1, water, top=0.0, fenders="tyre", step=6.0, look=180, deep=3.5, wall="sheet_pile"):
    """The dressing of a straight quay that looks to −x (``look`` 180): coping, sheet piles, fenders, bollards, a ladder."""
    turn = look - 180
    M = lambda u, v, z: tuple((rotation((0, 0, 1), turn) @ np.array([u, v, 0.0]) + (x, 0, 0) + (0, 0, z)).tolist())      # noqa: E731
    add = lambda *p: b.add(*[q.moved(rotation((0, 0, 1), turn), (x, 0, 0)) for q in p], node="ground")     # noqa: E731
    L = y1 - y0
    add(on("COPING", "precast", -.16, .55, y0, y1, top - .55, top + .02, .02))
    if wall:
        w = .60
        n = max(1, round(L / (2 * w)))
        w = L / n / 2
        z0 = water - deep
        P = []
        for k in range(n):
            u = y0 + 2 * k * w
            P += [(-.03, u + .08), (-.30, u + .28), (-.30, u + w - .06), (-.03, u + w + .14)]
        outline = [(.04, y0), (-.03, y0), *P, (-.03, y1), (.04, y1)]
        add(plate("SHEET PILES", wall, outline, TOP, z0, top - .5))
    key = b.piece("tyre", tyre) if fenders == "tyre" else b.piece("fender", cylinder_fender) if fenders else None
    n = max(1, round(L / step))
    for k in range(n):
        v = y0 + (k + .5) * L / n
        if key:
            v = b.aside(v, .6)
            b.put(key, M(-.46 if fenders == "tyre" else -.72, v, max(water + .55, top - 1.1) if fenders == "tyre" else top - 1.6), turn, "ground")
    if not light():
        _quay_small(b, x, y0, y1, water, top, turn, M, wall, max(3.0, step))
    b.piece("bollard", bollard)
    for k in range(max(1, round(L / (2 * step)))):
        v = y0 + (k + .5) * L / max(1, round(L / (2 * step)))
        b.put("bollard", M(.55, b.aside(v + step * .3), top), 0, "ground")


def _quay_small(b, x, y0, y1, water, top, turn, M, wall, step):
    """What hangs and lies along a quay's edge: ladders with their grips, lifebuoys, a kerb, rings, weeds in the joint, chipped coping, ropes."""
    from . import detail as D
    L, dice = y1 - y0, np.random.default_rng(int(abs(x) * 7 + abs(y0) * 3))
    if L < 4 or top - water < .5:
        return
    n = max(1, round(L / 1.6))
    w = L / n
    for k in range(n):                                                              # the coping is cast in lengths; some have lost a corner
        i = int(dice.integers(4))
        b.put(b.piece(f"quay kerb {w:.2f} {i}", lambda i=i: [D.cast("COPING STONE", "precast", (.70, w - .015, .16), (.20, 0, -.045), 11 + i, (3, 9, 14, 6)[i], .09)]), M(0, y0 + (k + .5) * w, top), turn, "ground")
    down = max(1.0, top - water + 1.6)
    lad = b.piece(f"quay ladder {down:.2f}", lambda: [ladder((-.16, 0, -down), (-.16, 0, .02), .42, "yellow", (1, 0), cage=False), *(tube("LADDER GRIP", "yellow", [(-.16, q * .21, 0), (-.10, q * .23, .55), (.35, q * .23, .62), (.62, q * .23, .06)], .020, 8, spline=3) for q in (1, -1))])
    m = max(1, round(L / 28))
    for k in range(m):
        v = b.aside(y0 + (k + .5) * L / m + step * .45, 2.0)
        if y0 + 1 < v < y1 - 1:
            b.put(lad, M(0, v, top + .03), turn, "ground")
            b.put(b.piece("lifebuoy", D.lifebuoy), M(1.15, v + 1.0, top), turn, "ground")
    for k in range(max(1, int(L / 9))):
        b.put(b.piece("mooring ring", lambda: [box("RING PLATE", "rust", (.03, .22, .22), (-.18, 0, -.30)), tube("MOORING RING", "rust", [(-.24, .15 * math.cos(a), -.42 + .15 * math.sin(a)) for a in np.arange(14) * math.pi / 7], .017, 7, closed=True)]), M(0, y0 + (k + .3) * L / max(1, int(L / 9)), top), turn, "ground")
        s = 1 + int(dice.integers(3))
        b.put(b.piece(f"weeds {s}", lambda s=s: D.weeds(s)), M(.56, y0 + dice.uniform(.03, .97) * L, top), turn + 90, "ground", stretch=(1, 1, dice.uniform(.6, 1.3)))
    b.put(b.piece("rope coil", lambda: D.coil(.55, .035, 5)), M(1.5, b.aside(y0 + L * .62, 1.2), top), 30, "ground")


def hose(a, b, down=.3, r=.02, mat="black"):
    a, b = np.asarray(a, float), np.asarray(b, float)
    s = np.linspace(0, 1, 9)
    P = a + (b - a) * s[:, None]
    P[:, 2] -= down * 4 * s * (1 - s)
    return tube("HOSE", mat, P, r, 7)


def sheet(name, mat, pts, t):
    """A flat plate ``t`` thick of any outline that bulges outwards: gussets, cheeks, brackets. ``pts`` = its corners in order (x, y, z)."""
    P = np.asarray(pts, float)
    n = np.cross(P[1] - P[0], P[2] - P[0])
    n /= np.linalg.norm(n)
    m = len(P)
    V = np.vstack([P - n * t / 2, P + n * t / 2])
    T = [(0, i + 1, i) for i in range(1, m - 1)] + [(m, m + i, m + i + 1) for i in range(1, m - 1)]
    for i in range(m):
        j = (i + 1) % m
        T += [(i, j, m + j), (i, m + j, m + i)]
    return part(name, mat, V, np.array(T), 25)


def ring_part(name, mat, r0, r1, z0, z1, gap=(0.0, 0.0), n=30):
    """A band round the upright that is open from angle to angle (degrees): a split collar."""
    a = np.radians(np.linspace(gap[1], gap[0] + 360.0, n))
    m, h = (r0 + r1) / 2, (r1 - r0) / 2
    P = np.stack([m * np.cos(a), m * np.sin(a), np.full(n, (z0 + z1) / 2)], 1)
    up = np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1)
    return K.bar(name, mat, P, [(-h, -(z1 - z0) / 2), (h, -(z1 - z0) / 2), (h, (z1 - z0) / 2), (-h, (z1 - z0) / 2)], up=up, angle=30)


def strap(path, w=.15, t=.012, along=(1, 0, 0), mat="sling"):
    """A flat sling along points (x, y, z), ``w`` wide along ``along``."""
    P = np.asarray(path, float)
    d = np.gradient(P, axis=0)
    out = np.cross(d, along)
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    return K.bar("SLING", mat, P, [(-t / 2, -w / 2), (t / 2, -w / 2), (t / 2, w / 2), (-t / 2, w / 2)], up=out, angle=30)
