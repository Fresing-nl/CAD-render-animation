"""The bodies of the big forklifts (task 0891c, group B): 10 – 18 t with twin tyres. The skin is one body (``hull``) that the covers, the counterweight
and what lies on them are cut from, so they stay flush. Sizes: ``tasks/0891/REF-trucks-big.md``; the cab: ``truck_big_cab.py``; steel and stone:
``truck_big_steel.py``; 5 – 9 t: ``truck_big_mid.py``."""
from __future__ import annotations

import math
from types import SimpleNamespace as NS

import numpy as np

from ..kit import part
from ..machine_frame import Body, Drive, Place, Weight
from . import _lift as L
from . import truck_big_cab as C
from . import truck_big_mast as M
from ._lift import (FLAT, FRONT, SIDE, TOP, K, Sd, arc, ball_box, bent, bolt, circle, cross, ease, ext, few, grown, pin, rbox, rect, revolve, rod, rounded,
                    shell, soft, tube, turned, unit)
from .truck_big_skin import fine
from .truck_big_wheels import steered
from .truck_big_cab import LIMIT, lean, slab, cast, join, less, meet, Cab, drawn, fair, hit, skin

ASKS = ("wheelbase", "width", "rear", "floor", "deck", "top", "under", "tyre_r", "tyre_w", "rear_r", "rear_w", "face", "lifts", "seat", "room", "nose", "n", "swing", "clear", "arm_wide", "run", "place")


# --------------------------------------------------------------------------------------------- pieces the big ones share
def spots(name, mat, outline, where, node="body"):
    """The same small flat outline laid down many times [(frame, at), …]: holes one looks at, not through."""
    o = np.pad(np.asarray(outline, float), ((0, 0), (0, 1)))
    n = len(o)
    T = np.array([(0, i, i + 1) for i in range(1, n - 1)])
    return part(name, mat, np.concatenate([o @ F.T + np.asarray(at) for F, at in where]), np.concatenate([T + n * i for i in range(len(where))]), 40, node)


def tread(m, x0, x1, y0, y1, z, side=1, mat="alu", lip=.045):
    """A step: a folded plate with grip holes, its front edge turned down."""
    a, b = sorted((side * y0, side * y1))
    o = rect(x0, a, x1, b, .012, 3 if m.close else 1)
    holes = []
    if m.close:
        e = max(1.0, ((x1 - x0) * (b - a) / .16) ** .5)
        n, k = max(2, int((x1 - x0 - .06) / .10 / e)), max(1, int((b - a - .03) / .066 / e))
        holes = [[(x + p * e, y + r * e) for p, r in ((-.027, 0), (-.018, -.0095), (.018, -.0095), (.027, 0), (.018, .0095), (-.018, .0095))] for x in np.linspace(x0 + .055, x1 - .055, n) for y in np.linspace(a + .040, b - .040, k)]
    m.add(slab("STEP", mat, o, TOP, z - .006, z, 0, holes=holes), rbox("STEP EDGE", mat, (x1 - x0, .006, lip), ((x0 + x1) / 2, side * (y1 - .003), z - lip / 2), .002, 1 if m.close else 0))
    if m.near:
        m.add(*(rbox("STEP END", mat, (.006, b - a, lip), (x, (a + b) / 2, z - lip / 2), 0) for x in (x0 + .003, x1 - .003)))


def grip_plate(m, outline, z, mat="rubber"):
    """A deck one walks on: a dark plate with rows of raised dots."""
    m.add(slab("DECK PLATE", mat, outline, TOP, z - .004, z + .004, .002))
    if m.close:
        o = cross(grown(outline, -.035))
        lo, hi = np.asarray(outline)[:, :2].min(0), np.asarray(outline)[:, :2].max(0)
        e = .07 * max(1.0, (abs(cross(outline).area()) / .5) ** .4)
        dot = np.array([(-.019, 0), (-.010, -.006), (.010, -.006), (.019, 0), (.010, .006), (-.010, .006)])
        at = [(x, y, z + .0062) for i, x in enumerate(np.arange(lo[0] + .05, hi[0] - .03, e)) for y in np.arange(lo[1] + .05 + (i % 2) * e / 2, hi[1] - .03, e) if not (o ^ cross(circle(x, y, .004, 6))).is_empty()]
        turn = np.array([[0, -1.0, 0], [1.0, 0, 0], [0, 0, 1.0]])
        m.add(spots("DECK GRIP", "plastic", dot, [(TOP if i % 2 else turn, q) for i, q in enumerate(at)]))


def rail(m, pts, r=.017, feet=(), mat="blackpaint", bend=.07):
    """A handrail, its feet on plates."""
    m.add(tube("HANDRAIL", mat, bent(pts, bend, 7 if m.close else 3), r, 14 if m.close else 6 if m.near else 5))
    if m.near:
        for p, to in feet:
            F, at = L.against(p, to)
            m.add(L.laid(slab("RAIL FOOT", mat, rect(-.034, -.034, .034, .034, .010, 1), FLAT, 0, .008, .002), (F, at)), few([L.laid(q, (F, at)) for a in (-.022, .022) for q in bolt((a, 0, .008), (0, 0, 1), .008)]))


