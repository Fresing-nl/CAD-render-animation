"""What the forklifts and warehouse trucks are drawn with (task 0891c): 0891b's ``machine_kit`` inside a module of the frame.

``@drawn("body")`` = a module's ``make`` that gets a ``Sheet`` to put pieces on: at its level, with flat faces that keep their shine, and – when it is too
much – thinned the way ``machine_kit`` does it (what one looks at last). Then what every one of these trucks has: a painted cover cut from its views
(``shell``), a guard of bent tube, a seat, a steering wheel, levers, a tiller's head, a tail lamp, a data plate, the badge.
Metres; x forward, y left, z up. How to use it: ``tasks/0891/TRUCK-KIT.md``.
"""
from __future__ import annotations

import functools
import math
from dataclasses import replace

import numpy as np

from .. import machine_kit as K
from ..kit import FRONT, LEVEL, SIDE, TOP, Model, Part, circle, cross, flats_keep, m3, prism, rbox, rect, revolve, rounded, solid, tube            # noqa: F401
from ..machine_kit import (FLAT, Sd, against, arc, around, ball_box, bolt, both, cast, ease, ext, faired, few, grown, hinge, hit, join, laid, less, letters, loft, many, meet, pane_in, pin, plane,          # noqa: F401
                           rod, seen, sheet, slab, soft, sticker, stuck, sym, through, turned, turned_about, wide)
from ..machines import beacon, bent, post, unit                                       # noqa: F401
from ..parts import fr_badge, tagged                                                  # noqa: F401
from ...lamps import Lamp

BOTH = (1, -1)
UP = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])      # stands a piece from ``turned`` (about y) upright: its y becomes z


class Sheet:
    """One module while it is drawn: ``add`` pieces, lists of them, or None."""
    def __init__(self, v):
        self.v, self.parts, self.lamps, self.boxes, self.far, self.doors, self.logo, self.steer = v, [], [], [], [], {}, [], ()
        self.close, self.near, self.light = v.close, v.near, not v.near

    def add(self, *ps):
        for p in ps:
            if isinstance(p, Part):
                if len(p.T):
                    self.parts.append(p)
            elif p is not None:
                self.add(*p)

    def two(self, *ps):
        """Pieces of the left side, and the same on the right."""
        n = len(self.parts)
        self.add(*ps)
        self.parts += [p.mirrored() for p in self.parts[n:]]

    def box(self, x0, x1, half, z0, z1, y=0.0):
        """A block of the shape one sees from far away."""
        self.boxes.append(((x1 - x0, 2 * half, z1 - z0), ((x0 + x1) / 2, y, (z0 + z1) / 2)))


# Keep the thinning used for the lift surfaces when excavators get a larger allowance (0908b).
_LIFT_CLOSE = {"body": 60000, "drive": 12000, "cab": 40000, "wheel": 8000, "axle": 6000, "arm": 10000, "line": 2600, "leg": 7000}


def drawn(kind, most=48, limits=(), *, keep=()):
    """``make(v)`` from a function ``fn(m, v)`` that draws on a ``Sheet``; ``kind`` = whose limit of triangles it has (``machine_frame.BUDGET``),
    or ``limits`` = its own (close, near, light): the module says the same as its ``budget``."""
    def wrap(fn):
        kept = {}

        @functools.wraps(fn)
        def make(v):
            key = (v.key(), v.level)
            m = kept.get(key)
            if m is None:
                from ..machine_frame import BUDGET
                was, K.DETAIL[0] = K.DETAIL[0], v.level
                old, LEVEL[0] = LEVEL[0], "light" if v.level == "light" else "near"
                try:
                    with flats_keep():
                        m = Sheet(v)
                        fn(m, v)
                        if m.light:                                 # nothing hides the driver's place: ``kit.light_only`` goes by the name
                            m.parts = [replace(p, name=p.name.replace("SEAT", "CHAIR").replace("STEERING WHEEL", "HAND WHEEL")) for p in m.parts if p is not None]
                        cap = (limits or BUDGET[kind])[("close", "near", "light").index(v.level)]
                        if not limits and v.level == "close":
                            cap = min(cap, _LIFT_CLOSE.get(kind, cap))
                        m.parts = K.fewer(m.parts, cap, keep=keep if not m.light else ())
                finally:
                    K.DETAIL[0], LEVEL[0] = was, old
                while len(kept) >= most:
                    kept.pop(next(iter(kept)))
                kept[key] = m
            return Model(list(m.parts), None, list(m.lamps), doors=dict(m.doors), boxes=list(m.boxes), far=list(m.far), logo=list(m.logo), steer=m.steer)
        return make
    return wrap


