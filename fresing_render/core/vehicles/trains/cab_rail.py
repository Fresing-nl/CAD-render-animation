"""The cabs of passenger trains (task 0905d1): one way of drawing, a sheet of numbers for each – regional, flat, sloping, high speed. The body's own section (``body_car.section``) is carried
forward, drawn in and closed by a raked front, so the side runs on into the nose without a step. A pane in a black mask, a dark cap with the top lamp, lamps behind bent covers, a side
window, the driver's door with its rails, a dark apron round the coupling. Sizes: ``tasks/0905/REF-looks.md``; the faces are ours.

x = 0 where the car begins, forward; z from the rail. A sheet is drawn at its own width, floor and roof; other sizes move with ``Size``."""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from functools import lru_cache

import numpy as np

from .. import machine_kit as M, words
from ..cab_kit import Cab, Tapered, _round, curve, side_line, sym
from ..kit import FRONT, SIDE, TOP, cutter, part, plate, rbox, rect, revolve, rounded, tube
from ..modular import Values
from ..parts import Lamp, bar, both_sides, bowl, lamp_over, tagged
from ..train_frame import SHELF, Field, Head, Option
from . import _inside as I
from ._look import LIMITS, Look, detail, train_lamp
from .body_car import section
from .cab_box import front_line


@dataclass
class Sheet:
    """The numbers of one cab, drawn at ``wide``, ``high``. ``front`` (z, how far behind the foremost point), ``roof`` (x, how far under the roof), ``draw`` (x, share of the width)."""
    long: float
    front: list
    roof: list
    draw: list
    bow: list
    corner: list
    screen: list                                 # (y, z), the right half from the middle's lower edge round
    cap: tuple                                   # the dark cap: (half width below, above, z from, z to, how far back its end lies)
    lamp: list                                   # (y, z) of the lamps' cover on the left
    lamps: tuple                                 # ((y, z, radius) white, (y, z, radius) red, second white or None)
    top: tuple                                   # the top lamp: (z, half width, half height)
    glass: list                                  # (x, z) of the side window, () = none
    door: tuple = ()                             # (x0, x1) of the driver's door
    apron: list = field(default_factory=list)    # (x, z) of the dark apron's upper edge
    mouth: list = field(default_factory=list)    # (y, z) of the opening round the coupling
    wide: float = 2.88
    high: float = 3.95
    low: float = .42
    seat: float = .95                            # x of the driver's seat
    wipers: int = 1
    dark: str = "chassis"
    display: float = 0.0                         # z of the destination display behind the screen, 0 = none
    door_z: tuple = (1.98, 2.86, 3.06)           # the door's pane from, to; the door's upper edge
    up: float = .06                              # the cab's floor above the car's
    deep: float = 1.6                            # how far behind the foremost point the screen ends
    guard: bool = True                           # the bent plate that clears the rails
    shape: object = None                         # the car's own section (wide, floor, high), when it is no coach's
    extra: object = None                         # what else this one carries: ``extra(s, q, c, v, sh)``
    number: float = 0.0                          # z of the unit's number, 0 = between the apron and the screen
    round_top: bool = False                      # the top lamp under a round cover
    board: tuple = (.62, .085, .105)             # the display: half its width, half its height, its letters' height
    face: object = None                          # another face than the one drawn here: ``face(v)`` -> (cut, dress, has its own display) or None (``front_city``)
    city: bool = False         # a metro's or a tram's: its desk is ``desk_city``'s
    aside: float = 0.0                           # how far left of the middle the display hangs


REGIONAL = Sheet(
    2.10, front=[(.30, .26), (.42, .17), (.60, .06), (.90, .0), (1.25, .02), (1.55, .08), (1.85, .20), (2.10, .335), (2.6, .635), (3.1, .945), (3.45, 1.18), (3.75, 1.46), (3.95, 1.75)],
    roof=[(-.3, 0), (.20, 0), (.50, .012), (.80, .06), (1.1, .17), (1.5, .42)], draw=[(-.3, 1), (.7, 1), (1.2, .988), (1.6, .955), (2.0, .905), (2.4, .84)],
    bow=[(.4, .13), (1.2, .12), (2.0, .105), (3.0, .095), (3.9, .12)], corner=[(.4, .34), (1.2, .30), (2.0, .24), (3.0, .22), (3.9, .30)],
    screen=[(0, 1.985), (1.010, 2.030), (.960, 2.60), (.880, 3.330), (0, 3.365)], cap=(.885, .760, 3.385, 4.3, 1.75),
    lamp=[(.745, 1.485), (1.185, 1.560), (1.275, 1.880), (.900, 1.770)], lamps=((1.105, 1.715, .070), (.895, 1.580, .050), (1.0, 1.655, .045)), top=(3.585, .30, .095),
    glass=[(.830, 2.110), (1.430, 1.985), (1.300, 2.480), (1.060, 2.960), (.830, 3.040)], door=(.130, .690), apron=[(-.2, .98), (.42, .98), (.95, 1.300), (4, 1.300)],
    mouth=[(0, .570), (.560, .570), (.690, 1.285), (0, 1.285)], display=3.215)

TALL = Sheet(                                                                          # before a double-decker: the driver sits half a floor up
    2.10, front=[(.30, .24), (.42, .16), (.60, .06), (.90, 0), (1.40, .0), (1.80, .04), (2.20, .12), (2.50, .22), (3.0, .45), (3.4, .67), (3.8, .96), (4.2, 1.35), (4.5, 1.78), (4.67, 2.1)],
    roof=[(-.3, 0), (.15, 0), (.40, .02), (.70, .11), (1.0, .28), (1.3, .52), (1.7, .90)], draw=[(-.3, 1), (.7, 1), (1.2, .988), (1.6, .955), (2.0, .910), (2.4, .85)],
    bow=[(.4, .11), (1.4, .10), (2.5, .085), (4.0, .085)], corner=[(.4, .30), (1.4, .27), (2.5, .24), (3.6, .26), (4.6, .34)],
    screen=[(0, 2.560), (1.060, 2.600), (1.020, 3.100), (.930, 3.640), (0, 3.675)], cap=(.935, .680, 3.695, 4.9, 1.75),
    lamp=[(.600, 1.740), (1.170, 1.790), (1.230, 2.080), (.660, 2.020)], lamps=((1.050, 1.935, .078), (.790, 1.890, .056), None), top=(3.905, .26, .085),
    glass=[(.830, 2.700), (1.420, 2.590), (1.290, 3.030), (1.060, 3.440), (.830, 3.500)], door=(.130, .690), apron=[(-.2, .98), (.42, .98), (.85, 1.330), (4, 1.330)],
    mouth=[(0, .570), (.600, .570), (.700, 1.315), (0, 1.315)], wide=3.02, high=4.67, display=3.50, door_z=(2.20, 3.12, 3.34), up=.62, wipers=2)