def drive_axle(m, R, half, k, W, w, twin):
    """The front axle: its housing with the differential, the brakes' drums at the wheels."""
    z = R * .985
    m.add(cast("DRIVE AXLE", "castiron", join(join(rod((0, -half + .06, z), (0, half - .06, z), .108 * k, .02), rod((-.20 * k, 0, z), (.08 * k, 0, z), .200 * k, .05), .05), ball_box((-.12 * k, -half + .10, z - .110 * k), (.085 * k, half - .10, z + .11 * k), .04), .03), .016, tol=3.0) if m.near else tube("DRIVE AXLE", "castiron", [(0, -half, z), (0, half, z)], .15 * k, 6))
    b, n = w / 2, 28 if m.close else 14
    end = W - b - (w + .03 if twin else 0) - b * (.48 if twin else .25)                 # to the web of the wheel's rim, or of the inner one's
    if m.near:
        m.add(tube("AXLE PIN", "castiron", [(0, -(W - .7 * b), z), (0, W - .7 * b, z)], .095 * k, n))                   # (it carries the wheels: through both rims)
        m.two(turned("BRAKE DRUM", "castiron", [(0, end), (.31 * R, end), (.33 * R, end - .010), (.33 * R, half + .030), (.30 * R, half + .012), (.20 * R, half + .004), (0, half + .004)], n).moved(t=(0, 0, z)))
        m.add(few([bolt((.08 * k, .16 * k * math.cos(a), z + .16 * k * math.sin(a)), (1, 0, 0), .014) for a in np.linspace(0, 2 * math.pi, 10, endpoint=False)]))


def front_beams(m, v, wheel, top, back, low, mat="greypaint"):
    """The frame's two side plates between mast and wheels: they carry the axle and, at their nose, the pins the mast turns on; across them the beam
    the tilting cylinders push from. ``wheel`` = the wheels' inner side, ``top`` / ``low`` / ``back`` = to where they reach."""
    R, n = v.tyre_r, v.nose
    y, t, r = M.ears(v)
    x, z = M.pivot(v)
    y1 = wheel - .024
    y0 = min(max(y + t + .018 + 2.2 * M.sizes(v)["lift_r"], y1 - .055), y1 - .016)
    o = soft([(back, low), (-R * .55, low), (-R * .30, z - r * .9), (x + r * .5, z - r * .9), (n, z - r * .2), (n, z + r), (n - .20 * (top - z) - .02, top), (back, top)], [0, .06, .06, .05, .05, .10, .05, 0])
    m.two(slab("FRAME BEAM", mat, o, SIDE, y0, y1, .005, seg=2))
    q, (tx, tz, _mz) = M.sizes(v)["tilt_r"], M.tilt(v)
    zt = tz - 2.4 * q - .006
    m.add(rbox("TILT BEAM", mat, (3.6 * q, 2 * y1 - .01, .09), (tx - .3 * q, 0, zt - .045), .010, 2 if m.close else 1 if m.near else 0))
    if m.near:                                                        # the pins' bosses, bolted
        m.two(turned("MAST PIN", "castiron", [(0, y1 + .008), (r * .80, y1 + .008), (r * .86, y1 + .002), (r * .86, y0 - .002), (r * .5, y0 - .006), (r * .5, y + t + .004), (0, y + t + .004)], 30 if m.close else 14).moved(t=(x, 0, z)))
    return y0, y1


def steer_axle(m, v, k, top):
    """The rear axle: a welded box, waisted, open at both ends – the arms with the wheels come out of it, the rod that steers them beside each –, and the pin
    it swings on under the counterweight."""
    a = steered(v)
    c, z, x, g = a.c, a.z, -v.wheelbase, a.g
    if m.light:
        m.add(rbox("STEERING AXLE", "castiron", (.16 * g, 2 * c, .10 * g), (x, 0, z), 0, 0))
        return
    w0, w1, t = a.mid, a.mouth, .009 * g
    seg = 2 if m.close else 1
    plan = rounded([(x - w0, 0), (x - w1, -c), (x + w1, -c), (x + w0, 0), (x + w1, c), (x - w1, c)], [.05, .016, .016, .05, .016, .016], 4 if m.close else 2)
    m.add(slab("STEERING AXLE", "castiron", plan, TOP, z - .046 * g, z - .030 * g, .004, seg=seg), slab("STEERING AXLE", "castiron", plan, TOP, z + .064 * g, z + .080 * g, .004, seg=seg))
    for s in L.BOTH:
        wall = [(x + s * w0, 0), (x + s * w1, c - .012), (x + s * (w1 - t), c - .012), (x + s * (w0 - t), 0), (x + s * (w1 - t), -c + .012), (x + s * w1, -c + .012)]
        m.add(slab("STEERING AXLE", "castiron", np.array(wall), TOP, z - .032 * g, z + .066 * g, 0))
        m.add(few([bolt((x + s * (w1 - .035), y * (c - .035), z + .080 * g), (0, 0, 1), .013) for y in L.BOTH]))
    zp = z + .080 * g + .085 * k                                     # the pin it swings on, in an eye on the box, its two blocks under the counterweight
    eye_ = [(-.13 * k, z + .078 * g), (.13 * k, z + .078 * g), *[(.075 * k * math.cos(b), zp + .075 * k * math.sin(b)) for b in np.radians(np.linspace(-10, 190, 15 if m.close else 9))]]
    m.add(slab("STEERING AXLE", "castiron", eye_, FRONT, x - .10 * k, x + .10 * k, .008, seg=seg))
    for s in L.BOTH:
        m.add(slab("AXLE BEARING", "castiron", [(-.14 * k, top + .03), (-.14 * k, zp + .06 * k), (-.07 * k, zp - .07 * k), (.07 * k, zp - .07 * k), (.14 * k, zp + .06 * k), (.14 * k, top + .03)], FRONT, *sorted((x + s * .115 * k, x + s * .175 * k)), .004))
    m.add(pin((x - .19 * k, 0, zp), (x + .19 * k, 0, zp), .045 * k))