def lists(o):
    return [tuple(round(float(q), 5) for q in p) for p in np.asarray(o, float)]


# --------------------------------------------------------------------------------------------- painted covers and castings
def body_of(cut, r=.02):
    """One body out of its views [(outline, frame, from, to), …], the edges where they meet round with ``r``."""
    from .truck_big_cab import meet as true_meet                                  # ``kit``'s quick one bends unevenly where two roundings meet
    f = None
    for o, frame, a, b, *own in cut:
        e = ext(o, frame, a, b, own[0] if own else r)
        f = e if f is None else true_meet(f, e, r)
    return f


def shell(name, mat, cut, r=.02, holes=(), h=.009, tol=1.4, node="body", even=None, both_=False, more=None):
    """A cover, a hood, a casting: what lies in all its views, less its ``holes`` [(outline, frame, from, to[, r]), …]. Traffic gets the plain solid."""
    if K.light():
        M = None
        for o, frame, a, b, *_ in cut:
            p = prism(cross(o).simplify(.014), frame, a, b)
            M = p if M is None else M ^ p
        for o, frame, a, b, *_ in holes:
            p = prism(cross(o).simplify(.02), frame, a, b)
            if b - a > .05 and abs(cross(o).area()) > .012:
                M = M - p
                M = M - p.mirror((0, 1, 0)) if both_ else M
        return solid(name, mat, M.simplify(.004), 38, node)
    f = body_of(cut, r)
    for o, frame, a, b, *own in holes:
        q = ext(o, frame, a, b, .004 if len(own) < 2 else own[1])
        f = less(f, q.both() if both_ else q, own[0] if own else .008)
    if more is not None:
        f = more(f)
    if (even is None and mat in ("body", "greypaint")) or even == 1:            # paint the light runs along: evened to the end, then only what neither shape nor shine needs goes
        from .truck_small_hidden import skin
        p = skin(name, mat, f, min(h, .0065 if K.close() else .009))
        p.node = node
        return p
    return cast(name, mat, f, h, node, tol, even)


def boxy(name, mat, x0, x1, half, z0, z1, r=.03, y=0.0, **kw):
    """A block with true round edges."""
    if K.light():
        return rbox(name, mat, (x1 - x0, 2 * half, z1 - z0), ((x0 + x1) / 2, y, (z0 + z1) / 2), 0, 0, kw.get("node", "body"))
    return cast(name, mat, ball_box((x0, y - half, z0), (x1, y + half, z1), r), kw.pop("h", max(.006, min(.012, r * .5))), kw.pop("node", "body"), kw.pop("tol", 1.4), kw.pop("even", None))


def cover(name, mat, outline, y, side=1, thick=.006, r=.004, node="body", gap=.004):
    """A flat cover on a side (x, z), standing ``thick`` proud of ``y``, a dark gap all round it."""
    o = _o(outline)
    s0, s1 = sorted((side * (y - .012), side * (y + thick)))
    out = [slab(name, mat, o, SIDE, s0, s1, r, node)]
    if not K.light() and gap:
        a, b = sorted((side * (y - .010), side * (y + .0006)))
        out.append(slab("COVER GAP", "dark", grown(o, gap), SIDE, a, b, 0, node))
    return out


def _o(o):
    return np.asarray(o, float)


