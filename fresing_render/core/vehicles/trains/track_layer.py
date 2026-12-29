"""The machine that lays the track (task 0907c), invented, mixed from several real ones: a long beam that stands on a crawler in front and rests with its tail on the wagon behind it. On
top the sleepers travel forward on a belt, go down a chute between its two girders and are set down one by one behind the crawler; at its sides clamps lead the two rails from the
ballast up past all that, in and down onto the new sleepers. x = 0 the body's middle, z = 0 the top of the finished rails; ``u`` = metres ahead of the crawler's pivot, as in
``core/rail_lay``, where the rails' way is written down."""
from __future__ import annotations

import math

import numpy as np

from .. import machine_kit as M, words
from ... import rail_lay
from ..kit import FRONT, SIDE, TOP, circle, rect, revolve, rounded, tube
from ..machines import beacon
from ..train_frame import Body, End, Field, Gear, Number, Option, Thing
from ._look import LIMITS, Look, drawn
from ._works import BELT, C, KIND_WORDS, PITCH, TAIL, YELLOW, beam, box_beam, chain, grating, hazard, hung_bogie, kit_model, ladder, ram, rail_clamp, railing, ribs, roller, say, sign, ties, turned, work_lamp
from .gear_goods import along

FLOOR, TOP_ = 1.30, 2.35            # the girders between the cab and the belt's end: lower and upper edge
IN, OUT = 1.355, 1.50               # a girder from its inner to its outer face: sleepers 2.60 m long pass between
PLATED = -9.4                       # u: from the cab back to here the girder is plated and carries doors and names, behind it one sees its ribs
CHUTE = ((-6.25, 2.36), (-3.80, .08))       # u, z: the sleepers slide down here …
TABLE = (-3.36, -.02)                # … onto this level end, where the gripper fetches them
WAITS = -3.53                       # u of the one that waits there
GUIDES = (-4.55, -6.9, -9.3, -15.1, -17.4, -19.4)
BOGIE = -12.35                      # u of the bogie that hangs lifted while it works
KIND = Field("kind", "Sleepers", tuple(Option(i, t) for i, t in KIND_WORDS))


def profile(L):
    """The girder's lower and upper edge as functions of the way from its rear end."""
    low = lambda x: float(np.interp(x + L, (0, 4.6, 7.6, 10.6), (1.34, 1.72, 1.72, FLOOR)))                       # noqa: E731
    high = lambda x: float(np.interp(x + L, (0, 5.6), (1.80, TOP_)))                                             # noqa: E731
    return low, high


@drawn
def layer(v):
    s, L, X = Look(v, LIMITS["machine"], 0, drop=("GREASE NIPPLE", "HOSE END")), v.length / 2, lambda u: v.front_x + u
    low, high = profile(L)
    s.boxes += [((2 * L - 6, 3.0, .85), (3.0, 0, 1.85)), ((6, 2.4, .5), (-L + 3, 0, 1.85))]
    xs = [-L, -L + 4.6, -L + 5.6, -L + 7.6, -L + 10.6]
    under = [(x, low(x)) for x in (xs[0], xs[1], xs[3], xs[4])] + [(L, FLOOR)]
    over = [(-L, high(-L)), (-L + 5.6, TOP_), (L, TOP_)]
    if not v.near:
        s.both(M.slab("GIRDER", C, [*under, *over[::-1]], SIDE, IN, OUT, 0))
        s.box("BELT", "rubber", (-L + .15, X(CHUTE[0][0])), (-.8, .8), (BELT - .10, BELT), 0, 0)
        s.put(M.slab("CHUTE", C, [(X(CHUTE[0][0]), 2.36), (X(CHUTE[1][0]), .10), (X(CHUTE[1][0]) - .25, .10), (X(CHUTE[0][0]) - .25, 2.36)], SIDE, -.9, .9, 0))
        load(s, v, X)
        for u in GUIDES[:int(v.guides)]:
            guide(s, v, X(u), u, low)
        return s.ready()
    girders(s, v, L, X, low, high, under, over)
    inside(s, v, L, X, low, high)
    belt(s, v, L, X, high)
    chute(s, v, X)
    load(s, v, X)
    for k, u in enumerate(GUIDES[:int(v.guides)]):
        guide(s, v, X(u), u, low, k)
    dressing(s, v, L, X, low, high)
    return s.ready()


def girders(s, v, L, X, low, high, under, over):
    r = v.pick(.006, .004, 0)
    p = X(PLATED)
    # the open half: a web with flanges and ribs, and a joint plate where the plated half begins
    line_low, line_high = [q for q in under if q[0] < p] + [(p, low(p))], [q for q in over if q[0] < p] + [(p, high(p))]
    y = (IN + OUT) / 2
    s.both(M.slab("GIRDER WEB", C, [*line_low, *line_high[::-1]], SIDE, y - .007, y + .007, 0), along(line_low, y, OUT - IN, .022, "GIRDER FLANGE", C), along(line_high, y, OUT - IN, .022, "GIRDER FLANGE", C))
    ribs(s, "GIRDER RIB", C, np.linspace(-L + .30, p - .55, v.pick(14, 9, 2)), y + .007, OUT - .006, lambda x: low(x) + .012, lambda x: high(x) - .012)
    s.both(M.slab("GIRDER JOINT", C, rect(p - .16, low(p) + .02, p + .02, high(p) - .02, .01, 1), SIDE, y + .005, OUT + .012, r, seg=1))
    if v.close:
        for z in np.linspace(low(p) + .09, high(p) - .09, 8):
            for x in (p - .12, p - .05):
                s.both(M.bolt((x, OUT + .012, z), (0, 1, 0), .016))
    # the plated half: a smooth side with doors, its edges folded
    face = [(p, FLOOR), (L, FLOOR), (L, TOP_), (p, TOP_)]
    doors = [(X(a), X(b)) for a, b in ((-9.0, -8.1), (-7.85, -6.95), (-3.15, -2.45))]
    holes = [rounded([(a, 1.46), (b, 1.46), (b, 2.18), (a, 2.18)], .04, v.pick(4, 2, 1)) for a, b in doors]
    s.both(M.slab("GIRDER SIDE", C, rounded(face, .012, 2), SIDE, OUT - .012, OUT, r, holes=holes if v.close else (), seg=1),
           M.slab("GIRDER SIDE", C, face, SIDE, IN, IN + .010, 0),
           M.slab("GIRDER EDGE", C, rect(p, IN, L, OUT - .004, 0), TOP, TOP_ - .016, TOP_ + .002, 0), M.slab("GIRDER EDGE", C, rect(p, IN, L, OUT - .004, 0), TOP, FLOOR - .002, FLOOR + .018, 0))
    if not v.close:
        return
    for k, ((a, b), h) in enumerate(zip(doors, holes)):
        leaf = M.grown(h, -.006)
        s.both(M.slab("GIRDER DOOR", C, leaf, SIDE, OUT - .020, OUT + .002, .004, seg=2), M.slab("DOOR GAP", "black", M.grown(h, .02), SIDE, OUT - .024, OUT - .021, 0))
        for z in (1.62, 2.02):
            s.both(M.hinge((a + .035, OUT + .002, z), (0, 0, 1), (0, 1, 0), .08, .009, .03, C))
        s.both(M.slab("DOOR LATCH", "blackpaint", rect(b - .10, 1.77, b - .045, 1.89, .012, 2), SIDE, OUT + .001, OUT + .008, .002, seg=1), tube("DOOR LATCH", "zinc", [(b - .072, OUT + .012, 1.79), (b - .072, OUT + .022, 1.81), (b - .072, OUT + .022, 1.86)], .006, 8))
        if k < 2:
            for q in range(7):
                z = 1.56 + .040 * q
                s.both(M.slab("DOOR LOUVRE", C, [(OUT, z), (OUT + .012, z - .012), (OUT + .012, z - .016), (OUT, z + .016)], FRONT, a + .16, b - .16, 0))