def stack(m, x, y, z0, z1, r=.048, side=1):
    """An exhaust standing up: a pipe with its heat shield full of holes, a bent end that looks back."""
    n = 28 if m.close else 14 if m.near else 7
    m.add(tube("EXHAUST", "stainless", bent([(x, y, z0), (x, y, z1 - .07), (x - .13, y, z1 + .02)], .09, 6), r, n))
    zs0, zs1 = z0 + .07, z1 - .22
    R = r * 1.52
    m.add(revolve("HEAT SHIELD", "alu", [(R - .004, zs0), (R, zs0), (R, zs1), (R - .004, zs1), (R - .004, zs0)], n, "z").moved(t=(x, y, 0)))
    if m.close:
        o = np.array([(0, -.013), (.005, -.009), (.005, .009), (0, .013), (-.005, .009), (-.005, -.009)])
        rows = [(a, z) for i, z in enumerate(np.arange(zs0 + .05, zs1 - .03, .050)) for a in np.linspace(0, 2 * math.pi, 9, endpoint=False) + (i % 2) * .349]
        m.add(spots("HEAT SHIELD HOLE", "dark", o, [(np.stack([[-math.sin(a), math.cos(a), 0], [0, 0, 1.0], [math.cos(a), math.sin(a), 0]], 1), (x + (R + .0008) * math.cos(a), y + (R + .0008) * math.sin(a), z)) for a, z in rows]))
    if m.near:
        for z in (zs0 + .02, zs1 - .02):
            m.add(revolve("SHIELD CLAMP", "zinc", [(R + .001, z - .008), (R + .004, z - .008), (R + .004, z + .008), (R + .001, z + .008)], n, "z").moved(t=(x, y, 0)))


def intake(m, x, y, z0, z1, r=.055):
    """The engine's air: a black pipe with its rain cap."""
    n = 32 if m.close else 16 if m.near else 7
    m.add(tube("AIR PIPE", "plastic", [(x, y, z0), (x, y, z1 - .15)], r, n), revolve("AIR CAP", "plastic", [(0, z1), (r * 1.2, z1 - .006), (r * 2.05, z1 - .035), (r * 2.15, z1 - .06), (r * 2.05, z1 - .115), (r * 1.5, z1 - .150), (r * 1.02, z1 - .165), (0, z1 - .165)], n, "z").moved(t=(x, y, 0)))
    if m.close:
        m.add(*[rbox("AIR SLOT", "dark", (.002, .010, .050), (r * 2.12, 0, z1 - .088), 0, 0).moved(L.turn_z(a), (x, y, 0)) for a in np.arange(0, 360, 20)])
    if m.near:
        m.add(revolve("AIR CLAMP", "zinc", [(r + .001, z1 - .19), (r + .005, z1 - .19), (r + .005, z1 - .175), (r + .001, z1 - .175)], n, "z").moved(t=(x, y, 0)))


def flanged(m, name, mat, outline, y, side, to=.008):
    """A cover on a flat side with its gap, two quarter-turn locks."""
    m.add(L.cover(name, mat, outline, y, side, to))
    if m.near:
        o = np.asarray(outline)
        x0, x1, z0, z1 = o[:, 0].min(), o[:, 0].max(), o[:, 1].min(), o[:, 1].max()
        m.add([revolve("COVER LOCK", "zinc", [(0, .004), (.013, .004), (.016, 0)], 20, "y").moved(np.diag([1, side, 1.0]) if side > 0 else np.diag([-1, -1, 1.0]), (x, side * (y + to), z)) for x, z in ((x0 + .06, z1 - .06), (x1 - .06, z1 - .06))] if x1 - x0 > .3 and z1 - z0 > .2 else [])


def stripes(m, f, y0, y1, z, s, h=.080):
    """Black and yellow at 45° on a tail's lower corner, from ``y0`` outwards to ``y1``: it swings out."""
    if not m.near:
        return
    n = max(3, int(round((y1 - y0 - h) / h)))
    b = (y1 - y0 - h) / n
    for i in range(n):
        y = y0 + b * i
        o = np.array([(s * y, z), (s * (y + b), z), (s * (y + b + h), z + h), (s * (y + h), z + h)])
        m.add(skin("EDGE MARK", "signal" if i % 2 else "ink", f, o if s > 0 else o[::-1], FRONT, -1, .0010 if m.close else .0024, .03))


def eye(m, x, y, z, k=1.0, f=None):
    """A lifting eye: a plate with a hole, welded on; ``f`` = the skin it stands on."""
    if f is not None:
        z = min(float(hit(f, (x + q * .07 * k, y, z + .5), (0, 0, -1), 2)[0][2]) for q in (-1, 0, 1)) - .010
    o = soft([(-.084 * k, -.004), (-.045 * k, .016 * k), (-.043 * k, .098 * k), (.043 * k, .098 * k), (.045 * k, .016 * k), (.084 * k, -.004)], [0, .030 * k, .0425 * k, .0425 * k, .030 * k, 0])
    o = lean(o, .0009 if m.close else .004)
    m.add(slab("LIFTING EYE", "body", o + [x, z], SIDE, y - .010 * k, y + .010 * k, .003, holes=[circle(x, z + .055 * k, .021 * k, 14 if m.close else 7)] if m.near else (), seg=1))


def name_of(text, h, mat):
    """The letters of a name, with few points round their bends, further off with fewer."""
    ps = L.letters(text, h, mat, .17, .0010, .12)
    out = []
    for p in ps:
        c = p.V[p.T][:, :, :2]
        a = np.linalg.det(np.stack([c[:, 1] - c[:, 0], c[:, 2] - c[:, 0]], 1))
        cs = L.m3.CrossSection([t if q > 0 else t[::-1] for t, q in zip(c, a) if abs(q) > 1e-9], L.m3.FillRule.Positive).offset(-.066 * h, L.m3.JoinType.Miter).simplify(.012 * h).offset(.066 * h, L.m3.JoinType.Miter).simplify((.009 if K.close() else .030) * h)
        g = cs.extrude(.001).to_mesh64()
        V, T = np.asarray(g.vert_properties)[:, :3], np.asarray(g.tri_verts, int)
        T = T[V[T][:, :, 2].min(1) > .0005]
        used, T = np.unique(T, return_inverse=True)
        out.append(part(p.name, p.mat, V[used], T.reshape(-1, 3), 30))
    return out


