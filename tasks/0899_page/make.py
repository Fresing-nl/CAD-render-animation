"""The page of 0899a: every lift down and up with a vehicle on it, close views, grey ones, all options, the garage things.

    ~/venv/bin/python tasks/0899_page/make.py shots <name> …      # pictures into a/img (no name = all; several of these at once: 3 on 4 cores)
    ~/venv/bin/python tasks/0899_page/make.py names | page
"""
from __future__ import annotations

import html
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from tools import lift_sheet as LS  # noqa: E402

OUT = os.path.join(ROOT, "tasks", "0899_page", "a")
BIG, SMALL = (960, 600, 22), (560, 380, 16)


# ------------------------------------------------------------------------------------------------- plain stand-ins: the app has no car, motorcycle or quad yet
def _wheel(b, K, x, y, r, w, spokes=False):
    s = 1 if y >= 0 else -1
    b.turn("TYRE", "tyre", [(r * .64, -w / 2), (r * .92, -w / 2), (r, -w * .36), (r, w * .36), (r * .92, w / 2), (r * .64, w / 2)], (x, y, r), (0, 1, 0), 40, closed=True)
    b.turn("RIM", "alu", [(0, w * .30), (r * .2, w * .32), (r * .56, w * .18), (r * .62, w * .44), (r * .66, w * .44), (r * .66, -w * .4), (0, -w * .4)], (x, y, r), (0, s, 0), 32)


def car(st, x=0.0, z=0.0, y=0.0, colour="RAL 3003", drop=0.0):
    """A plain small car, 4.10 x 1.76 x 1.46 m, wheelbase 2.55; ``x`` = its middle, ``drop`` = how far its wheels hang."""
    from fresing_render.core.lifts import _kit as K
    b, r, wb = K.Bench("close"), .315, 2.55
    ax = (wb / 2 + .02, -wb / 2 + .02)

    def arch(cx, back):
        a = [math.radians(t) for t in range(0, 181, 15)]
        return [(cx - (.385 * math.cos(t)) * back, max(.20, r + .385 * math.sin(t))) for t in a]
    low = [(-2.02, .24), *arch(ax[1], 1), *arch(ax[0], 1), (1.98, .24), (2.05, .42), (2.02, .66), (1.75, .80), (1.05, .93), (-1.75, .95), (-2.0, .86), (-2.06, .55)]
    b.plate("BODY", "paint", K.rounded(low, [0] * 28 + [.05, .08, .10, .10, .10, .06, .08, .08], 3)[:], K.SIDE, -.87, .87, .05)
    b.box("FLOOR PAN", "dark", -1.7, 1.7, -.62, .62, .20, .34, .02)
    top = [(1.08, .90), (.42, 1.42), (-1.20, 1.45), (-1.82, .92)]
    b.plate("CABIN", "paint", K.rounded(top, [.02, .16, .14, .05], 5), K.SIDE, -.66, .66, .04)
    glass = [(.92, .95), (.36, 1.37), (-1.14, 1.39), (-1.62, .96)]
    b.plate("SIDE GLASS", "screen", K.rounded(glass, [.02, .12, .10, .04], 4), K.SIDE, -.668, .668, .004)
    for t in (-.02, -.05):
        b.box("DOOR POST", "paint", -.36 + t, -.30 + t, -.672, .672, .93, 1.40, .002)
    b.plate("WINDSCREEN", "screen", [(1.10, .915), (.44, 1.41), (.43, 1.40), (1.09, .905)], K.SIDE, -.58, .58, 0)
    for s in (1, -1):
        b.box("LAMP", "glass", 1.88, 2.035, s * .50, s * .82, .60, .72, .02)
        b.box("REAR LAMP", "red", -2.04, -1.96, s * .60, s * .84, .66, .82, .015)
        b.box("MIRROR", "paint", .62, .74, s * .86, s * 1.0, .92, 1.03, .03)
        for x0 in (.70, -.32, -1.02):
            b.box("DOOR GAP", "black", x0, x0 + .008, s * .868, s * .8712, .30, .90, 0)
        b.box("SILL", "black", -.86, .86, s * .80, s * .872, .19, .26, .01)
    n = len(b.parts)
    for a in ax:
        for s in (1, -1):
            _wheel(b, K, a, s * .755, r, .20)
    for p in b.parts[n:]:
        p.V[:, 2] -= drop
    st.mesh("car", b.parts, lambda k: LS.material(k, colour, "new", st.grey), K.at(x, y, z))
    return .19