def inside(s, v, L, X, low, high):
    """Between the girders: cross frames, oil tank, valve blocks and their pipes along the web."""
    a, b = X(-7.4), -L + .5
    xs = np.linspace(a, b, v.pick(9, 7, 2))
    for x in xs:
        z0, z1 = low(x) + .02, high(x) - .06
        s.put(beam("CROSS FRAME", C, (x, -IN, z0 + .06), (x, IN, z0 + .06), "I", .12, .09), beam("CROSS FRAME", C, (x, -IN, z1 - .05), (x, IN, z1 - .05), "I", .10, .08))
        s.close(beam("CROSS FRAME", C, (x, -IN, z0 + .10), (x, 0, z1 - .10), "L", .06, .06), beam("CROSS FRAME", C, (x, IN, z0 + .10), (x, 0, z1 - .10), "L", .06, .06))
    for q, w in zip(xs[:-1], xs[1:]):
        k = 1 if q > w else -1
        s.close(beam("WIND BRACE", C, (q, -IN + .05, low(q) + .05), (w, IN - .05, low(w) + .05), "L", .06, .06, up=(0, 0, k)))
    n = v.pick(10, 6, 3)
    # pipes and hoses in a bundle along the inside and below the girders
    for i, (y, z, r) in enumerate(((1.28, .22, .017), (1.28, .28, .017), (1.28, .34, .013), (1.28, .39, .013)) if v.close else ((1.28, .30, .05),)):
        s.both(tube("OIL PIPE", "zinc", [(X(-6.7), y, low(X(-6.7)) + z), (X(-9.8), y, low(X(-9.8)) + z), (X(-13.3), y, low(X(-13.3)) + z - .06), (-L + 4.6, y, 1.72 + z - .06), (-L + .8, y, low(-L + .8) + z - .06)], r, n))
    s.box("OIL TANK", "panel_grey", (X(-9.9), X(-8.6)), (-1.05, .15), (1.42, 2.14), .05, 3)
    s.put(revolve("TANK CAP", "black", [(0, 0), (.07, 0), (.07, .05), (.05, .06), (0, .06)], v.pick(20, 12, 5), "z").moved(t=(X(-9.0), -.4, 2.14)))
    s.box("VALVE BLOCK", "castiron", (X(-8.3), X(-7.7)), (-.9, -.2), (1.5, 1.72), .01, 1)
    if v.close:
        for k in range(6):
            x = X(-8.24) + .095 * k
            s.box("VALVE", "greypaint", (x, x + .06), (-.80, -.30), (1.72, 1.82), .008, 1)
            s.put(M.hose([(x + .03, -.24, 1.62), (x + .03, .1, 1.50 - .02 * k), (x + .1, .8, 1.46), (x + .3, 1.2, 1.55)], .012, ends=False))
    # the arms' root at the tail: a cross beam the fork is bolted to
    s.box("TAIL BEAM", C, (-L, -L + .30), (-IN, IN), (1.34, 1.80), .012, 2)


def belt(s, v, L, X, high):
    a, b = -L + .20, X(CHUTE[0][0]) - .05
    n = v.pick(18, 9, 4)
    for y in (.52, -.52):
        s.box("BELT", "rubber", (a, b), (y - .20, y + .20), (BELT - .012, BELT), .004, 1)
        s.box("BELT", "rubber", (a, b), (y - .20, y + .20), (BELT - .165, BELT - .153), .004, 1)
        for x in (a, b):
            s.put(revolve("BELT DRUM", "rubber", [(0, -.20), (.082, -.20), (.082, .20), (0, .20)], n, "y").moved(t=(x, y, BELT - .082)))
    for y in (.88, -.88, .14, -.14) if v.close else (.88, -.88):
        s.put(beam("BELT FRAME", C, (a - .05, y, BELT - .10), (b + .05, y, BELT - .10), "U", .15, .055, up=(0, 0, 1)))
    if v.close:
        for x in np.arange(a + .3, b - .1, .46):
            s.put(tube("BELT ROLLER", "worn", [(x, -.86, BELT - .045), (x, .86, BELT - .045)], .030, 8))
    for x in np.linspace(a + .15, b - .4, v.pick(9, 6, 2)):          # it stands on the girders in front, on legs over the sloping tail
        h = high(x) if x < -L + 5.6 else TOP_
        s.put(beam("BELT CROSS BEAM", C, (x, -OUT + .05, BELT - .21), (x, OUT - .05, BELT - .21), "box", .06, .08))
        if BELT - .24 - h > .03:
            s.both(beam("BELT LEG", C, (x, 1.42, h), (x, 1.42, BELT - .19), "box", .07, .07, up=(1, 0, 0)))
    s.both(beam("SLEEPER GUIDE", YELLOW, (a + .1, 1.36, BELT + .10), (b - .2, 1.36, BELT + .10), "box", .10, .012))
    s.both(beam("SLEEPER GUIDE", YELLOW, (a + .1, 1.36, BELT + .10), (a - .28, 1.44, BELT + .10), "box", .10, .012))    # its end opens like a funnel: the next wagon's belt has none, the gantry's claws need the room there
    for x in np.linspace(a + .3, b - .5, v.pick(10, 6, 2)):
        s.both(M.slab("GUIDE POST", C, [(1.355, BELT - .20), (1.415, BELT - .20), (1.385, BELT + .15), (1.367, BELT + .15)], FRONT, x - .03, x + .03, 0))
    # the belt's motor, at its front end
    s.put(turned("BELT MOTOR", "castiron", [(0, 0), (.10, 0), (.10, .05), (.075, .06), (.075, .24), (.05, .26), (0, .26)], n).moved(M._turn((0, 1, 0)), (b, .90, BELT - .082)))
    # over its end a portal with the arm that hands the sleepers on, one at a time
    x = b - .55
    s.both(box_beam("HAND-OVER POST", C, (x, 1.43, TOP_), (x, 1.43, 3.18), .14, .12, up=(1, 0, 0)))
    s.put(box_beam("HAND-OVER BEAM", C, (x, -1.475, 3.15), (x, 1.475, 3.15), .20, .16))
    s.both(M.slab("HAND-OVER FINGER", C, rounded([(x - .06, 3.10), (x + .08, 3.12), (x + .74, 2.90), (x + .80, 2.62), (x + .70, 2.62), (x + .64, 2.82), (x - .02, 2.96)], .03, v.pick(3, 1, 1)), SIDE, .50, .56, v.pick(.004, 0, 0), seg=1))
    s.both(ram("HAND-OVER RAM", (x + .02, .72, 3.22), (x + .60, .72, 2.95), .030, .30))
    s.both(tube("HAND-OVER PIN", "zinc", [(x + .60, .46, 2.93), (x + .60, .78, 2.93)], .020, v.pick(12, 6, 4)))