def name_on(m, f, text, h, at, side, mat="white"):
    """The machine's name on the skin itself."""
    if m.light:
        return
    p, _n = hit(f, (at[0], side * 3, at[1]), (0, -side, 0), 6)
    F = L.against(p, (0, side, 0))
    m.add(K.stuck([q.moved(t=(-L.wide(text, h) / 2, -h / 2, 0)) for q in name_of(text, h, mat)], f, F, .0016 if m.close else .0030))                       # (over the skin as it is drawn, with fewer triangles from further off)


# --------------------------------------------------------------------------------------------- 10 – 18 t
def heavy_cab(v) -> Cab:
    x1, x0 = v.seat[0] + v.room[0] / 2, v.seat[0] - v.room[0] / 2
    return Cab(x0, x1, v.floor - C.WALL, v.top, min(v.room[1] / 2, .74), lean=.085, rake=.27, back=.12, bow=.17, round_=.26, sill=.46, front=.24, roof=.13, split=.42)


def lines(v) -> NS:
    """The places its pieces share."""
    R, W, wb = v.tyre_r, v.width / 2, v.wheelbase
    c = heavy_cab(v)
    q = NS(W=W, R=R, wb=wb, cab=c, back=c.x0 - .015, inner=W - 2 * v.tyre_w - .07, wheel=W - 2 * v.tyre_w - .03, plat=c.z0 - .055, hood=v.deck, sill=v.under + .02)
    q.beam = min(q.inner, .66)                                      # half the frame's width between the front wheels
    q.step0 = -R - .115                                              # the steps: from behind the front wheel
    q.step1 = q.step0 - .74
    q.arch = v.rear_r + .10
    q.split = -wb + v.rear_r * .25
    q.tail = v.rear
    return q


def shouldered(d, e, z, r, q, slope, lo, hi) -> Sd:
    """A wide lower body (``d``) with a level edge, a narrower one (``e``) standing on it: ``z`` = how high each point lies over that edge, ``r`` / ``q`` =
    the round of the edge and of the corner behind it, ``slope`` = how much the ledge rises inwards."""
    n = math.sqrt(1 + slope * slope)
    top = Sd(lambda P: (z(P) + slope * np.maximum(d(P), -.8)) / n, lo, hi)
    return join(meet(Sd(d, lo, hi), top, r), Sd(e, lo, hi), q)


def hull(v, q) -> Sd:
    """The skin behind the steps: wide below, a shoulder that rises to the back, a hood that grows into the tail."""
    W, X, wb = q.W, q.tail, q.wb
    xf = q.step1 + .30
    half = [(xf, W - .012), (-wb + .3, W - .012), (-wb - .15, W - .02), (X + .42, W - .13), (X + .20, W * .72), (X + .06, W * .42), (X, 0)]
    plan = fair(half + [(x, -y) for x, y in half[-2::-1]], .008, .03, bow=True)
    h = q.cab.half + .06
    up_ = [(xf, h), (q.back - .55, h), (-wb + .1, h), (-wb - .30, h - .05), (X + .32, min(h - .16, W * .62)), (X + .20, W * .35), (X + .150, 0)]
    upper = fair(up_ + [(x, -y) for x, y in up_[-2::-1]], .02, .03, bow=True)
    o, u = ext(plan, TOP, -.5, 3.5, 0), C.wide(upper, TOP, -.5, 3.5)
    ar = ext(arch_of(v, q), SIDE, -2, 2, 0)
    z0, z1 = q.plat, q.hood - .235                                  # the shoulder: at the platform in front, higher at the tail

    def at(P):
        return P[:, 2] - (z0 + (z1 - z0) * ease((q.step1 - P[:, 0]) / (q.step1 - X)))

    def low(P):
        x, z = P[:, 0], P[:, 2]
        k = np.stack([x, 0 * x, z], 1)
        flare = .012 * ease(1 - (ar.f(k) - .02) / .07) * ease(-at(P) / .06)
        return o.f(P) - flare + .13 * ease((.95 - z) / .75) * ease((-wb - .30 - x) / .5)          # (the tail comes in towards the ground)
    return shouldered(low, lambda P: np.maximum(u.f(P) + .11 * np.maximum(at(P) - .10, -.15), -at(P) - .22), lambda P: at(P) - .055, .058, .068, .18, [X - .02, -W - .02, -.3], [xf, W + .02, 2.6])


def corner(q, z, up=.42) -> Sd:
    """What is cut off below at the tail's corners: from behind one sees the tyres there, and no tip is left beside the wheel."""
    W = q.W
    return ext(fine([(W * .42, z - .6), (W * .42, z), (W * .80, z + up * .62), (W + .1, z + up), (W + .1, z - .6)], [0, .26, .30, 0, 0]), FRONT, -30, -q.wb, 0).both()


def arch_of(v, q):
    r, x, z = q.arch, -q.wb, v.rear_r * .985
    A = arc(x, z, r, 180, 0, 37 if K.light() else 121)
    A[:, 0] = np.where(A[:, 0] < x, x + (A[:, 0] - x) * (1 - .030 / r), A[:, 0])         # a little closer behind: more iron there, and the steered tyre still goes past
    return np.concatenate([[(A[0, 0] - .02, -.2)], A, [(x + r + .05, -.2)]])