FLAT = Sheet(                                                                          # an upright front, everything in one dark face
    1.20, front=[(.30, .16), (.42, .10), (.62, .03), (.95, 0), (1.30, 0), (1.90, .03), (2.40, .085), (3.0, .175), (3.4, .275), (3.7, .400), (3.95, .575), (4.05, .68)],
    roof=[(-.3, 0), (.30, 0), (.50, .012), (.70, .055), (.95, .17), (1.3, .40)], draw=[(-.3, 1), (.40, 1), (.75, .988), (1.05, .960), (1.4, .905)],
    bow=[(.4, .070), (1.9, .065), (3.9, .070)], corner=[(.4, .22), (1.9, .20), (3.3, .20), (3.9, .24)],
    screen=[(0, 1.980), (1.130, 2.000), (1.110, 2.800), (1.030, 3.330), (0, 3.360)], cap=(1.030, .860, 3.385, 4.4, .80),
    lamp=[(.760, 1.420), (1.200, 1.420), (1.235, 1.730), (.790, 1.730)], lamps=((1.095, 1.580, .078), (.890, 1.570, .054), None), top=(3.590, .24, .080),
    glass=[], door=(.110, .650), apron=[(-.2, 1.02), (.40, 1.02), (.62, 1.250), (4, 1.250)], mouth=[(0, .570), (.600, .570), (.690, 1.235), (0, 1.235)], wide=2.83, high=4.05, seat=.52, display=3.20, wipers=2, deep=.7)
SLOPE = Sheet(                                                                         # a long wedge, the screen lying in it
    3.20, front=[(.28, .34), (.42, .20), (.60, .08), (.90, 0), (1.15, .03), (1.45, .15), (1.80, .36), (2.10, .62), (2.6, 1.10), (3.1, 1.63), (3.45, 2.06), (3.75, 2.60), (3.95, 3.10)],
    roof=[(-.3, 0), (.35, 0), (.80, .025), (1.2, .115), (1.6, .27), (2.1, .55), (2.7, .95)], draw=[(-.3, 1), (.9, 1), (1.6, .985), (2.2, .940), (2.8, .865), (3.4, .76)],
    bow=[(.4, .19), (1.2, .18), (2.0, .15), (3.0, .13), (3.9, .13)], corner=[(.4, .42), (1.2, .40), (2.0, .34), (3.0, .32), (3.9, .34)],
    screen=[(0, 1.950), (.960, 2.020), (.900, 2.600), (.770, 3.230), (0, 3.260)], cap=(.775, .600, 3.280, 4.3, 3.0),
    lamp=[(.560, 1.360), (1.060, 1.470), (1.190, 1.830), (.800, 1.660)], lamps=((.990, 1.660, .064), (.750, 1.500, .044), (.875, 1.590, .042)), top=(3.450, .24, .070),
    glass=[(1.05, 2.120), (2.020, 2.020), (1.720, 2.460), (1.320, 2.860), (1.05, 2.920)], door=(.160, .740), apron=[(-.2, .98), (.42, .98), (1.30, 1.190), (5, 1.190)],
    mouth=[(0, .570), (.540, .570), (.640, 1.180), (0, 1.180)], seat=1.30, display=3.08, deep=2.6)
FAST = Sheet(                                                                          # drawn out to a rounded point, for more than 250 km/h
    5.20, front=[(.24, .60), (.40, .36), (.58, .16), (.78, .04), (.95, 0), (1.10, .04), (1.30, .20), (1.50, .46), (1.75, .84), (2.0, 1.22), (2.3, 1.66), (2.6, 2.09), (2.9, 2.53), (3.2, 3.02), (3.5, 3.62), (3.7, 4.18), (3.89, 4.9)],
    roof=[(-.3, 0), (.45, 0), (.90, .035), (1.3, .125), (1.85, .30), (2.45, .56), (2.95, .84), (3.4, 1.12), (4.0, 1.51), (4.6, 1.90)],
    draw=[(-.3, 1), (1.1, 1), (1.9, .988), (2.7, .945), (3.5, .860), (4.2, .745), (4.9, .590), (5.5, .44)],
    bow=[(.4, .36), (1.0, .38), (1.6, .26), (2.4, .17), (3.5, .13)], corner=[(.4, .44), (1.0, .46), (2.0, .44), (3.0, .40), (3.9, .36)],
    screen=[(0, 2.270), (.800, 2.350), (.780, 2.750), (.640, 3.270), (0, 3.300)], cap=(.640, .500, 3.320, 3.62, 4.3),
    lamp=[(.330, 1.330), (.760, 1.500), (.960, 1.840), (.610, 1.620)], lamps=((.790, 1.690, .052), (.545, 1.480, .036), (.660, 1.590, .040)), top=(3.420, .20, .050),
    glass=[(1.45, 2.260), (2.560, 2.190), (2.260, 2.560), (1.840, 2.840), (1.45, 2.890)], door=(.200, .800), apron=[(-.2, .640), (7, .640)],
    mouth=[(0, .620), (.440, .620), (.500, 1.270), (0, 1.270)], wide=2.95, high=3.89, low=.26, seat=1.75, deep=3.5)
SHEETS = {"cab": REGIONAL, "cab_tall": TALL, "cab_flat": FLAT, "cab_slope": SLOPE, "cab_fast": FAST}


class Size:
    def __init__(self, sheet, wide, high):
        self.k, self.w = wide / sheet.wide, wide / 2
        self.e = (high - 1.35) / (sheet.high - 1.35)

    def z(self, z):
        q = np.asarray(z, float)
        q = np.where(q > 1.35, 1.35 + (q - 1.35) * self.e, q)                     # what is low stays: the coupling and the rail are where they are
        return q if q.ndim else float(q)

    def yz(self, pts):
        return [(y * self.k, self.z(z)) for y, z in pts]

    def xz(self, pts):
        return [(x, self.z(z)) for x, z in pts]