def motorcycle(st, x=0.0, z=0.0, colour="RAL 5002"):
    from fresing_render.core.lifts import _kit as K
    b, r = K.Bench("close"), .31
    f, e = .72, -.72
    for c in (f, e):
        b.turn("TYRE", "tyre", [(r * .80, -.05), (r * .95, -.05), (r, -.02), (r, .02), (r * .95, .05), (r * .80, .05)], (c, 0, r), (0, 1, 0), 44, closed=True)
        b.turn("RIM", "alu", [(r * .74, -.045), (r * .81, -.045), (r * .81, .045), (r * .74, .045)], (c, 0, r), (0, 1, 0), 40, closed=True)
        for k in range(5):
            b.turned(K.at(c, 0, r, K.ry(2 * math.pi * k / 5)), lambda: b.box("SPOKE", "alu", .02, r * .76, -.018, .018, -.016, .016, .004))
        b.turn("BRAKE DISC", "steel", [(.07, -.003), (.13, -.003), (.13, .003), (.07, .003)], (c, .065, r), (0, 1, 0), 28, closed=True)
    for s in (1, -1):
        b.rod("FORK", "chrome", (f, s * .085, r), (f - .27, s * .085, .88), .022)
        b.box("SWING ARM", "dark", e - .04, -.20, s * .075, s * .105, r - .03, r + .05, .008)
        b.rod("HANDLEBAR", "black", (f - .30, s * .04, .98), (f - .40, s * .36, 1.0), .014)
        b.rod("FOOT PEG", "dark", (-.22, s * .10, .34), (-.22, s * .24, .34), .012)
    b.box("ENGINE", "grey", -.22, .28, -.14, .14, .20, .56, .03)
    for i in range(6):
        b.box("COOLING FIN", "alu", -.02, .22, -.12, .12, .56 + i * .025, .572 + i * .025, .002)
    b.plate("TANK", "paint", K.rounded([(.40, .72), (.36, .90), (.10, .93), (-.12, .80), (-.10, .70)], [.05, .06, .10, .06, .02], 5), K.SIDE, -.13, .13, .035)
    b.plate("SEAT", "black", K.rounded([(-.08, .72), (-.06, .82), (-.40, .80), (-.80, .90), (-.82, .84), (-.45, .72)], [.02, .04, .10, .03, .02, .06], 4), K.SIDE, -.11, .11, .03)
    b.rod("LAMP", "paint", (f - .22, 0, .84), (f - .08, 0, .83), .085)
    b.rod("LAMP GLASS", "glass", (f - .08, 0, .83), (f - .07, 0, .83), .078)
    b.tube("EXHAUST", "chrome", [(.24, -.10, .45), (.32, -.13, .28), (.10, -.15, .20), (-.40, -.16, .24), (-.82, -.17, .34)], .030, spline=6)
    b.plate("REAR GUARD", "paint", [(e + .30, .70), (e + .02, .68), (e - .24, .60), (e - .25, .62), (e + .02, .705), (e + .30, .73)], K.SIDE, -.07, .07, 0)
    st.mesh("motorcycle", b.parts, lambda k: LS.material(k, colour, "new", st.grey), K.at(x, 0, z))


def quad(st, x=0.0, z=0.0, colour="RAL 6005"):
    from fresing_render.core.lifts import _kit as K
    b, r = K.Bench("close"), .30
    for c in (.62, -.62):
        for s in (1, -1):
            _wheel(b, K, c, s * .42, r, .24)
            b.plate("GUARD", "paint", K.rounded([(c - .40, .62), (c - .22, .74), (c + .22, .74), (c + .40, .60), (c + .38, .58), (c + .20, .70), (c - .20, .70), (c - .38, .60)], [.02] * 8, 3), K.SIDE, s * .24, s * .56, .003)
        b.rod("AXLE", "dark", (c, -.34, r), (c, .34, r), .03)
        b.box("RACK", "black", c - .22, c + .22, -.32, .32, .80, .82, .008)
    b.box("ENGINE", "grey", -.35, .35, -.17, .17, .26, .62, .03)
    b.plate("SEAT", "black", K.rounded([(.10, .72), (.06, .86), (-.55, .88), (-.60, .74)], [.03, .06, .06, .03], 4), K.SIDE, -.14, .14, .04)
    b.plate("TANK", "paint", K.rounded([(.42, .70), (.36, .88), (.10, .88), (.10, .70)], [.05] * 4, 4), K.SIDE, -.15, .15, .04)
    b.rod("STEERING", "dark", (.55, 0, .60), (.36, 0, 1.0), .018)
    for s in (1, -1):
        b.rod("HANDLEBAR", "black", (.36, 0, 1.0), (.28, s * .36, 1.04), .014)
    st.mesh("quad", b.parts, lambda k: LS.material(k, colour, "new", st.grey), K.at(x, 0, z))