def vents(at, to, along, long, high, n, mat="plastic", node="body"):
    """A panel of ``n`` slanting fins in a frame, dark behind: a cooler's or a motor's air. ``at`` = its middle, ``to`` = the way it looks, ``along`` = its length."""
    w = unit(*to)
    u = unit(*(np.asarray(along, float) - (np.asarray(along, float) @ w) * w))
    F, at = np.stack([u, np.cross(w, u), w], 1), np.asarray(at, float)
    o = rect(-long / 2, -high / 2, long / 2, high / 2, .012, 4)
    if K.light():
        return [slab("VENT", "dark", o, FLAT, -.002, .003, 0, node).moved(F, at)]
    out = [slab("VENT", "dark", o, FLAT, -.004, .001, 0, node), slab("VENT FRAME", mat, grown(o, .008), FLAT, -.004, .006, .003, node, holes=[grown(o, -.004)])]
    for z in np.linspace(-1, 1, n) * (high / 2 - high / n * .55):
        out.append(rbox("VENT FIN", mat, (long - .012, high / n * .62, .003), (0, 0, 0), 0, 0, node).moved(np.array([[1, 0, 0], [0, .80, -.60], [0, .60, .80]]), (0, z, .003)))
    return [p.moved(F, at) for p in out]


def seam(a, b, to, w=.005, node="body"):
    """The dark joint between two sheets, along a straight line on them."""
    a, b, to = (np.asarray(q, float) for q in (a, b, to))
    t = unit(*(b - a))
    u = unit(*np.cross(to, t))
    if K.light():
        return []
    return [slab("SEAM", "dark", [(0, -w / 2), (np.linalg.norm(b - a), -w / 2), (np.linalg.norm(b - a), w / 2), (0, w / 2)], FLAT, -.002, .0007, 0, node).moved(np.stack([t, u, unit(*to)], 1) if np.linalg.det(np.stack([t, u, unit(*to)], 1)) > 0 else np.stack([t, -u, unit(*to)], 1), a)]


K._STROKES.setdefault("Q", [*K._STROKES["O"], [(.34, .28), (.64, -.04)]])                    # (the alphabet of the names had no Q)
MISFITS: list = []                                                 # signs that found no flat place, for the test


def _ground(m, at, n, r):
    """The triangles that look along ``n`` within ``r`` of a point: (corner, edge, edge, twice their area as a vector, its part along n)."""
    T = [p.V[p.T[((p.V[p.T] < at + r).any(1) & (p.V[p.T] > at - r).any(1)).all(1)]] for p in m.parts if p is not None and len(p.T) and (p.V.min(0) < at + r).all() and (p.V.max(0) > at - r).all()]
    T = np.concatenate(T) if T else np.zeros((0, 3, 3))
    e, f = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    c = np.cross(e, f)
    det = c @ n
    ok = det > 1e-12
    return T[ok, 0], e[ok], f[ok], c[ok], det[ok]


def _under(ground, n, P, room=.045):
    """How far those triangles stand over points ``P`` of a plane that looks along ``n`` (− = under it), nan = nothing within ``room``."""
    A, e, f, c, det = ground
    if not len(A):
        return np.full(len(P), np.nan)
    o = P[:, None] - A[None]                                       # (points, triangles, 3)
    w = np.cross(n, o)                                             # where the line through a point along n meets each triangle
    u, v = np.einsum("pti,ti->pt", w, f) / det, -np.einsum("pti,ti->pt", w, e) / det
    d = -np.einsum("ti,pti->pt", c, o) / det
    d = np.where((u > -1e-6) & (v > -1e-6) & (u + v < 1 + 1e-6) & (np.abs(d) < room), d, -np.inf).max(1)
    return np.where(np.isfinite(d), d, np.nan)


