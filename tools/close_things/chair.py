"""1034a - a folding chair of beech, oiled for outdoors. Front to -y, feet on z = 0, open; ``fold`` 1 = flat. Sizes in mm.

How it folds: the two long legs run on as the back. The short legs hang on them at P. The seat turns on the long legs at Q and
rides with a pin R in a slot of the short legs: open, the pin stands at the slot's upper end and carries the seat; lift the
seat's front and the pin runs down the slot until all three lie flat. Sources: tasks/1034/a/REF.md.
"""
import math

import numpy as np
from mathutils import Matrix

import kit as K
import looks as L

# ------------------------------------------------------------ sizes
WIDE = 462                    # over the long legs
HIGH = 853
LEAN = 24.                    # the long legs lean back, degrees
LEG = (34., 20.)              # depth, thickness of the long legs
SHORT = (29., 20.)            # the short legs
GAP = 1.6                     # air (a nylon washer) between moving parts
P_Z, Q_Z = 648., 421.         # heights of the two hinges on the long legs
SHORT_FOOT = 194.             # the short legs' feet, behind the middle
SEAT_FRONT, SEAT_BACK = 278., 158.  # from Q to the seat's ends
SEAT_TILT = 3.5               # it falls to the back, degrees
RAIL = (38., 20.)             # the seat's frame
QR = 138.                     # hinge to pin along the seat
SLATS, SLAT_T, SLAT_GAP = 8, 11., 4.5
BACK_SLATS = ((783., 828.), (876., 921.))   # along the long leg from its foot
BACK_T, BACK_BOW = 14., 11.
STRETCH_F, STRETCH_R = (188., 46., 13.), (152., 42., 13.)   # height, width, thickness
BOLT = 6.                     # M6 furniture bolts with sleeve nuts
EDGE = 2.2                    # rounded edges
FLAT = 1.6                    # degrees between long and short legs when it lies flat

FOOT_Y = -195.
U = np.array((math.sin(math.radians(LEAN)), math.cos(math.radians(LEAN))))   # up along the long leg in (y, z)


def on_leg(z):
    return np.array((FOOT_Y + z * math.tan(math.radians(LEAN)), z))


P, Q = on_leg(P_Z), on_leg(Q_Z)


def pose(fold):
    """Angle of the short leg (from straight down, degrees), pin R, angle of the seat (degrees, front up +)."""
    open_ = math.degrees(math.atan2(SHORT_FOOT - P[0], P[1]))
    shut = -LEAN + FLAT
    # open: the pin where the seat lies at its tilt
    a = open_ + (shut - open_) * fold
    d = np.array((math.sin(math.radians(a)), -math.cos(math.radians(a))))
    w = P - Q
    b = w @ d
    s = -b + math.sqrt(max(0, b * b - w @ w + QR * QR))
    r = P + d * s
    v = r - Q
    return a, r, math.degrees(math.atan2(-v[1], v[0])), s


def bar(length, depth, thick, seed, segs=1):
    """A sawn piece along +x from 0, depth along y, thickness along z; its grain runs along it."""
    n = max(1, segs)
    v, f = [], []
    for i in range(n + 1):
        x = length * i / n
        v += [(x, -depth / 2, -thick / 2), (x, depth / 2, -thick / 2), (x, depth / 2, thick / 2), (x, -depth / 2, thick / 2)]
    for i in range(n):
        for j in range(4):
            f.append((4 * i + j, 4 * i + 4 + j, 4 * i + 4 + (j + 1) % 4, 4 * i + (j + 1) % 4))
    f += [(3, 2, 1, 0)[::-1][::-1], tuple(4 * n + j for j in range(4))]
    return K.outward(K.Geo(v, f)).shift(seed)


def plane(p, u, x):
    """Matrix: a piece's x along u in the side plane (y, z), its depth across, its thickness along the chair's x, middle at x."""
    m = np.eye(4)
    m[:3, 0] = (0, u[0], u[1])
    m[:3, 1] = (0, -u[1], u[0])
    m[:3, 2] = (1, 0, 0)
    m[:3, 3] = (x, p[0], p[1])
    return m