@drawn("body")
def heavy(m, v):
    q = lines(v)
    W, R, X = q.W, q.R, q.tail
    f = hull(v, q)
    arch = arch_of(v, q)
    # ---- the side covers, from a leaning front edge to the counterweight
    xa, xb = q.step1, q.split
    side = soft([(xa + .02, q.sill), (xb - .04, q.sill), (xb - .04, 3.0), (xa - .38, 3.0), (xa - .30, q.plat + .10), (xa - .14, q.plat + .005)], [.09, 0, 0, 0, .15, .05])
    b = meet(f, less(ext(side, SIDE, -3, 3, 0), ext(arch, SIDE, -4, 4, 0), .060), .014)
    b = meet(b, ext(hood_line(q), SIDE, -3, 3, 0), .055)
    m.add(cast("SIDE COVER", "body", b, .010, even=1) if m.near else cast("SIDE COVER", "body", b, .03))
    if m.near:
        louvres(m, q, f)
    hood_top(m, v, q, f)
    steps(m, v, q, f)
    fenders(m, v, q)
    m.box(X, q.step0, W * .96, v.under, q.plat), m.box(X + .1, q.back, q.cab.half, q.plat, q.hood), m.box(q.step0, .3, q.beam, v.under, q.plat - .1)
    for s in L.BOTH:
        m.box(q.step0, R * .7, (W - q.inner) / 2, 2 * R + .04, 2 * R + .12, s * (W + q.inner) / 2)


def hood_line(q):
    """Its upper side, seen from the side: level behind the cab, falling at the tail."""
    X, z = q.tail, q.hood
    P = fair([(q.back + .3, z), (q.back - .4, z - .004), (-q.wb - .1, z - .022), (X + .30, z - .064), (X + .10, z - .095), (X - .10, z - .125)], .006, .04)       # (it stays clear of the ledge: two planes that nearly meet leave a crack)
    return np.concatenate([P, [(X - .10, -1), (q.step1 + .5, -1), (q.step1 + .5, z)]])


def frame(m, v, q):
    """The welded frame: two beams between the front wheels with the room for the tilting cylinders between them, a wall across, the sills."""
    b, z1, R = q.beam, q.plat - .02, q.R
    x0, n = q.step1 - .1, v.nose
    o = soft([(x0, v.under + .05), (-R * .5, v.under + .05), (-R * .5, z1), (x0, z1)], [0, .06, .03, 0])
    plan = rect(x0, -b, 1, b, .03, 4)
    room = [(rect(-R - .38, -b + .055, 1, b - .055, .03, 3), TOP, R + .21, 3, .012)]
    front_beams(m, v, q.wheel, z1, -R * .62, v.under + .05)
    m.add(shell("FRAME", "greypaint", [(o, SIDE, -3, 3, 0), (plan, TOP, -3, 3, 0)], .010, holes=room, h=.016, tol=2.0, even=0))
    if m.near:                                                        # what one sees in there past the mast: hoses, a valve block, the cross tube
        x = -R - .30
        m.add(rbox("VALVE BLOCK", "zinc", (.14, .40, .16), (x, -.05, R + .42), .012, 2), *(tube("HOSE", "hose", [(x + .08, y, R + .44), (x + .20, y, R + .46), (x + .34, y * .8, R + .34), (n - .16, y * .7, R + .25)], .011, 8, spline=4) for y in (-.18, -.12, -.06, .0, .06, .12)),
              tube("CROSS TUBE", "greypaint", [(x + .22, -b + .04, z1 - .06), (x + .22, b - .04, z1 - .06)], .045, 18))
    # sills along the steps, and the box the steps are fixed to
    y = q.cab.half + .03
    m.add(slab("STEP WALL", "blackpaint", rounded([(q.step1 - .06, q.sill), (q.step0 + .03, q.sill), (q.step0 + .03, q.plat - .012), (q.step1 - .06, q.plat - .012)], .02, 3), SIDE, -y, y, .006))


def louvre(q):
    """The opening in the hood's flank, clear of the ledge below it, which rises to the back."""
    x1, x0 = q.back - .14, q.back - .70
    z0, z1 = q.plat, q.hood - .235
    lo = [z0 + (z1 - z0) * float(ease(np.array([(q.step1 - x) / (q.step1 - q.tail)]))[0]) + .215 for x in (x0, x1)]
    hi = q.hood - .070
    lo = [min(z, hi - .10) for z in lo]
    return soft([(x0, lo[0]), (x1, lo[1]), (x1, hi), (x0, hi)], .025)


def louvres(m, q, f):
    """A louvred plate on the hood's flank."""
    o = louvre(q)
    for s in L.BOTH:
        m.add(skin("VENT FRAME", "plastic", f, o, SIDE, s, .004, .05), skin("VENT", "dark", f, grown(o, -.016), SIDE, s, .0055, .05))
        x0, x1 = o[:, 0].min() + .012, o[:, 0].max() - .012
        for z in np.arange(o[:, 1].max() - .035, o[:, 1].min() + .040, -.034):
            (a, _n), (b, _k) = hit(f, (x0 + .01, s * 3, z), (0, -s, 0)), hit(f, (x1 - .01, s * 3, z), (0, -s, 0))
            m.add(fin(a + [0, s * .010, 0], b + [0, s * .010, 0], s, .028))


def pressed(m, f, slots):
    """Louvres pressed out of a sheet: a dark slot each with a lip in the sheet's colour over it."""
    for o in slots:
        x0, x1, z = o[:, 0].min() + .008, o[:, 0].max() - .008, o[:, 1].max()
        for s in L.BOTH:
            slot = skin("VENT", "dark", f, o, SIDE, s, .0008, .03)
            if slot is None:                                         # (the smallest: no room left there)
                continue
            m.add(slot)
            (a, n), (b, _k) = hit(f, (x0, s * 3, z), (0, -s, 0)), hit(f, (x1, s * 3, z), (0, -s, 0))
            m.add(fin(a + n * .008, b + n * .008, s, .030, .006, "LOUVRE", "body"))


def fin(a, b, s, w=.034, t=.006, name="VENT FIN", mat="plastic"):
    d = b - a
    u = unit(*d)
    n = unit(*np.cross(u, [0, 0, 1.0]))
    n = n if n[1] * s > 0 else -n
    v = unit(*(n * .84 + np.array([0, 0, -1.0]) * .54))
    F = np.stack([u, v, np.cross(u, v)], 1)
    return rbox(name, mat, (np.linalg.norm(d), w, t), (0, 0, 0), .002, 1).moved(F, (a + b) / 2)