class Nose(Tapered):
    """The car's section carried forward: across by ``half``, its upper part let down to ``roof``."""
    inset, step = .13, .085

    def on(self, S, fold):
        self.sec, self.fold = S, fold
        z = np.linspace(S.P[0, 1], S.P[-1, 1], 1500)
        self._z = z
        self._w = np.interp(z, S.P[:, 1], S.P[:, 0])
        steep = np.abs(np.gradient(self._w, z))
        up = z > S.high * .7
        self._over = float(z[up][np.argmax(steep[up] > .45)]), float(z[up][np.argmax(steep[up] > 2.2)])
        y = np.linspace(0, S.w, 900)
        k = int(np.argmax(S.P[:, 0]))
        self._y, self._top = y, np.interp(y, S.P[k:, 0][::-1], S.P[k:, 1][::-1])
        return self

    def field(self, P):
        x, y, z = np.asarray(P, float).T
        r, h = self._r(x), self._h(x) / self.sec.w
        fold = np.minimum(self.fold, self.low + .55 * (r - self.low))                 # above it the section is pressed down to the roof line
        k = np.where(z > fold, (self.sec.high - fold) / (r - fold), 1.0)
        q = np.where(z > fold, fold + (z - fold) * k, z)
        Y = np.abs(y) / h
        a = (Y - np.interp(q, self._z, self._w)) * h                              # from the side, from above: each where the section runs that way; both in true metres
        e = 2e-3
        ta = (np.interp(q + e, self._z, self._w) - np.interp(q - e, self._z, self._w)) / (2 * e) * k * h
        b = (q - np.interp(Y, self._y, self._top)) / k
        tb = (np.interp(Y + e, self._y, self._top) - np.interp(Y - e, self._y, self._top)) / (2 * e) / (k * h)
        fa, fb = a / np.sqrt(1 + ta * ta), b / np.sqrt(1 + tb * tb)
        t = np.clip((q - self._over[0]) / (self._over[1] - self._over[0]), 0, 1)         # from the one to the other without a step
        t = t * t * (3 - 2 * t)
        s = fa * (1 - t) + fb * t
        f = _round(x - self.nose_at(y, z), s, self._c(z))
        f = _round(f, self._k(z) - x, self.rb)
        return _round(f, self.low - z, self.rl)


def nose(sh: Sheet, c: Size, v, out) -> Nose:
    S = sh.shape(v.wide, v.floor, v.high) if sh.shape else section(v.wide, v.floor, v.high, min(v.low_edge, v.floor - .16), v.decks)
    N = sh.long + out
    zv = lambda t: [(c.z(z), q) for z, q in t]                                                                        # noqa: E731
    P = S.P
    zs = [z for z in np.linspace(sh.low, S.gutter, 9)]
    tuck = [(z, float(np.interp(z, P[:, 1], P[:, 0])) / S.w) for z in zs]
    B = Nose(front=[(c.z(z), N - q) for z, q in sh.front], roof=[(x, v.high - d * c.e) for x, d in sh.roof], half=[(x, S.w * q) for x, q in sh.draw], tuck=tuck, bow=zv(sh.bow), corner=zv(sh.corner),
             back=[(.3, -.05), (4.9, -.05)], low=sh.low, rt=.05, rb=.012, rl=.03, crown=.0, core=.42)
    return B.on(S, c.z(1.9))


@lru_cache(12)
def _made(kind, wide, floor, high, reach, lamps, mask, closed, sign, pivot, half, level, out="no", eyes="mirrors"):
    m = SHELF.get("head", kind)
    v = Values(m, {"wide": wide, "floor": floor, "high": high, "end": "front", "reach": reach, "lamps": lamps, "mask": mask, "cover": closed, "sign": sign, "pivot": pivot, "gear_half": half, "way_out": out, "eyes": eyes}, level)
    with detail(v):
        return _head(SHEETS[kind], v)


def covered(sh, c, v):
    """How far a nose must reach to hold the coupler inside it: its face, its upper and lower corners, the cone that stands before it."""
    X = sh.long + v.reach
    P = np.array([(X - .05, y, z) for y in (-.16, .16) for z in (.72, 1.20)] + [(X + .02, y, z) for y in (-.12, .12) for z in (.88, 1.14)] + [(X + .02, y, 1.28) for y in (-.11, .11)] + [(X + .115, y, z) for y in (-.11, .11) for z in (.98, 1.08)])
    out = v.reach + .06
    while out < v.reach + .6 and nose(sh, c, Facts(v, sh), out).field(P).max() > -.03:
        out += .04
    return out


def head(v):
    pivot = (v.front_x if v.end == "front" else -v.rear_x) - v.length / 2                       # of the bogie nearest to it, from where the car begins
    long = SHEETS[v._module.id].long
    pivot = round(pivot, 2) if -v.gear_half - .3 < pivot < long + 1 else -99.0
    m = _made(v._module.id, v.wide, v.floor, v.high, v.reach, getattr(v, "lamps", "round"), getattr(v, "mask", "slim"), getattr(v, "cover", "open"), v.sign, pivot, v.gear_half, v.level, getattr(v, "way_out", "no"), getattr(v, "eyes", "mirrors"))
    other = {train_lamp("front", c): train_lamp(v.end, c) for c in ("white", "red")}
    if v.end != "front":
        other.update(left="right", right="left")                                     # turned round: its left is the car's right
    return replace(m, parts=[replace(p) for p in m.parts if v.end == "front" or p.name != "DRIVER"], lamps=[replace(q, function=other.get(q.function, q.function)) for q in m.lamps], boxes=list(m.boxes))


def pane(q, name, outline, look="side", band=.045, deep=.85, lift=-.006, rubber=.008, mat="pane"):
    """``Shell.pane`` for an opening that reaches far back over a raked front."""
    cut = lambda o: q.by(look, o, deep)                                                                                   # noqa: E731
    inner = max(M.cross(outline).offset(-band, M.m3.JoinType.Round, 2.0, 24).to_polygons(), key=len)
    q.cut(name, cut(inner), mat, gap=0, lip=False, lift=lift)
    q.cut(name + " EDGE", cut(outline), "frit", gap=rubber, r=.0015, depth=.010, lift=lift)
    q.holes.append(cut(max(M.cross(outline).offset(-band * .6, M.m3.JoinType.Round, 2.0, 24).to_polygons(), key=len))())
    if q.near:
        q.seam(name + " RUBBER", outline, look, out=.0025, w=.0085, mat="rubber", deep=.004 - 2 * lift)