def slope():
    (u0, z0), (u1, z1) = CHUTE
    return math.atan2(z1 - z0, u1 - u0), math.hypot(u1 - u0, z1 - z0)


def chute(s, v, X):
    (u0, z0), (u1, z1) = CHUTE
    a, _long = slope()
    t = np.array([math.cos(a), 0, math.sin(a)])
    n = np.array([-math.sin(a), 0, math.cos(a)])                    # out of the slope, up
    P, Q = np.array([X(u0), 0, z0]), np.array([X(u1), 0, z1])
    for y in (.95, -.95):
        s.put(beam("CHUTE SIDE", C, P + [0, y, 0] - n * .10, Q + [0, y, 0] - n * .10, "U", .17, .06, up=n))
    for y in (.45, -.45):                                           # two chains with dogs carry them down
        s.put(beam("CHUTE RAIL", "scuffed", P + [0, y, 0] - n * .055, Q + [0, y, 0] - n * .055, "box", .06, .09, up=n), beam("CHUTE CHAIN", "greased", P + [0, y, 0] - n * .012, Q + [0, y, 0] - n * .012, "box", .022, .045, up=n))
        for e in (P, Q):
            s.put(turned("CHUTE SPROCKET", "castiron", [(0, -.03), (.10 if e is P else .08, -.03), (.10 if e is P else .08, .03), (0, .03)], v.pick(18, 10, 5)).moved(M._turn((0, 1, 0)), e + [0, y, 0] - n * .10))
        if v.close:
            for d in np.arange(.10, _long, .355):
                q = P + t * d + [0, y, 0]
                s.put(M.slab("CHUTE DOG", "worn_steel", [(-.03, 0), (.03, 0), (.012, .075), (-.012, .075)], SIDE, -.02, .02, 0).moved(np.stack([t, [0, 1.0, 0], n], 1), q))
    for d in np.linspace(.25, _long - .2, v.pick(5, 4, 1)):
        q = P + t * d - n * .16
        s.put(beam("CHUTE CROSS BEAM", C, q + [0, -.95, 0], q + [0, .95, 0], "box", .07, .07, up=n))
    s.put(tube("CHUTE SHAFT", "worn", [Q + [0, -1.02, 0] - n * .10, Q + [0, 1.02, 0] - n * .10], .025, v.pick(12, 6, 4)))
    # its level end: two skids and two sides, a lip in front that stops the sleeper
    line = lambda d: [(X(u1) - .10, z1 + .093 - d), (X(u1) + .06, TABLE[1] + .006 - d), (X(u1) + .10, TABLE[1] - d), (X(TABLE[0]), TABLE[1] - d)]                                  # noqa: E731
    for y, w in ((.45, .045), (.95, .03)):
        s.both(M.slab("CHUTE TABLE", "scuffed" if y < .5 else C, [*line(.004), *line(.034)[::-1]], SIDE, y - w, y + w, 0))
    s.both(M.slab("CHUTE LIP", "worn_steel", rect(X(TABLE[0]) - .012, TABLE[1] - .034, X(TABLE[0]), TABLE[1] + .035, 0), SIDE, .38, .98, 0))
    s.put(box_beam("CHUTE CROSS BEAM", C, (X(TABLE[0]) - .05, -.95, TABLE[1] - .042), (X(TABLE[0]) - .05, .95, TABLE[1] - .042), .016, .07, .004))
    # two rams from a beam under its upper half lift its lower end: beside them the sleepers could not pass
    m = P + t * (_long * .62) - n * .20
    s.put(box_beam("CHUTE ANCHOR", C, (X(u0) - .05, -IN - .01, 1.42), (X(u0) - .05, IN + .01, 1.42), .16, .14))
    s.both(ram("CHUTE RAM", (X(u0) + .06, .74, 1.42), m + [0, .74, 0], .045, .6, across=(0, 1, 0)), M.slab("CHUTE LUG", C, rounded([(m[0] - .09, m[2] + .12), (m[0] + .09, m[2] + .02), (m[0] + .04, m[2] - .06), (m[0] - .05, m[2] - .05)], .02, 2), SIDE, .80, .82, 0))
    s.both(M.slab("CHUTE BRACKET", C, [(X(u0) - .22, 2.02), (X(u0) + .16, 2.02), (X(u0) + .10, 2.34), (X(u0) - .22, 2.34)], SIDE, .98, 1.02, 0))


def load(s, v, X):
    """The sleepers on the belt and down the chute."""
    n = int(v.on_belt)
    if not n:
        return
    lv = {"close": "near", "near": "mid", "light": "far"}[v.level]
    a, long = slope()
    (u0, z0), _q = CHUTE
    rest = {"close": "mid", "near": "far", "light": "far"}[v.level]
    down = [(X(u0) + math.cos(a) * d - .0, z0 + math.sin(a) * d, a, 0.0) for d in np.arange(.2775, long - .15, .355)] + [(X(WAITS), TABLE[1], 0.0, 0.0)]      # one between every two dogs, the last one waits for the gripper
    if v.near:                                                      # the upper ones stand between the girders
        s.put(ties(v.kind, down[-5:], lv), ties(v.kind, down[:-5], rest))
    first = X(CHUTE[0][0]) - .42
    room = int((first + v.length / 2 - .25) / PITCH)
    row = [(first - PITCH * k, BELT, 0.0, 0.0) for k in range(min(n, room))]
    s.put(ties(v.kind, row[:15], lv if v.close else rest), ties(v.kind, row[15:], rest))


