"""What a ship's own boats hang in (task 0892c): a turning davit for the fast rescue boat, two beams that slide out for the daughter craft, a pair of arms for the
closed lifeboat, and the ramp over the stern for the one that falls free. Each holds the real boat of its type, one level plainer, with nobody forgotten in it.

Drawn at the port side: x along the ship, +y outboard, z = 0 the deck; the ship's edge is at y = half the breadth of ``size``. ``state`` says where the boat is (on her
cradle, swung out, going down, on the water): the wires are drawn as long as they are then. The moves go on from there.
"""
from __future__ import annotations

import math
from functools import lru_cache
from types import SimpleNamespace

import numpy as np

from .. import boat_kit as K, fit as F
from ..boat_kit import box, by, close, cyl, light
from ..model import Model, Move
from ..ship_frame import Field, Number, Option, Thing
from ...vehicles import kit
from ...vehicles.kit import part, tube
from .boat_rubber import E, _out, fair, grid, pipe, slab

G = "Boats"
X = Number("x", "From the middle of the ship", -200, 200, .1, "m", True, G)
STATE = Field("state", "The boat", tuple(Option(*q) for q in (("home", "On her cradle", 4), ("out", "Swung out", 1), ("down", "Going down", 1), ("water", "On the water", 1))), True, G)
PAINT = Field("paint", "Davit", tuple(Option(*q) for q in (("white", "White", 3), ("signal", "Yellow", 1), ("orange", "Orange", 1))), True, G)


# --------------------------------------------------------------------------------------------- the boat in it
@lru_cache(maxsize=24)
def _laid(design, length, crew, own):
    from ..ship_frame import FRAME
    who = {} if crew else {"hull_people": "none", "house_people": "none"}
    sp = {"design": design, "length": length, "name": "", "port": "", **who, **dict(own)}
    return sp, FRAME.layout(sp)


@lru_cache(maxsize=16)
def _drawn(design, length, crew, own, level):
    from .. import ship_frame as S
    sp, lay = _laid(design, length, crew, own)
    if level == "far":
        got = S.far(lay).parts
    else:
        with kit.at_level(level):
            got = S.joined(lay, level, units=True).parts
    return [p for p in got if p.name not in ("NAME", "MARKING", "LETTERS")]                             # (at the starboard side she is mirrored: a word would read backwards)


OWN = {"tube": "orange", "hull": "orange", "house": "white", "band": "orange"}


def held(design, length, node="boat", crew=False, **own):
    """The boat as she hangs there: (parts all in ``node``, her layout). One level plainer than the ship round her."""
    own = tuple(sorted(own.items()))
    level = "near" if close() else "far" if light() else "light"
    _sp, lay = _laid(design, length, crew, own)
    out = []
    for p in _drawn(design, length, crew, own, level):
        q = p.moved(np.eye(3), (0, 0, 0), node=node)
        q.lamp = ""
        q.mat = OWN.get(q.mat, q.mat)                                  # her own colours, not those of the ship she hangs on
        out.append(q)
    return out, lay


def put(parts, t=(0, 0, 0), z=0.0, y=0.0, x=0.0):
    return F.turned(parts, z=z, y=y, x=x, t=t)


def across(name, mat, outline, x0, x1, r=.02, corner=.03, node="body", seg=None):
    """A plate body given by its outline in a cut across the ship [(y, z)], from x0 to x1."""
    if light():
        r = corner = 0
    return slab(name, mat, [(y, z) for y, z in outline], -x1, -x0, r, corner, seg, node).moved(E([[0, -1, 0], [1, 0, 0], [0, 0, 1.0]]), (0, 0, 0), node=node)


def ribbon(P, w):
    """The outline of a bent plate: its middle line and how broad it is at each point."""
    P, w = E(P, float), E(w, float)
    d = np.gradient(P, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1, keepdims=True)
    return np.concatenate([P + n * w[:, None] / 2, (P - n * w[:, None] / 2)[::-1]])


def bent(P, w, n):
    """``ribbon`` along a fair line through the points."""
    P = E(P, float)
    Q = fair(np.column_stack([P[:, 0], 0 * P[:, 0], P[:, 1]]), n)[:, [0, 2]]
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    return ribbon(Q, np.interp(t / t[-1], s / s[-1], w)), Q


def sheave(at, axis, r=.16, w=.07, node="body", mat="gear"):
    a, d = E(at, float), E(axis, float)
    out = [cyl("SHEAVE", mat, a - d * w * .5, a - d * w * .18, r, by(24, 14, 7), node), cyl("SHEAVE", mat, a + d * w * .18, a + d * w * .5, r, by(24, 14, 7), node), cyl("SHEAVE", "steel", a - d * w * .3, a + d * w * .3, r * .82, by(20, 12, 6), node)]
    return out if not light() else out[-1:]


def wire(P, r=.012, node="body"):
    return tube("WIRE", "steel", E(P, float), r, by(7, 5, 3), node)


def block(at, node, k=1.0, ring=True):
    """The block at the end of a fall: two cheeks, a sheave, the eye the boat hangs in. ``at`` = the middle of the eye."""
    x, y, z = at
    out = [slab("FALL BLOCK", "signal", [(x - .10 * k, z + .10 * k), (x + .10 * k, z + .10 * k), (x + .13 * k, z + .30 * k), (x + .07 * k, z + .46 * k), (x - .07 * k, z + .46 * k), (x - .13 * k, z + .30 * k)], y - .06 * k, y + .06 * k, .015, .03, node=node)]
    if not light() and ring:
        q = np.linspace(0, 2 * math.pi, by(16, 10, 6), endpoint=False)
        out.append(tube("FALL EYE", "steel", np.stack([x + 0 * q, y + .06 * k * np.cos(q), z + .02 + .085 * k * np.sin(q)], 1), .016 * k, by(8, 6, 4), node, closed=True))
    return out


