"""Tank wagons and the silo wagon (task 0905c2): a barrel with dished ends on two saddles, bare or in a jacket with bands, a walk along its top with ladder and platform, valves on both sides under
its middle, the orange plate and the diamond; for gas a sun shield and the orange line along its side. Sizes: ``tasks/0905/REF-looks.md``."""
from __future__ import annotations

import numpy as np

from .. import machine_kit as M
from ..kit import FRONT, SIDE, TOP, rect, revolve, rounded, tube
from ..train_frame import Body, Field, Option
from ..trains_plain.wagons import FULL, TANK, W
from . import _wagon as G
from ._kit import sized
from ._look import LIMITS, Look, drawn

C = "body"
# what is in it: (its name, the upper number, the lower one = the UN's, the diamond's colour, its small word)
INSIDE = {"petrol": ("Petrol", "33", "1203", "tap_red"), "diesel": ("Diesel", "30", "1202", "tap_red"), "alcohol": ("Alcohol", "33", "1170", "tap_red"), "acid": ("Hydrochloric acid", "80", "1789", "plate_white"), "gas": ("Liquid gas", "23", "1965", "tap_red"),
          "food": ("Nothing dangerous: no plates", "", "", "")}


def barrel(name, mat, prof, z, n, x0=0.0):
    """A round body along x: ``prof`` = [(x, radius)], back to front."""
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    return M.loft(name, mat, [np.stack([np.full(n, x0 + x), max(r, .004) * np.cos(a), z + max(r, .004) * np.sin(a)], 1) for x, r in prof], angle=34)