@drawn("weight")
def heavy_weight(m, v):
    """The cast counterweight round the rear wheels, its band with the lamps, the tow pin; the steered axle under it."""
    q = lines(v)
    f, arch = hull(v, q), arch_of(v, q)
    W, X, z = q.W, q.tail, q.hood
    s0 = q.split
    side = fine([(s0 - .025, v.under + .02), (s0 - .025, 3), (X - .3, 3), (X - .3, v.under + .12), (X - .02, v.under + .10), (X + .30, v.under + .02)], [0, 0, 0, 0, 0, .15])
    w = less(f, corner(q, v.under + .06), .075)                      # (before the wheel's hollow: where the wall is thinner than a round, the round is torn)
    w = meet(meet(w, less(ext(side, SIDE, -3, 3, 0), ext(arch, SIDE, -4, 4, 0), .035), .016), ext(hood_line(q), SIDE, -3, 3, 0), .05)
    if m.near:
        # the band across with the lamps, the pocket with the tow pin, two hollows below it as a hand would cast them
        zc, ye = z - .425, W * .80
        (ex, _y, _z), (nx, ny, _w) = hit_back(f, X, ye, zc)               # its ends stand square on the skin, leaning outwards
        band = soft([(-ye + .023 + ny * .04, zc - .09), (ye - .023 - ny * .04, zc - .09), (ye - .015 + ny * .04, zc + .09), (-ye + .015 - ny * .04, zc + .09)], .03)
        ends = Sd(lambda P: (P[:, 0] - ex) * ny - (np.abs(P[:, 1]) - ye) * nx - .45 * (P[:, 2] - zc), f.lo, f.hi)
        inside = less(meet(ball_box((X - 1, -3, zc - .09), (X + 1.2, 3, zc + .09), .0), ends, .03), f.grown(-.028), .004)
        w = less(w, inside, .018)
        pocket = ext(soft([(-.15, z - .98), (.15, z - .98), (.18, z - .66), (-.18, z - .66)], .04), FRONT, X - 1, X + .20, .02)
        shelf = meet(f.grown(-.035), ball_box((X - 1, -.4, z - .84), (X + 1, .4, z - .795), .008), .01)
        w = less(w, less(pocket, shelf, .012), .02)
        w = less(w, rod((X + .10, 0, z - 1.0), (X + .10, 0, z - .60), .026), .003)
    m.add(cast("COUNTERWEIGHT", "body", w, .010, tol=1.6, even=1.55) if m.near else cast("COUNTERWEIGHT", "body", w, .03))
    if m.light:
        return
    m.add(skin("REAR BAND", "plastic", f, grown(band, -.004), FRONT, -1, -.022, .06))
    y = W * .60
    for s in L.BOTH:
        p, n = hit(f, (X - 1, s * y, z - .425), (1, 0, 0))
        m_tail(m, "tail", p + n * -.020, unit(n[0], n[1], 0), s)
    name_back(m, f, "FR %d" % round(v.lifts * 10), .085, X, z - .425)
    m.add(turned("TOW PIN", "zinc", [(0, 0), (.024, 0), (.024, .30), (.017, .33), (0, .33)], 22).moved(L.UP, (X + .10, 0, z - 1.0)), tube("TOW PIN GRIP", "zinc", bent([(X + .10, -.05, z - .665), (X + .10, -.05, z - .625), (X + .10, .05, z - .625), (X + .10, .05, z - .665)], .02, 4), .008, 10))
    m.two(few([revolve("REFLEX", "lens_red", [(0, .007), (.030, .007), (.034, .003), (.034, 0)], 24, "z").moved(L.against(*hit_back(f, X, W * .74, z - .60))[0], hit_back(f, X, W * .74, z - .60)[0])]))


@drawn("drive")
def heavy_drive(m, v):
    """What drives it: the frame with the front axle, the rear one, the exhaust and the air pipe beside the cab."""
    q = lines(v)
    o, k = q.cab, min(q.R / .56, 1.15)
    frame(m, v, q)
    drive_axle(m, q.R, q.inner + .02, k, q.W, v.tyre_w, True)
    steer_axle(m, v, min(k, 1.1), v.rear_r * .985 + q.arch)
    if m.near:
        stack(m, o.x0 - .10, -o.half - .13, q.hood - .30, v.top + .02)
        intake(m, o.x0 - .10, o.half + .13, q.hood - .30, v.top - .06)


def hit_back(f, X, y, z):
    return hit(f, (X - 1, y, z), (1, 0, 0))


def name_back(m, f, text, h, X, z, y=0.0, mat="white", up=-.0212):
    up += .0006 if m.close else .0022
    p, _n = hit(f, (X - 1, y, z), (1, 0, 0))
    m.add(K.stuck([q.moved(t=(-L.wide(text, h) / 2, -h / 2, 0)) for q in name_of(text, h, mat)], f, L.against(p, (-1, 0, 0)), up))