# ------------------------------------------------------------------------------------------------- what stands on a lift
def under(st, ob, points):
    """The lowest thing of a vehicle over these places, its wheels left out: where pads touch it."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    st.bpy.context.view_layer.update()
    low = 9.0
    for c in ob.children_recursive:
        if c.type != "MESH" or "wheel" in c.name.lower():
            continue
        back = c.matrix_world.inverted()
        tree = BVHTree.FromPolygons([v.co for v in c.data.vertices], [q.vertices for q in c.data.polygons])
        for x, y in points:
            at = tree.ray_cast(back @ Vector((x, y, -2)), back.to_3x3() @ Vector((0, 0, 1)))[0]
            if at:
                low = min(low, (c.matrix_world @ at).z)
    if low > 1:
        raise SystemExit("nothing of the vehicle over the pads")
    return low


def van(st, x=0.0, up=None, points=None, colour="RAL 9010", hang=.09, **kw):
    """The app's van, its middle between the axles at ``x``; lifted so that what is over ``points`` lies at height ``up``, or its wheels stand at ``up``."""
    ob = st.vehicle("van", (x + 1.82, 0, 0), 0, colour, **kw)
    z = 0.0
    if up is not None:
        z = up - under(st, ob, points) if points else up
    ob.location.z = z
    if points and up is not None and z > .1:
        for c in ob.children_recursive:
            if "wheel" in c.name.lower():
                c.location.z -= hang
    return ob


def truck(st, x=0.0, up=0.0, colour="RAL 5015", **kw):
    ob = st.vehicle("truck", (x + 1.85, 0, 0), 0, colour, **kw)
    ob.location.z = up
    return ob


VAN_POINTS = [(1.0, .72), (1.0, -.72), (-1.15, .72), (-1.15, -.72)]


def lift(st, kind, h=None, level="close", at=(0, 0, 0), heading=0.0, **choices):
    from fresing_render.core import lifts as L
    return st.lift(L.new(kind, **choices), h, level, at, heading)


def upper_floor(st, z, x0=3.02, x1=9.0):
    """The other floor of the lift between floors, cut open so that one sees it."""
    from fresing_render.core.lifts import _kit as K
    b = K.Bench("close")
    b.box("UPPER FLOOR", "concrete", x0, x1, -4.0, 8.9, z - .28, z, .01)
    for y in (-3.6, 3.6):
        b.box("COLUMN", "concrete", 8.2, 8.6, y - .2, y + .2, 0, z - .28, .02)
    st.mesh("upper", b.parts, lambda k: LS.material(k, "", "used", st.grey))


def two_post(st, h, grey=False):
    lift(st, "two_post", h, size="5", points=VAN_POINTS)
    van(st, 0, h, VAN_POINTS) if h else van(st)


def pick_up(kind, h, body, **choices):
    def make(st):
        it = lift(st, kind, h, **choices)
        body(st, it, it.low if h is None else h)
    return make


def on(z=0.0):
    return lambda f, **kw: (lambda st, it, h: f(st, up=h + z, **kw))


def blocks(st, it, h):
    p = [(x, y) for x, y, _z in it.takes()["blocks"]]
    if h <= it.low + .01:
        return van(st, 0, 0.0)
    return van(st, 0, h + it.takes()["blocks"][0][2] * (it.n.get("form") != "x") * (0 if it.sp["kind"] == "in_ground" else 1), p)


def car_on(st, it, h):
    c = .19
    z = 0.0 if h <= it.low + .01 else h + .04 - c
    car(st, 0, z, drop=.07 if z > .1 else 0)


def cars_parked(st, it, h):
    lv = it.levels(h)
    x = -.05
    car(st, x, lv["top"], colour="RAL 7046")
    if "mid" in lv and h > it.low + 1:                              # down, all platforms lie on each other: only the first car is there
        car(st, x, lv["mid"], colour="RAL 3003")
    if h > it.low + 1:
        car(st, x, 0, colour="RAL 5003")


P_ = {}                                                             # name -> (size, make(stage), eye, aim, lens, person (x, y, heading) or None, more)


def shot(name, size, make, eye, aim, lens=30, person=None, **more):
    P_[name] = (size, make, eye, aim, lens, person, more)