class Facts:
    """What the section wants to know from a head: its values, and what a car's body would say."""
    def __init__(self, v, sheet):
        self.wide, self.floor, self.high, self.decks, self.low_edge = v.wide, v.floor, v.high, "two" if v.high > 4.25 and v.wide > 2.8 and v.floor < 1.2 else "one", sheet.low


def _head(sh, v):
    s, c = Look(v, LIMITS["head"], 0, drop=("DESK", "SEAT")), Size(sh, v.wide, v.high)
    auto = v.reach < .5                                                              # with an automatic coupler the nose reaches round it; buffers want it behind them
    shut = auto and v.cover == "shut"
    out = covered(sh, c, v) if shut else max(0.0, v.reach - .20) if auto else 0.0
    cab = Cab(v.level)
    B = nose(sh, c, Facts(v, sh), out)
    q = cab.shell(B, keep=v.pick(.80, .42, .9))
    seam, frame_ = q.seam, q.frame
    seen = []                                                                        # the windows' outlines, for their trims inside at "Full"

    def seam_(name, outline, look="side", *a, n=110, **k):
        seen.append((name, outline, look))
        return seam(name, outline, look, *a, n=v.pick(int(n * .62), 24, 0), **k) if v.near else None
    q.seam = seam_
    q.frame = lambda *a, n=100, **k: frame_(*a, n=v.pick(int(n * .7), 26, 0), **k) if v.near else None
    s.skin = q.S
    z, w, X = c.z, c.w, sh.long + out
    near = v.pick(9, 4, 3)
    side = lambda pts: cutter(np.array(pts), SIDE, -2, 2)                                                                # noqa: E731
    q.room("CAR", cutter(rect(-1.0, -.5, 0.0, 6, 0), SIDE, -2, 2))
    under = min(v.floor - .16, 1.05)
    if under > sh.low + .1 and not sh.extra:                                                          # behind, the lower edge rises to the car's: the wheels are there
        e = max(.06, v.pivot + v.gear_half + .10) if v.pivot > -90 else .06
        q.room("WHEEL ROOM", side([(-1, 0), (e + .36, 0), (e + .30, sh.low), (e, under), (-1, under)]))
    dark = v.mask != "slim"
    # ---- the front: the screen in its mask, the cap over it with the top lamp
    face = sh.face(v) if sh.face else None
    if face:
        face[0](q, c, v, sh, out)
    else:
        pane(q, "WINDSCREEN", sym(rounded(c.yz(sh.screen), [0, .10, 0, .10, 0], near)), "front", .055, sh.deep + out)
    a, b, z0, z1, back = sh.cap
    deep = back + out
    if sh.top and not face:
        zt, wt, ht = sh.top
        top = rounded(c.yz([(-wt * .80, zt - ht), (wt * .80, zt - ht), (wt, zt + ht), (-wt, zt + ht)]), .045, near) if not sh.round_top else \
            [(wt * math.cos(t), c.z(zt) + wt * math.sin(t)) for t in np.linspace(0, 2 * math.pi, v.pick(41, 21, 11))[:-1]]
        q.cut("TOP LAMP COVER", q.f(top, deep), "clear", gap=.006, r=.003, depth=.018, lift=-.003)
        q.sunk("TOP LAMP", top, "front", .12, "bezel", "bezel", way=(-1, 0, 0 if sh.round_top else -.35), deep=deep, shrink=.80, cut=False)
    if dark and not face:
        cap = sym(rounded([(0, z(z0)), (a * c.k, z(z0)), (b * c.k, z(z1)), (0, z(z1))], [0, .03, 0, 0], near))
        q.cut("FRONT CAP", q.f(cap, deep), "gloss", gap=.006, r=.004, depth=.02)
    mouth = sym(rounded([(y * c.k, h) for y, h in sh.mouth], [0, .10, .12, 0], near)) if sh.mouth and auto and not shut else None
    if mouth is not None:
        q.sunk("COUPLER ROOM", mouth, "front", .50, "dark", "dark", r=.010, gap=.002, way=(-1, 0, 0))
    if not face:
        lamp = rounded(c.yz(sh.lamp), [.05, .07, .09, .05], near)
        q.cut("HEAD LAMP COVER", q.f2(lamp, 1.6), "clear", gap=.007, r=.004, depth=.020, lift=-.002)
        q.sunk("HEAD LAMP", lamp, "pair", .13, "bezel", "bezel", way=(-1, -.30, 0), deep=1.6, shrink=.86, cut=False)
    # ---- the sides
    if sh.glass and not {"SIDE WINDOW", "CORNER PANE"} & {p.name for p in cab.out}:
        g = rounded(c.xz(sh.glass), .085, near)
        q.pane("SIDE WINDOW", g, "side", .035, lift=-.006, rubber=.009)
    if sh.door:
        x0, x1 = sh.door
        zd = max(under + .07, v.floor - .10)
        g0, g1, zt_ = sh.door_z
        glass = rounded([(x0 + .13, z(g0)), (x1 - .13, z(g0)), (x1 - .13, z(g1)), (x0 + .13, z(g1))], .06, near)
        q.pane("DOOR GLASS", glass, "side", .022, lift=-.010, rubber=.009)
        door = rounded([(x0, zd), (x1, zd), (x1, z(zt_)), (x0, z(zt_))], .07, near)
        was, q.S.keep = q.S.keep, 1.0                                                # a frame round a window: made plainer, it came to lie across the glass
        q.cut("CAB DOOR", q.s2(door), "body", gap=.008, r=.004, depth=.025, lift=-.003)
        q.S.keep = was
        q.seam("DOOR SEAL", door, "side", out=-.004, w=.007, deep=.024, n=90)
    if sh.apron:                                                                     # what is dark round the coupling and under the sides
        q.cut("FRONT APRON", side([*[(x, under + .004 if x < .45 and under > sh.low + .1 and len(sh.apron) > 2 else h) for x, h in sh.apron], (6, 0), (-1, 0)]), sh.dark, gap=.008, r=.005, depth=.02)
    q.S.rest("CAB NOSE", "body", r=.003, depth=.02)
    if v.near:
        q.backing(.055, "dark")
    if face:
        face[1](s, q, c, v, sh, mouth)
    else:
        lamps(s, q, c, v, sh)
        if v.near:
            front(s, q, c, v, sh, mouth)
    if v.near:
        sides(s, q, c, v, sh)
    if sh.extra:
        sh.extra(s, q, c, v, sh)
    if sh.city and v.full:                                                           # a cab one can stand in (task 0905h)
        from .saloon import cab as room_
        room_.fill(s, q, c, v, sh, X, seen)
        board(s, q, c, v, sh, bool(face) and face[2])
    else:
        inside(s, q, c, v, sh, X, bool(face) and face[2])
    plough(s, v, sh, X, under)
    if sh.city and v.close:                                                                  # the light lining of the cab, before the dark one that closes the joints
        from ..kit import Part
        cab.out += [Part("CAB LINING", "rail_wall" if not v.full else "room_wall", p.V - p.N * .014, p.T[:, ::-1], -p.N) for p in list(cab.out) if p.name == "JOINT BACK" and len(p.T) > 60]
    s.out += cab.out + cab.fixed
    s.lamps += cab.lamps
    m, zb = sh.long * .62, min(3.55, sh.high - .30)
    s.boxes += [((m, v.wide, z(zb) - sh.low), (m / 2, 0, (z(zb) + sh.low) / 2)), ((m * .8, v.wide * .74, .40 * c.e), (m * .4, 0, v.high - .20 * c.e)), ((X - m, v.wide * .88, z(2.3) - sh.low), ((X + m) / 2, 0, (z(2.3) + sh.low) / 2))]
    return s.ready()