def guide(s, v, x, u, low, k=0):
    """An arm under each girder with a clamp that holds the rail where it has to pass: out and in by one ram, up and down by the other."""
    (y, z), (y1, z1) = rail_lay.rail([u, u - .2])
    way, tilt = math.atan2((y - y1), .2), math.atan2((z - z1), .2)
    top = np.array([x - .62, 1.44, low(x - .62) + .02])            # outside the sleepers that come down the chute
    end = np.array([x, y, z + .245])
    if not v.near:
        s.both(tube("GUIDE ARM", C, [top, end], .08, 4), rail_clamp(v, (x, y, z)))
        return
    s.both(rail_clamp(v, (x, y, z), 1, way, tilt))
    n = v.pick(20, 10, 5)
    # a foot under the girder, the arm (a box beam, thinner to its end), the inner tube with the clamp's eye
    s.both(M.slab("GUIDE FOOT", C, rect(top[0] - .22, 1.34, top[0] + .22, 1.545, .015, 1), TOP, top[2] - .045, top[2] - .015, .003, seg=1))
    for q in (.084, -.084):
        s.both(M.slab("GUIDE EAR", C, rounded([(top[0] - .16, top[2] - .03), (top[0] + .16, top[2] - .03), (top[0] + .08, top[2] - .25), (top[0] - .08, top[2] - .25)], [0, 0, .07, .07], v.pick(5, 2, 1)), SIDE, top[1] + q - .012, top[1] + q + .012, 0))
    a = top - [0, 0, .15]
    e = end + [0, 0, .06]
    t = (e - a) / np.linalg.norm(e - a)
    long = np.linalg.norm(e - a)
    side = np.cross(t, [0, 0, 1.0])
    side /= np.linalg.norm(side)
    up = np.cross(side, t)
    side_in = side * (1 if side[1] > 0 else -1)
    s.both(box_beam("GUIDE ARM", C, a - t * .10, a + t * long * .66, .21, .13, .016, up), box_beam("GUIDE TUBE", "scuffed", a + t * long * .5, e + t * .02, .140, .046, .010, up), M.pin(a - side * .12, a + side * .12, .036))
    s.both(M.slab("GUIDE COLLAR", C, rect(-.128, -.088, .128, .088, .012, 1), M.FLAT, -.045, .045, .003, seg=1).moved(np.stack([up, side, np.cross(up, side)], 1), a + t * long * .66))
    s.both(ram("GUIDE RAM", a + side * .0 + up * .165 + t * .14, e - t * .10 + up * .115, .040, long * .42, way=up, across=side))
    b = np.array([x - .10, 1.385, low(x) + .01])
    s.both(ram("GUIDE LIFT", b, a + t * long * .60 + up * .06 - side_in * .115, .042, .45, way=(1, 0, 0), across=(0, 1, 0)))
    s.both(M.slab("GUIDE LIFT EAR", C, rounded([(b[0] - .07, b[2] + .03), (b[0] + .07, b[2] + .03), (b[0] + .04, b[2] - .06), (b[0] - .04, b[2] - .06)], .02, 2), SIDE, 1.425, 1.445, 0), M.slab("GUIDE LIFT EAR", C, rounded([(b[0] - .07, b[2] + .03), (b[0] + .07, b[2] + .03), (b[0] + .04, b[2] - .06), (b[0] - .04, b[2] - .06)], .02, 2), SIDE, 1.325, 1.345, 0))
    if v.close:
        p, q = M.port(a + up * .165 + t * .14, e - t * .10 + up * .115, .040, long * .42, .10, up), M.port(b, a + t * long * .60 + up * .06 - side_in * .115, .042, .45, .10, (1, 0, 0))
        for at, way_ in ((p, up), (q, np.array([1.0, 0, 0]))):
            s.both(M.hose([at, at + way_ * .10 + [0, 0, .06], [at[0] - .22, 1.345, low(x) + .02], [at[0] - .34, 1.345, low(x) + .14]], .010))


def dressing(s, v, L, X, low, high):
    """The platform behind the cab, lamps, lettering, stripes, what is clipped to the sides."""
    a = X(-2.12)
    s.put(grating(v, a - 1.0, a, -IN + .02, IN - .02, TOP_ + .01), railing(v, [(a - .98, IN - .06, TOP_ + .01), (a - .98, -IN + .06, TOP_ + .01)], 1.0))
    s.both(railing(v, [(a - .05, OUT - .05, TOP_ + .01), (X(-5.3), OUT - .05, TOP_ + .01)], 1.0))
    m = kit_model()
    lamps_ = [(X(-3.6), 1.43, 1.24, (.25, .25, -1)), (X(-6.1), 1.43, 1.24, (.5, .35, -1)), (X(-11.0), 1.43, low(X(-11.0)) - .06, (.3, .35, -1)), (X(-16.3), 1.43, low(X(-16.3)) - .06, (-.3, .35, -1))]
    for i, (x, y, z, to) in enumerate(lamps_):
        for k in (1, -1):
            work_lamp(m, f"work_{i + 1}.{'L' if k > 0 else 'R'}", (x, k * y, z), (to[0], k * to[1], to[2]), (.15, .11, .06))
    for k in (1, -1):
        work_lamp(m, f"belt.{'L' if k > 0 else 'R'}", (X(CHUTE[0][0]) - .50, k * 1.1, 3.34), (1, 0, -.75), (.15, .11, .06))
    beacon(m, (X(CHUTE[0][0]) - .60, 0, 3.26))
    s.out += m.parts
    s.lamps += m.lamps
    for sgn in (1, -1):
        o = (0, sgn, 0)
        s.put(words.strip("name", .21, 2.6, (X(-5.0), sgn * OUT, 2.02), o, "auto", name="MACHINE NAME", lift=.002), words.strip("number", .11, 1.8, (X(-5.0), sgn * OUT, 1.62), o, "auto", name="MACHINE NUMBER", lift=.002))
        s.logo.append((sgn, X(-9.62) - 1.3, low(X(-10.9)) + .42, .9, .40, OUT + .001))
        s.put(M.slab("MARK PLATE", C, rect(X(-10.92) - .5, low(X(-10.9)) + .18, X(-10.92) + .5, low(X(-10.9)) + .66, .01, 1), SIDE, min(sgn * (OUT - .012), sgn * OUT), max(sgn * (OUT - .012), sgn * OUT), 0))
        s.put(hazard((L - .20, sgn * (OUT + .001), 1.40), (-sgn, 0, 0), (0, 0, 1), .36, .16), hazard((-L + .16, sgn * (IN + .147), 1.60), (-sgn, 0, 0), (0, 0, 1), .28, .30))
        if v.close:
            for u in (-3.9, -8.55, -2.8):
                s.put(sign("warn", .15, (X(u), sgn * (OUT + .003), 1.40), o))
            s.put(say("KEEP CLEAR - SLEEPERS COMING DOWN", .062, (X(-6.0), sgn * (OUT + .001), 1.40), o))
            s.put(sign("round", .13, (X(-6.0) + sgn * 1.50, sgn * (OUT + .001), 1.40), o))
    # a cable tray along the outside of the open half, its cables in it; a fire extinguisher; a hose reel
    if v.close:
        tray = [(x, 1.485, low(x) + .13) for x in np.linspace(X(-9.8), -L + .5, 9)]
        s.both(*[tube("CABLE", "hose", [np.array(p) + [0, .012, .022 * k] for p in tray], .010, 6) for k in range(3)])
        for x in np.linspace(X(-10.0), -L + .7, 12):
            s.both(M.slab("CABLE CLIP", "zinc", rect(x - .012, low(x) + .105, x + .012, low(x) + .20, .003, 1), SIDE, 1.475, 1.512, 0))
    # along the plated side: folded edges, straps over its joints, pipes in clips, boxes with switches, a stop button, lifting eyes
    p = X(PLATED)
    s.both(beam("SIDE EDGE", C, (p, OUT + .010, FLOOR + .035), (L, OUT + .010, FLOOR + .035), "box", .05, .022), beam("SIDE EDGE", C, (p, OUT + .010, TOP_ - .03), (L, OUT + .010, TOP_ - .03), "box", .045, .022))
    for u in (-6.62, -3.42):
        s.both(M.slab("SIDE STRAP", C, rect(X(u) - .045, FLOOR + .06, X(u) + .045, TOP_ - .055, .006, 1), SIDE, OUT - .001, OUT + .008, v.pick(.002, 0, 0), seg=1))
        s.close(*[M.bolt((X(u) + q, OUT + .008, h), (0, 1, 0), .011) for q in (-.025, .025) for h in np.linspace(FLOOR + .12, TOP_ - .12, 6)], both=True)
    for i, h in enumerate((2.255, 2.225) if v.close else ()):
        s.both(tube("SIDE PIPE", "zinc" if i else "hose", [(p + .15, OUT + .016, h), (X(-2.4), OUT + .016, h)], .010, 7))
    if v.close:
        s.both(*[M.slab("PIPE CLIP", "zinc", rect(x - .010, 2.205, x + .010, 2.275, .003, 1), SIDE, OUT, OUT + .030, 0) for x in np.arange(p + .3, X(-2.4), .72)])
        for u, w, h0, h1 in ((-3.72, .20, 1.52, 1.86), (-6.36, .17, 1.70, 1.98)):
            x = X(u)
            s.both(M.slab("SWITCH BOX", "panel_grey", rect(x - w / 2, h0, x + w / 2, h1, .012, 2), SIDE, OUT, OUT + .075, .005, seg=2), tube("SWITCH CABLE", "hose", [(x, OUT + .035, h1), (x, OUT + .030, 2.215)], .009, 6))
            s.both(*[turned("SWITCH BUTTON", m_, [(0, 0), (.014, 0), (.014, .010), (0, .012)], 10).moved(M._turn((0, 1, 0)), (x + q, OUT + .075, h)) for q, h, m_ in ((-.04, h1 - .08, "tap_red"), (.04, h1 - .08, "greypaint"), (-.04, h1 - .15, "black"), (.04, h1 - .15, "black"))])
        for u in (-9.25, -2.32):                                     # stop buttons on yellow boxes, lifting eyes with red shackles
            x = X(u)
            s.both(M.slab("STOP BOX", YELLOW, rect(x - .045, 1.56, x + .045, 1.67, .01, 2), SIDE, OUT, OUT + .045, .004, seg=1), turned("STOP BUTTON", "tap_red", [(0, 0), (.016, 0), (.016, .015), (.027, .018), (.027, .028), (.018, .036), (0, .038)], 18).moved(M._turn((0, 1, 0)), (x, OUT + .045, 1.615)))
            s.both(M.slab("LIFT EYE", C, rounded([(x - .07, 1.98), (x + .07, 1.98), (x + .045, 2.12), (x - .045, 2.12)], .03, 3), SIDE, OUT, OUT + .025, .003, seg=1), tube("SHACKLE", "tap_red", [(x - .030, OUT + .036, 2.075), (x - .034, OUT + .040, 2.01), (x, OUT + .044, 1.965), (x + .034, OUT + .040, 2.01), (x + .030, OUT + .036, 2.075)], .010, 8, spline=3), tube("SHACKLE", "zinc", [(x - .046, OUT + .036, 2.075), (x + .046, OUT + .036, 2.075)], .012, 8))
    for y in (1.0,):
        s.put(revolve("FIRE EXTINGUISHER", "tap_red", [(0, 0), (.075, 0), (.080, .02), (.080, .40), (.05, .47), (.022, .49), (.022, .53), (0, .53)], v.pick(20, 10, 5), "z").moved(t=(a - .88, y, TOP_ + .06)))