def flush(m, at, to, w, h, up=(0, 0, 1), what=""):
    """Where a sign ``w`` x ``h`` lies flat on what is drawn already: -> (at, to, its size times …). It moves a little, or gets smaller, until its edges have
    ground under them; what lies flat as given stays as it is."""
    at, n = np.asarray(at, float), np.asarray(unit(*to), float)
    ground = _ground(m, at, n, float(np.hypot(w, h)) * .8 + .05)
    uv = np.array([(a, b) for a in (-1, -.5, 0, .5, 1) for b in (-1, 0, 1)], float)
    for k in (1.0, .92, .84, .76, .68, .60, .52):
        for x, y in ((0, 0), (.1, 0), (-.1, 0), (0, .2), (0, -.2), (.2, 0), (-.2, 0), (.1, .2), (-.1, .2), (.1, -.2), (-.1, -.2)):
            F = against(at, n, up)[0]
            c, q = at + F @ (x * w, y * h, 0), uv * (w * k / 2 + .002, h * k / 2 + .002)
            d = _under(ground, n, c + q @ F[:, :2].T)
            if k == 1 and not x and not y and np.isnan(d).all():
                return at, to, 1.0                                  # nothing there: it is laid on something of another piece
            if np.isnan(d).any():
                continue
            if np.ptp(d) < .0008 and abs(d.mean()) < .0008 and k == 1 and not x and not y:
                return at, to, 1.0
            a = np.linalg.lstsq(np.c_[q, np.ones(len(q))], d, rcond=None)[0]
            off = d - np.c_[q, np.ones(len(q))] @ a
            if np.abs(off).max() < .0012 + .004 * h and np.hypot(a[0], a[1]) < .6:
                return c + n * (a[2] + off.max() + .0001), unit(*(F @ (-a[0], -a[1], 1.0))), k          # just clear of a bent sheet
    MISFITS.append((what, tuple(np.round(at, 3))))
    return at, to, 1.0


def finer(p, long):
    """The same thin sheet with no edge much longer than ``long``: longer ones are cut in the middle, in every triangle that has them."""
    V, T = np.asarray(p.V, float), np.asarray(p.T, int)
    for _ in range(6):
        e = np.sort(np.stack([T, np.roll(T, -1, 1)], 2), 2)                 # (triangles, 3, 2): its edges 0–1, 1–2, 2–0
        cut = np.linalg.norm(V[e[..., 0]] - V[e[..., 1]], axis=2) > long
        if not cut.any():
            break
        key, at = np.unique(e[cut], axis=0, return_inverse=True)
        mid = np.full(cut.shape, -1)
        mid[cut] = len(V) + at.ravel()
        V = np.vstack([V, V[key].mean(1)])
        new = []
        for t, m in zip(T.tolist(), mid.tolist()):
            k = sum(q >= 0 for q in m)
            j = next((j for j in range(3) if (k == 1 and m[j] >= 0) or (k == 2 and m[j] < 0)), 0)
            (a, b, c), (u, v, w) = t[j:] + t[:j], m[j:] + m[:j]
            new += [(a, b, c)] if k == 0 else [(a, u, c), (u, b, c)] if k == 1 else [(a, b, v), (a, v, w), (w, v, c)] if k == 2 else [(a, u, w), (u, b, v), (w, v, c), (u, v, w)]
        T = np.array(new)
    q = K.part(p.name, p.mat, V, T, 30)
    p.V, p.T, p.N = q.V, q.T, q.N