def build(fold=0., wear=.45, light=(.60, .355, .155), dark=(.36, .175, .062)):
    root = K.begin("Folding chair")
    beech = L.wood("beech, oiled", light, dark, ring=4.2, oil=.55, grey=.22 * wear, pore=.85, soil=.4 * wear + .1)
    grime = L.rubber("dirt in the socket", (.03, .025, .018), .8, dust=.3)
    steel = L.metal("bolt, yellow zinc", (.42, .33, .18), .3, pits=.4, dust=.3)
    nylon = L.plastic("nylon washer", (.60, .58, .52), .5, dust=.3, sss=.2)
    leg_len = HIGH / U[1]
    ed = (EDGE, 3)

    def touch(ob, f):
        me = ob.data
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get("co", co)
        me.attributes.new("touch", "FLOAT", "POINT").data.foreach_set("value", np.clip(f(co.reshape(-1, 3) * 1000), 0, 1).astype(np.float32))

    lx = WIDE / 2 - LEG[1] / 2
    sx = WIDE / 2 - LEG[1] - GAP - SHORT[1] / 2
    seat_w = 2 * (sx - SHORT[1] / 2 - GAP)

    def hole(ob, at, axis, r, deep):
        if K.LEVEL == 0:
            K.cut(ob, K.lathe([(0, -deep), (r, -deep), (r, deep), (0, deep)], 24).at(K.look(axis, at)))

    def bolt(at, out, parent=None, d=11.):
        """The bolt's head in its counterbore: a flat head with a hexagon socket."""
        if K.LEVEL > 1:
            return
        a = np.radians(np.arange(6) * 60)
        o = K.circle(d / 2 - .4, 28)
        h = np.c_[np.cos(a), np.sin(a)] * 4 / math.sqrt(3)
        g = K.plate([o, h[::-1]], 1.8, .35).move(z=-1.4)
        K.add("bolt socket", K.lathe([(d / 2 - 2.4, -1.), (d / 2 - 2.4, -4.4), (0, -4.4)], 16).at(K.look(out, at)), grime, parent=parent)
        K.add("bolt head", g.at(K.look(out, at)), steel, parent=parent)

    # the long legs: foot cut level with the ground, top rounded
    lo = []
    for i, s in enumerate((-1, 1)):
        g = bar(leg_len, *LEG, 11 + i, segs=1)
        g.v[g.v[:, 0] < 1, 0] += -g.v[g.v[:, 0] < 1, 1] * math.tan(math.radians(LEAN))
        ob = K.add("long leg", g.at(plane(on_leg(0), U, s * lx)), beech, bevel=(EDGE, 3))
        hole(ob, (s * WIDE / 2, *P), (1, 0, 0), 5.6, 2.2)
        hole(ob, (s * WIDE / 2, *Q), (1, 0, 0), 5.6, 2.2)
        touch(ob, lambda v: np.maximum(np.clip(1 - v[:, 2] / 60, 0, 1), np.clip((v[:, 2] - 700) / 120, 0, .7)))
        for w in (P, Q):
            bolt((s * (WIDE / 2 - 1.2), *w), (s, 0, 0))
        lo.append(ob)
    # the back: two slats, sawn to a bow, tenoned into the legs
    inner = WIDE - 2 * LEG[1]
    for k, (a, b) in enumerate(BACK_SLATS):
        n = K.level(24, 10, 4)
        g = bar(inner + 6, b - a, BACK_T, 21 + k, n)
        g.v[:, 0] -= inner / 2 + 3
        x = g.v[:, 0] / (inner / 2)
        g.v[:, 2] += BACK_BOW * (1 - np.minimum(1, x * x)) - 3
        c = np.array((FOOT_Y, 0.)) + U * (a + b) / 2
        m = np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = (1, 0, 0), (0, *U), (0, U[1], -U[0]), (0, *c)
        ob = K.add("back slat", g.at(m), beech, bevel=(3.2, 3, 50))
        touch(ob, lambda v: np.full(len(v), .45))
    # the front stretcher, near the legs' front
    z, w, t = STRETCH_F
    c = np.array((FOOT_Y, 0.)) + U * (z / U[1])
    g = bar(inner + 6, w, t, 31).move(-inner / 2 - 3)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = (1, 0, 0), (0, *U), (0, U[1], -U[0]), (0, *(c + np.array((U[1], -U[0])) * -9.5))
    ob = K.add("front stretcher", g.at(m), beech, bevel=ed)
    touch(ob, lambda v: np.clip(1 - abs(v[:, 0]) / 190, 0, 1) * .9)

    # the short legs with their slot and stretcher
    a, r, tilt, s = pose(fold)
    _, _, tilt0, s0 = pose(0)
    s1 = pose(1)[3]
    hinge = K.pivot("short legs", (0, *P))
    d0 = lambda q: np.array((math.sin(math.radians(q)), -math.cos(math.radians(q))))
    a0 = pose(0)[0]
    d = d0(a0)
    long_ = P[1] / -d[1]
    for i, q in enumerate((-1, 1)):
        g = bar(long_ + 19, *SHORT, 41 + i)
        far = g.v[:, 0] > long_
        g.v[:, 0] -= 19
        g.v[far, 0] += g.v[far, 1] * math.tan(math.radians(a0)) * 1
        ob = K.add("short leg", g.at(plane((0, 0), d, q * sx)), beech, bevel=(EDGE, 3), parent=hinge)
        if K.LEVEL < 2:
            o = K.loop([(s0 - 3.6, -3.6), (s1 + 3.6, -3.6), (s1 + 3.6, 3.6), (s0 - 3.6, 3.6)], 3.55)
            cu = K.plate([o], 14).move(z=-q * (SHORT[1] / 2)).at(plane((0, 0), d, q * sx))
            K.cut(ob, cu)
        touch(ob, lambda v: np.clip(1 - (v[:, 2] + P[1]) / 60, 0, 1))
        K.add("washer", K.washer(8.5, 3.2, GAP - .1).at(K.look((q, 0, 0), (q * (sx + SHORT[1] / 2 + .05), 0, 0))), nylon, parent=hinge)
        bolt((q * (sx - SHORT[1] / 2 + .6), 0, 0), (-q, 0, 0), hinge)
        hole(ob, (q * (sx - SHORT[1] / 2), 0, 0), (1, 0, 0), 5.6, 2.2)
    z, w, t = STRETCH_R
    c = d * ((P[1] - z) / -d[1])
    n_ = np.array((-d[1], d[0]))
    ws = 2 * (sx - SHORT[1] / 2)
    g = bar(ws + 6, w, t, 51).move(-ws / 2 - 3)
    m = np.eye(4)
    m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = (1, 0, 0), (0, *(-d)), (0, *n_), (0, *(c + n_ * 6.5))
    if np.linalg.det(m[:3, :3]) < 0:
        m[:3, 2] *= -1
    K.add("rear stretcher", g.at(m), beech, bevel=ed, parent=hinge)

    # the seat: a frame round eight slats that lie in a rebate
    seat = K.pivot("seat", (0, *Q))
    zt = 0.
    side = lambda y0, y1: (y0, y1)
    dp, th = RAIL
    drop = 0.
    fr = []
    corner = 13.
    # one frame line, front corners rounded: side rails, front rail
    for i, q in enumerate((-1, 1)):
        g = bar(SEAT_FRONT + SEAT_BACK - 0, dp, th, 61 + i)
        mm = np.eye(4)
        mm[:3, 0], mm[:3, 1], mm[:3, 2], mm[:3, 3] = (0, 1, 0), (0, 0, 1), (1, 0, 0), (q * (seat_w / 2 - th / 2), -SEAT_FRONT + th, drop)
        g.v[:, 0] *= (SEAT_FRONT + SEAT_BACK - th) / (SEAT_FRONT + SEAT_BACK)
        ob = K.add("seat rail", g.at(mm), beech, bevel=ed, parent=seat)
        hole(ob, (q * (seat_w / 2 - th), 0, 0), (1, 0, 0), 5.6, 2.2)
        bolt((q * (seat_w / 2 - th + .6), 0, 0), (-q, 0, 0), seat)
        # hinge: the bolt runs in a sleeve across the gap where the short leg swings past
        K.add("sleeve", K.tube([(q * (seat_w / 2 - 1), 0, 0), (q * (WIDE / 2 - LEG[1] + 1), 0, 0)], 4.4, 20), steel, parent=seat, smooth=50)
        # the pin in the slot
        pr = (QR, 0.)
        K.add("slot pin", K.tube([(q * (seat_w / 2 - 6), QR, 0), (q * (seat_w / 2 + GAP + 6.2), QR, 0)], 3., 16), steel, parent=seat, smooth=50)
        hole(ob, (q * (seat_w / 2 - th), QR, 0), (1, 0, 0), 5.6, 2.2)
        bolt((q * (seat_w / 2 - th + .6), QR, 0), (-q, 0, 0), seat)
    w = seat_w - 2 * th
    o = K.loop([(-seat_w / 2, th), (-seat_w / 2, 0), (seat_w / 2, 0), (seat_w / 2, th)], [0, corner, corner, 0], K.level(9, 30, 60))
    g = K.plate([o], dp, .01, 0).move(0, -SEAT_FRONT, drop)
    g = K.Geo(g.v, g.f, g.v).shift(71)
    K.add("seat front rail", g, beech, bevel=(EDGE, 3, 40), parent=seat)
    g = bar(w + 8, dp - 12, 16, 73).move(-w / 2 - 4)
    mm = np.eye(4)
    mm[:3, 0], mm[:3, 1], mm[:3, 2], mm[:3, 3] = (1, 0, 0), (0, 0, 1), (0, -1, 0), (0, SEAT_BACK - 24, drop - 4)
    K.add("seat back rail", g.at(mm), beech, bevel=ed, parent=seat)
    sw = (w - (SLATS + 1) * SLAT_GAP) / SLATS
    rng = np.random.default_rng(5)
    front, back = -SEAT_FRONT + th - 7, SEAT_BACK - 12
    for i in range(SLATS):
        n = K.level(12, 5, 1)
        g = bar(back - front, sw, SLAT_T, 81 + i, n)
        g.v[:, 2] -= 5.5 * np.sin(np.clip((g.v[:, 0] + rng.uniform(-2, 2)) / (back - front), 0, 1) * math.pi) ** 1.  # dished for sitting
        x = -w / 2 + SLAT_GAP + sw / 2 + i * (sw + SLAT_GAP) + rng.normal(0, .25)
        mm = np.eye(4)
        mm[:3, 0], mm[:3, 1], mm[:3, 2], mm[:3, 3] = (0, 1, 0), (-1, 0, 0), (0, 0, 1), (x, front, drop + dp / 2 - SLAT_T / 2 - .8 + rng.normal(0, .15))
        ob = K.add("seat slat", g.at(mm), beech, bevel=(2.0, 3, 50), parent=seat)
        touch(ob, lambda v: np.full(len(v), .30))
        if K.LEVEL < 2:             # each slat is held by a brass screw at the back
            K.add("slat screw", K.screw(3.6, "flat").move(x, SEAT_BACK - 24, drop + dp / 2 - 1.5), steel, parent=seat)
    # a groove for the slats' front ends is what the front rail's inner edge hides

    hinge.rotation_euler[0] = math.radians(-(a - a0)) * -1
    seat.rotation_euler[0] = -math.radians(tilt)
    return root