# ------------------------------------------------------------------------------------------------- the crawler
@drawn
def crawler(v):
    """Two tracks on the levelled ballast, between the two rails that lie ready; a cross yoke with the ball joint the machine turns on."""
    s, g = Look(v, LIMITS["bogie"], 0, drop=("BOLT",)), rail_lay.GROUND
    half, r, y, w = 1.12, .355, 1.05, .52                           # from the pivot to a sprocket's middle, round it, a track's middle, its width
    s.boxes += [((2 * (half + r), w, 2 * r + .10), (0, k * y, g + r + .05)) for k in (1, -1)]
    z = g + r + .045
    loop = [(half + r * math.sin(a), z + r * math.cos(a)) for a in np.linspace(0, math.pi, v.pick(15, 9, 5))] + [(-half - r * math.sin(a), z - r * math.cos(a)) for a in np.linspace(0, math.pi, v.pick(15, 9, 5))]
    if not v.near:
        s.both(M.slab("CRAWLER", "castiron", loop, SIDE, y - w / 2, y + w / 2, 0))
        s.box("CRAWLER YOKE", C, (-.3, .3), (-y, y), (.18, .62), 0, 0)
        s.box("CRAWLER POST", C, (-.35, .35), (-.45, .45), (.55, 1.3), 0, 0)
        return s.ready()
    # the shoes: one shape, set round the loop
    P = np.array(loop + loop[:1])
    d = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    n = v.pick(int(v.shoes), 30, 8)
    step = d[-1] / n
    at = lambda q: np.array([np.interp(q % d[-1], d, P[:, i]) for i in (0, 1)])                                   # noqa: E731
    shoe = [(-step * .48, 0), (step * .48, 0), (step * .48, .016), (step * .12, .016), (step * .06, .045), (-step * .06, .045), (-step * .12, .016), (-step * .48, .016)]
    for i in range(n):
        q = step * i
        a, b = at(q - step * .4), at(q + step * .4)
        t = (b - a) / np.linalg.norm(b - a)
        R = np.array([[t[0], 0, -t[1]], [0, 1, 0], [t[1], 0, t[0]]])
        s.both(M.slab("TRACK SHOE", "worn_steel" if i % 7 else "castiron", shoe, SIDE, -w / 2, w / 2, 0).moved(R, (at(q)[0], y, at(q)[1])))
        if v.close:
            s.both(M.slab("TRACK LINK", "castiron", rect(-step * .52, -.075, step * .52, -.002, .02, 1), SIDE, -.075, -.045, 0).moved(R, (at(q)[0], y, at(q)[1])), M.slab("TRACK LINK", "castiron", rect(-step * .52, -.075, step * .52, -.002, .02, 1), SIDE, .045, .075, 0).moved(R, (at(q)[0], y, at(q)[1])))
    m = v.pick(26, 14, 6)
    for x, mat in ((half, "castiron"), (-half, "castiron")):
        teeth = [(q * math.cos(a), q * math.sin(a)) for a, q in ((2 * math.pi * (k + e) / 12, h) for k in range(12) for e, h in ((-.24, r - .085), (-.12, r - .035), (.12, r - .035), (.24, r - .085)))] if x > 0 else circle(0, 0, r - .075, m)
        s.both(M.slab("TRACK WHEEL", mat, teeth, SIDE, y - .038, y + .038, 0).moved(t=(x, 0, z)), turned("TRACK DRIVE", C, [(0, 0), (.17, 0), (.17, .06), (.13, .09), (.13, .12), (0, .12)], m).moved(M._turn((0, 1, 0)), (x, y + .10, z)))
    for x in np.linspace(-half + .36, half - .36, 5):
        s.both(turned("TRACK ROLLER", "castiron", [(0, -.15), (.085, -.15), (.085, .15), (0, .15)], v.pick(16, 9, 5)).moved(M._turn((0, 1, 0)), (x, y, g + .045 + .165)))
    frame = rounded([(-half + .10, z - .10), (half - .10, z - .10), (half - .05, z + .06), (half - .38, z + .20), (-half + .38, z + .20), (-half + .05, z + .06)], .04, v.pick(4, 2, 1))
    s.both(M.slab("TRACK FRAME", C, frame, SIDE, y - .17, y + .235, v.pick(.008, .004, 0), seg=v.pick(2, 1, 1)))
    s.close(*[M.slab("TRACK STEP", "galv", rect(k * .45 - .16, z + .205, k * .45 + .16, z + .215, .01, 1), SIDE, y + .02, y + .20, 0) for k in (1, -1)], both=True)
    # the yoke across, the slewing ring, the post up into the machine
    s.put(M.slab("CRAWLER YOKE", C, [(-y - .02, z + .02), (y + .02, z + .02), (y + .02, z + .20), (.55, z + .52), (-.55, z + .52), (-y - .02, z + .20)], FRONT, -.27, .27, v.pick(.012, .006, 0), seg=v.pick(2, 1, 1)))
    top = z + .52
    s.put(turned("SLEWING RING", "greased", [(0, top), (.44, top), (.44, top + .035), (.41, top + .045), (.41, top + .060), (.44, top + .070), (.44, top + .105), (0, top + .105)], v.pick(40, 20, 8)),
          M.slab("CRAWLER POST", C, rounded([(-.52, top + .105), (.52, top + .105), (.66, 1.30), (-.66, 1.30)], .02, 2), FRONT, -.34, .34, v.pick(.012, .006, 0), seg=1))
    if v.close:
        for k in range(16):
            a = 2 * math.pi * k / 16
            s.put(M.bolt((.425 * math.cos(a), .425 * math.sin(a), top + .035), (0, 0, 1), .014))
    for k in (1, -1):                                               # level: four rams from the yoke to the machine
        s.both(ram("LEVEL RAM", (k * .20, .92, z + .25), (k * .62, 1.12, 1.24), .050, .40))
        s.both(M.slab("LEVEL EAR", C, rounded([(k * .62 - .10, 1.30), (k * .62 + .10, 1.30), (k * .62 + .05, 1.18), (k * .62 - .05, 1.18)], .02, 2), SIDE, 1.055, 1.075, 0), M.slab("LEVEL EAR", C, rounded([(k * .62 - .10, 1.30), (k * .62 + .10, 1.30), (k * .62 + .05, 1.18), (k * .62 - .05, 1.18)], .02, 2), SIDE, 1.165, 1.185, 0))
        s.close(M.hose([(k * .25, .3, 1.28), (k * .42, .55, 1.0), (k * .34, .78, .62), (k * .30, .90, .36)], .015), M.hose([(k * .20, .3, 1.28), (k * .38, .60, .95), (k * .55, .85, .45), (k * .80, 1.0, .16)], .015), both=True)
    s.both(M.slab("BALLAST GUARD", "rubber", rect(half + r + .03, z - .28, half + r + .045, z + .12, 0), SIDE, y - w / 2, y + w / 2, 0), beam("BALLAST GUARD", C, (half + r - .30, y, z + .32), (half + r + .06, y, z + .12), "box", .02, w))
    return s.ready()