def signs(m, rows, node="body"):
    """Stickers and names: [(kind or text, size, at, to, up), …], each laid flat on what is there (``flush``)."""
    if m.light:
        return
    done = []
    for what, size, at, to, *up in rows:
        kind = what in ("warn", "round", "load", "hook", "arrow")
        at, to, k = flush(m, at, to, size if kind else wide(what, size), size, *(up[:1] or [(0, 0, 1)]), what=what)
        size *= k
        F = against(at, to, *up[:1])
        ps = sticker(what, size) if kind else [p.moved(t=(-wide(what, size) / 2, -size / 2, 0)) for p in letters(what, size, "white" if len(up) < 2 else up[1], .17, .0010, .12)]
        ps = [laid(p, F) for p in ps]
        if not kind:                                                # letters follow a bent sheet
            n, at = np.asarray(unit(*to), float), np.asarray(at, float)
            ground = _ground(m, at, n, wide(what, size) * .6 + .05)
            for q in ps:
                foot = q.V - ((q.V - at) @ n)[:, None] * n
                d = _under(ground, n, foot, .030)
                if np.isfinite(d).any() and np.nanmax(d) - np.nanmin(d) > .0005:         # on a bulge: enough points to follow it between its corners
                    finer(q, size * .22)
                    foot = q.V - ((q.V - at) @ n)[:, None] * n
                    d = _under(ground, n, foot, .030)
                q.V = q.V + np.where(np.isnan(d), 0, d)[:, None] * n
        for q in ps:
            q.node = node
            done.append(q)
    m.add(done)


def badge(m, at, to, h=.05):
    if not m.light:
        at, to, k = flush(m, at, to, h * 1.22, h, what="badge")
        m.add(fr_badge(np.asarray(at, float), unit(*to), h * k, True))


# --------------------------------------------------------------------------------------------- the driver
@functools.lru_cache(4)
def _kept(what, level):
    """The seat and what stands round the driver of 0891b's forklift, as groups of pieces at their own zero."""
    from ..machine_looks import forklift_diesel as D
    m = K.MachineModel([])
    (D.seat_ if what == "seat" else D.inside)(m, *(() if what == "seat" else ({},)))
    return m.parts


def _group(what, words, zero):
    with flats_keep():
        ps = [p for p in _kept(what, K.DETAIL[0]) if any(p.name.startswith(w) for w in words)]
    return [p.moved(t=-np.asarray(zero, float)) for p in ps]


def turn_z(deg):
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1.0]])


def seat(at, turn=0.0, k=1.0):
    """The sprung seat with its belt; ``at`` = under its middle, where its bellows stand; ``turn`` = degrees to the left it looks."""
    R = turn_z(turn) * k
    ps = _group("seat", ("SEAT", "BELT"), (-.92, .07, 1.036))
    ps += few([tube("BELT STALK", "blackpaint", [(-.18, -.21, .115), (-.18, -.247, .135), (-.18, -.262, .20)], .007, 8), tube("BELT STALK", "blackpaint", [(-.27, .21, .115), (-.27, .248, .135), (-.27, .262, .21)], .010, 8)])        # what the belt's two ends stand on
    return [_scaled(p, R, at) for p in ps]


def _scaled(p, R, at):
    k = np.linalg.norm(R[:, 0])
    q = p.moved(np.asarray(R) / k)
    q.V = q.V * k + np.asarray(at, float)
    return q


def wheel_column(at, turn=0.0, long=None):
    """Steering wheel with its knob, column and lever; ``at`` = the wheel's middle. ``long``: only the wheel and a plain column that long."""
    zero = (-.505, .10, 1.505)
    if long is None:
        return [_scaled(p, turn_z(turn), at) for p in _group("inside", ("STEERING", "COLUMN"), zero)]
    ps = [p for p in _group("inside", ("STEERING",), zero)]
    t = np.array([.50, 0, -.866])
    ps += [tube("COLUMN", "plastic", [t * .012, t * (.10 + .3 * long), t * long], [.032, .038, .040], 16 if K.close() else 8)]
    return [_scaled(p, turn_z(turn), at) for p in ps]


def armrest(at, turn=0.0):
    """The armrest with two levers and switches, on its post; ``at`` = where a seat put down by ``seat`` stands."""
    if K.light():
        return []
    return [_scaled(p, turn_z(turn), at) for p in _group("inside", ("ARMREST", "LEVER", "SWITCH"), (-.92, .07, 1.036))]


def pedals(at, turn=0.0):
    """Three pedals; ``at`` = on the floor under the middle one."""
    if K.light():
        return []
    return [_scaled(p, turn_z(turn), at) for p in _group("inside", ("PEDAL",), (-.255, .12, .843))]