def dish(r, deep, n):
    """[(how far out of the barrel's end, radius)] of a dished end: a flat ball with a tight bend at its rim; a deep one is half an egg."""
    if deep < .5 * r:                                                  # crown = twice the radius, bend = a fifth of it
        c, k = 2 * r, .2 * r
        a = np.arcsin((r - k) / (c - k))
        d = c - (c - k) * np.cos(a)
        m = max(2, n // 2)
        out = [((k * np.sin(q)), r - k + k * np.cos(q)) for q in np.linspace(0, np.pi / 2 - a, m)] + [(c * np.cos(q) - c + d, c * np.sin(q)) for q in np.linspace(a, 0, n - m + 1)[1:]]
        return [(x * deep / d, y) for x, y in out]
    t = np.linspace(0, np.pi / 2, n)
    return [(deep * np.sin(q) ** .9, r * np.cos(q) ** .62) for q in t[:-1]] + [(deep, 0.0)]


def arc(r, a0, a1, n, x, z):
    return [(x, r * np.cos(np.radians(a)), z + r * np.sin(np.radians(a))) for a in np.linspace(a0, a1, n)]


def strap(name, mat, x, wide, r, out, z, n, a0=-90.0, a1=270.0):
    """A band round the barrel, ``out`` proud, over an angle (0 = left, 90 = up)."""
    t = np.radians(np.linspace(a0, a1, n))
    P = [np.stack([np.full(n, x + dx), q * np.cos(t), z + q * np.sin(t)], 1) for dx, q in ((-wide / 2, r - .002), (-wide / 2, r + out), (wide / 2, r + out), (wide / 2, r - .002))]
    V, T = np.concatenate(P), []
    i = np.arange(n - 1)
    for k in range(3):
        T += [np.stack([k * n + i, k * n + i + 1, k * n + n + i + 1], 1), np.stack([k * n + i, k * n + n + i + 1, k * n + n + i], 1)]
    T = np.concatenate(T)
    p = M.part(name, mat, V, T, 34)
    c = V[T].mean(1) - [x, 0, z]
    c[:, 0] = 0
    f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    return p if np.einsum("ij,ij->", f, c) > 0 else M.part(name, mat, V, T[:, ::-1], 34)


@drawn
def tank(v):
    s = Look(v, LIMITS["body"], 0, drop=("BOLT",))
    L, z, h, r = v.length / 2, v.floor, v.high, v.tank / 2
    gas = v.shield == "yes"
    mid, zc = (v.front_x + v.rear_x) / 2, h - r - (.25 if not gas else .10)
    x1 = L - (1.02 if v.walk == "end" else .42)                       # the platform stands before its front end
    x0 = -L + .30
    deep = .40 * r if not gas else .62 * r
    Y = 1.30
    n = v.pick(96, 40, 12)
    top = zc + r
    s.boxes.append(((x1 - x0, 1.72 * r, 2 * r), ((x0 + x1) / 2, 0, zc)))
    if gas:
        s.boxes.append(((x1 - x0 - 2 * deep + .70, r, .10), ((x0 + x1) / 2, 0, top + .05)))
    if v.walk != "none":
        end = x1 - .30 if v.walk == "end" else mid + .8
        s.boxes.append(((end - mid + .8, .64, .18), ((end + mid - .8) / 2, 0, top + .09)))
        if v.walk == "end":
            s.boxes.append(((.30, .50, .31), (x1 - .42, 0, top + .155)))
    bend = dish(r, deep, v.pick(16, 8, 3))
    a, b = x0 + deep, x1 - deep
    s.put(barrel("TANK SHELL", C, [*((a - d, q) for d, q in bend[::-1]), *((b + d, q) for d, q in bend)], zc, n))
    G.frame(s, v, Y, z - .02, .22, sill=.30, side="chassis", cross=[-L + .5, v.rear_x, v.rear_x + 1.4, mid, v.front_x - 1.4, v.front_x, L - .5], hang=.05)
    for p in s.out:                                                  # the frame is dark, the barrel has the colour
        p.mat = "chassis" if p.mat == C and p.name != "TANK SHELL" else p.mat
    if not v.near:
        for x in (v.front_x, v.rear_x):
            s.box("TANK SADDLE", "chassis", (x - .8, x + .8), (-1.2, 1.2), (z - .05, zc - .75 * r), 0, 0)
        if v.walk != "none":
            if v.walk == "end":
                s.box("PLATFORM", "galv", (x1 - .4, L), (-Y, Y), (z - .02, z + .06), 0, 0)
            s.box("TOP WALK", "galv", (mid - .8, end), (-.32, .32), (top, top + .18), 0, 0)
            if v.walk == "end":
                for y in (-.23, .23):
                    s.put(tube("END LADDER", "galv", [(x1 + .12, y, z + .05), (x1, y, top), (x1 - .42, y, top + .30), (x1 - .62, y, top + .16)], .017, 4))
        if gas:
            s.put(strap("SUN SHIELD", C, (a + b) / 2, b - a + .7, r, .07, zc, 7, 28, 152))
        if v.band == "yes":
            stripe(s, v, a, b, r, zc)
        return s.ready()
    saddles(s, v, r, z, zc, Y, a, b)
    # the joints of its plates, or the jacket's bands
    k = max(3, round((b - a) / 1.95))
    for i in range(k + 1):
        x = a + (b - a) * i / k
        if v.skin == "jacket":
            s.put(strap("JACKET BAND", C, x, .10, r, .020, zc, n + 1))
            if i < k:
                s.close(strap("JACKET SEAM", C, x + .30, .016, r, .006, zc, n + 1))
        else:
            s.put(strap("WELD SEAM", C, x, .022, r, .0035, zc, n + 1))
    if gas:
        shield(s, v, a, b, r, zc, n)
    if v.band == "yes":
        stripe(s, v, a, b, r, zc)
    if v.walk != "none":
        walk(s, v, mid, x1, r, zc, h, L, z, Y)
    if v.walk != "end":
        platform(s, v, L, z, Y)
    valves(s, v, mid, r, z, zc, Y, gas)
    board(s, v, r, z, zc, Y, a, b, mid)
    return s.ready()


def saddles(s, v, r, z, zc, Y, a, b):
    """What it lies on: a trough of plate over each bogie that runs up beside the barrel and ends in a slope towards the middle, ribs under it."""
    e = v.pick(.003, 0, 0)
    low = zc - r
    for px, k in ((v.front_x, 1), (v.rear_x, -1)):
        x0, x1 = px - k * 1.75, px + k * min(1.35, abs(k * v.length / 2 - px) - .35)
        lo, hi = min(x0, x1), max(x0, x1)
        up = zc - r * .74
        for sgn in (1, -1):
            y = sgn * min(r * .72, Y - .03)
            o = [(x0, z - .03), (x1, z - .03), (x1, up - .10), (x1 - k * .10, up), (px - k * .75, up), (x0, z + .02)]
            s.put(M.slab("SADDLE SIDE", "chassis", o, SIDE, y - .006, y + .006, e, seg=1))
            t = [(y0, zc - np.sqrt(max(r * r - y0 * y0, 0)) + .012) for y0 in np.linspace(0, abs(y), 7)]
            for x in np.linspace(lo + .25, hi - .08, 5):
                if k * (x - (px - k * .75)) > 0:
                    s.put(M.slab("SADDLE RIB", "chassis", [(sgn * p, q) for p, q in t] + [(y, z - .03), (0, z - .03)], FRONT, x - .006, x + .006, 0))
            s.put(tube("SADDLE EDGE", "chassis", [(px - k * .75, y, up), (x1 - k * .08, y, up)], .022, v.pick(8, 5, 4)))
    # stops at the middle: two short feet
    m = (v.front_x + v.rear_x) / 2
    for x in (m - 1.9, m + 1.9) if v.shield != "silo" else ():        # the cement wagon has its cones there
        if min(abs(x - v.front_x), abs(x - v.rear_x)) > 2.2:
            s.both(M.slab("TANK FOOT", "chassis", [(.55, z - .03), (.95, z - .03), (.92, zc - np.sqrt(r * r - .85) + .02), (.50, zc - np.sqrt(r * r - .25) + .02)], FRONT, x - .05, x + .05, e, seg=1))
    _ = low


def shield(s, v, a, b, r, zc, n):
    """A roof of sheet over the upper third, standing off on ribs, its ends cut in a bow."""
    ang = 30.0
    m = v.pick(33, 13, 5)
    t = np.radians(np.linspace(ang, 180 - ang, m))
    reach = lambda q: .62 * np.maximum(np.sin((q - np.radians(ang)) / np.radians(180 - 2 * ang) * np.pi), 0) ** .55                 # noqa: E731
    cols = np.linspace(0, 1, 9)
    for R, side in ((r + .085, 1), (r + .080, -1)):
        P = np.stack([np.stack([(a - reach(t)) * (1 - u) + (b + reach(t)) * u, R * np.cos(t), zc + R * np.sin(t)], 1) for u in cols])
        i = (np.arange(len(cols) - 1)[:, None] * m + np.arange(m - 1)[None]).ravel()
        T = np.concatenate([np.stack([i, i + m, i + m + 1], 1), np.stack([i, i + m + 1, i + 1], 1)])
        s.put(M.part("SUN SHIELD", C, P.reshape(-1, 3), T if side > 0 else T[:, ::-1], 34))
    k = max(4, round((b - a) / 1.9))
    for i in range(k + 1):
        x = a + (b - a) * i / k
        s.put(strap("SHIELD RIB", C, x, .045, r + .085, .014, zc, m, ang, 180 - ang))
        for sgn in (1, -1):
            q = np.radians(ang + 1.5)
            y, w = sgn * (r + .045) * np.cos(q), zc + (r + .045) * np.sin(q)
            s.put(M.slab("SHIELD CLIP", C, rect(x - .035, w - .035, x + .035, w + .035, .006, 1), SIDE, y - .045, y + .045, 0))
    for sgn in (1, -1):
        q = np.radians(ang)
        s.put(tube("SHIELD EDGE", C, [(a, sgn * (r + .083) * np.cos(q), zc + (r + .083) * np.sin(q)), (b, sgn * (r + .083) * np.cos(q), zc + (r + .083) * np.sin(q))], .013, v.pick(7, 5, 3)))


def stripe(s, v, a, b, r, zc):
    """The orange line of a gas tank: along both sides and round the ends."""
    n = v.pick(5, 3, 2)
    for sgn in (1, -1):
        t = np.radians(np.linspace(-5.6, 5.6, n))
        P = np.stack([np.stack([np.full(n, x), sgn * (r + .006) * np.cos(t), zc + (r + .006) * np.sin(t)], 1) for x in (a - .02, b + .02)])
        i = np.arange(n - 1)
        T = np.concatenate([np.stack([i, i + n, i + n + 1], 1), np.stack([i, i + n + 1, i + 1], 1)])
        s.put(M.part("TANK LINE", "tank_orange", P.reshape(-1, 3), T if sgn < 0 else T[:, ::-1], 34))
    deep = .62 * r
    bend = dish(r, deep, v.pick(16, 8, 3))
    for e, k in ((b, 1), (a, -1)):
        L = [(e + k * (d + .003), y) for d, y in bend]
        L = L + [(x, -y) for x, y in L[-2::-1]]
        m = len(L)
        P = np.array([(x, y * (1.0015), zc + q) for q in (-.14, .14) for x, y in L])
        i = np.arange(m - 1)
        T = np.concatenate([np.stack([i, i + 1, i + m + 1], 1), np.stack([i, i + m + 1, i + m], 1)])
        f = np.cross(P[T[m // 2, 1]] - P[T[m // 2, 0]], P[T[m // 2, 2]] - P[T[m // 2, 0]])
        s.put(M.part("TANK LINE", "tank_orange", P, T if f[0] * k > 0 else T[:, ::-1], 34))


def grating(s, x0, x1, y0, y1, z, name="WALK"):
    """An open walk: a frame, bearing bars, and at Close-up its cross bars."""
    v = s.v
    s.put(*[M.slab(name + " FRAME", "galv", rect(x0, y - .004, x1, y + .004, 0), TOP, z - .035, z, 0) for y in (y0, y1)], *[M.slab(name + " FRAME", "galv", rect(x - .004, y0, x + .004, y1, 0), TOP, z - .035, z, 0) for x in (x0, x1)])
    k = max(3, round(abs(y1 - y0) / v.pick(.045, .13, 1)))
    for y in np.linspace(y0, y1, k + 1)[1:-1]:
        s.put(M.slab(name + " BAR", "galv", rect(x0, y - .0025, x1, y + .0025, 0), TOP, z - .028, z - .002, 0))
    if v.close:
        for x in np.arange(x0 + .06, x1, .06 if x1 - x0 < 3 else .12):
            s.put(M.slab(name + " BAR", "galv", rect(x - .002, y0, x + .002, y1, 0), TOP, z - .010, z - .003, 0))


def walk(s, v, mid, x1, r, zc, h, L, z, Y):
    """The way up: a ladder at the end from a platform with rails (or at the side), the walk along the top to the domes, a rail that folds."""
    n = v.pick(9, 5, 4)
    top = zc + r
    at_end = v.walk == "end"
    a, b = mid - .85, (x1 - .55) if at_end else mid + .85
    for q, p in ((a, b),) if b - a < 4 else ((a, a + (b - a) / 3 - .01), (a + (b - a) / 3 + .01, a + 2 * (b - a) / 3 - .01), (a + 2 * (b - a) / 3 + .01, b)):
        grating(s, q, p, -.30, .30, top + .15)
    for x in np.linspace(a + .15, b - .15, max(3, round((b - a) / 1.1))):
        s.both(M.slab("WALK FOOT", C, [(.20, zc + np.sqrt(r * r - .04) - .01), (.30, zc + np.sqrt(r * r - .09) - .01), (.30, top + .12), (.20, top + .12)], FRONT, x - .02, x + .02, 0))
    # domes with their screwed lid, a small valve beside
    for x, q in ((mid, .27), (mid + .72, .11)):
        s.put(revolve("DOME", C, [(0, top - .05), (q, top - .05), (q, top + .085), (0, top + .085)], v.pick(36, 18, 8), "z").moved(t=(x, .58, -.12 * (q > .2) - .04)), revolve("DOME LID", C, [(0, 0), (q + .045, 0), (q + .045, .022), (q * .9, .045), (0, .060)], v.pick(36, 18, 8), "z").moved(t=(x, .58, top - .075)))
        if v.close:
            for p in M.around([M.slab("DOME BOLT", "zinc", rect(-.012, -.012, .012, .012, 0), TOP, -.02, .045, 0).moved(np.array([[0, 0, 1.0], [0, 1.0, 0], [-1.0, 0, 0]]) if False else np.eye(3), (q + .028, 0, 0))], 1):
                for t in np.arange(0, 2 * np.pi, .55):
                    c_, s_ = np.cos(t), np.sin(t)
                    s.put(p.moved(np.array([[c_, -s_, 0], [s_, c_, 0], [0, 0, 1.0]]), (x, .58, top - .075)))
    grating(s, mid - .85, mid + 1.05, .30, .98, top + .02)
    # the rail beside the domes, folded down as it travels: two bars on short posts
    for q in (.10, .17):
        s.put(tube("WALK RAIL", "galv", [(mid - .80, 1.00, top + q), (mid + 1.0, 1.00, top + q)], .014, n))
    for x in (mid - .75, mid + .10, mid + .95):
        s.put(tube("WALK RAIL", "galv", [(x, 1.0, top - .10), (x, 1.0, top + .18)], .015, n))
    if at_end:
        x = x1 + .10
        P = lambda y, d=.0: [(x + .02, y, z + .05), (x + d, y, zc + r * .55), (x - .10 + d, y, top + .02), (x - .22 + d, y, top + .22), (x - .52, y, top + .30), (x - .72, y, top + .16)]                       # noqa: E731
        for y in (.23, -.23):
            s.put(tube("END LADDER", "galv", P(y), .017, n, spline=v.pick(4, 1, 0)))
        for q in np.arange(z + .32, top - .05, .28):
            s.put(tube("LADDER RUNG", "galv", [(x + .02 - .02 * (q - z) / (top - z), -.23, q), (x + .02 - .02 * (q - z) / (top - z), .23, q)], .011, v.pick(8, 5, 3)))
        for q in (zc - .3 * r, zc + .55 * r):
            s.both(tube("LADDER STAY", "galv", [(x, .23, q), (x1 - .32, .23, q)], .012, n))
        p0, p1 = x1 - .18, L - .03
        grating(s, p0, p1, -Y + .08, Y - .08, z + .06, "PLATFORM")
        for sgn in (1, -1):                                             # rails round the platform, open where one climbs on
            y = sgn * (Y - .09)
            s.put(tube("PLATFORM RAIL", "galv", [(p1 - .03, sgn * .52, z + .04), (p1 - .03, sgn * .52, z + .98), (p1 - .03, sgn * .56, z + 1.02), (p1 - .03, y - sgn * .05, z + 1.02), (p1 - .03, y, z + .98), (p1 - .03, y, z + .04)], .017, n), tube("PLATFORM RAIL", "galv", [(p1 - .03, sgn * .52, z + .55), (p1 - .03, y, z + .55)], .013, n),
                  tube("PLATFORM RAIL", "galv", [(p0 + .04, y, z + .04), (p0 + .04, y, z + .98), (p0 + .09, y, z + 1.02), (p1 - .45, y, z + 1.02), (p1 - .40, y, z + .98), (p1 - .40, y, z + .04)], .017, n))
        s.put(tube("HANDWHEEL SHAFT", "castiron", [(p1 - .16, -.86, z + .05), (p1 - .16, -.86, z + 1.10)], .016, n), *[tube("HANDWHEEL", "tap_yellow", [(p1 - .16 + .15 * np.cos(t), -.86 + .15 * np.sin(t), z + 1.10) for t in np.linspace(0, 2 * np.pi, v.pick(25, 13, 7))], .011, v.pick(7, 5, 3))],
              *[tube("HANDWHEEL", "tap_yellow", [(p1 - .16, -.86, z + 1.10), (p1 - .16 + .15 * np.cos(t), -.86 + .15 * np.sin(t), z + 1.10)], .009, v.pick(6, 4, 3)) for t in (0.2, 2.3, 4.4)])
    else:
        for x in (mid + 1.35, mid + 1.75):
            s.put(tube("SIDE LADDER", "galv", [(x, r + .09, z - .30), (x, r + .09, zc), *[(x, (r + .09) * np.cos(t), zc + (r + .09) * np.sin(t)) for t in np.radians((22, 40, 56, 68))]], .016, n))
        for q in np.arange(z - .15, zc + r * .55, .28):
            y = (r + .09) * np.cos(np.arcsin(np.clip((q - zc) / (r + .09), 0, 1)))
            s.put(tube("LADDER RUNG", "galv", [(mid + 1.35, y, q), (mid + 1.75, y, q)], .010, v.pick(8, 5, 3)))


def platform(s, v, L, z, Y):
    """Under the round ends: a walk with rails where the shunter stands at the front, a covered frame at the rear."""
    n = v.pick(9, 5, 4)
    grating(s, L - .60, L - .03, -Y + .08, Y - .08, z + .06, "PLATFORM")
    s.put(M.slab("END FLOOR", "chassis", rect(-L + .03, -Y + .08, -L + .62, Y - .08, 0), TOP, z, z + .008, 0))
    x0, x1 = L - .52, L - .06
    for sgn in (1, -1):
        y = sgn * (Y - .09)
        s.put(tube("PLATFORM RAIL", "galv", [(x1, sgn * .62, z + .04), (x1, sgn * .62, z + .98), (x1, sgn * .66, z + 1.02), (x1, y - sgn * .04, z + 1.02), (x1, y, z + .98), (x1, y, z + .04)], .017, n), tube("PLATFORM RAIL", "galv", [(x1, sgn * .62, z + .55), (x1, y, z + .55)], .013, n))
    s.put(tube("HANDWHEEL SHAFT", "castiron", [(x1 - .12, -.40, z + .05), (x1 - .12, -.40, z + .80)], .016, n), *[tube("HANDWHEEL", "tap_yellow", P, q, v.pick(7, 5, 3)) for P, q in (([(x1 - .12 + .15 * np.cos(t), -.40 + .15 * np.sin(t), z + .80) for t in np.linspace(0, 2 * np.pi, v.pick(25, 13, 7))], .011),
          *[([(x1 - .12, -.40, z + .80), (x1 - .12 + .15 * np.cos(t), -.40 + .15 * np.sin(t), z + .80)], .009) for t in (.2, 2.3, 4.4)])])
    _ = x0


def valves(s, v, mid, r, z, zc, Y, gas):
    """Under the lowest point: the bottom valve, a pipe to each side with its flap, lid, chain and lever."""
    n = v.pick(18, 9, 6)
    low = zc - r
    s.put(revolve("BOTTOM VALVE", "castiron", [(0, low - .34), (.13, low - .34), (.15, low - .30), (.15, low - .10), (.20, low - .08), (.20, low + .05), (0, low + .05)], v.pick(26, 12, 6), "z").moved(t=(mid + .35, 0, 0)))
    h = max(low - .26, z - .50)
    for sgn in (1, -1):
        x = mid + .35 + (.32 * sgn if gas else 0)
        s.put(tube("OUTLET PIPE", "castiron", [(mid + .35, sgn * .10, h), (x, sgn * .55, h), (x, sgn * (Y - .10), h - .05)], .062, n))
        for y, q, d in ((Y - .36, .115, .030), (Y - .32, .115, .030), (Y - .10, .095, .030), (Y - .04, .085, .075)):
            s.put(M.turned("OUTLET FLANGE", "castiron" if q > .09 else "alu", [(0, 0), (q, 0), (q, d), (0, d)], n).moved(np.diag([1.0, sgn, sgn]) if sgn > 0 else np.diag([-1.0, -1.0, 1.0]), (x, sgn * y, h - .04)))
        s.put(tube("OUTLET LEVER", "tap_yellow", [(x, sgn * (Y - .34), h + .08), (x, sgn * (Y - .34), h + .15), (x + .06, sgn * (Y - .28), h + .16), (x + .24, sgn * (Y - .24), h + .13)], .012, v.pick(8, 5, 4)))
        s.close(tube("LID CHAIN", "galv", [(x, sgn * (Y + .01), h - .11), (x - .08, sgn * (Y + .01), h - .20), (x - .16, sgn * (Y - .06), h - .10), (x - .18, sgn * (Y - .10), h + .02)], .006, 6, spline=4))
        s.put(M.slab("OUTLET HOLDER", "chassis", rect(x - .11, h - .02, x + .11, z - .10, 0), SIDE, *sorted((sgn * (Y - .22), sgn * (Y - .21))), 0))


def board(s, v, r, z, zc, Y, a, b, mid):
    """The dark board on the frame with the number and the tables, and what stands on the barrel: the owner's mark, the orange plate, the diamond."""
    _name, up, un, sign = INSIDE[v.inside]
    e = v.pick(.003, 0, 0)
    for k in (1, -1):                                                     # each side, as one looks at it
        x = (v.front_x if k > 0 else v.rear_x) + k * .10
        lo, hi, y = z - .06, z + .46, Y + .004
        s.put(M.slab("TEXT BOARD", "chassis", rect(x - 1.05, lo, x + 1.05, hi, .02, 2), SIDE, *sorted((k * (y - .016), k * y)), e, seg=1))
        for q in (x - .8, x, x + .8):
            s.put(M.slab("BOARD HOLDER", "chassis", rect(q - .03, z - .18, q + .03, hi - .08, 0), SIDE, *sorted((k * (Y - .02), k * (y - .015))), 0))
        G.load_table(s, k, x + k * 1.0, lo + .18, y, (41, 49, 58, 66))
        G.number(s, k, x - k * .42, lo + .36, y, high=.095, wide=1.10, ink="white")
        G.owner(s, k, x - k * .42, lo + .07, y, high=.075, wide=1.10, ink="white")
        G.write(s, k, x - k * .0, lo + .175, y, (0, 0, "UACNS" if v.shield == "silo" else "ZAGNS" if v.inside == "gas" else "ZACNS", .070), (.42, .010, f"{v.length + 1.24:.2f} M", .046), mat="white")
        G.write(s, k, x + k * 1.0, lo + .05, y, (0, 0, "24.0 T   REV 05.26", .044), mat="white")
        w = [q for q in s.out if q.name == "LETTERS" and q.mat == "marking"]
        for q in w:                                                     # on the dark board everything is white
            q.mat = "white"
        # on the barrel
        t = lambda q, d=.004: (k * np.sqrt(max((r + d) ** 2 - (q - zc) ** 2, .01)))                                  # noqa: E731
        s.logo.append((k, mid - k * .1, zc + (.46 if v.shield == "yes" else .16), 1.9, .46 if v.shield == "yes" else .74, None))          # it follows the round
        if up:
            q, X = z + .02, x - k * 1.62
            y = Y + .006
            s.put(M.slab("DANGER PLATE", "tank_orange", rect(X - .20, q, X + .20, q + .30, .01, 1), SIDE, *sorted((k * (y - .006), k * y)), 0), M.slab("PLATE HOLDER", "chassis", rect(X - .215, q - .015, X + .215, q + .315, .01, 1), SIDE, *sorted((k * (y - .022), k * (y - .007))), e, seg=1),
                  M.slab("PLATE HOLDER", "chassis", rect(X - .03, z - .18, X + .03, q + .1, 0), SIDE, *sorted((k * (Y - .02), k * (y - .021))), 0))
            if v.near:
                f = np.stack([np.array([-k, 0, 0.]), np.array([0, 0, 1.]), np.array([0, k, 0.])], 1)
                for text, dz in ((up, .168), (un, .030)):
                    for p in M.letters(text, .100, "black", weight=.17, name="DANGER NUMBER"):
                        s.put(p.moved(f, (X + k * M.wide(text, .100) / 2, k * y, q + dz)))
                s.put(M.slab("DANGER NUMBER", "black", rect(X - .20, q + .146, X + .20, q + .154, 0), SIDE, *sorted((k * y, k * (y + .001))), 0), *[M.slab("DANGER NUMBER", "black", rect(*o, 0), SIDE, *sorted((k * y, k * (y + .001))), 0) for o in ((X - .20, q, X + .20, q + .009), (X - .20, q + .291, X + .20, q + .30), (X - .20, q, X - .191, q + .30), (X + .191, q, X + .20, q + .30))])
            c = zc - r * .50
            X = x - k * 1.62
            m = max(3, round((b - a) / 1.95))                          # beside a band, not over one
            band = a + (b - a) * round((X - a) / (b - a) * m) / m
            X = band + (.27 if X >= band else -.27) if abs(X - band) < .27 else X
            # the diamond lies on the round: turned to its slope
            ny, nz = np.cos(np.arcsin((c - zc) / r)) * k, (c - zc) / r
            F = np.stack([np.array([-k, 0, 0.0]), np.cross([0, ny, nz], [-k, 0, 0.0]), np.array([0, ny, nz])], 1)
            at = np.array([X, t(c), c])
            for d, mat, l0 in ((.150, "plate_white" if sign == "tap_red" else "black", .008), (.138, sign, .0095)):
                s.put(M.slab("DANGER SIGN", mat, [(-d, 0), (0, -d), (d, 0), (0, d)], np.eye(3), l0 - .006, l0 + .001, 0).moved(F, at))
            if v.near:                                                  # a flame over a line
                s.put(M.slab("SIGN PICTURE", "black", [(-.030, .0), (-.042, .030), (-.030, .058), (-.022, .040), (-.004, .092), (.012, .050), (.022, .064), (.036, .034), (.028, .0)][::-1], np.eye(3), .0105, .0112, 0).moved(F, at), M.slab("SIGN PICTURE", "black", rect(-.045, -.018, .045, -.010, 0), np.eye(3), .0105, .0112, 0).moved(F, at))


@drawn
def silo(v):
    """The barrel for powder: two or three round hoppers under it in a row, blown out through a pipe along the wagon."""
    s = Look(v, LIMITS["body"], 0, drop=("BOLT",))
    L, z, h, r = v.length / 2, v.floor, v.high, v.tank / 2
    mid, zc = (v.front_x + v.rear_x) / 2, h - r - .2
    n = v.pick(96, 40, 12)
    a, b, deep, Y = -L + .30 + .50, L - .30 - .50, .50, 1.30
    s.boxes.append(((b - a + 1.0, 1.72 * r, 2 * r), (0, 0, zc)))
    s.boxes.append(((b - a, 1.48, .19), (0, 0, zc + r + .095)))
    bend = dish(r, deep, v.pick(16, 8, 3))
    s.put(barrel("TANK SHELL", C, [*((a - d, q) for d, q in bend[::-1]), *((b + d, q) for d, q in bend)], zc, n))
    free = max(0.0, v.low)
    k = max(1, round(free / 2.7)) if free > 1.6 else 0
    out = .42
    for i in range(k):                                                    # hoppers that grow out of the barrel
        x = mid + free * ((i + .5) / k - .5)
        R = min(r * .93, free / k / 2 - .03)
        t = np.linspace(0, 2 * np.pi, v.pick(72, 28, 8), endpoint=False)
        ring = lambda q, zz: np.stack([x + q * np.cos(t), q * np.sin(t), np.full(len(t), zz) if np.isscalar(zz) else zz], 1)                                      # noqa: E731
        up = zc - np.sqrt(np.maximum(r * r - (R * np.sin(t)) ** 2, .0)) + .01
        s.put(M.loft("SILO CONE", C, [ring(.15 + (R - .15) * u, out + (up - out) * u) for u in np.linspace(0, 1, v.pick(6, 3, 2))], angle=50))
        if v.near:
            s.put(revolve("CONE FLANGE", "castiron", [(0, out - .10), (.17, out - .10), (.17, out - .03), (.21, out - .03), (.21, out + .03), (0, out + .03)], v.pick(26, 12, 6), "z").moved(t=(x, 0, 0)))
            q = [np.stack([x + (R + .02) * np.cos(t), (R + .02) * np.sin(t), up - .012], 1)]
            s.put(tube("CONE SEAM", C, q[0], .016, v.pick(6, 4, 3), closed=True))
    G.frame(s, v, Y, z - .02, .22, sill=.30, side="chassis", cross=[-L + .5, v.rear_x, v.front_x, L - .5], hang=.05, mid_beam=False, brakes=False)
    for p in s.out:
        p.mat = "chassis" if p.mat == C and p.name not in ("TANK SHELL", "SILO CONE", "CONE SEAM") else p.mat
    if not v.near:
        for x in (v.front_x, v.rear_x):
            s.box("TANK SADDLE", "chassis", (x - .8, x + .8), (-1.2, 1.2), (z - .05, zc - .75 * r), 0, 0)
        s.box("TOP WALK", "galv", (a, b), (-.32, .32), (zc + r, zc + r + .19), 0, 0)
        return s.ready()
    saddles(s, _Plain(v), r, z, zc, Y, a, b)
    for x in np.linspace(a, b, max(3, round((b - a) / 2.4))):
        s.put(strap("WELD SEAM", C, x, .022, r, .0035, zc, n + 1))
    # along the top: a walk on both sides of the hatches, a ladder in the middle of each side
    top, N = zc + r, v.pick(9, 5, 4)
    m = max(2, k)
    for i in range(m):
        x = mid + (b - a) * .72 * ((i + .5) / m - .5)
        s.put(revolve("ROOF HATCH", C, [(0, top - .10), (.24, top - .10), (.24, top + .075), (.285, top + .075), (.285, top + .10), (.22, top + .135), (0, top + .15)], v.pick(36, 18, 8), "z").moved(t=(x, 0, 0)))
        for t in np.arange(0, 6.2, .785 * 2):
            s.put(M.slab("HATCH CLAMP", "zinc", rect(-.02, -.05, .02, .02, 0), TOP, top + .04, top + .15, 0).moved(np.array([[np.cos(t), -np.sin(t), 0], [np.sin(t), np.cos(t), 0], [0, 0, 1.0]]), (x + .30 * np.sin(t) * -1, .30 * np.cos(t), 0)))
    for sgn in (1, -1):
        for q in np.linspace(a + .4, b - .4, 4)[:-1]:
            e = (b - a - .8) / 3
            grating(s, q + .01, q + e - .01, *sorted((sgn * .34, sgn * .70)), top + .03)
        s.put(tube("WALK RAIL", "galv", [(a + .4, sgn * .74, top - .06), (a + .4, sgn * .74, top + .18), (b - .4, sgn * .74, top + .18), (b - .4, sgn * .74, top - .06)], .014, N))
        x = mid + sgn * free / 2 * (1 if k > 1 else 1.1)
        pts = lambda X: [(X, sgn * (r + .10), z - .50), (X, sgn * (r + .10), zc), *[(X, sgn * (r + .10) * np.cos(t), zc + (r + .10) * np.sin(t)) for t in np.radians((25, 42, 58))]]                                        # noqa: E731
        s.put(tube("SIDE LADDER", "galv", pts(x - .2), .016, N), tube("SIDE LADDER", "galv", pts(x + .2), .016, N))
        for q in np.arange(z - .4, zc + r * .7, .28):
            y = sgn * (r + .10) * np.cos(np.arcsin(np.clip((q - zc) / (r + .10), 0, 1)))
            s.put(tube("LADDER RUNG", "galv", [(x - .2, y, q), (x + .2, y, q)], .010, v.pick(8, 5, 3)))
    if k:                                                                # the pipe the powder is blown out through, one for the air
        x0, x1 = mid - free / 2 + .1, mid + free / 2 - .1
        s.put(tube("OUTLET PIPE", "castiron", [(x0, .16, out - .06), (x1, .16, out - .06)], .055, v.pick(16, 9, 5)), tube("AIR PIPE", "galv", [(x0, -.62, z - .16), (x1, -.62, z - .16)], .038, v.pick(12, 7, 4)))
        for i in range(k):
            x = mid + free * ((i + .5) / k - .5)
            s.put(tube("AIR PIPE", "galv", [(x + .1, -.62, z - .16), (x + .1, -.45, z - .30), (x + .05, -.18, out)], .022, v.pick(8, 5, 3)))
        for sgn in (1, -1):
            s.put(tube("OUTLET PIPE", "castiron", [(mid, .16, out - .06), (mid, sgn * .5, out - .02), (mid, sgn * 1.16, out + .10)], .055, v.pick(16, 9, 5)), M.turned("OUTLET FLANGE", "alu", [(0, 0), (.095, 0), (.095, .09), (0, .09)], 20).moved(np.eye(3) if sgn > 0 else np.diag([-1.0, -1.0, 1.0]), (mid, sgn * 1.14, out + .10)))
    platform(s, v, L, z, Y)
    board(s, _Plain(v), r, z, zc, Y, a, b, mid)
    return s.ready()


class _Plain:
    """A silo's values with what only a tank chooses."""
    inside, shield, skin = "food", "silo", "bare"

    def __init__(self, v):
        self._v = v

    def __getattr__(self, n):
        return getattr(self._v, n)


OWN = (TANK, Field("inside", "What is in it", tuple(Option(i, q[0]) for i, q in INSIDE.items())), Field("skin", "Its skin", (Option("jacket", "Jacket with bands"), Option("bare", "Bare steel"))),
       Field("walk", "The way up", (Option("end", "Platform and ladder at the end"), Option("side", "Ladder at the side"), Option("none", "None"))), Field("shield", "Sun shield", (Option("no", "No"), Option("yes", "Yes"))),
       Field("band", "Orange line", (Option("no", "No"), Option("yes", "Yes"))))
_ = (rounded,)
MODULES = (
    Body("tank", "Tank", tank, version=2, says=("number", "name", "mark"), zone=0, weight=5, length=(8.0, 20.0, .01, 17.0), over=2.77, holds=lambda v: round((v.length - 1.6) * .785 * (v.tank - .02) ** 2 * .85, 1), mass=lambda v: .9 * v.length,
         usual={**W, "body_across": 2.7, "body_bed": 1.2, "body_top": 4.28, "body_tank": 2.90}, **{**sized(FULL[:-1], fields=OWN), "close": True, "width": lambda v: max(v.across, v.tank), "clear": lambda v: min(v.bed - .22, v.top - v.tank - .25)}),
    Body("silo", "Silo for powder", silo, version=2, says=("number", "name", "mark"), zone=0, weight=2, length=(8.0, 20.0, .01, 16.24), over=2.52, low=lambda v: 0.0, holds=lambda v: round((v.length - 1.8) * .785 * v.tank ** 2 * 1.0, 1), mass=lambda v: .7 * v.length,
         usual={**W, "body_across": 2.9, "body_bed": 1.2, "body_top": 4.28, "body_tank": 2.8}, clear=lambda v: min(v.bed - .22, v.top - v.tank - .2), **{**sized(FULL[:-1], fields=(TANK,)), "close": True}),
)