def bolted(x, y, l, w, mat="white", h=.03):
    """A foot plate with its bolts."""
    out = [box("FOOT PLATE", mat, (l, w, h), (x, y, h / 2), .008)]
    if not light():
        out += [cyl("FOOT BOLT", "steel", (x + a * (l / 2 - .06), y + b * (w / 2 - .06), h), (x + a * (l / 2 - .06), y + b * (w / 2 - .06), h + .035), .020, by(6, 6, 4)) for a in (-1, 0, 1) for b in (-1, 1)]
    return out


def small_winch(at, turn=0.0, k=1.0, mat="white"):
    """A boat's winch: a grooved drum between two cheeks, gear box, motor, brake lever."""
    out = [slab("WINCH CHEEK", mat, [(-.30, 0), (.30, 0), (.22, .46), (-.22, .46)], s * .30 - .02, s * .30 + .02, .008, .06) for s in (1, -1)] + [cyl("WINCH DRUM", "steel", (0, -.28, .27), (0, .28, .27), .13, by(22, 14, 7)), box("WINCH BED", mat, (.72, .86, .05), (0, 0, .025), .01)]
    if not light():
        q = np.linspace(-.24, .24, by(15, 8, 3))
        out += [tube("WINCH ROPE", "steel", np.stack([.145 * np.cos(t := np.linspace(0, 2 * math.pi, by(16, 10, 6), endpoint=False)), 0 * t + y, .27 + .145 * np.sin(t)], 1), .013, by(6, 5, 3), closed=True) for y in q]
        out += [box("WINCH GEAR", mat, (.34, .20, .38), (0, .43, .27), .04), cyl("WINCH MOTOR", "crate_blue", (0, .53, .30), (0, .88, .30), .11, by(20, 12, 6)), pipe("BRAKE LEVER", "red", [(.05, -.34, .40), (.05, -.40, .46), (.05, -.42, .86)], .016, soft=.04)]
    return F.turned([p.moved(np.eye(3) * k) for p in out], z=turn, t=at)


def power(at, turn=0.0, mat="white"):
    """The pump unit that works it when the ship is dark: a cabinet with bottles beside it, gauges, hoses."""
    out = [box("PUMP CABINET", mat, (.62, .46, .92), (0, 0, .50), .03), box("PUMP FOOT", "gear", (.66, .50, .05), (0, 0, .025), .01)]
    if not light():
        out += [box("PUMP DOOR", mat, (.54, .02, .74), (0, .235, .52), .01), box("PUMP LATCH", "steel", (.03, .03, .10), (.21, .255, .52), .008), box("PUMP SIGN", "signal", (.12, .008, .12), (-.12, .248, .70), .001), box("PANEL BOX", "steel", (.30, .12, .30), (0, .27, 1.08), .02)]
        for i in range(3):
            x = .44 + .19 * i
            out += [cyl("GAS BOTTLE", "gear", (x, -.05, .08), (x, -.05, 1.02), .080, by(18, 11, 6), bevel=.03), cyl("GAS BOTTLE", "steel", (x, -.05, 1.02), (x, -.05, 1.12), .025)]
        out += [box("BOTTLE RACK", mat, (.62, .22, .04), (.63, -.05, .06), .006), box("BOTTLE BAND", "steel", (.60, .03, .05), (.63, .035, .70), .004)] + [tube("PUMP HOSE", "black", fair([(x, .10, .95), (x, .16, 1.10), (x + .30, .14, 1.16), (x + .44, -.05, 1.12)], by(12, 7, 4)), .014, by(7, 5, 3)) for x in (.02, .12)]
    return F.turned(out, z=turn, t=at)


def cradle(x, half, z, mat="white", y=0.0, deep=.0):
    """A bed for a boat: two posts with rubber pads that follow her bottom, a beam under them. ``half`` = how far from her middle, ``z`` = her bottom's height there."""
    out = [box("CRADLE BEAM", mat, (.16, 2 * half + .30, .12), (x, y, .06), .012)]
    for s in (1, -1):
        out.append(across("CRADLE POST", mat, [(y + s * (half - .10), .10), (y + s * (half + .12), .10), (y + s * (half + .10), z - .02), (y + s * (half - .06), z - .10)], x - .07, x + .07, .01, .02))
        if not light():
            out.append(across("CRADLE PAD", "rubber", [(y + s * (half - .12), z - .13), (y + s * (half + .13), z - .02), (y + s * (half + .13), z + .03), (y + s * (half - .12), z - .08)], x - .11, x + .11, .015, .02))
    return out


def _state(v, home):
    """(is it swung out, how far the boat hangs under where she hung at the top)"""
    drop = v.tall + home                                               # from her water line on the cradle to the sea
    return v.state != "home", {"home": 0.0, "out": 0.0, "down": .45 * drop, "water": drop - .02}[v.state], drop


# --------------------------------------------------------------------------------------------- the fast rescue boat's: a post with an arm that turns
def _r_sizes(v):
    _sp, lay = _laid("fast_rescue_boat", v.long, False, ())
    house = next(p for p in lay.puts if p.module.role == "house")
    f = lay.form
    lift = float(f.draught) + .22                                      # her water line over the deck when she lies on her cradle
    hook = E(house.at) + [.80, 0, 1.58]
    return f, lift, hook, float(f.whole)