def screen(at, to, w=.19, h=.13, arm=None, node="body"):
    """A small screen in its housing, on an arm from ``arm``."""
    F = against(at, to)
    if K.light():
        return [laid(rbox("SCREEN HOUSING", "plastic", (w, h, .03), (0, 0, -.015), 0, 0, node), F)]
    out = [slab("SCREEN HOUSING", "plastic", rect(-w / 2, -h / 2, w / 2, h / 2, .014, 4), FLAT, -.030, 0, .007, node), slab("SCREEN", "gloss", rect(-w / 2 + .012, -h / 2 + .012, w / 2 - .012, h / 2 - .012, .005, 2), FLAT, 0, .0008, 0, node)]
    out += few([slab("SCREEN", "white", rect(x * w, z * h, x * w + q * w, z * h + .007, .001, 1), FLAT, .0008, .0012, 0, node) for x, z, q in ((-.38, .24, .26), (-.38, .10, .18), (.06, -.16, .28), (.06, .02, .2))])
    out = [laid(p, F) for p in out]
    if arm is not None:
        out.append(tube("SCREEN ARM", "blackpaint", [np.asarray(at, float) - unit(*to) * .02, arm], .010, 10, node))
    return out


def stick(at, high=.10, lean=(0, 0, 1), node="body", mat="plastic"):
    """A small lever with its rubber boot."""
    F = np.stack([unit(*np.cross([0, 1.0, 0], lean)), [0, 1.0, 0], unit(*lean)], 1)
    F[:, 1] = np.cross(F[:, 2], F[:, 0])
    k = high / .10
    if K.light():
        return [tube("LEVER", mat, [at, np.asarray(at, float) + unit(*lean) * high], .012, 5, node)]
    return [p.moved(F, at, node=node) for p in (revolve("LEVER BOOT", "rubber", [(0, .038), (.012, .036), (.014, .030), (.020, .027), (.018, .021), (.026, .018), (.023, .012), (.031, .008), (.033, 0)][::-1], 20 if K.close() else 10, "z"),
                                                revolve("LEVER", mat, [(0, .100 * k), (.012, .098 * k), (.018, .088 * k), (.018, .074 * k), (.012, .058 * k), (.007, .048 * k), (.006, .030)], 18 if K.close() else 8, "z"))]


def mat_of(x0, x1, y0, y1, z, node="body", t=.010, name="FLOOR MAT"):
    """A ribbed rubber mat on a floor."""
    out = [rbox(name, "rubber", (x1 - x0, y1 - y0, t), ((x0 + x1) / 2, (y0 + y1) / 2, z + t / 2), .004, 1, node)]
    if K.close():
        n = max(3, int((x1 - x0) / .034))
        out += [rbox("FLOOR MAT RIB", "rubber", (.010, y1 - y0 - .04, .005), (x, (y0 + y1) / 2, z + t + .002), .002, 1, node) for x in np.linspace(x0 + .03, x1 - .03, n)]
    return out