# --------------------------------------------------------------------------------------------- lamps
def round_lamp(s, q, v, name, colour, y, z, r, behind, two=True):
    """One round lamp behind the cover, and what of the train's lights it is."""
    P, _n = front_line(q.S, [(y, z)])
    at = P[0] - [behind, 0, 0]
    side = ".L" if two else ""
    out = bowl("HEAD LAMP", name + side, at, r, .7 * r, 1, colour == "white")
    if colour == "red":
        for p in out:
            p.mat = "lens_red" if p.mat in ("white_lamp", "lens_glass") else p.mat
        out.append(tagged(revolve("HEAD LAMP GLASS", "lens_red", [(0, .010), (r * .7, .007), (r, -.002)], v.pick(28, 14, 8), "x").moved(t=at), name + side, "face"))
    if v.near:
        out.append(revolve("HEAD LAMP RING", "reflector" if v.close else "bezel", [(r + .001, -.03), (r + .001, .003), (r + .006, .008), (r + .011, .003), (r + .013, -.03)], v.pick(28, 14, 8), "x").moved(t=at))
    ls = [Lamp(name + side, "front_position" if colour == "white" else "tail", tuple(float(k) for k in at), (1.0, 0.0, 0.0), 2 * r, 2 * r, function=train_lamp("front", colour))]
    if two:
        out, ls = both_sides(out, ls)
    s.out += out
    s.lamps += ls


def bar_lamp(s, q, v, name, colour, line, r=.011, behind=.045):
    """A line of light behind the cover, along (y, z) points."""
    P, _n = front_line(q.S, line if v.near else line[::max(1, len(line) - 1)])
    P = P - [behind, 0, 0]
    lens = "lens_white" if colour == "white" else "lens_red"
    out = [tagged(tube("HEAD LAMP GLASS", lens, P, r, v.pick(10, 6, 4), spline=v.pick(3, 0, 0)), name + ".L", "face")]
    if v.near:
        out.append(tube("HEAD LAMP CARRIER", "bezel", P - [.012, 0, 0], r + .008, v.pick(8, 6, 4), spline=v.pick(3, 0, 0)))
    e = P[-1] - P[0]
    ls = [Lamp(name + ".L", "front_position" if colour == "white" else "tail", tuple(float(k) for k in P.mean(0)), (1.0, 0.0, 0.0), max(2 * r, abs(float(e[1]))), max(2 * r, abs(float(e[2]))), round=False,
               function=train_lamp("front", colour))]
    out, ls = both_sides(out, ls)
    s.out += out
    s.lamps += ls


def dots(ps, tall, name="DISPLAY TEXT"):
    """Letters as a display shows them: small square points in rows, nine to a letter's height."""
    from ..kit import part
    Q, d = np.concatenate([p.V[p.T] for p in ps]), tall / 9.0
    a, b = Q[:, 1, :2] - Q[:, 0, :2], Q[:, 2, :2] - Q[:, 0, :2]
    k = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    Q, a, b, k = Q[k > 1e-9, 0, :2], a[k > 1e-9], b[k > 1e-9], k[k > 1e-9]
    lo, hi = np.min([p.V.min(0) for p in ps], 0), np.max([p.V.max(0) for p in ps], 0)
    G = np.stack(np.meshgrid(np.arange(lo[0] + d / 2, hi[0], d), np.arange(lo[1] + d / 2, hi[1], d), indexing="ij"), -1).reshape(-1, 2)
    e = G[:, None] - Q[None]
    u, w = (e[..., 0] * b[:, 1] - e[..., 1] * b[:, 0]) / k, (a[:, 0] * e[..., 1] - a[:, 1] * e[..., 0]) / k
    G = G[((u >= 0) & (w >= 0) & (u + w <= 1)).any(1)]
    n, h, z = len(G), .40 * d, hi[2]
    V = np.stack([np.column_stack([G + [i * h, j * h], np.full(n, z)]) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))], 1).reshape(-1, 3)
    T = (np.array([[0, 1, 2], [0, 2, 3]])[None] + 4 * np.arange(n)[:, None, None]).reshape(-1, 3)
    return [part(name, ps[0].mat, V, T, 30)]


def stand(p, where):
    """A turned piece (about y) set upright on a surface: its axis comes to point out of it."""
    return M.laid(p.moved(np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])), where)