# ------------------------------------------------------------------------------------------------- under it
@drawn
def lay_unit(v):
    """What sets the sleepers down: a blade that levels the ballast, a gripper that takes each one at both ends, lifts it off the chute and presses it into its place. x = 0 its front."""
    s, g = Look(v, LIMITS["works"], 0, drop=("BOLT", "HOSE CLIP")), rail_lay.GROUND
    a = -1.05                                                       # here the sleeper goes down: ``rail_lay.SET``
    s.boxes += [((1.2, 2.6, .9), (a, 0, .55))]
    n = v.pick(20, 10, 5)
    # ---- the blade: curved, with wings, on two arms
    q = [(-.10 - .16 * math.sin(t) ** 1.0, g + .02 + .30 * (1 - math.cos(t))) for t in np.linspace(0, 1.45, v.pick(9, 5, 3))]
    blade = [*q, *[(x - .018, z + .004) for x, z in q[::-1]]]
    s.put(M.slab("LEVEL BLADE", C, blade, SIDE, -1.46, 1.46, 0), M.slab("BLADE EDGE", "worn_steel", rect(-.108, g - .02, -.086, g + .08, 0), SIDE, -1.46, 1.46, 0))
    s.both(M.slab("BLADE WING", C, rounded([(-.09, g), (.14, g + .02), (.10, g + .22), (-.17, g + .30)], .02, 2), SIDE, 1.44, 1.46, 0))
    s.both(box_beam("BLADE ARM", C, (-.24, .78, g + .22), (-.36, .78, 1.02), .13, .10, up=(1, 0, 0)), ram("BLADE RAM", (-.10, .60, 1.22), (-.25, .60, g + .30), .035, .40), box_beam("BLADE ARM", C, (-.36, .55, 1.02), (-.36, 1.0, 1.02), .12, .12))
    s.both(box_beam("BLADE HANGER", C, (-.36, .78, 1.0), (-.36, .78, FLOOR), .16, .12, up=(1, 0, 0)))
    # ---- what it all runs on: a rail under each girder, a carriage that goes back to the chute's end and forward again
    s.both(beam("CARRIAGE RAIL", "scuffed", (-.44, 1.22, 1.215), (-2.70, 1.22, 1.215), "I", .15, .11, plain=not v.near))
    for x in (-.50, -1.22, -1.94, -2.62) if v.near else ():
        s.both(M.slab("RAIL HANGER", C, rect(x - .05, 1.17, x + .05, 1.42, .008, 1), TOP, 1.288, FLOOR + .006, 0))
    s.put(box_beam("CARRIAGE STOP", C, (-2.65, -1.18, 1.215), (-2.65, 1.18, 1.215), .12, .09))
    s.both(box_beam("CARRIAGE SIDE", C, (a - .50, 1.085, 1.10), (a + .50, 1.085, 1.10), .20, .11), ram("CARRIAGE RAM", (-2.58, .22, 1.23), (a - .20, .22, 1.23), .045, 1.02, way=(0, 1, 0)))
    for x in (a - .36, a + .36):
        s.both(box_beam("CARRIAGE BEAM", C, (x, 0, 1.10), (x, 1.05, 1.10), .18, .20, .014), roller("CARRIAGE ROLLER", (x, 1.185, 1.206), (0, 1, 0), .046, .034, v.pick(16, 8, 5), caps=()))
        s.both(tube("COLUMN BUSH", C, [(x, .62, .955), (x, .62, 1.02)], .092, n), tube("COLUMN BUSH", "castiron", [(x, .62, 1.18), (x, .62, 1.215)], .075, n))
    s.put(M.slab("CARRIAGE HEAD", C, rounded([(a - .40, -.40), (a + .40, -.40), (a + .40, .40), (a - .40, .40)], .04, 2), TOP, 1.185, 1.215, v.pick(.004, 0, 0), seg=1))
    # ---- the gripper: a frame on four bright columns, under it two strong boxes with a sliding jaw at each end
    z = g + v.lift + .235                                           # over the sleeper's back
    s.both(ram("LIFT RAM", (a, .30, 1.26), (a, .30, z + .66), .058, .45, way=(1, 0, 0)))
    for x in (a - .36, a + .36):
        s.both(tube("GUIDE COLUMN", "chrome", [(x, .62, z + .60), (x, .62, 1.262)], .054, n))
    s.both(box_beam("GRIPPER FRAME", C, (a - .47, .62, z + .56), (a + .47, .62, z + .56), .16, .20, .014))
    s.put(box_beam("GRIPPER FRAME", C, (a, -.60, z + .56), (a, .60, z + .56), .15, .30, .014), M.slab("GRIPPER NECK", C, [(-.36, z + .33), (.36, z + .33), (.48, z + .49), (-.48, z + .49)], FRONT, a - .12, a + .12, v.pick(.006, 0, 0), seg=1))
    s.put(box_beam("GRIPPER BEAM", C, (a, -.40, z + .235), (a, .40, z + .235), .20, .24, .012))
    s.both(box_beam("GRIPPER BOX", C, (a, .38, z + .235), (a, .97, z + .235), .26, .30, .014))
    for k in (1, -1):
        s.both(tube("JAW BAR", "chrome", [(a + k * .085, .95, z + .235), (a + k * .085, 1.36, z + .235)], .036, n))
    jaw = rounded([(1.340, z + .37), (1.475, z + .37), (1.475, z + .08), (1.440, z - .13), (1.332, z - .18), (1.332, z - .02), (1.348, z + .10)], [.03, .03, .02, .03, .01, 0, 0], v.pick(4, 2, 1))
    s.both(M.slab("JAW", C, jaw, FRONT, a - .075, a + .075, v.pick(.006, 0, 0), seg=1), M.slab("JAW PAD", "rubber", rect(1.316, z - .16, 1.334, z - .03, .004, 1), FRONT, a - .10, a + .10, 0))
    for k in (1, -1):
        s.both(M.slab("JAW", C, M.grown(jaw, .010), FRONT, a + k * .118 - .016, a + k * .118 + .016, v.pick(.003, 0, 0), seg=1), M.pin((a + k * .085, 1.345, z + .235), (a + k * .085, 1.488, z + .235), .044))
    s.both(ram("JAW RAM", (a, .44, z + .425), (a, 1.405, z + .425), .046, .20, way=(1, 0, 0), across=(1, 0, 0)))
    for k in (1, -1):
        s.both(M.slab("JAW EAR", C, rounded([(1.35, z + .34), (1.46, z + .34), (1.46, z + .47), (1.35, z + .47)], .03, v.pick(4, 2, 1)), FRONT, a + k * .066 - .012, a + k * .066 + .012, 0), M.slab("JAW EAR", C, rounded([(.40, z + .36), (.52, z + .36), (.49, z + .47), (.42, z + .47)], .03, v.pick(4, 2, 1)), FRONT, a + k * .066 - .012, a + k * .066 + .012, 0))
    for y in (.62, .20):                                            # pads that press it down
        s.both(M.slab("PRESS PAD", "rubber", rect(a - .12, z - .02, a + .12, z + .012, .004, 1), SIDE, y - .10, y + .10, 0), tube("PRESS FOOT", C, [(a, y, z + .012), (a, y, z + .14)], .055, n))
    if v.sleeper == "yes":
        s.put(ties(v.kind, [(a, g + v.lift, 0.0, 0.0)], v.pick("close", "near", "far")))
    if not v.near:
        return s.ready()
    # ---- hoses in loops from the machine to everything that moves, chains, lamps, signs
    if v.close:
        for k, (x0, y0, x1, y1, z1, out) in enumerate(((a + .18, .40, a + .16, .56, z + .36, .20), (a + .24, .34, a + .16, .70, z + .36, .26), (a + .12, .46, a + .16, .84, z + .36, .30), (a - .18, .40, a - .16, .60, z + .36, -.20),
                                                       (a - .24, .34, a - .16, .80, z + .36, -.27), (a + .30, .28, a + .055, .50, z + .47, .24), (a + .06, .52, a + .055, 1.02, z + .47, .30))):
            s.both(M.hose([(x0, y0, 1.03), (x0 + out * .35, y0 + .04, .90 - .015 * k), (x1 + out, (y0 + y1) / 2 + .06, (.94 + z1) / 2), (x1 + out * .55, y1 + .02, z1 + .06), (x1, y1, z1)], .0165))
            s.both(tube("HOSE UNION", "zinc", [(x1, y1, z1 - .01), (x1 + out * .06, y1, z1 + .035)], .021, 8))
        for k in range(4):                                          # from the machine to the carriage: loops that give way when it runs
            s.both(M.hose([(-.52, .42 + .05 * k, 1.29), (-.54, .42 + .05 * k, 1.12), (-.60 - .02 * k, .44 + .05 * k, .98), (a + .42, .46 + .05 * k, 1.00), (a + .40, .46 + .05 * k, 1.04)], .0165))
        s.both(tube("VALVE CAN", "tap_red", [(a + .06, .24, z + .47), (a + .30, .24, z + .47)], .052, 18), M.slab("BOX LID", C, rect(a - .12, .52, a + .02, .92, .012, 2), TOP, z + .364, z + .374, .002, seg=1))
        s.both(*[M.bolt((a + q, y, z + .374), (0, 0, 1), .011) for q in (-.10, 0) for y in (.55, .89)], *[M.bolt((a + q, .971, z + h), (0, 1, 0), .013) for q in (-.125, .125) for h in (.14, .33)])
        for x in (a + .155,):                                       # a safety chain from the box to the jaw, a red shackle on it
            s.both(chain([(x, .80, z + .30), (x + .02, .84, z + .22), (x + .03, .92, z + .16), (x + .03, 1.02, z + .15), (x + .02, 1.14, z + .19), (x + .01, 1.24, z + .27), (x - .01, 1.345, z + .34)], .060, .0065))
        for k in (1, -1):
            s.both(M.bolt((a + k * .47, .57, z + .60), (k, 0, 0), .016), M.bolt((a + k * .47, .67, z + .52), (k, 0, 0), .016), M.bolt((a + k * .34, .30, 1.215), (0, 0, 1), .018))
    m = kit_model()
    for k in (1, -1):
        work_lamp(m, f"set.{'L' if k > 0 else 'R'}", (a + .56, k * .92, 1.04), (-.35, 0, -1), (.13, .105, .055))
    s.out += m.parts
    s.lamps += m.lamps
    for k in (1, -1):
        s.put(hazard((a, k * 1.1405, 1.10), (-k, 0, 0), (0, 0, 1), .92, .15, stripe=.06))
    return s.ready()