def tiller_head(node="body", old=False):
    """The head of a tiller, its middle at 0, looking along +x (away from the truck), its grips along y: a closed loop of plastic, a thumb wheel on each
    side of the middle, lift buttons, a horn, and the red belly button in front."""
    if K.light():
        return [rbox("TILLER HEAD", "plastic", (.10, .30, .05), (0, 0, 0), 0, 0, node)]
    outer = soft([(-.085, -.075), (.010, -.190), (.110, -.175), (.150, -.070), (.150, .070), (.110, .175), (.010, .190), (-.085, .075)], [.05, .07, .06, .08, .08, .06, .07, .05])
    f = ext(outer, TOP, -.021, .021, .018)
    for s in BOTH:
        f = less(f, ext(soft([(.012, s * .055), (.020, s * .150), (.088, s * .140), (.112, s * .062)], .026), TOP, -1, 1, 0), .014)
    f = join(f, ball_box((-.075, -.050, -.034), (.125, .050, .032), .020), .020)
    out = [cast("TILLER HEAD", "plastic", f, .0055 if K.close() else .009, node, 1.2)]
    # what the thumbs find
    for s in BOTH:
        out.append(turned("THUMB WHEEL", "greypaint", [(0, -.017), (.016, -.017), (.020, -.012), (.020, .012), (.016, .017), (0, .017)], 24).moved(t=(.030, s * .062, .004), node=node))
        out += few([rbox("THUMB WHEEL", "plastic", (.050, .010, .006), (.030, s * .062, .024), .002, 1, node), rbox("LIFT BUTTON", "greypaint", (.020, .014, .008), (.072, s * .022, .033), .003, 1, node), rbox("LIFT BUTTON", "greypaint", (.020, .014, .008), (.046, s * .022, .033), .003, 1, node)])
    out.append(slab("BELLY BUTTON", "gasred", rounded([(-.030, -.024), (.030, -.024), (.030, .024), (-.030, .024)], .012, 4), np.array([[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]]), .120, .166, .010, node))
    out += few(revolve("HORN BUTTON", "signal", [(0, .008), (.008, .008), (.010, .005), (.010, 0)], 16, "z").moved(t=(.098, 0, .031), node=node))
    out += few(slab("TILLER SCREEN", "gloss", rect(-.050, -.030, .006, .030, .005, 3), TOP, .030, .0335, .001, node))
    return out


# --------------------------------------------------------------------------------------------- lamps
def tail(m, name, at, to, w=.07, h=.17, side=1, node="body", plain=False):
    """An upright tail lamp in a black frame: tail, stop, indicator, reversing one under the other. ``side`` 1 = the left one."""
    tail_, fn = ("L", "left") if side > 0 else ("R", "right")
    F = against(at, to)
    rows = [("tail", "tail", "lens_red", .02, .47), ("stop", "stop", "lens_red", -.17, .00), ("turn_rear", "indicator", "lens_amber", -.33, -.19), ("reverse", "reversing", "lens_white", -.47, -.35)][:1 if plain else 4]
    if plain:
        rows = [("tail", "tail", "lens_red", -.42, .42)]
    m.add(laid(slab("REAR LAMP", "black", rect(-w / 2 - .006, -h / 2 - .006, w / 2 + .006, h / 2 + .006, .012, 4), FLAT, -.012, .008, .004, node), F))
    for nm, kind, mat, a, b in rows:
        o = rect(-w / 2 + .002, a * h, w / 2 - .002, b * h, min(.008, (b - a) * h * .3), 3)
        q = laid(slab("REAR LAMP", mat, o, FLAT, .002, .013, .004, node), F)
        m.add(tagged(q, f"{nm}.{tail_}", "face"))
        c = F[1] + F[0] @ [0, (a + b) / 2 * h, .013]
        m.lamps.append(Lamp(f"{nm}.{tail_}", kind, tuple(c.tolist()), tuple(F[0][:, 2].tolist()), w * .9, (b - a) * h, function=fn if kind == "indicator" else ""))


def work(m, name, at, to, size=(.115, .090, .045), kind="work", node="body", bow=True):
    K.work_lamp(m, name, at, to, size, kind, bow=bow, node=node)


def blue_spot(m, at, to, node="body"):
    """The small lamp whose blue spot runs ahead of a truck on the hall's floor."""
    F = against(at, to)
    m.add(*[laid(p, F) for p in (revolve("SPOT LAMP", "blackpaint", [(0, -.055), (.022, -.055), (.028, -.040), (.028, .0), (.024, .0), (.022, -.006), (0, -.006)], 22 if m.close else 10, "z"), revolve("SPOT LAMP LENS", "lens_glass", [(0, -.002), (.023, -.002), (.023, -.006), (0, -.006)], 18, "z"))])


