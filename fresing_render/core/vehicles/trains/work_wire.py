"""The car that looks after the overhead line (task 0907b): a railcar with a cab at both ends, windows and a wide door on the side; on its roof a platform that rises and swings aside, a crane
with a basket, and a bow that measures the wire. x = 0 the body's middle, z from the rail.

What moves: ``lift`` (the platform's column), on it ``platform`` (swings aside), on that ``rails`` (the railing comes up) · ``mast`` (turns), on it ``arm``, on that ``fore``, on that ``basket``
(stays level) · ``pan_low``, on it ``pan_up``, on that ``pan_head``. How: ``core/track_work.py``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M, words
from ... import track_work as W
from ..kit import FRONT, SIDE, TOP, cross, prism, rbox, rect, rounded, solid, tube
from ..train_frame import Body, Field, Option
from ._kit import sized
from ._look import LIMITS, drawn
from ._works import RAIL_MAT, Works
from .cab_works import ROOF_MAT, ROOFS, roof_sheet, section
from .work_tamper import COLOUR, COLOURS, hatch

UP = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
BANDS = {"dark": "ink", "white": "white", "red": "tap_red"}


@drawn
def wire(v):
    s = Works(v, LIMITS["body"], 1, drop=("BOLT", "GREASE", "STICKER", "HOSE END", "PIN HEAD"))
    L, w, f = v.length / 2, v.wide / 2, v.floor
    h = v.high                                                         # the house's roof; what stands on it is higher
    now, unit = W.WIRE.pose(v.pose), COLOUR[v.units]
    s.boxes.append(((2 * L, 2 * w, h - f + .1), (0, 0, (h + f) / 2)))
    house(s, v, L, w, f, h)
    under(s, v, L, w, f)
    if v.platform == "yes":
        platform(s, v, 1.35, w, h, unit, now)
    if v.crane == "yes":
        crane(s, v, -L + 1.20, h, unit, now)
    if v.bow == "yes":
        bow(s, v, L - .85, h, now)
    return s.ready()


def house(s, v, L, w, f, h):
    belt = f + .92
    r = v.pick(5, 2, 1)
    pane = lambda a, b, lo=belt: rounded([(a, lo), (b, lo), (b, h - .52), (a, h - .52)], .055, r)                    # noqa: E731
    d0, d1 = -.75, .75                                                 # the workshop's door: two leaves
    n = max(1, int((L - d1 - .45) / 1.45))
    panes = [pane(d1 + .40 + 1.45 * k, d1 + 1.60 + 1.45 * k) for k in range(n)] + [pane(d0 - 1.60 - 1.45 * k, d0 - .40 - 1.45 * k) for k in range(max(1, n - 1))]
    leaf = [pane(d0 + .12, -.10, f + .95), pane(.10, d1 - .12, f + .95)]
    s.shell("BODY SHELL", section(2 * w, f, h, n=v.pick(4, 2, 1)), -L, L, holes=[(0, o) for o in panes + leaf], lines=[((x, 0), (x, h - .42)) for x in (-L * .62, L * .62)])
    for o in panes:
        s.glass("BODY", o, w)
    for o in leaf:
        s.glass("DOOR", o, w)
    roof_sheet(s, 2 * w, f, h, -L, L, ROOF_MAT[v.roof])
    if v.band != "none":
        no = [cross(np.asarray(M.grown(o, .03))) for o in [*panes, rect(d0 - .02, f - 1, d1 + .02, h, 0)]]
        for z0, z1 in ((f + .30, f + .52),) if v.band != "dark" else ((f + .62, f + .69), (f + .73, f + .80)):
            c = cross(rect(-L + .02, z0, L - .02, z1, 0))
            for q in no:
                c = c - q
            for a, b in ((w, w + .0012 if v.near else w + .003), (-w - (.0012 if v.near else .003), -w)):
                s.put(solid("BODY BAND", BANDS[v.band], prism(c, SIDE, a, b), 30))
    if not v.near:
        s.box("BODY DOOR", "body", (d0, d1), (w, w + .004), (f + .02, h - .42), 0, 0, both=True)
        return
    # ---- the door: rubber round both leaves, handles, grips and a ladder below
    for a, b in ((d0, -.006), (.006, d1)):
        o = rect(a, f - .10, b, h - .44, .03, 3)
        s.both(M.slab("DOOR JOINT", "seal", M.grown(o, .010), SIDE, w - .001, w + .004, 0, holes=[M.grown(o, -.004)]))
    s.both(*[tube("DOOR HANDLE", "zinc", [(x, w, f + .80), (x, w + .05, f + .80), (x, w + .05, f + 1.0), (x, w, f + 1.0)], .010, 7, spline=2) for x in (-.09, .09)], tube("DOOR RAIL", "body", [(d0 - .75, w + .012, h - .425), (d1 + .75, w + .012, h - .425)], .018, 8))
    for k in (1, -1):
        s.ladder(0, w - .02, .40, f - .12, k=k, wide=.80, step=.27)
        for u in (d0 - .14, d1 + .14):
            s.bar("GRAB RAIL", RAIL_MAT, [(u, k * (w - .01), f + .05), (u, k * (w + .06), f + .09), (u, k * (w + .06), f + 1.42), (u, k * (w - .01), f + 1.46)], .015, spline=2)
        s.put(words.strip("number", .13, 1.3, (k * L * .55, k * (w + .0018), f + .14), (0, k, 0), name="SIDE NUMBER", lift=.002))
        s.logo.append((k, -k * L * .52, f + .40, 1.0, .42, w + .002))
    s.louvre(-L + .15, -L + 1.05, f - .02, f + .50, w, pitch=.05)
    hatch(s, v, L - 1.05, L - .25, f - .04, f + .50, w)
    s.sign("warn", .13, d1 + .32, f + .20, w)
    # ---- inside: floor, a bench with vices along the far wall, shelves, two seats
    s.box("BODY FLOOR", "castiron", (-L + .01, L - .01), (-w + .06, w - .06), (f - .05, f), 0, 0)
    for x in (-L + .10, L - .10):
        c = cross(section(2 * w, f, h, n=1)).offset(-.06, M.m3.JoinType.Miter, 2.0)
        s.put(solid("WALL ACROSS", "panel_grey", prism(c, FRONT, x - .015, x + .015), 30))
    s.box("WORK BENCH", "interior", (.9, L - .4), (-w + .08, -w + .65), (f + .80, f + .85), .005, 1)
    s.box("WORK BENCH", "panel_grey", (.95, L - .45), (-w + .08, -w + .60), (f, f + .80), 0, 0)
    for z in (.35, .80, 1.25):
        s.box("SHELF", "galv", (-L + .4, -.95), (-w + .08, -w + .50), (f + z, f + z + .02), 0, 0)
    g = np.random.default_rng(5)
    for z in (.37, .82):
        for x in np.arange(-L + .55, -1.05, .34):
            q = g.uniform(.14, .30)
            s.box("SHELF BOX", ("tap_red", "bogiegrey", "tap_yellow", "plastic")[int(g.integers(4))], (x, x + .27), (-w + .10, -w + .42), (f + z, f + z + q), .006, 1)
    s.seat(L - .9, .45, f), s.seat(-L + .9, .45, f, -1)


def under(s, v, L, w, f):
    """The frame and what hangs below the floor: engine, tank, boxes."""
    s.slab("MAIN BEAM", "chassis", rect(-L, .98, L, f - .05, 0), SIDE, .86, 1.0, 0, both=True)
    a, b = v.rear_x + 1.80, v.front_x - 1.80
    if not v.near:
        s.box("UNDER BOX", "chassis", (a, b), (-1.15, 1.15), (.42, .98), 0, 0)
        return
    for x in np.arange(-L + .4, L, 1.3):
        s.box("CROSS BEAM", "chassis", (x - .04, x + .04), (-1.2, 1.2), (1.02, f - .05), 0, 0)
    m = (a + b) / 2
    s.put(M.slab("FUEL TANK", "chassis", rounded([(-1.12, .52), (-.98, .40), (.98, .40), (1.12, .52), (1.12, .96), (-1.12, .96)], .06, v.pick(4, 2, 1)), FRONT, a, m - .62, v.pick(.012, 0, 0)))
    for x in (a + .3, m - .92):
        s.bar("TANK STRAP", "zinc", [(x, -1.13, .96), (x, -1.13, .51), (x, -.98, .392), (x, .98, .392), (x, 1.13, .51), (x, 1.13, .96)], .012)
    s.both(tube("TANK CAP", "tap_red", [(a + .7, 1.11, .84), (a + .7, 1.18, .87)], .05, v.pick(16, 8, 5)))
    s.box("BATTERY BOX", "bogiegrey", (m + .62, b), (.42, 1.13), (.44, .96), .012, 2, both=True)
    s.slab("BATTERY DOOR", "bogiegrey", rect(m + .66, .48, b - .04, .92, .015, 2), SIDE, 1.128, 1.140, .004, both=True)
    s.box("ENGINE", "castiron", (m + .62, b - .1), (-.38, .38), (.42, .96), .03, 1)


def platform(s, v, x, w, h, unit, now):
    """A floor of 5.2 x 1.7 m on a column that rises; it swings aside over the next track. The railing comes up in its posts."""
    G = W.WIRE
    z, n, r = h + .16, v.pick(26, 14, 7), v.pick(.006, 0, 0)
    a, b, y = 2.75, 2.45, .86
    s.box("LIFT FRAME", "bogiegrey", (x - .62, x + .62), (-.55, .55), (h - .06, h + .035), .01, 1)
    s.both(rbox("PLATFORM REST", "bogiegrey", (.10, .10, .12), (x + a - .3, .62, h - .01), .006, 1), rbox("PLATFORM REST", "bogiegrey", (.10, .10, .12), (x - b + .3, .62, h - .01), .006, 1))
    with s.move("lift", (x, 0, h), "slide", (0, 0, G.lift), now["platform"]):
        for q, d in ((-.26, .10), (.26, .10)) if v.near else ((0, .14),):   # its two posts, long enough to stay in the car
            s.put(tube("LIFT POST", "chrome", [(x + q, 0, h - G.lift - .10), (x + q, 0, z - .02)], d, n))
        s.put(tube("TURN RING", "bogiegrey", [(x, 0, z - .06), (x, 0, z - .005)], .42, n))
        with s.move("platform", (x, 0, z), "z", G.aside, now["aside"]):
            s.slab("PLATFORM", unit, rect(x - b, -y, x + a, y, 0), TOP, z, z + .06, 0)
            if v.near:
                s.grating(x - b + .02, x + a - .02, -y + .02, y - .02, z + .085, edge="bogiegrey")
                s.box("PLATFORM EDGE", unit, (x - b - .012, x + a + .012), (y - .010, y + .012), (z - .02, z + .16), 0, 0, both=True)
                for q in (x - b, x + a):
                    s.box("PLATFORM EDGE", unit, (q - .012, q + .012), (-y, y), (z - .02, z + .16), 0, 0)
                s.box("TOOL BOX", "tap_red", (x - b + .15, x - b + .75), (-.30, .30), (z + .09, z + .36), .02, 2)
            P = [(x - b, y), (x + a, y), (x + a, -y), (x - b, -y), (x - b, y)]
            for p, q in zip(P[:-1], P[1:]):                            # the sleeves the posts slide in
                L_ = np.hypot(q[0] - p[0], q[1] - p[1])
                m = max(1, round(L_ / 1.3))
                s.put([tube("RAIL SLEEVE", unit, [(*(np.array(p) + (np.array(q) - p) * k / m), z), (*(np.array(p) + (np.array(q) - p) * k / m), z + .50)], .024, v.pick(9, 6, 4)) for k in range(m)] if v.near else [])
            up = .52
            with s.move("rails", (x, 0, z), "slide", (0, 0, up), now["platform"]):
                s.rails([(*p, z + .02) for p in P], high=.55, mid=(.45,), mat=RAIL_MAT, posts=1.3, r=.017, kick=0)


def crane(s, v, x, h, unit, now):
    """A turning post; two arms that fold over each other along the roof, at their end a basket for two."""
    G = W.WIRE
    n, r = v.pick(26, 14, 7), v.pick(.008, 0, 0)
    z = h + .30
    long1, long2 = 2.9, 2.35                                            # (the forearm lies back over the arm)
    s.box("MAST FOOT", "bogiegrey", (x - .42, x + .42), (-.42, .42), (h - .08, h + .05), .02, 1)
    with s.move("mast", (x, 0, h), "z", G.mast, now["mast"]):
        s.put(tube("MAST", unit, [(x, 0, h + .03), (x, 0, h + .16)], .30, n), M.slab("MAST CHEEK", unit, rounded([(x - .22, h + .10), (x + .20, h + .10), (x + .10, z + .10), (x - .12, z + .10)], .05, 3), SIDE, .13, .17, r), M.slab("MAST CHEEK", unit, rounded([(x - .22, h + .10), (x + .20, h + .10), (x + .10, z + .10), (x - .12, z + .10)], .05, 3), SIDE, -.17, -.13, r))
        with s.move("arm", (x, 0, z), "y", G.arm, now["arm"]):
            s.put(tube("ARM PIN", "steel", [(x, -.20, z), (x, .20, z)], .045, n))
            s.slab("ARM", unit, rounded([(x - .10, z - .09), (x + long1 + .06, z - .07), (x + long1 + .06, z + .08), (x - .10, z + .10)], .05, v.pick(4, 2, 1)), SIDE, -.10, .10, r)
            s.put(tube("ELBOW PIN", "steel", [(x + long1, -.14, z), (x + long1, .32, z)], .04, n))
            if v.near:
                s.put(M.ram("ARM RAM", (x + .55, -.16, z), (x + 1.75, -.16, z), .045, .5), tube("ARM PIPE", "zinc", [(x + .2, .112, z + .03), (x + long1 - .2, .112, z + .03)], .012, 6))
                s.striped(rect(x + long1 - .75, z - .05, x + long1 - .25, z + .06, 0), SIDE, -.1005, .07)
            with s.move("fore", (x + long1, 0, z), "y", G.fore, now["fore"]):
                xe = x + long1 - long2
                s.slab("FOREARM", unit, rounded([(xe - .06, z - .06), (x + long1 + .08, z - .08), (x + long1 + .08, z + .08), (xe - .06, z + .06)], .04, v.pick(4, 2, 1)), SIDE, .14, .29, r)
                if v.near:
                    s.put(M.ram("ARM RAM", (x + long1 - .35, .34, z), (x + long1 - 1.35, .34, z), .038, .4))
                with s.move("basket", (xe, 0, z), "y", 360.0, now["basket"]):
                    basket(s, v, xe, z, unit, n)


def basket(s, v, x, z, unit, n):
    """A basket of tubes: beside the forearm, its floor low when folded so that it clears the roof."""
    y0, y1, a = .34, 1.12, .55
    zf, high = z - .10, .54
    s.put(tube("BASKET PIN", "steel", [(x, .10, z), (x, y0 + .02, z)], .035, n))
    s.box("BASKET FLOOR", unit, (x - a, x + a), (y0, y1), (zf - .03, zf), .005, 1)
    P = [(x - a, y0, zf), (x + a, y0, zf), (x + a, y1, zf), (x - a, y1, zf), (x - a, y0, zf)]
    s.rails(P, high=high, mid=(.5,), mat=unit, posts=.55, r=.016, kick=.14)
    if v.near:
        s.put(rbox("BASKET BOX", "blackpaint", (.20, .12, .16), (x + a - .15, y0 + .09, zf + high - .07), .01, 1), [tube("DESK LEVER", "tap_red", [(x + a - .20 + .05 * i, y0 + .09, zf + high), (x + a - .20 + .05 * i, y0 + .09, zf + high + .05)], .007, 6) for i in range(3)])


def bow(s, v, x, h, now):
    """The measuring bow: a frame on four porcelain posts, two arms, on top a light strip that feels the wire."""
    n = v.pick(18, 10, 5)
    z = h + .24
    l1, l2 = .95, 1.05
    a = 48.0 * W.WIRE.pan
    for dx in (-.45, .45):
        for y in (-.42, .42):
            rings = [(0, 0), (.045, 0)] + [q for i in range(4) for q in ((.045, .02 + .035 * i), (.075, .032 + .035 * i), (.045, .045 + .035 * i))] + [(.045, .17), (0, .17)]
            s.put(M.turned("INSULATOR", "porcelain", rings[::-1], n).moved(UP, (x + dx - .25, y, h - .01)))
        s.put(tube("BOW FRAME", "tap_red", [(x + dx - .25, -.46, z - .03), (x + dx - .25, .46, z - .03)], .025, n))
    s.both(tube("BOW FRAME", "tap_red", [(x - .72, .42, z - .03), (x + .22, .42, z - .03)], .025, n))
    x0 = x + .12
    with s.move("pan_low", (x0, 0, z), "y", -a, now["pan"]):
        s.put(tube("BOW SHAFT", "tap_red", [(x0, -.42, z), (x0, .42, z)], .032, n))
        s.both(tube("BOW ARM", "tap_red", [(x0, .30, z), (x0 - l1, .14, z)], .024, n))
        x1 = x0 - l1
        with s.move("pan_up", (x1, 0, z), "y", 2 * a, now["pan"]):
            s.put(tube("BOW SHAFT", "tap_red", [(x1, -.16, z), (x1, .16, z)], .026, n))
            s.both(tube("BOW ARM", "tap_red", [(x1, .13, z + .01), (x1 + l2, .30, z + .04)], .018, n))
            x2 = x1 + l2
            with s.move("pan_head", (x2, 0, z + .04), "y", -a, now["pan"]):
                for d in (-.14, .14):
                    line = [(-.98, z + .02), (-.86, z + .10), (-.60, z + .13), (.60, z + .13), (.86, z + .10), (.98, z + .02)]
                    s.put(tube("BOW STRIP", "copper", [(x2 + d, y, q) for y, q in line], .016, n))
                s.both(tube("BOW HEAD", "tap_red", [(x2 - .14, .45, z + .115), (x2, .40, z + .04), (x2 + .14, .45, z + .115)], .012, n))
                s.put(tube("BOW HEAD", "tap_red", [(x2, -.42, z + .04), (x2, .42, z + .04)], .016, n))


FIELDS = (
    Field("pose", "Its tools", (Option("travel", "Folded on the roof", 5), Option("work", "Up at the wire", 1)), True), Field("platform", "Platform on the roof", (Option("yes", "Yes", 5), Option("no", "No", 1)), True), Field("crane", "Crane with a basket", (Option("yes", "Yes", 3), Option("no", "No", 3)), True),
    Field("bow", "Bow that measures the wire", (Option("yes", "Yes", 3), Option("no", "No", 3)), True), Field("units", "Colour of platform and crane", tuple(Option(*o) for o in COLOURS), False),
    Field("band", "Band along the side", (Option("dark", "Two dark ones", 3), Option("white", "White", 3), Option("red", "Red", 2), Option("none", "None", 2)), True), Field("roof", "Roof colour", tuple(Option(*q) for q in ROOFS), False))
MOVING = {"lift": "Platform, up", "platform": "Platform, aside", "rails": "Platform's railing", "mast": "Crane, turning", "arm": "Crane's arm", "fore": "Crane's forearm", "basket": "Basket, level",
          "pan_low": "Measuring bow, lower arm", "pan_up": "Measuring bow, upper arm", "pan_head": "Measuring bow, strip"}
ASKS = ("length", "wide", "floor", "high", "front_x", "rear_x")
MODULES = (
    Body("wire_car", "Overhead-line car", wire, version=1, weight=3, kinds=("rail_work",), length=(15.0, 25.0, .1, 18.4), over=3.7, says=("number", "mark"), mass=lambda v: 1.5 * v.length, moving=MOVING, zone=1,
         above=lambda v: 5.4 if v.pose == "work" else .80 if v.crane == "yes" or v.platform == "yes" else .45, usual={"gear": "works", "head": "crew", "tail": "crew", "head_entry": "none", "tail_entry": "none", "body_across": 2.90, "body_bed": 1.24, "body_top": 3.46}, waist=lambda v: v.bed + .76,
         **{**sized(ASKS, across=(2.6, 3.1), bed=(1.15, 1.4), top=(3.3, 3.9), fields=FIELDS), "close": True}),
)