def lamps(s, q, c, v, sh):
    white, red, more = sh.lamps
    o = c.yz(sh.lamp)
    if v.lamps == "slim":                                                            # a line of light along the cover's upper edge, a red one along its lower
        a, b = np.array(o[3]), np.array(o[2])
        up = [tuple(a + (b - a) * t + [0.0, -.050]) for t in np.linspace(.12, .86, 6)]
        a, b = np.array(o[0]), np.array(o[1])
        lo = [tuple(a + (b - a) * t + [0.0, .045]) for t in np.linspace(.12, .80, 6)]
        bar_lamp(s, q, v, "head", "white", up)
        bar_lamp(s, q, v, "tail", "red", lo)
    else:
        if white:
            round_lamp(s, q, v, "head", "white", white[0] * c.k, c.z(white[1]), white[2], .055)
        round_lamp(s, q, v, "tail", "red", red[0] * c.k, c.z(red[1]), red[2], .050)
    if more and v.near:                                                              # the second projector: only its glass
        P, _n = front_line(q.S, [(more[0] * c.k, c.z(more[1]))])
        for p in bowl("HEAD LAMP", "", P[0] - [.060, 0, 0], more[2], .7 * more[2], 1, True):
            p.lamp = ""
            s.both(p)
    if sh.top and not sh.round_top or sh.top and v.lamps == "one":
        round_lamp(s, q, v, "top", "white", 0.0, c.z(sh.top[0]), sh.top[1] * .80 if sh.round_top else min(.060, sh.top[2] * .62 * c.e), .050, two=False)


# --------------------------------------------------------------------------------------------- what stands on the front and the sides
def front(s, q, c, v, sh, mouth):
    z, k = c.z, c.k
    zs = min(h for _y, h in sh.screen)
    # ---- wipers: a foot under the pane, two arms, the blade lying low on the glass
    for sgn in ((1,) if sh.wipers == 1 else (1, -1)):
        y0, reach = (-.10, .62) if sh.wipers == 1 else (sgn * .20, .52)
        foot, nf = front_line(q.S, [(y0 * k, z(zs - .005))])
        a, na = front_line(q.S, [((y0 + sgn * reach * t) * k, z(zs + .035 + .34 * t)) for t in (.10, .5, 1.0)])
        b, nb = front_line(q.S, [((y0 + sgn * reach + .10 * sgn * t) * k, z(zs + .34 + .42 * t)) for t in np.linspace(-.72, .85, 9)])
        s.put(stand(M.turned("WIPER BEARING", "blackpaint", [(0, .045), (.020, .042), (.026, .030), (.030, 0), (0, 0)], v.pick(20, 10, 6)), M.against(foot[0], nf[0])))
        for d in (0, .035):
            A = np.array([foot[0] + nf[0] * .035 + [0, 0, d], a[0] + na[0] * .040 + [0, 0, d], a[1] + na[1] * .038 + [0, 0, d * .8], a[2] + na[2] * .030 + [0, 0, d * .5]])
            s.put(tube("WIPER ARM", "blackpaint", A, .0065, v.pick(8, 5, 4), spline=v.pick(4, 0, 0)))
        s.put(bar("WIPER BLADE", "black", b + nb * .014, [(.016, -.006), (.016, .006), (.004, .010), (-.014, .002), (-.014, -.002), (.004, -.010)], nb))
    # ---- joints of the hood over the coupling: two lines up the front, where it opens
    if mouth is not None and v.close:
        zm = max(h for _y, h in sh.mouth)
        lo = max(h for x, h in sh.apron) if sh.apron else zm
        for sgn in (1, -1):
            P, N = front_line(q.S, [(sgn * (.60 - .10 * t) * k, z(lo + .02 + (zs - .11 - lo) * t)) for t in np.linspace(0, 1, 40)])
            s.put(bar("HOOD JOINT", "dark", P + N * .0012, [(0, -.0035), (.0006, 0), (0, .0035)], N))
    if v.way_out == "yes":
        way_out(s, q, c, v, sh)
    # ---- the unit's number beside the middle
    zn = sh.number or (max(h for _x, h in [*sh.apron, *sh.mouth]) + max(zs - .10, 1.45)) / 2
    P, N = front_line(q.S, [(0, z(zn))])
    skin = lambda Q: front_line(q.S, [(y, h) for _x, y, h in Q])                                                       # noqa: E731
    s.put(words.strip("number", .085, .70, P[0], N[0], name="FRONT NUMBER", lift=.002, on=skin, bends=v.pick(8, 4, 1)))


def way_out(s, q, c, v, sh):
    """A door in the middle of the front: a rubber joint round it over pane and paint, hinges, a handle, a rail on each side."""
    a, z0, z1, r = .36, max(h for _x, h in [*sh.apron, *((y, h) for y, h in sh.mouth)]) + .035, max(h for _y, h in sh.screen) - .04, .06
    o = rounded([(-a, c.z(z0)), (a, c.z(z0)), (a, c.z(z1)), (-a, c.z(z1))], r, v.pick(6, 3, 1))
    P, N = q.ring(o, "front", v.pick(150, 60, 20))
    s.put(bar("FRONT DOOR RUBBER", "rubber", P + N * .001, [(-.010, -.011), (.005, -.009), (.007, 0), (.005, .009), (-.010, .011)], N, closed=True))
    zs = min(h for _y, h in sh.screen)
    for h in (z0 + .10, (z0 + zs) / 2 + .05, z1 - .12):
        P, N = front_line(q.S, [(-a - .035, c.z(h))])
        s.put(M.laid(rbox("FRONT DOOR HINGE", "blackpaint", (.075, .11, .022), (0, 0, .010), .006, 1), M.against(P[0], N[0])))
    P, N = front_line(q.S, [(a - .09, c.z(zs) - .10 - .03 * k) for k in range(5)])
    s.put(tube("FRONT DOOR HANDLE", "stainless", P + N * np.array([.0, .028, .032, .028, .0])[:, None], .009, v.pick(8, 5, 3), spline=v.pick(3, 0, 0)))