def m_tail(m, name, at, to, s, w=.26, h=.075):
    """A lying tail lamp: tail and stop outside, indicator and reversing lamp beside them."""
    L_, fn = ("L", "left") if s > 0 else ("R", "right")
    F = L.against(at, to)
    m.add(L.laid(slab("REAR LAMP", "black", rect(-w / 2 - .008, -h / 2 - .008, w / 2 + .008, h / 2 + .008, .018, 4), FLAT, -.02, .010, .004, seg=2), F))
    for nm, kind, mat, a, b in (("tail", "tail", "lens_red", -.48, -.14), ("stop", "stop", "lens_red", -.12, .10), ("turn_rear", "indicator", "lens_amber", .12, .32), ("reverse", "reversing", "lens_white", .34, .48)):
        a, b = (a, b) if s > 0 else (-b, -a)                          # (seen from behind u runs to the right: the outside of the left one is at −)
        o = rect(a * w, -h / 2 + .002, b * w, h / 2 - .002, .010, 3)
        m.add(L.tagged(L.laid(slab("REAR LAMP", mat, o, FLAT, .004, .017, .005, seg=2), F), f"{nm}.{L_}", "face"))
        c = F[1] + F[0] @ [(a + b) / 2 * w, 0, .017]
        m.lamps.append(L.Lamp(f"{nm}.{L_}", kind, tuple(c.tolist()), tuple(F[0][:, 2].tolist()), (b - a) * w, h * .9, function=fn if kind == "indicator" else ""))


def hood_top(m, v, q, f):
    """The black grille over the engine, a step at the hood's end, two lifting eyes."""
    z, h = q.hood, q.cab.half - .10
    x1, x0 = q.back - .06, -q.wb + .02
    if m.light:
        m.add(rbox("HOOD GRILLE", "plastic", (x1 - x0, 2 * h, .02), ((x0 + x1) / 2, 0, z + .004), 0, 0))
        return
    o = soft([(x0, -h - .02), (x1, -h), (x1, h), (x0, h + .02)], .06)
    m.add(slab("HOOD GRILLE", "plastic", o, TOP, z - .015, z + .020, .008, holes=[lean(grown(o, -.05), .0005)], seg=2), slab("HOOD GRILLE", "dark", grown(o, -.04), TOP, z - .010, z + .0085, 0))
    for x in np.arange(x0 + .075, x1 - .05, .052 if m.close else .08):
        m.add(rbox("HOOD FIN", "plastic", (.034, 2 * h - .06, .006), (0, 0, 0), 0).moved(np.array([[.88, 0, .47], [0, 1, 0], [-.47, 0, .88]]), (x, 0, z + .010)))
    m.add(*(rbox("HOOD RIB", "plastic", (x1 - x0 - .08, .018, .020), ((x0 + x1) / 2, y, z + .012), .004, 1) for y in (-h * .36, h * .36)))
    for s in L.BOTH:
        eye(m, x0 - .16, s * h * .92, z - .030)


def steps(m, v, q, f):
    """Three steps up to the platform on both sides, the strip beside them with the name, the platform's plate."""
    W, x0, x1, y = q.W, q.step1, q.step0, q.cab.half + .03
    zs = np.linspace(q.sill + .035, q.plat, 4)
    n = 3
    for s in L.BOTH:
        for k in range(n):
            out = W - .03 - (W - .06 - y - .30) * k / 3.2
            tread(m, x0 + .035, x1 - .012, y + .004, out, zs[k], s)
        # the platform beside the cab
        o = rounded([(x0 - .16, y - .06), (x1 + .05, y - .06), (x1 + .05, W - .42), (x0 - .10, W - .42)], .02, 3)
        o = o if s > 0 else np.asarray(o)[::-1] * [1, -1]
        grip_plate(m, o, q.plat)
        # ends the steps are bolted to
        for x, t in ((x0 + .026, .008), (x1 - .008, .008)):
            e = rounded([(y, q.sill), (W - .03, q.sill), (W - .03, q.sill + .10), (W - .40, q.plat - .012), (y, q.plat - .012)], .03, 4)
            e = np.asarray(e) * [s, 1]
            m.add(slab("STEP SIDE", "body" if x < x0 + .1 else "blackpaint", e, FRONT, x - t / 2, x + t / 2, .002))
        # rails: one at the door's rear post, one along the hood
        if m.near:
            yr = W - .13
            p = (x0 - .22, s * yr, q.plat + .02)
            z0 = hit(f, (p[0], p[1], 3), (0, 0, -1))[0][2]
            xe = q.back - .72
            z1 = hit(f, (xe, s * (yr - .06), 3), (0, 0, -1))[0][2]
            rail(m, [(p[0], s * yr, z0 - .01), (p[0], s * yr, z0 + .78), (xe, s * (yr - .06), z0 + .78), (xe, s * (yr - .06), z1 - .01)], .017)
            rail(m, [(p[0] - .003, s * yr, z0 + .42), (xe, s * (yr - .06), z0 + .42)], .012)
            for x, yy, zz in ((p[0], s * yr, z0), (xe, s * (yr - .06), z1)):
                m.add(revolve("RAIL FOOT", "blackpaint", [(0, .012), (.035, .012), (.040, .006), (.040, -.006), (0, -.006)] if m.close else [(0, .012), (.037, .011), (.040, -.006)], 22 if m.close else 8, "z").moved(t=(x, yy, zz)))
    name = "FR %d" % round(v.lifts * 10)
    for s in L.BOTH:
        name_on(m, f, name, .13, ((x0 + q.split) / 2 - .08, q.plat - .20), s)
    if m.near:
        for s in L.BOTH:                                              # a door in the side: the tank's or the batteries'
            xa, xb = x0 - .15, q.split + v.rear_r * .72
            d = soft([(xb + .30, q.sill + .10), (xa - .06, q.sill + .10), (xa - .20, q.plat - .34), (xb + .36, q.plat - .34)], .035)
            m.add(skin("COVER GAP", "dark", f, C.ring_of(d, .003, .003), SIDE, s, .0006, .08))
            p, n = hit(f, (xb + .45, s * 3, q.plat - .42), (0, -s, 0), 6)
            m.add([L.laid(k, L.against(p, n)) for k in (slab("LATCH", "plastic", rect(-.045, -.022, .045, .022, .012, 4), FLAT, -.002, .006, .003), slab("LATCH", "dark", rect(-.030, -.012, .030, .012, .009, 3), FLAT, .005, .0062, 0))])
        for s in L.BOTH:
            for kind, dx in (("warn", 0), ("hook", .09)):
                p, n = hit(f, (x0 - .30 - dx, s * 3, q.plat - .075), (0, -s, 0), 6)
                m.add([K.stuck(k, f, L.against(p, (0, s, 0)), .0008) for k in L.sticker(kind, .062)])