def _shots():
    truck_ax = [1.85, -1.85]
    for grey in (False, True):
        g = "_grey" if grey else ""
        kw = {"grey": grey}
        up = [("two_post", lambda st: two_post(st, 1.75), (5.2, -6.2, 1.75), (0, 0, 1.85), 27, (3.3, -1.7, 2.6)),
              ("four_post", pick_up("four_post", 1.55, on()(van), size="5", jack=.0), (-6.4, -6.0, 1.9), (0, 0, 1.7), 27, (1.3, -2.5, 1.6)),
              ("scissor", pick_up("scissor", 1.75, blocks, size="full3.5"), (5.6, -6.0, 1.7), (0, 0, 1.6), 28, (3.4, -1.6, 2.6)),
              ("columns", pick_up("columns", 1.5, lambda st, it, h: truck(st, 0, h - it.low), size="4x7.5", axles=truck_ax, outside=2.5), (7.6, -8.6, 2.2), (0, 0, 2.0), 27, (4.4, -2.6, 2.4))]
        down = [("two_post", lambda st: two_post(st, None), (5.2, -6.2, 1.75), (0, 0, 1.85), 27, (3.3, -1.7, 2.6)),
                ("four_post", pick_up("four_post", None, on()(van), size="5"), (-6.4, -6.0, 1.9), (0, 0, 1.3), 27, (1.3, -2.5, 1.6)),
                ("scissor", pick_up("scissor", None, blocks, size="full3.5"), (5.6, -6.0, 1.7), (0, 0, 1.2), 28, (3.4, -1.6, 2.6)),
                ("columns", pick_up("columns", None, lambda st, it, h: truck(st), size="4x7.5", axles=truck_ax, outside=2.5), (7.6, -8.6, 2.2), (0, 0, 1.7), 27, (4.4, -2.6, 2.4))]
        for n, make, eye, aim, lens, who in up:
            shot(f"{n}_up{g}", BIG, make, eye, aim, lens, who, **kw)
        if grey:
            continue
        for n, make, eye, aim, lens, who in down:
            shot(f"{n}_down", BIG, make, eye, aim, lens, who)
    shot("in_ground_down", BIG, pick_up("in_ground", None, blocks, size="van2"), (5.4, -5.6, 2.2), (0, 0, .9), 28, (3.4, -1.5, 2.6))
    shot("in_ground_up", BIG, pick_up("in_ground", 1.6, blocks, size="van2"), (5.4, -5.6, 1.9), (0, 0, 1.4), 28, (3.4, -1.5, 2.6))
    ax = {"size": "truck2", "axles": [1.85]}

    def rams(st, it, h):                                                # the still ram takes the rear axle, the other the front one
        ob = truck(st, it.x[0] + 1.85, 0)
        if h > it.low + .01:
            ob.location.z = h - .42
    ax = {"size": "truck2", "axles": [3.70]}
    shot("in_ground_truck_down", BIG, pick_up("in_ground", None, rams, **ax), (6.4, -7.4, 2.6), (-.6, 0, 1.2), 27, (-.4, -2.6, 1.6))
    shot("in_ground_truck_up", BIG, pick_up("in_ground", 1.75, rams, **ax), (6.4, -7.4, 2.0), (-.6, 0, 1.9), 27, (-.4, -2.6, 1.6))
    shot("platform_down", BIG, pick_up("platform", None, on()(truck), size="20"), (-7.6, -7.2, 2.2), (0, 0, 1.5), 27, (-1.2, -2.6, 1.4))
    shot("platform_up", BIG, pick_up("platform", 1.6, on()(truck), size="20"), (-7.6, -7.2, 2.2), (0, 0, 2.0), 27, (-1.2, -2.6, 1.4))
    shot("pit_down", BIG, pick_up("pit", None, lambda st, it, h: truck(st, -1.4), size="truck", covered=.12, jack_x=-1.0), (8.2, -3.4, 2.5), (1.0, 0, .3), 26, (3.8, -1.6, 2.6))
    shot("pit_up", BIG, pick_up("pit", .30, lambda st, it, h: truck(st, -4.6), size="truck", covered=.0, jack_x=-2.6), (4.9, -.05, .55), (-3.0, 0, -.35), 22)
    shot("moto_down", BIG, pick_up("moto", None, lambda st, it, h: motorcycle(st, .10, h)), (2.6, -3.1, 1.5), (0, 0, .6), 34, (-.3, 1.1, -1.4))
    shot("moto_up", BIG, pick_up("moto", .80, lambda st, it, h: motorcycle(st, .10, h)), (2.6, -3.1, 1.5), (0, 0, .8), 34, (-.3, 1.1, -1.4))
    shot("quad_up", BIG, pick_up("moto", .70, lambda st, it, h: quad(st, 0, h), size="quad", drive="motor"), (2.8, -3.2, 1.6), (0, 0, .7), 34, (-.3, 1.4, -1.4))
    shot("parking_down", BIG, pick_up("parking", None, cars_parked, size="3x2.0"), (6.4, -6.2, 2.1), (0, 0, 2.3), 24, (3.3, -1.2, 2.6))
    shot("parking_up", BIG, pick_up("parking", 3.6, cars_parked, size="3x2.0"), (6.4, -6.2, 2.1), (0, 0, 2.3), 24, (3.3, -1.2, 2.6))

    def between(st, it, h):
        upper_floor(st, it.high)
        car(st, 0, h)
    shot("car_elevator_down", BIG, pick_up("car_elevator", None, between), (-6.8, -7.4, 3.4), (.6, 0, 2.2), 24, (-3.6, -2.4, .8))
    shot("car_elevator_up", BIG, pick_up("car_elevator", 3.2, between), (-6.8, -7.4, 3.4), (.6, 0, 2.2), 24, (-3.6, -2.4, .8))
    # close by
    shot("close_post", BIG, lambda st: lift(st, "two_post", 1.1, size="5", points=VAN_POINTS), (1.0, .45, 1.65), (0, 1.62, 1.35), 32)
    shot("close_arm", BIG, lambda st: two_post(st, 1.45), (1.9, -2.55, 1.05), (.45, -1.05, 1.40), 36)
    shot("close_scissor", BIG, lambda st: lift(st, "scissor", 1.35, size="full3.5"), (1.45, -2.05, .95), (0, -.65, .60), 34)
    shot("close_column", BIG, pick_up("columns", .9, lambda st, it, h: truck(st, 0, h - it.low), size="4x7.5", axles=truck_ax, outside=2.5), (3.9, -3.5, 1.5), (1.85, -1.45, 1.15), 34)
    shot("close_track", BIG, lambda st: lift(st, "four_post", 1.4, size="5", jack=.33, jack_x=.9), (3.3, -.35, 1.95), (.7, 0, 1.45), 30)
    shot("close_pit", BIG, lambda st: lift(st, "pit", .1, size="car", covered=.25), (1.9, -.75, 1.05), (-.5, .08, -.55), 24)
    shot("close_post_grey", BIG, lambda st: lift(st, "two_post", 1.1, size="5", points=VAN_POINTS), (1.0, .45, 1.65), (0, 1.62, 1.35), 32, grey=True)
    shot("close_scissor_grey", BIG, lambda st: lift(st, "scissor", 1.35, size="full3.5"), (1.45, -2.05, .95), (0, -.65, .60), 34, grey=True)
    # sizes and options
    o = [("two_post floor", "two_post", 1.2, {"link": "floor", "size": "3.5"}, (4.2, -5.0, 1.9), (0, 0, 1.3), 30), ("two_post none", "two_post", 1.2, {"link": "none", "size": "3.5"}, (4.2, -5.0, 1.9), (0, 0, 1.3), 30),
         ("two_post 8", "two_post", 1.2, {"size": "8"}, (5.6, -6.4, 2.2), (0, 0, 2.4), 25), ("four_post 3.5", "four_post", 1.2, {"size": "3.5", "between": "none", "lamps": "off"}, (-5, -5, 2.4), (0, 0, 1), 28),
         ("four_post 25", "four_post", 1.2, {"size": "25"}, (-9, -7.5, 3.2), (0, 0, 1), 28), ("scissor low3", "scissor", .9, {"size": "low3"}, (2.6, -3.2, 1.7), (0, 0, .5), 32),
         ("scissor mid3", "scissor", 1.1, {"size": "mid3"}, (2.6, -3.2, 1.7), (0, 0, .5), 32), ("scissor in", "scissor", 1.2, {"mount": "in"}, (2.6, -3.2, 1.9), (0, 0, .5), 30),
         ("scissor in down", "scissor", None, {"mount": "in"}, (2.6, -3.2, 1.9), (0, 0, .2), 30), ("scissor track5", "scissor", 1.5, {"size": "track5"}, (-5, -4.8, 2.4), (0, 0, .8), 30),
         ("in_ground car1", "in_ground", 1.3, {"size": "car1"}, (3, -3.4, 2), (0, 0, .6), 32), ("in_ground tracks", "in_ground", 1.3, {"size": "van2", "carrier": "tracks"}, (-4.6, -4.6, 2.2), (0, 0, .7), 30),
         ("in_ground truck3", "in_ground", 1.4, {"size": "truck3"}, (-6.6, -6.4, 3), (0, 0, .6), 28), ("columns 8", "columns", 1.2, {"size": "8x7.5", "power": "battery"}, (7.5, -7.6, 3.6), (0, 0, .9), 27),
         ("platform in", "platform", 1.4, {"size": "25", "mount": "in"}, (-8, -7, 3), (0, 0, .8), 28), ("platform 35", "platform", 1.4, {"size": "35"}, (10, -7.6, 3.4), (0, 0, .7), 27),
         ("pit roll", "pit", .2, {"size": "car", "covered": .55}, (-4.6, -2.8, 2.4), (.2, 0, -.2), 28), ("pit plates", "pit", .2, {"size": "car", "cover": "plates", "covered": .5}, (-4.6, -2.8, 2.4), (.2, 0, -.2), 28),
         ("parking 2", "parking", 1.8, {}, (4.6, -4.8, 2.2), (0, 0, 1.2), 28), ("car_elevator", "car_elevator", 1.5, {}, (-6.6, -6.4, 3), (0, 0, 2), 26)]
    for n, kind, h, c, eye, aim, lens in o:
        shot("option " + n, SMALL, lambda st, kind=kind, h=h, c=c: lift(st, kind, h, **c), eye, aim, lens)
    b = [("trolley_jack", .35, {}, (.95, -1.15, .65), (0, 0, .2), 34), ("trolley_jack long", .5, {"size": "3long"}, (1.2, -1.5, .9), (0, 0, .25), 34), ("bottle_jack", .35, {}, (.5, -.6, .4), (0, 0, .16), 34),
         ("jack_stand", .5, {}, (.95, -1.15, .75), (0, 0, .22), 34), ("gearbox_jack", 1.5, {}, (1.6, -2, 1.3), (0, 0, .8), 32), ("engine_crane", 1.0, {}, (2.0, -2.5, 1.4), (0, 0, .8), 32),
         ("engine_stand", None, {"turned": 25, "engine": "block"}, (1.5, -1.7, 1.1), (0, 0, .5), 34), ("tyre_changer", None, {}, (2, -2.7, 1.7), (0, 0, .85), 34), ("tyre_changer truck", None, {"size": "truck"}, (2, 2.7, 1.7), (0, .1, .5), 34),
         ("balancer", None, {}, (1.6, -2.5, 1.6), (0, 0, .85), 34), ("brake_tester", None, {}, (-2.6, -2.8, 2.0), (.9, 0, .5), 30), ("aligner", 1.2, {}, (-3.8, -2.6, 1.9), (0, .4, 1.2), 28),
         ("ramps", None, {}, (-1.9, -2, 1.2), (0, 0, .1), 34), ("oil_drain", 1.5, {}, (1.6, -1.9, 1.6), (0, 0, .85), 34), ("exhaust_rail", .5, {}, (1.2, -5.8, 2), (0, 0, 2.2), 26)]
    for n, h, c, eye, aim, lens in b:
        shot("beside " + n, SMALL, lambda st, n=n, h=h, c=c: lift(st, n.split()[0], h, **c), eye, aim, lens)
    for lv in ("close", "near", "light"):
        shot("level " + lv, SMALL, lambda st, lv=lv: lift(st, "two_post", 1.2, lv, size="3.5"), (3.6, -4.6, 1.8), (0, 0, 1.6), 30)
    for w in ("new", "used", "worn"):
        shot("wear " + w, SMALL, lambda st, w=w: lift(st, "two_post", 1.2, wear=w, size="3.5"), (1.0, -3.0, 1.3), (0, -1.7, 1.0), 40)