def sides(s, q, c, v, sh):
    z = c.z
    if sh.door:
        x0, x1 = sh.door
        zd = max(1.02, v.floor - .10)
        for x in (x0 - .055, x1 + .055):                                             # two long rails beside the door
            if x < .02:
                x = .045
            a, b = zd + .06, z(min(2.58, sh.high - .90))
            P, N = side_line(q.S, [(x, a), (x, a), (x, a + .05), (x, (a + b) / 2), (x, b - .05), (x, b), (x, b)])
            off = np.array([-.01, .02, .045, .048, .045, .02, -.01])
            s.both(tube("DOOR RAIL", "stainless", P + N * off[:, None], .0135, v.pick(10, 6, 4), spline=v.pick(3, 0, 0)))
        for h in ((sh.door_z[0] - .17,) if sh.city else (1.46, 1.80)) if v.close else ():                                  # two bowls to hold on to in the door
            P, N = side_line(q.S, [(x1 - .13, z(h))])
            s.both(rbox("DOOR BOWL", "black", (.095, .008, .16), tuple(P[0] - N[0] * .0045), .003, 1), tube("DOOR GRIP", "stainless", [(x1 - .13, P[0][1] - .004, z(h) - .055), (x1 - .13, P[0][1] + .012, z(h) - .03), (x1 - .13, P[0][1] + .012, z(h) + .03), (x1 - .13, P[0][1] - .004, z(h) + .055)], .006, 7, spline=3))
        for h, d in ((zd - .20, .10), (zd - .48, .10)):                              # steps cut under it
            if h > sh.low + .06:
                P, N = side_line(q.S, [((x0 + x1) / 2, h)])
                if sh.city:                                                          # a small tunnel's car leans in down there: the step's back leans with it
                    s.both(M.laid(M.slab("CAB STEP", "dark", rounded([(-.18, -.065), (.18, -.065), (.18, .065), (-.18, .065)], .03, 3), TOP, -.004, .004, .002, seg=1), M.against(P[0], N[0])),
                           rbox("CAB STEP", "stainless", (.34, .06, .012), (float((x0 + x1) / 2), float(P[0][1]) - .004, h - .040), .003, 0))
                    continue
                s.both(rbox("CAB STEP", "dark", (.36, .012, .13), (float((x0 + x1) / 2), float(P[0][1]) - .004, h), .004, 1), rbox("CAB STEP", "stainless", (.34, .05, .012), (float((x0 + x1) / 2), float(P[0][1]) - .012, h - .055), .003, 0))
    if v.close and not sh.extra:                                                     # the camera that looks back along the train
        P, _N = side_line(q.S, [(.05, z(min(3.12, sh.high - .72)))])
        at = P[0]
        s.both(revolve("SIDE CAMERA", "blackpaint", [(0, .045), (.028, .043), (.040, .030), (.044, .006), (.055, .004), (.055, -.02), (0, -.02)], 24, "y").moved(t=at + [.03, 0, 0]),
               revolve("SIDE CAMERA LENS", "gloss", [(0, .051), (.012, .050), (.016, .042)], 14, "y").moved(t=at + [.03, 0, 0]))
    # ---- aerials on the roof
    if sh.city:                                                                               # two small flat ones
        for y in (.16, -.16) if v.near and not sh.round_top else ():
            s.put(revolve("AERIAL", "blackpaint", [(0, .022), (.040, .018), (.052, .004), (.052, -.03), (0, -.03)], v.pick(20, 10, 6), "z").moved(t=(.16, y, v.high - .012)))
    else:
        s.put(revolve("AERIAL", "blackpaint", [(0, .085), (.030, .080), (.055, .060), (.072, .028), (.080, .0), (.080, -.04), (0, -.04)], v.pick(24, 12, 8), "z").moved(t=(.16, 0, v.high - .006)))


def inside(s, q, c, v, sh, X, own=False):
    """What one sees through the screen: light walls, a dark desk with its screens and a hood, a seat, the display, a blind, a lit strip of the ceiling."""
    z, w = c.z, c.w
    if not v.near:
        return
    fl, up = v.floor + sh.up, min(3.42, sh.high - .38)
    up_z = [(min(w - .10, room(q.B, .05, (h - .02, h), .08)), h) for h in np.linspace(fl, z(up), 7)]                    # as wide as the car is there: a round tunnel's is narrow above
    if sh.city:                                                                      # out to the lining, nothing dark to look into beside it
        up_z = [(room(q.B, .05, (h - .02, h), .030), h) for _y, h in up_z]
    s.put(M.slab("CAB WALL", "rail_wall", [*up_z, *[(-y, h) for y, h in up_z[::-1]]], M.FRONT, .02, .05, 0))
    x0 = np.linspace(.02 if not sh.city else -.10, X - .3, 14)
    y0 = [room(q.B, max(x, .02), (fl - .03, fl), .10 if not sh.city else .05) for x in x0]
    e = [(x, y) for x, y in zip(x0, y0) if y > .2]
    s.put(plate("CAB FLOOR", "rail_floor", [*e, *[(x, -y) for x, y in e[::-1]]], TOP, fl - .03, fl))
    e = [x for x in np.linspace(.1, sh.long * .6, 20) if room(q.B, x, (z(up), z(up + .02)), .07) > .5]
    if sh.city and e:                                                                # as wide as the car is at every place: no gap at the walls
        y0 = [(x, room(q.B, x, (z(up), z(up) + .02), .030)) for x in np.linspace(.02, max(e), 12)]
        s.put(plate("CAB CEILING", "rail_wall", [*y0, *[(x, -y) for x, y in y0[::-1]]], TOP, z(up), z(up) + .02))
        s.close(revolve("CAB LAMP", "white_lamp", [(0, -.030), (.080, -.026), (.105, -.008), (.108, 0), (0, 0)], 24, "z").moved(t=(max(e) * .45, 0, z(up))))
    elif e:
        s.box("CAB CEILING", "rail_wall", (.04, max(e)), (-.5, .5), (z(up), z(up + .02)), 0, 0)
    if not (sh.city and v.close):
        s.box("CAB WALL DOOR", "rail_shell", (.048, .066), (-.34, .34), (fl, z(up - .20)), .01, 0)
    zs = min(h for _y, h in sh.screen)
    x1 = float(q.B.nose_at(0, z(zs))) - .10
    wd = min(.98 * c.k, *[room(q.B, a, (b,), .09) for a, b in ((x1, z(zs) - .04), (x1 - .18, z(zs) + .03), (x1 - .5, z(zs)))])
    desk = [(x1 - .95, min(fl + .55, z(zs) - .26)), (x1 - .60, fl), (x1 - .12, fl), (x1, z(zs) - .04), (x1 - .18, z(zs) + .03), (x1 - .45, z(zs) + .015), (x1 - .62, z(zs) - .13), (x1 - .92, z(zs) - .19)]
    if sh.city:
        from . import desk_city
        desk_city.desk(s, v, x1, wd, z(zs) - .02, fl, more=room(q.B, x1 - .42, (z(zs) - .33, z(zs) + .08), .10))
        desk_city.wall(s, v, fl, z(up), up_z[3][0])
        if v.close:
            desk_city.far_wall(s, -.10, v.floor, min(z(up), v.high - .45), up_z[3][0] - .02, "rail_wood" if sh.round_top else "rail_wall")
    else:
        s.put(M.slab("DESK", "interior", desk, SIDE, -wd, wd, v.pick(.015, 0, 0), seg=1))
    if v.close and not sh.city:
        for y in (-.52, -.18, .18, .52) if wd > .70 else (-.32, 0, .32):
            s.put(rbox("DESK SCREEN", "gloss", (.025, .27, .19), (x1 - .50, y, z(zs) + .035), .008, 1))
        s.box("DESK LEVER", "tap_red", (x1 - .80, x1 - .76), (.30, .33), (z(zs) - .18, z(zs) - .06), .008, 1)
    x = sh.seat
    s.put(*[p.moved(t=(x - .25, 0, fl + .14)) for p in I.seat(v, .50, "seat", 1.25, fine=True)])
    if v.close:
        s.put(revolve("SEAT POST", "black", [(0, 0), (.16, 0), (.15, .03), (.05, .05), (.05, .52), (0, .52)], 14, "z").moved(t=(x, 0, fl)))
        s.put(*[p.moved(t=(x - .23, 0, fl + .14), name="DRIVER") for p in I.person(3, True)])
    board(s, q, c, v, sh, own)