def _rescue(v):
    f, lift, hook, B = _r_sizes(v)
    w = _r_room(v)[1]
    out, down, drop = _state(v, lift)
    yb = w / 2 - B / 2 - .10
    eye = E([hook[0], yb, lift + hook[2]])                              # where the block's eye is, on the cradle
    top = max(eye[2] + 1.05, lift + 3.45)                              # the arm's height: over the boat's frame
    foot = E([f.stern - .80, yb - .42, 0.0])
    R = float(np.hypot(*(eye - foot)[:2]))
    rest = math.degrees(math.atan2(eye[1] - foot[1], eye[0] - foot[0]))
    want = 90.0                                                        # swung out: straight over the side
    now = want if out else rest
    paint = v.paint
    parts, moves = [], {}
    # the post: a box that stands on a wide foot, a ring on it, the arm
    h = top - .62
    parts += bolted(foot[0], foot[1], .98, .98, paint) + [cyl("DAVIT POST", paint, (foot[0], foot[1], .02), (foot[0], foot[1], h), .27, by(28, 16, 8)), cyl("SLEW RING", "gear", (foot[0], foot[1], h), (foot[0], foot[1], h + .09), .34, by(30, 18, 8))]
    if not light():
        for a in range(6):
            t = math.radians(60 * a + 30)
            c, s = math.cos(t), math.sin(t)
            g = slab("POST GUSSET", paint, [(.25, .02), (.47, .02), (.45, .08), (.27, .52), (.25, .52)], -.011, .011, .003, .008)
            parts.append(g.moved(E([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]), foot))
        parts += [cyl("SLEW MOTOR", "crate_blue", (foot[0] - .34, foot[1] - .16, h - .32), (foot[0] - .34, foot[1] - .16, h - .02), .085, by(18, 11, 6)), box("SLEW GEAR", paint, (.30, .24, .10), (foot[0] - .30, foot[1] - .14, h - .02), .02)]
        parts += small_winch((foot[0] - .02, foot[1] - .52, .92), 90, .62, paint) + [box("WINCH SHELF", paint, (.66, .62, .04), (foot[0], foot[1] - .50, .90), .008), across("WINCH BRACKET", paint, [(foot[1] - .78, .88), (foot[1] - .24, .88), (foot[1] - .24, .40)], foot[0] - .02, foot[0] + .02, .004, .02)]
        parts += power((foot[0] + .25, -w / 2 + .32, 0), 0, paint)
        parts += F.ladder(foot + [-.30, .0, .30], foot + [-.30, .0, h - .30], .34, "steel")
    # the arm, drawn along +x from the post, then turned
    z = top
    arm = [slab("DAVIT ARM", paint, [(-.62, z - .30), (.30, z - .56), (.95, z - .36), (R + .16, z - .05), (R + .20, z + .13), (R + .02, z + .20), (.2, z + .20), (-.55, z + .12)], -.15, .15, .025, .06, node="davit_arm"), cyl("ARM HUB", paint, (0, 0, h + .08), (0, 0, z - .26), .31, by(28, 16, 8), "davit_arm")]
    arm += sheave((R, 0, z + .02), (0, 1, 0), .15, .34, "davit_arm")
    if not light():
        arm += [slab("ARM WEB", paint, [(.10, z - .60), (.34, z - .60), (1.35, z - .27), (1.30, z - .20), (.12, z - .36)], s * .15, s * .19, .006, .02, node="davit_arm") for s in (1, -1)]
        arm += [wire([(-.10, 0, h + .1), (-.10, 0, z + .24), (R - .02, 0, z + .21)], .011, "davit_arm"), *sheave((-.10, 0, z + .20), (0, 1, 0), .09, .08, "davit_arm")]
        arm += [box("LOAD PLATE", "signal", (.42, .006, .15), (R * .55, -.153, z + .06), .001, "davit_arm"), pipe("ARM RAIL", "rail", [(.2, 0, z + .18), (.25, 0, z + .32), (R - .6, 0, z + .32), (R - .5, 0, z + .18)], .012, soft=.04, node="davit_arm")]
        p = []
        lamp = F.flood(p, "davit", (R - .32, .19, z - .10), (.3, .4, -1), .16, .11)
        for q in p:
            q.node = "davit_arm"
        arm += p
    else:
        lamp = None
    parts += put(arm, foot, z=now)
    head = foot + [R * math.cos(math.radians(now)), R * math.sin(math.radians(now)), 0]
    # the block and the wire, the boat
    d = E([head[0], head[1], eye[2] - down])
    parts += block(d, "boat", .80)
    parts += [wire([(head[0] + s * .05, head[1], z - .08), (d[0] + s * .05, d[1], d[2] + .30)], .010, "boat" if down < .01 else "body") for s in (1, -1)]
    boat, _ = held("fast_rescue_boat", v.long, crew=out)
    parts += put(boat, d - [hook[0], hook[1], hook[2]])
    # her cradle
    for x in (f.X(-2.3), f.X(1.2)):
        parts += cradle(x, .55 * f.k, lift + f.under(x, .55 * f.k) - .01, paint, yb)
    moves["davit_arm"] = Move(tuple(foot), (0, 0, 1), "turn", rest - now - 5, 120 - now, title="Boat davit: turn out")
    moves["boat_turn"] = Move((head[0], head[1], z), (0, 0, 1), "turn", -180, 180, on="davit_arm", title="Rescue boat: turn on her hook")
    moves["boat"] = Move((head[0], head[1], z), (0, 0, -1), "slide", -down, drop - down, on="boat_turn", title="Rescue boat: down")
    return _named(parts, moves, lamp and _turn_lamp(lamp, foot, now), "rescue")