def run(names):
    _shots()
    for n in names or P_:
        (w, h, spp), make, eye, aim, lens, who, more = P_[n]
        st = LS.Stage(w, h, spp, **more)
        make(st)
        if who:
            st.person((who[0], who[1], 0), who[2])
        st.finish()
        st.shot(os.path.join(OUT, "img", n.replace(" ", "_") + ".jpg"), eye, aim, lens)
        print("made", n, flush=True)


KINDS = [  # number's key, title, words, big pictures (name, what it shows), options
    ("two_post", "Two posts", "2.5 to 8 t. Up to 2.05 m. The four arms swing and pull out to the lifting points and the pads touch the van.",
     [("two_post_down", "down: the arms turned in under the van"), ("two_post_up", "up: the wheels hang"), ("close_post", "close: carriage, arms, chain and lock"), ("close_arm", "close: the arms and pads under the van")],
     [("two_post floor", "ropes under a plate on the floor"), ("two_post none", "nothing between the posts: two motors"), ("two_post 8", "8 t, the biggest")]),
    ("four_post", "Four posts", "3.5 to 25 t, tracks of 4.4 to 11.5 m. A small lift rides between the tracks, so the wheels can come free.",
     [("four_post_down", "down: you drive on over the ramps"), ("four_post_up", "up"), ("close_track", "close: the small lift between the tracks")],
     [("four_post 3.5", "3.5 t, without the small lift"), ("four_post 25", "25 t for trucks and buses")]),
    ("scissor", "Scissor", "3 to 5.5 t. Low (1.0 m), middle (1.25 m) and full height (2.0 m), on the floor or let into it, and one with tracks.",
     [("scissor_down", "down: the van drives over it"), ("scissor_up", "up"), ("close_scissor", "close: legs, cylinder, pins")],
     [("scissor low3", "low"), ("scissor mid3", "middle"), ("scissor in", "let into the floor, up"), ("scissor in down", "the same, down: flush with the floor"), ("scissor track5", "with tracks")]),
    ("in_ground", "Rams in the floor", "One or two rams for cars and vans; two or three for trucks, that move along a slot to the axles.",
     [("in_ground_down", "vans, down: flush with the floor"), ("in_ground_up", "vans, up"), ("in_ground_truck_down", "trucks, down"), ("in_ground_truck_up", "trucks, up: a ram under each axle")],
     [("in_ground car1", "one ram"), ("in_ground tracks", "with tracks"), ("in_ground truck3", "three rams, 45 t")]),
    ("columns", "Mobile columns", "Sets of 4, 6 or 8 columns of 5.5 to 8.5 t each. They take the truck by its wheels and stand wherever its axles are.",
     [("columns_down", "down: the forks round the tyres"), ("columns_up", "up"), ("close_column", "close: fork, column and the wheels to roll it")], [("columns 8", "8 columns on batteries, no cables")]),
    ("platform", "Platform for trucks", "20, 25 or 35 t, 8 to 14.5 m long, on the floor or let into it.", [("platform_down", "down"), ("platform_up", "up")],
     [("platform in", "let into the floor"), ("platform 35", "35 t, 14.5 m")]),
    ("pit", "Inspection pit", "For cars (6 m), trucks (12 m) and long ones (20 m), with steps, lamps, a jack on rails and a cover.",
     [("pit_down", "a truck over the pit"), ("pit_up", "from the pit: the jack goes up to the axle"), ("close_pit", "close: jack, steps and wall")], [("pit roll", "the cover rolled half shut"), ("pit plates", "cover of loose plates")]),
    ("moto", "Motorcycle and quad lift", "A normal one, a wide one and one for quads. With a pedal or a motor.",
     [("moto_down", "down: the ramp is there"), ("moto_up", "up: the ramp hangs"), ("quad_up", "the quad lift, with a motor")], []),
    ("parking", "Parking lift", "Two or three cars above each other, 2.0 or 2.6 t each.", [("parking_down", "down: the platforms lie on each other, the first car drives on"), ("parking_up", "up: every car on its own floor")], [("parking 2", "two cars")]),
    ("car_elevator", "Lift between two floors", "For a car with its driver, 3 or 4 t, from floor to floor 2.4 to 6 m.", [("car_elevator_down", "below"), ("car_elevator_up", "on the way up")], [("car_elevator", "without a car: platform, chains, rails")]),
]
BESIDE = [("trolley_jack", "Trolley jack"), ("trolley_jack long", "Trolley jack, long"), ("bottle_jack", "Bottle jack"), ("jack_stand", "Axle stands"), ("gearbox_jack", "Gearbox jack"), ("engine_crane", "Engine hoist"),
          ("engine_stand", "Engine stand with an engine"), ("tyre_changer", "Tyre changer, cars"), ("tyre_changer truck", "Tyre changer, trucks"), ("balancer", "Wheel balancer"), ("brake_tester", "Brake tester with rollers"),
          ("aligner", "Wheel aligner"), ("ramps", "Drive-on ramps"), ("oil_drain", "Oil drain"), ("exhaust_rail", "Exhaust hose on a rail")]