@drawn
def lifted_bogie(v):
    """The machine's own bogie: it carries it on the way to the work, there it hangs under the beam. x = 0 is ``back`` metres before its front."""
    s, x = Look(v, LIMITS["bogie"], 0, drop=("BOLT", "HANGER PIN", "BRAKE")), -v.back - 1.63
    up = v.up
    s.boxes.append(((3.2, 2.2, .8), (x, 0, up + .5)))
    s.put(hung_bogie(v, x, up))
    if not v.near:
        s.box("BOGIE HANGER", C, (x - .4, x + .4), (-.9, .9), (up + .9, 1.62), 0, 0)
        return s.ready()
    r = v.pick(.006, 0, 0)
    s.put(turned("LIFT POST", "chrome", [(0, up + .90), (.17, up + .90), (.17, 1.48), (0, 1.48)], v.pick(32, 16, 6)).moved(t=(x, 0, 0)),
          M.slab("BOGIE HANGER", C, rounded([(-1.36, 1.68), (-1.36, 1.56), (-.45, 1.42), (.45, 1.42), (1.36, 1.56), (1.36, 1.68)], .015, 2), FRONT, x - .24, x + .24, r, seg=1))
    for k in (1, -1):                                               # two hooks that hold it while it is up
        s.both(M.slab("BOGIE HOOK", YELLOW, rounded([(x + k * .55 - .05, 1.70), (x + k * .55 + .05, 1.70), (x + k * .55 + .05, up + .62), (x + k * .55 + .13, up + .62), (x + k * .55 + .13, up + .56), (x + k * .55 - .05, up + .56)], .02, 2), SIDE, 1.085, 1.115, r, seg=1), ram("BOGIE RAM", (x + k * .30, .62, 1.60), (x + k * .30, .62, up + .86), .045, .35, way=(k, 0, 0)))
    return s.ready()