# --------------------------------------------------------------------------------------------- a roof over the driver
def guard(m, front, rear, half, top, a=.060, b=.045, bars=9, mat="blackpaint", inset=.03, bend=.10, along=False, x=None, feet=True, name="GUARD", y=0.0, node="body"):
    """An overhead guard: two bent posts in front and two behind [(x, z), …] at ``half`` from ``y``, the frame they carry at ``top`` and its bars. The
    posts lean in by ``inset`` at the top. ``along``: the bars run along the truck."""
    lean = lambda z, z0: half - inset * max(0.0, (z - z0) / (top - z0))                  # noqa: E731
    ends = []
    for P in (front, rear):
        z0 = P[0][1]
        for s in BOTH:
            m.add(post(name + " POST", mat, [(px, y + s * (lean(pz, z0) - b / 2), pz) for px, pz in P], a, b, (1, 0, .35), min(a, b) * .30, bend, node))
            if feet and m.near:
                fx, fz = P[0]
                m.add(rbox(name + " FOOT", mat, (a * 2.1, b * 1.7, .012), (fx, y + s * (half - b / 2), fz + .006), .003, 1, node), *(bolt((fx + q * a * .78, y + s * (half - b / 2), fz + .012), (0, 0, 1), .012, node=node) for q in BOTH))
        ends.append(P[-1][0])
    xf, xr = ends
    w = half - inset
    h = .052
    z = top - h / 2
    for fx in (xf, xr):
        m.add(rbox(name + " FRAME", mat, (a, 2 * w - .004, h), (fx, y, z), .012, 2 if m.close else 1, node))
    for s in BOTH:
        m.add(rbox(name + " FRAME", mat, (abs(xf - xr), b, h), ((xf + xr) / 2, y + s * (w - b / 2), z), .012, 2 if m.close else 1, node))
    n = bars if m.near else min(bars, 4)
    if along:
        m.add(*(rbox(name + " BAR", mat, (abs(xf - xr) - .02, .012, .036), ((xf + xr) / 2, y + q, z), .004, 1 if m.near else 0, node) for q in np.linspace(-w + b, w - b, n + 2)[1:-1]))
    else:
        R = np.array([[.90, 0, .436], [0, 1, 0], [-.436, 0, .90]])                      # leaning, so the driver looks through them
        m.add(*(rbox(name + " BAR", mat, (.010, 2 * w - b, .040), (0, 0, 0), .003, 1 if m.near else 0, node).moved(R, (q, y, z)) for q in np.linspace(xr, xf, n + 2)[1:-1]))
    m.boxes.append(((abs(xf - xr), 2 * w, .05), ((xf + xr) / 2, y, z)))
    return xf, xr, w


def grab(m, pts, r=.0125, mat="blackpaint", node="body", bend=.03):
    """A bent handle to hold on to, with its two feet."""
    m.add(tube("GRAB HANDLE", mat, bent(pts, bend, 6), r, 12 if m.close else 7, node))


def plate_(name, mat, pts, frame, a, b, r=.003, node="body", holes=(), round_=.012):
    """A cut plate from its corners."""
    return slab(name, mat, rounded(pts, round_, 4) if round_ else pts, frame, a, b, r, node, holes)


def light_wheel(m, r, w, rim, rubber, paint):
    """Ten sides with a corner on the road. Stay within 100 triangles so thinning cannot lift it."""
    a, b = .42 * w, .34 * w
    m.add(revolve("TYRE", rubber, [(rim, -a), (r, -b), (r, b), (rim, a)], 10, angle=50),
          revolve("DISC", paint, [(0, .25 * w), (rim, .25 * w), (rim, a), (0, a)], 10))


def tyre_gives(parts, most):
    """A wheel within ``most`` triangles by its tyre alone: disc, hub and rim have few corners, thinned they get holes."""
    for _k in range(5):
        n, own_ = K.triangles(parts), sum(len(p.T) for p in parts if p.name.startswith("TYRE"))
        if n <= most:
            break
        parts = [K.thinned(p, 1 - (n - most) * 1.05 / own_) if p.name.startswith("TYRE") else p for p in parts]
    return parts