def page():
    from tools.vehicle_sheet import SCRIPT, STYLE
    e = html.escape
    used = []

    def img(name, words):
        size = SMALL if name.split()[0] in ("option", "beside", "level", "wear") else BIG
        used.append(name)
        f = name.replace(" ", "_") + ".jpg"
        return f'<a href="img/{f}"><figure><img src="img/{f}" width="{size[0]}" height="{size[1]}" loading="lazy" alt="{e(words)}"><figcaption>{e(words)}</figcaption></figure></a>'

    def box(n, key, title, words, body):
        return (f'<section class="d" id="d{n}"><label class="h"><input type="checkbox" value="{n}" data-id="{e(key)}"><h2>{n} · {e(title)}</h2></label><p>{e(words)}</p>{body}'
                f'<input type="text" data-n="{n}" placeholder="What is wrong or missing at {n}? (optional)" aria-label="A remark on {n}"></section>')
    out = []
    for n, (key, title, words, big, options) in enumerate(KINDS, 1):
        body = f'<div class="two">{"".join(img(i, w) for i, w in big)}</div>'
        if options:
            body += f'<div class="six">{"".join(img("option " + i, w) for i, w in options)}</div>'
        out.append(box(n, key, title, words, body))
    n = len(KINDS) + 1
    out.append(box(n, "beside", "Beside the lifts", "What else stands in a garage. The jacks, the hoist, the drain and the aligner's beam go up and down too.", f'<div class="six">{"".join(img("beside " + i, w) for i, w in BESIDE)}</div>'))
    grey = [("two_post_up_grey", "two posts"), ("scissor_up_grey", "scissor"), ("four_post_up_grey", "four posts"), ("columns_up_grey", "mobile columns"), ("close_post_grey", "a post, close"), ("close_scissor_grey", "a scissor, close")]
    out.append(box(n + 1, "depth", "Real depth: grey, with a low sun", "Everything one colour, so only the shapes and their shadows show. Nothing is painted on.", f'<div class="two">{"".join(img(i, w) for i, w in grey)}</div>'))
    looks = [("wear new", "new"), ("wear used", "used: the normal one"), ("wear worn", "worn: greasy, bare edges"), ("level close", "Close-up"), ("level near", "Normal"), ("level light", "Traffic, for far away")]
    out.append(box(n + 2, "looks", "Wear, and the three levels of detail", "The same lift each time.", f'<div class="six">{"".join(img(i, w) for i, w in looks)}</div>'))
    _shots()
    assert set(used) == set(P_), set(used) ^ set(P_)
    more = "\n.two{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,460px),1fr));gap:12px;margin-bottom:14px}.d a{color:inherit;text-decoration:none}@media(min-width:801px){.six{grid-template-columns:repeat(auto-fill,minmax(300px,1fr))}}"
    nav = "".join(f'<a href="#d{k}">{k} · {e(t)}</a>' for k, t in enumerate([q[1] for q in KINDS] + ["Beside the lifts", "Grey", "Wear and detail"], 1))
    more += ":root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}dialog{border:0;padding:0;background:#1a2027;color:#e9edf0;max-width:98vw;max-height:98vh}dialog::backdrop{background:#000c}dialog img{width:auto;max-width:98vw;max-height:88vh}dialog p{padding:8px 12px;margin:0}"
    more += ".nav{display:flex;flex-wrap:wrap;gap:6px 18px}.nav a{color:#a9d994}"
    text = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Vehicle lifts (0899a)</title><meta name="claude:search" content="Pictures of vehicle lifts and garage equipment for a 3D app, to approve: two posts, four posts, scissor, rams in the floor, mobile columns, platform, pit, motorcycle and parking lifts. One ticks what is good, writes remarks and copies the answer."><meta name="viewport" content="width=device-width,initial-scale=1"><style>{STYLE}{more}</style></head><body>'
            '<header class="band top"><div class="in"><h1>Vehicle lifts and garage things</h1><p>Tick what is good. Is something wrong or missing? Write it under that number. Then press Copy my answer and paste the line in the chat. '
            'Click a picture to see it big.</p><p>The van and the truck are the app\'s own. The car, the motorcycle and the quad are plain stand-ins for these pictures only. The person is 1.75 m tall.</p>'
            f'<nav class="nav">{nav}</nav></div></header><main class="band"><div class="in">{"".join(out)}</div></main>'
            '<div id="bar"><div class="in"><div id="out" role="status"></div><input id="note" type="text" placeholder="Anything else? (optional)" aria-label="Anything else"><button id="copy" type="button">Copy my answer</button></div></div>'
            '<dialog id="big"><img alt=""><p></p></dialog>'
            '<script>{const d=document.getElementById("big");document.querySelectorAll(".d a").forEach(a=>a.onclick=e=>{e.preventDefault();d.querySelector("img").src=a.querySelector("img").src;d.querySelector("p").textContent=a.innerText+" (click to close)";d.showModal()});d.onclick=()=>d.close()}</script>'
            f'<script>{SCRIPT.replace("__TASK__", chr(34) + "0899a" + chr(34)).replace("Copy my picks", "Copy my answer").replace(" pick: ", " good: ")}</script></body></html>\n')
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(text)
    print("page written,", len(used), "pictures")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else "names"
    if what == "shots":
        run(sys.argv[2:])
    elif what == "names":
        _shots()
        print("\n".join(P_))
    else:
        page()