# ------------------------------------------------------------------------------------------------- how it hangs on the wagon behind it
@drawn
def tail(v):
    """Two arms that reach over the next wagon's first bogie and rest there on a ball."""
    s = Look(v, LIMITS["end"])
    r = v.pick(.008, .004, 0)
    for k in (1, -1):
        s.put(M.slab("TAIL ARM", C, rounded([(-.02, .72), (0, .72), (TAIL - .25, .10), (TAIL + .12, .10), (TAIL + .12, .34), (TAIL - .10, .34), (.10, 1.10), (-.02, 1.10)], [0, 0, .05, .02, .02, .05, .05, 0], v.pick(4, 2, 1)), TOP, 1.42, 1.62, r, seg=1) if k > 0 else
              M.slab("TAIL ARM", C, rounded([(-.02, .72), (0, .72), (TAIL - .25, .10), (TAIL + .12, .10), (TAIL + .12, .34), (TAIL - .10, .34), (.10, 1.10), (-.02, 1.10)], [0, 0, .05, .02, .02, .05, .05, 0], v.pick(4, 2, 1)), TOP, 1.42, 1.62, r, seg=1).mirrored())
    s.box("TAIL HEAD", C, (TAIL - .22, TAIL + .22), (-.30, .30), (1.40, 1.66), .02, 2)
    s.put(revolve("TAIL BALL", "greased", [(0, 1.24), (.11, 1.26), (.15, 1.32), (.15, 1.40), (0, 1.40)], v.pick(28, 14, 6), "z").moved(t=(TAIL, 0, 0)))
    if v.near:
        n = v.pick(10, 6, 4)
        for i, y in enumerate((-.52, -.58, .52, .58, .64)):         # power, air and oil from one to the other, in a sag
            s.put(tube("TRAIN HOSE", "hose" if i % 3 else "red_hose", [(-.02, y, 1.50), (.35, y, 1.36), (1.0, y * 1.05, 1.20 + .02 * i), (1.55, y * 1.1, 1.26), (1.80, y * 1.1, 1.34)], .018, n, spline=v.pick(5, 2, 0)))
    s.close(M.bolt((TAIL, .2, 1.66), (0, 0, 1), .02), M.bolt((TAIL, -.2, 1.66), (0, 0, 1), .02))
    return s.ready()


@drawn
def seat(v):
    """The pan the arms' ball stands in, over the wagon's first bogie."""
    s = Look(v, LIMITS["end"])
    x = -TAIL
    s.box("SEAT BLOCK", "chassis", (x - .34, x + .34), (-.42, .42), (1.02, 1.20), .015, 2)
    s.put(revolve("TAIL SEAT", "castiron", [(0, 1.20), (.30, 1.20), (.30, 1.27), (.26, 1.30), (.17, 1.30), (.15, 1.26), (0, 1.24)], v.pick(32, 16, 6), "z").moved(t=(x, 0, 0)))
    s.box("END BEAM", "chassis", (-.30, -.22), (-1.05, 1.05), (.98, 1.16), .008, 1)
    if v.near:
        for y in (.80, -.80):
            s.box("SOCKET BOX", "greypaint", (-.24, -.12), (y - .12, y + .12), (1.02, 1.16), .01, 1)
    return s.ready()


ENDS = dict(kinds=("rail_wagon",), joins=("layer",), height=(1.0, 1.6, 1.3), apart=1.0, reach=0.0, weight=.05, asks=("end_z",), deep=TAIL)
MODULES = (
    Body("track_layer", "Beam of a laying machine", layer, version=1, limit="machine", zone=0, weight=.05, length=(26.0, 30.0, .01, 27.3), over=6.6, width=lambda v: 3.0, floor=lambda v: FLOOR, high=lambda v: 3.4,
         belly=lambda v: 1.75, asks=("length", "front_x"), says=("number", "name", "mark"), gives=("track_layer",), waist=lambda v: 2.0, mass=32.0,
         fields=(KIND, Number("on_belt", "Sleepers on the belt", 0, 44, 1, ""), Number("guides", "Pairs of rail guides", 3, 6, 1, "")),
         usual={"gear": "layer_crawler", "body_on_belt": 26, "body_guides": 5, "gear_shoes": 44, "head": "layer_cab", "tail": "wall", "rear": "layer_tail", "below": (["lay_unit", {}], ["lifted_bogie", {}])}),
    Gear("layer_crawler", "Crawler on the ballast", crawler, version=1, weight=.05, axles=lambda v: (1.0, -1.0), wheel=lambda v: .40, half=lambda v: 1.5, high=1.28, load=40.0, speed=20.0, bend=150.0, mass=12.0, wheels=False,
         fields=(Number("shoes", "Shoes on a track", 28, 60, 1, ""),)),
    Thing("lay_unit", "Unit that sets the sleepers", lay_unit, version=1, where="below", kinds=("rail_wagon",), room=lambda v: 2.7, high=lambda v: 1.70, limit="works", weight=.05, mass=4.5, usual={"lift": .06},
          fields=(KIND, Field("sleeper", "A sleeper in it", (Option("yes", "Yes"), Option("no", "No"))), Number("lift", "Held above the ballast", 0.0, .30, .01, "m"))),
    Thing("lifted_bogie", "Bogie, lifted", lifted_bogie, version=1, where="below", kinds=("rail_wagon",), room=lambda v: v.back + 3.3, high=lambda v: 1.0, limit="bogie", weight=.05, mass=5.0, usual={"back": 6.4, "up": .42},
          fields=(Number("back", "So far behind the one before it", 0.0, 9.0, .05, "m"), Number("up", "Above the rail", .10, .45, .01, "m"))),
    End("layer_tail", "Arms that rest on the next wagon", tail, support="rests", mass=1.2, **ENDS),
    End("layer_seat", "Seat for a laying machine's arms", seat, support="carries", mass=.4, **ENDS),
)