def fenders(m, v, q):
    """Over the twin wheels: a pressed cover with a round shoulder, black inside, its edge turned down."""
    R, W, y0 = q.R, q.W, q.wheel - .012
    g = R + .055
    top = 2 * R + .075
    line = [(R * .72, top - .10), (R * .50, top - .012), (R * .20, top), (-R * .45, top), (-R * .92, top - .085), (-g - .035, R * 1.35), (-g - .055, R * .82)]
    P = fair(line, .008, .03, True)
    t = .030
    n = np.gradient(P, axis=0)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    inn = P + np.stack([-n[:, 1], n[:, 0]], 1) * t
    o = np.concatenate([P, inn[::-1]])
    yo = W + .004
    if m.near:
        o = lean(grown(grown(o, -.011), .011), .0007 if m.close else .0022)                             # its ends' corners rounded
    if m.light:
        m.two(slab("FENDER", "body", o, SIDE, y0, yo))
        return
    lip = np.concatenate([(P + (inn - P) * -.06)[1:-1], (P + (inn - P) * 2.4)[1:-1][::-1]])          # a hair above the sheet: a bead
    lip = lean(grown(grown(lip, -.016), .016) if m.close else lip)
    m.two(slab("FENDER", "body", o, SIDE, y0, yo - .012, .012), slab("FENDER", "body", lip if m.close else lean(lip, .0022), SIDE, yo - .034, yo, .010 if m.close else .006))
    m.two(slab("FENDER LINER", "blackpaint", lean(np.concatenate([inn + (inn - P) * .02, (inn + (inn - P) * .25)[::-1]]), .001), SIDE, y0 + .01, yo - .035, .002, seg=1))
    # the lamps that light the way, on the fender's front
    for s, i in ((1, "dipped.L"), (-1, "dipped.R")):
        head(m, i, (R * .60, s * (W - .30), top + .055), s)
    grip = [(-R * .35, y0 + .10), (R * .10, y0 + .10), (R * .10, W - .12), (-R * .35, W - .12)]
    for s in L.BOTH:
        a = np.asarray(rounded(grip, .02, 3)) * [1, s]
        m.add(slab("FENDER GRIP", "rubber", a if s > 0 else a[::-1], TOP, top - .002, top + .003, .001))


def head(m, name, at, s):
    """A headlamp with its indicator in one black housing."""
    L.work(m, name, at, (1, s * .06, -.10), (.15, .10, .06), kind="dipped", bow=False)
    x, y, z = at
    d = "L" if s > 0 else "R"
    m.add(rbox("LAMP FOOT", "blackpaint", (.05, .10, .035), (x - .035, y, z - .062), .006, 2 if m.close else 1))
    o = rect(-.03, -.045, .03, .045, .012, 4)
    F = L.against((x, y + s * .115, z), (1, 0, 0))
    m.add(L.laid(slab("INDICATOR", "black", grown(o, .006), FLAT, -.045, 0, .006), F), L.tagged(L.laid(slab("INDICATOR", "lens_amber", o, FLAT, -.002, .010, .004), F), f"turn_front.{d}", "face"), rbox("LAMP FOOT", "blackpaint", (.02, .06, .02), (x - .025, y + s * .085, z), .004, 1))
    m.lamps.append(L.Lamp(f"turn_front.{d}", "indicator", (x + .011, y + s * .115, z), (1.0, 0.0, 0.0), .06, .09, function="left" if s > 0 else "right"))


@drawn("cab")
def heavy_place(m, v):
    q = lines(v)
    o = q.cab
    f = C.shell(m, o, v.doors)
    C.fit_out(m, o)
    m.box(o.x0, o.x1 - .1, o.half, o.z0, o.z1)
    if m.light:
        return
    C.mirrors(m, o, f)
    xg = lambda z: o.x1 - o.bow - .012 - o.rake * max(z - .30, 0) / (o.z1 - o.z0 - .40)                          # noqa: E731
    for s in L.BOTH:                                                  # to hold on to: on the front post, beside the door
        a, _n = hit(f, (xg(.66), s * 3, o.z0 + .66), (0, -s, 0), 5)
        b, _n = hit(f, (xg(1.16), s * 3, o.z0 + 1.16), (0, -s, 0), 5)
        m.add(L.grab(m, [a - [0, s * .004, 0], a + [0, s * .055, 0], b + [0, s * .055, 0], b - [0, s * .004, 0]], .0115))
        xd = o.x0 + (o.x1 - o.x0) * o.split - .09
        a, _n = hit(f, (xd, s * 3, o.z0 + .40), (0, -s, 0), 5)
        b, _n = hit(f, (xd, s * 3, o.z0 + 1.15), (0, -s, 0), 5)
        m.add(L.grab(m, [a - [0, s * .004, 0], a + [0, s * .065, 0], b + [0, s * .065, 0], b - [0, s * .004, 0]], .0125))


def roof_mounts(v):
    o = heavy_cab(v)
    return C.roof_mounts(o)


MODULES = (Body("big_heavy", "Heavy truck", heavy, asks=ASKS, budget=LIMIT["body"]), Weight("heavy_weight", "Cast round the rear wheels", heavy_weight, asks=ASKS, budget=LIMIT["weight"]), Drive("heavy_diesel", "Diesel", heavy_drive, asks=ASKS, budget=LIMIT["drive"]), Place("heavy_cab", "Closed cab in the middle", heavy_place, asks=(*ASKS, "doors"), budget=LIMIT["cab"], gives=("roof", "door"), mounts=roof_mounts))