def _turn_lamp(lamp, foot, a):
    from dataclasses import replace
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
    R = E([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
    return replace(lamp, at=tuple(R @ E(lamp.at) + foot), aim=tuple(R @ E(lamp.aim)))


def _named(parts, moves, lamp, pre):
    """Its moving parts under names of their own: a ship may carry more than one kind of boat."""
    from dataclasses import replace
    new = {n: f"{pre}_{n}" for n in moves}
    for p in parts:
        p.node = new.get(p.node, p.node)
    return Model(parts, (), [lamp] if lamp else [], {new[n]: replace(m, on=new.get(m.on, m.on)) for n, m in moves.items()})


# --------------------------------------------------------------------------------------------- the daughter craft's: two beams that slide out over the side
OUT = 3.35


def _d_sizes(v):
    _sp, lay = _laid("daughter_craft", v.long, False, ())
    f = lay.form
    lift = float(f.draught) + .30
    aft = E([f.X(-5.12), 0, f.Z(.95) + .11])
    fore = E([f.X(4.05), 0, _fore_z(f) + .20])
    return f, lift, aft, fore, float(f.whole)


def _fore_z(f):
    return f.top(f.X(4.05)) + .07


def _daughter(v):
    f, lift, aft, fore, B = _d_sizes(v)
    w = _d_room(v)[1]
    out, down, drop = _state(v, lift)
    yb = w / 2 - .95                                                   # she lies with her outer half over the side
    go = B / 2 + 1.35                                                  # so far the beams slide
    s = go if out else 0.0
    paint = v.paint
    zb = lift + max(aft[2], fore[2]) + 1.45                            # the beams' under side
    parts, moves = [], {}
    yi = -w / 2 + .42                                                  # the columns
    for P in (aft, fore):
        x = P[0]
        # a column of two flanges and a web, leaning beam housing on it, a knee between them
        parts += bolted(x, yi, .86, .80, paint)
        parts.append(across("DAVIT COLUMN", paint, [(yi - .27, .02), (yi + .27, .02), (yi + .20, zb + .02), (yi - .20, zb + .02)], x - .19, x + .19, .02, .02))
        parts.append(across("DAVIT KNEE", paint, [(yi + .15, zb - 1.05), (yi + .24, zb - 1.05), (yi + 1.35, zb - .02), (yi + 1.35, zb + .04), (yi + .15, zb + .04)], x - .09, x + .09, .012, .05))
        y1 = yb - .42
        parts += [across("BEAM HOUSING", paint, [(-w / 2 + .02, zb), (y1, zb), (y1, zb + .52), (-w / 2 + .02, zb + .52)], x + a, x + b, .010, .015) for a, b in ((-.26, -.20), (.20, .26))]
        parts += [across("BEAM HOUSING", paint, [(-w / 2 + .02, zb + q), (y1, zb + q), (y1, zb + q + .035), (-w / 2 + .02, zb + q + .035)], x - .25, x + .25, .006, .008) for q in (.0, .485)]
        if not light():
            for y in np.linspace(-w / 2 + .10, y1 - .06, by(5, 4, 2)):
                parts += [across("HOUSING RIB", paint, [(y - .03, zb - .02), (y + .03, zb - .02), (y + .03, zb + .54), (y - .03, zb + .54)], x + c * .29 - .03, x + c * .29 + .03, .004, .008) for c in (1, -1)]
            parts += [across("COLUMN RIB", paint, [(yi - .25, q), (yi + .25, q), (yi + .25, q + .02), (yi - .25, q + .02)], x - .23, x + .23, .004, .006) for q in np.arange(.75, zb - .3, .85)]
        # the beam that slides
        tail = -w / 2 + .12
        got = [across("DAVIT BEAM", paint, [(tail, zb + .06), (yb + .30, zb + .06), (yb + .34, zb + .16), (yb + .30, zb + .44), (tail, zb + .44)], x - .15, x + .15, .02, .03, "davit_beams")]
        got += sheave((x, yb, zb + .06), (1, 0, 0), .15, .20, "davit_beams")
        if not light():
            got += [across("BEAM HEAD", "signal", [(yb + .31, zb + .10), (yb + .36, zb + .10), (yb + .36, zb + .40), (yb + .31, zb + .40)], x - .16, x + .16, .008, .02, "davit_beams"), wire([(x, tail + .1, zb + .47), (x, yb + .12, zb + .46)], .012, "davit_beams")]
        parts += put(got, (0, s, 0))
        z = lift + P[2] - down
        parts += block((x, yb + s, z), "boat", .95)
        parts += [wire([(x + c * .05, yb + s, zb + .05), (x + c * .05, yb + s, z + .38)], .012, "boat" if down < .01 else "body") for c in (1, -1)]
    xa, xf = aft[0], fore[0]
    # what ties the two together, inboard: beams, a walkway with a rail, the winch and its pump
    parts += [kit.rbox("DAVIT TIE", paint, (xf - xa, .20, .24), ((xa + xf) / 2, yi, zb - .20), .02, by(2, 1, 1)), kit.rbox("DAVIT TIE", paint, (xf - xa, .16, .16), ((xa + xf) / 2, yi, 1.0), .02, by(2, 1, 1))]
    if not light():
        parts += [cyl("DAVIT BRACE", paint, (xa + .2, yi, 1.05), ((xa + xf) / 2, yi, zb - .3), .055), cyl("DAVIT BRACE", paint, (xf - .2, yi, 1.05), ((xa + xf) / 2, yi, zb - .3), .055)]
        m = (xa + xf) / 2
        parts += small_winch((m, yi + .10, 1.10), 0, 1.0, paint) + power((m + 1.4, yi - .02, 0), 0, paint) + power((m - 2.4, yi - .02, 0), 0, paint)
        parts += [wire([(m, yi + .1, 1.50), (m, yi, zb - .05), (x, yi, zb - .05)], .012) for x in (xa + .2, xf - .2)]
        # a platform at her side door, with steps
        a, b, z = f.X(-4.4), f.X(-3.0), lift + f.Z(.40) + .25
        y0, y1 = yi + .30, yb - B / 2 - .10
        if y1 - y0 > .35:
            parts += [box("BOARDING PLATFORM", "grating", (b - a, y1 - y0, .05), ((a + b) / 2, (y0 + y1) / 2, z), .006), *[cyl("PLATFORM LEG", paint, (q, y, 0), (q, y, z), .035) for q in (a + .06, b - .06) for y in (y0 + .05, y1 - .05)]]
            parts += F.rail([(a + .04, y1 - .02, z + .02), (a + .04, y0 + .02, z + .02), (b - .04, y0 + .02, z + .02)], 1.0, step=1.0)
            parts += F.ladder((b + .12, (y0 + y1) / 2, 0), (b + .02, (y0 + y1) / 2, z), .5, "steel")
    boat, _ = held("daughter_craft", v.long, crew=out)
    parts += put(boat, (0, yb + s, lift - down))
    for x in (f.X(-3.4), f.X(.2), f.X(2.6)):
        half = .62 * f.k
        q = lift + f.under(x, half) - .01
        parts.append(box("CRADLE BEAM", paint, (.18, yb + half + .1 - yi - .2, .14), (x, (yb + half + .1 + yi + .2) / 2 - .05, .07), .012))
        for c in (-1, 1):
            y = yb + c * half
            if y < w / 2 - .05:
                parts += [across("CRADLE POST", paint, [(y - .11, .12), (y + .11, .12), (y + .09, q - .06), (y - .09, q - .06)], x - .08, x + .08, .01, .02), across("CRADLE PAD", "rubber", [(y - .13, q - .08 + c * -.03), (y + .13, q - .08 + c * .03), (y + .13, q - .02 + c * .03), (y - .13, q - .02 - c * .03)], x - .13, x + .13, .015, .02)]
    moves["davit_beams"] = Move((0, 0, zb), (0, 1, 0), "slide", -s, go - s, title="Boat davit: beams out")
    moves["boat"] = Move(((xa + xf) / 2, yb + s, zb), (0, 0, -1), "slide", -down, drop - down, on="davit_beams", title="Daughter craft: down")
    lamp = None
    if not light():
        p = []
        lamp = F.flood(p, "davit", (xa + .5, yb - .45, zb - .06), (.2, .5, -1), .20, .14)
        parts += p + [box("LAMP ARM", paint, (.5, .05, .05), (xa + .25, yb - .45, zb + .06), .006)]
    return _named(parts, moves, lamp, "daughter")


# --------------------------------------------------------------------------------------------- the closed lifeboat's: a pair of arms
def _l_sizes(v):
    from .boat_lifeboats import HOOKS, _high, canopy
    _sp, lay = _laid("lifeboat_closed", v.long, False, ())
    f, hv = lay.form, lay.hull_v
    k = 1.25 if f.k < 1.3 else 1.6
    can = canopy(f, _high(hv))
    hooks = [E([x, 0, can.z(x) - .06 + .375 * k]) for x in (f.S(HOOKS[0]), f.S(HOOKS[1]))]
    return f, float(f.draught) + .55, hooks, float(f.whole), can


def _pair(v):
    f, lift, hooks, B, can = _l_sizes(v)
    w = _l_room(v)[1]
    out, down, drop = _state(v, lift)
    yb = -w / 2 + B / 2 + .85
    paint = v.paint
    top = lift + max(h[2] for h in hooks) + .62
    H = E([w / 2 - .46, .42])                                          # the hinge (y, z)
    head = E([yb, top])
    r = float(np.linalg.norm(head - H))
    a0 = math.degrees(math.asin((yb - H[0]) / r))
    a1 = math.degrees(math.asin(min(.94, (w / 2 + B / 2 + .35 - H[0]) / r)))
    turn = a1 - a0 if out else 0.0
    parts, moves = [], {}
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    T = E([[1, 0, 0], [0, c, s], [0, -s, c]])
    pivot = E([0, *H])
    swung = lambda P: T @ (E(P, float) - pivot) + pivot                                                 # noqa: E731
    now = swung((0, *head))
    yi = yb - B / 2 - .42                                              # behind her
    way = [(H[0], H[1]), (H[0] - .55, H[1] - .10), (yb, .24), (yi + .55, .42), (yi + .02, 1.05), (yi - .02, .5 * top), (yi + .10, top - .95), (yb - .55, top + .10), (yb + .05, top + .20)]
    out_, mid = bent(way, [.44, .40, .36, .42, .48, .44, .40, .34, .22], by(46, 26, 11))
    arms = []
    for h in hooks:
        x = h[0]
        arms.append(across("DAVIT ARM", paint, out_, x - .13, x + .13, .022 if not light() else .0, .02, "davit_arms", by(2, 1, 1)))
        arms += [cyl("ARM HUB", paint, (x - .20, *H), (x + .20, *H), .26, by(28, 16, 8), "davit_arms")]
        arms += sheave((x, yb, top), (1, 0, 0), .16, .12, "davit_arms")
        # the foot: two cheeks with the hinge pin
        parts += bolted(x, H[0], .80, .84, paint) + [across("HINGE CHEEK", paint, [(H[0] - .34, .02), (H[0] + .34, .02), (H[0] + .16, H[1] + .20), (H[0] - .16, H[1] + .20)], x + q - .025, x + q + .025, .006, .10) for q in (-.25, .25)]
        parts += [cyl("HINGE PIN", "steel", (x - .31, *H), (x + .31, *H), .09, by(20, 12, 6))]
        if not light():
            n, tt = len(mid), np.linalg.norm(np.diff(mid, axis=0), axis=1)
            d = np.gradient(mid, axis=0)
            nn = np.column_stack([-d[:, 1], d[:, 0]]) / np.linalg.norm(d, axis=1, keepdims=True)
            q = mid + nn * (-.27 if (nn[n // 2] @ (E([yb, 1.5]) - mid[n // 2])) > 0 else .27)
            arms.append(wire([*np.column_stack([np.full(n, x), q])[max(2, n // 10):int(n * .86)], (x, yb - .12, top + .12)], .013, "davit_arms"))
            for i in (int(n * .42), int(n * .62), int(n * .80)):
                arms += sheave((x, *q[i]), (1, 0, 0), .10, .10, "davit_arms") + [box("SHEAVE BRACKET", paint, (.16, .10, .10), (x, *((q[i] + mid[i]) / 2)), .01, "davit_arms")]
            arms += [box("ARM PAD", "rubber", (.26, .10, .55), (x, yi + .34, lift + .45), .02, "davit_arms")]
            # rungs up the arm's back
            arms += [pipe("ARM STEP", "steel", [(x - .11, yi - .24, z), (x - .11, yi - .36, z), (x + .11, yi - .36, z), (x + .11, yi - .24, z)], .010, soft=.02, node="davit_arms") for z in np.arange(1.1, top - 1.2, .32)] if x < 0 else []
    xa, xf = hooks[0][0], hooks[1][0]
    for p in arms:
        parts.append(p.moved(T, pivot - T @ pivot, node="davit_arms"))
    # on deck: the beams under it, the winch between the arms, the pump, a rail
    yo = -w / 2 + .20
    parts += [kit.rbox("DAVIT BED", paint, (xf - xa, .20, .18), ((xa + xf) / 2, H[0] - .10, .10), .02, by(2, 1, 1))] + [kit.rbox("DAVIT BED", paint, (.24, w - .7, .16), (x, -.05, .09), .02, by(2, 1, 1)) for x in (xa, xf)]
    if not light():
        m = (xa + xf) / 2
        parts += small_winch((m, yb, .02), 90, 1.0, paint) + power((xf - 1.25, yo + .22, 0), 0, paint)
        parts += [wire([(m, yb + .1, .30), (m, H[0] - .02, H[1]), (x, H[0], H[1])], .012) for x in (xa + .24, xf - .24)] + [q for x in (m,) for q in sheave((x, H[0] - .02, H[1] - .04), (0, 0, 1), .13, .08)]
        for x in (xa, xf):
            z = lift + f.under(x * .72, .3) - .03
            parts += [across("KEEL REST", paint, [(yb - .16, .15), (yb + .16, .15), (yb + .12, z - .06), (yb - .12, z - .06)], x * .72 - .10, x * .72 + .10, .012, .03), across("KEEL REST", "rubber", [(yb - .20, z - .07), (yb + .20, z - .07), (yb + .20, z - .01), (yb - .20, z - .01)], x * .72 - .14, x * .72 + .14, .012, .02)]
    for h in hooks:
        z = lift + h[2] - (top - now[2]) - down
        parts += block((h[0], now[1], z), "boat", .80, False)
        parts += [wire([(h[0] + q, now[1], now[2] - .12), (h[0] + q, now[1], z + .30)], .012, "boat" if down < .01 else "body") for q in (.05, -.05)]
    boat, _ = held("lifeboat_closed", v.long)
    zb = lift - (top - now[2]) - down
    parts += put(boat, (0, now[1], zb))
    if not light() and v.state == "home":                              # what keeps her on her place at sea
        for x in (f.S(-1.68), f.S(2.75)):
            over = [can.at(x, q, .015)[0] + [0, yb, lift] for q in np.linspace(3, 177, by(20, 12, 6))]
            P = [(x, H[0] - .30, .20), *over, (x, yi + .52, .28)]
            parts.append(kit.bar("GRIPE", "crate_blue", P, [(-.028, -.004), (.028, -.004), (.028, .004), (-.028, .004)], up=(1, 0, 0)))
    rest = drop - (top - now[2])
    moves["davit_arms"] = Move(tuple(pivot), (-1, 0, 0), "turn", -turn, a1 - a0 - turn, title="Lifeboat davit: arms out")
    moves["boat_level"] = Move(tuple(now), (1, 0, 0), "turn", -turn, a1 - a0 - turn, on="davit_arms", title="Lifeboat: hangs level (as far as the arms)")
    moves["boat"] = Move(tuple(now), (0, 0, -1), "slide", -down, max(.1, rest - down), on="boat_level", title="Lifeboat: down")
    return _named(parts, moves, None, "lifeboat")


# --------------------------------------------------------------------------------------------- the ramp over the stern
ANGLE = 35.0


def _ramp_sizes(v):
    _sp, lay = _laid("lifeboat_free_fall", v.long, False, ())
    return lay.form, float(lay.form.whole)


def _ramp(v):
    f, B = _ramp_sizes(v)
    a = math.radians(ANGLE)
    d, n = E([-math.cos(a), 0, -math.sin(a)]), E([-math.sin(a), 0, math.cos(a)])       # down the ramp, out of it
    L = v.long
    paint = v.paint
    under = f.Z(-.12) - .06                                            # her slide bars rest on the rails: so high over her own zero
    half = float(f.side(0.0, f.Z(-.12))) + .02
    keel = f.draught + .10
    # where her middle is: her bow just over the stern, her keel's lowest point free of the deck's edge
    foot = E([-.55, 0, .62 + keel * .55])                              # the rails' lower end
    mid = foot - d * (.50 * L) - n * under                             # her zero, on the rails
    gone = {"home": 0.0, "slip": .62 * L, "fall": None}[v.state]
    parts, moves = [], {}
    top = foot - d * (1.02 * L)
    for s in (1, -1):
        y = s * half
        parts += [kit.bar("RAMP RAIL", paint, [foot + [0, y, 0], top + [0, y, 0]], [(-.09, -.26), (.09, -.26), (.09, -.22), (.02, -.22), (.02, -.05), (.09, -.05), (.09, -.01), (-.09, -.01), (-.09, -.05), (-.02, -.05), (-.02, -.22), (-.09, -.22)] if not light() else [(-.09, -.26), (.09, -.26), (.09, -.01), (-.09, -.01)], up=tuple(n))]
        if not light():
            for q in np.linspace(.10, .82, by(6, 6, 3)):               # rollers she runs on
                p = foot - d * L * q + [0, y, 0]
                parts.append(cyl("RAMP ROLLER", "black", p - n * .055 - [0, .075, 0], p - n * .055 + [0, .075, 0], .055, by(16, 10, 5)))
    q0 = (.45 - foot[0]) / (L * math.cos(a))                           # the first legs stand on her deck, the rails reach over the edge
    qs = [q0, q0 + (.98 - q0) / 3, q0 + (.98 - q0) * 2 / 3, .98]
    for q in qs:
        p = foot - d * L * q - n * .26
        x = p[0]
        for s in (1, -1):
            b = E([p[0], s * half, p[2]])
            g = E([x, s * (half + .10), 0])
            parts.append(kit.bar("RAMP LEG", paint, [g + [0, 0, .02], b], [(-.09, -.09), (.09, -.09), (.09, .09), (-.09, .09)], up=(1, 0, 0)))
            parts += bolted(g[0], g[1], .46, .46, paint)
        parts.append(kit.bar("RAMP CROSS", paint, [(p[0], -half, p[2] - .06), (p[0], half, p[2] - .06)], [(-.07, -.07), (.07, -.07), (.07, .07), (-.07, .07)], up=(0, 0, 1)))
    if not light():
        ps = [foot - d * L * q - n * .26 for q in qs]
        for s in (1, -1):
            for p, q in zip(ps, ps[1:]):
                parts += [cyl("RAMP BRACE", paint, (p[0], s * (half + .09), .12), (q[0], s * (half + .03), q[2] - .15), .045)]
            t = foot - d * L * .05 - n * .26
            parts.append(cyl("RAMP BRACE", paint, (ps[0][0], s * (half + .02), ps[0][2] * .35), (t[0], s * half, t[2]), .06))
        parts.append(kit.bar("RAMP CROSS", paint, [foot - d * L * .05 - n * .30 + [0, y, 0] for y in (-half, half)], [(-.05, -.05), (.05, -.05), (.05, .05), (-.05, .05)], up=(0, 0, 1)))
        for p in ps[1:]:
            parts += [cyl("RAMP BRACE", paint, (p[0], -half, .15), (p[0], half, p[2] - .25), .040), cyl("RAMP BRACE", paint, (p[0], half, .15), (p[0], -half, p[2] - .25), .040)]
    # where people step in: a platform at her stern, stairs up to it
    e = mid - d * (L / 2 + .10)                                        # her stern's middle
    z = float(e[2]) + f.top(f.stern) * math.cos(a) - .05
    x0, x1 = float(e[0]) + .38, float(e[0]) + 1.75
    yw = half + .45
    parts += [box("RAMP PLATFORM", "grating", (x1 - x0, 2 * yw, .05), ((x0 + x1) / 2, 0, z), .006), *[box("PLATFORM EDGE", paint, (x1 - x0 + .06, .06, .16), ((x0 + x1) / 2, s * yw, z - .04), .01) for s in (1, -1)], *[box("PLATFORM EDGE", paint, (.06, 2 * yw + .06, .16), (x, 0, z - .04), .01) for x in (x0, x1)]]
    parts += [cyl("PLATFORM LEG", paint, (x, s * (yw - .05), 0), (x, s * (yw - .05), z - .05), .06, by(12, 8, 5)) for x in (x0 + .06, x1 - .06) for s in (1, -1)]
    xs = x1 + z / math.tan(math.radians(52))
    parts += K.stairs((xs, -yw + .55, 0), (x1 + .02, -yw + .55, z + .02), .75, max(3, int(z / .24)), paint, "signal") if not light() else [kit.bar("STAIRS", paint, [(xs, -yw + .55, .1), (x1, -yw + .55, z)], [(-.37, -.08), (.37, -.08), (.37, .08), (-.37, .08)], up=(0, 0, 1))]
    if not light():
        w = lambda *P: F.rail([(*q, z + .03) for q in P], 1.05, step=1.1, mat="signal")                 # noqa: E731
        parts += w((x0, yw - .03), (x1 - .03, yw - .03), (x1 - .03, -yw + 1.02)) + w((x0, -yw + .03), (x1 - .03, -yw + .03), (x1 - .03, -yw + .10))
        # a walk along each side of her for the crew that looks after her
        parts += [slab("RELEASE STOP", "red", [(top[0] - .1, top[2] - .30), (top[0] + .22, top[2] - .30), (top[0] + .22, top[2] + .35), (top[0] - .1, top[2] + .20)], -.14, .14, .02, .05), kit.bar("RAMP CROSS", paint, [(top[0] + .06, -half, top[2] - .2), (top[0] + .06, half, top[2] - .2)], [(-.08, -.08), (.08, -.08), (.08, .08), (-.08, .08)], up=(0, 0, 1))]
        parts += power((x1 + .55, yw - .55, 0), 180, paint)
        parts += F.lifebuoy((x1 + .0, .2, z + .62), (1, 0, 0), .30)
    boat, _ = held("lifeboat_free_fall", L)
    c, s = math.cos(a), math.sin(a)
    # her bow points aft and down
    T = E([[-c, 0, -s], [0, -1, 0], [-s, 0, c]])
    if gone is not None:
        at, now = mid + d * gone, T
        lo, hi = -gone, max(3.0, (v.tall + mid[2]) / math.sin(a) + 2) - gone
    else:                                                              # in the air: she has turned a little further, her bow meets the water first
        b = math.radians(47)
        now = E([[-math.cos(b), 0, -math.sin(b)], [0, -1, 0], [-math.sin(b), 0, math.cos(b)]])
        at = E([-.80 * L - .15 * v.tall, 0, -v.tall + .40 * L])
        lo, hi = -6.0, 6.0
        d = E([-math.cos(b), 0, -math.sin(b)])
    parts += [p.moved(now, at) for p in boat]
    moves["boat"] = Move(tuple(at), tuple(d), "slide", lo, hi, title="Lifeboat: down the ramp")
    return _named(parts, moves, None, "ramp")


# --------------------------------------------------------------------------------------------- the modules
def by_length(room):
    """A room that goes by the boat's length alone, worked out once per length: the frame asks for it at every place it tries on the deck (~50 times a change)."""
    @lru_cache(maxsize=256)
    def got(long):
        return room(SimpleNamespace(long=long))
    return lambda v: got(v.long)


@by_length
def _r_room(v):
    f, lift, hook, B = _r_sizes(v)
    return v.long + 2.2, B + .55, max(lift + hook[2] + 1.05, lift + 3.45) + .4


@by_length
def _d_room(v):
    f, lift, aft, fore, B = _d_sizes(v)
    return v.long + .3, B + 1.85, lift + max(aft[2], fore[2]) + 2.1


@by_length
def _l_room(v):
    _f, lift, hooks, B, _c = _l_sizes(v)
    return v.long + .3, B + 1.55, lift + max(h[2] for h in hooks) + 1.0


@by_length
def _ramp_room(v):
    f, B = _ramp_sizes(v)
    a = math.radians(ANGLE)
    return v.long * math.cos(a) + 4.8, B + 1.2, v.long * math.sin(a) + 4.6


def _around(room, dx=0.0):
    def of(v):
        l, w, h = room(v)
        return ((-l / 2 + dx, l / 2 + dx, -w / 2, w / 2, 0, h),)
    return of


def _ramp_rooms(v):
    l, w, h = _ramp_room(v)
    return ((-1.2, l - 1.6, -w / 2, w / 2, 0, h),)


def _long(lo, hi, usual, share):
    return (Number("long", "The boat's length", lo, hi, .1, "m", True, G),), {"long": lambda f: float(np.clip(share * f["length"], lo, usual))}


def _thing(i, label, make, room, ships, long, likes, mass, limits, **more):
    fields, auto = _long(*long)
    return Thing(i, label, make, where=more.pop("where", "edge"), over=True, likes=likes, ships=ships, weight=more.pop("weight", 1), size=room, rooms=more.pop("rooms", _around(room)), mass=mass, high=lambda v: 1.6, far="orange", limits=limits, asks=("tall",),
                 fields=(X, *([Field("side", "Side", (Option("port", "Port side"), Option("starboard", "Starboard side")), True, G)] if more.pop("sides", True) else []), *fields, more.pop("state", STATE), PAINT), auto=auto, **more)


RESCUE = _thing("rescue_davit", "Fast rescue boat in a turning davit", _rescue, _r_room, (35, 400), (6.0, 8.5, 7.2, .10), .85, lambda v: 2.4 + .42 * v.long, (40000, 12500, 1300), most=2)
DAUGHTER = _thing("daughter_davit", "Daughter craft under two sliding beams", _daughter, _d_room, (45, 400), (9.5, 12.5, 11.0, .16), .80, lambda v: 8 + .9 * v.long, (62000, 19000, 2600), most=2)
PAIR = _thing("lifeboat_davits", "Closed lifeboat between a pair of arms", _pair, _l_room, (55, 400), (5.0, 12.0, 8.6, .075), .9, lambda v: 3 + .75 * v.long, (50000, 16500, 1700), most=2)
RAMP = _thing("lifeboat_ramp", "Free-fall lifeboat on a ramp over the stern", _ramp, _ramp_room, (70, 500), (6.5, 12.0, 9.0, .075), .5, lambda v: 4 + .9 * v.long, (32000, 12000, 1000), where="stern", sides=False, rooms=_ramp_rooms,
              state=Field("state", "The boat", (Option("home", "On the ramp", 5), Option("slip", "Slides off", 1), Option("fall", "In the air", 1)), True, G))
MODULES = (RESCUE, DAUGHTER, PAIR, RAMP)