def board(s, q, c, v, sh, own=False):
    """The destination display behind the screen."""
    z = c.z
    if sh.display and not own:
        h, wb, hb, tall = z(sh.display), sh.board[0] * c.k, sh.board[1], sh.board[2]
        x, ym = float(q.B.nose_at(.45, h)) - .085, sh.aside * c.k
        while x > .3 and q.B.field(np.array([(x, y, h + a) for y in (ym - wb, ym + wb) for a in (-hb, hb)])).max() > -.045:          # its corners stay behind the pane
            x -= .01
        s.box("DISPLAY", "gloss", (x - .05, x), (ym - wb, ym + wb), (h - hb, h + hb), .01, 0)
        if (v.close or sh.city and v.near) and SIGNS[v.sign][1]:
            text = SIGNS[v.sign][1]
            w = [M.letters(text, tall, "white", weight=.15)]
            tall *= min(1.0, (2 * wb - .06) / (max(p.V[:, 0].max() for p in w[0]) - min(p.V[:, 0].min() for p in w[0])))
            ps = M.letters(text, tall, "lens_amber", weight=.15, name="DISPLAY TEXT")
            m = (min(p.V[:, 0].min() for p in ps) + max(p.V[:, 0].max() for p in ps)) / 2
            ps = dots(ps, tall) if sh.city and v.close else ps
            R = np.stack([np.array([0, 1., 0]), np.array([0, 0, 1.]), np.array([1., 0, 0])], 1)
            ps = [tagged(p.moved(R, (x + .001, ym - m, h - tall / 2)), "sign_letters", "face") for p in ps]
            s.put(*ps)
            s.lamps.append(lamp_over("sign_letters", "train_sign", ps, (1, 0, 0)))


def room(B, x, zs, off):
    """Half the width free inside the skin at x, over these heights."""
    y = np.linspace(0, B.wide * 1.05, 160)
    return min(float(y[B.field(np.stack([np.full(160, x), y, np.full(160, h)], 1)) < -off].max(initial=0)) for h in zs)


def plough(s, v, sh, X, under):
    """Below the apron: a bent plate that clears the rails, on two arms; the dark floor of the nose."""
    low = [(x, room(s.skin.body, x, (sh.low + .06,), .03)) for x in np.linspace(X * .5, X - .25, 7)]
    low = [q for q in low if q[1] > .2]
    s.put(plate("NOSE FLOOR", "dark", [(.40, -v.wide * .44), *[(x, -y) for x, y in low], *[(x, y) for x, y in low[::-1]], (.40, v.wide * .44)], TOP, sh.low + .06, sh.low + .07))
    if not v.near or not sh.guard:
        return
    a = np.linspace(-1, 1, v.pick(17, 9, 3))
    B = s.skin.body
    y = a * v.wide * .40
    x = np.minimum(X - .42 - .42 * np.abs(a) ** 2.2, B.nose_at(y, np.full(len(a), sh.low + .06)) - .16 - .25 * np.abs(a) ** 3)
    rows = [np.stack([x + d, y, np.full(len(a), h)], 1) for h, d in ((sh.low + .03, -.06), (.30, -.02), (.17, .035), (.155, .03), (.29, -.04), (sh.low + .03, -.08))]
    s.put(M.loft("RAIL GUARD", sh.dark, np.stack(rows, 1).tolist()))
    for y in (.62, -.62):
        s.put(rbox("RAIL GUARD ARM", "chassis", (.05, .06, .28), (float(np.interp(y, B.wide * .4 * a, x)) - .10, y, .34), .005, 0))


SIGNS = {"regio": ("Regio 905", "REGIO 905"), "city": ("Intercity 905", "INTERCITY 905"), "night": ("Night 905", "NIGHT 905"), "special": ("Special", "SPECIAL"), "line": ("Line 5", "5 CENTRAL STATION"), "ring": ("Ring line", "9 RING"), "school": ("Not in service", "NOT IN SERVICE"), "off": ("Dark", "")}
CHOICES = (Field("lamps", "Its lamps", (Option("round", "Round lamps"), Option("slim", "Lines of light"))), Field("mask", "Round the screen", (Option("cap", "A dark cap up to the roof"), Option("slim", "Only the screen dark"))),
           Field("cover", "Round the coupling", (Option("open", "Open, ready to couple"), Option("shut", "Closed by a cover"))),
           Field("sign", "Sign over the screen", tuple(Option(k, SIGNS[k][0]) for k in ("regio", "city", "night", "special", "off"))))


def one(id_, label, mass, weight=3, kinds=("rail_coach",), **kw):
    return Head(id_, label, head, version=2, weight=weight, kinds=kinds, long=lambda v, L=SHEETS[id_].long: L, mass=mass, asks=("wide", "floor", "high", "end", "reach", "front_x", "rear_x", "length", "gear_half"), says=("number",), fields=CHOICES, close=True, **kw)


MODULES = (
    one("cab", "Cab, regional train", 1.4, 5), one("cab_tall", "Cab, half a floor up", 1.8, 2), one("cab_flat", "Cab, flat front", 1.0, 1, ("rail_coach", "rail_metro")),
    one("cab_slope", "Cab, sloping front", 1.9, 3), one("cab_fast", "Nose for high speed", 2.6, 2),
)
