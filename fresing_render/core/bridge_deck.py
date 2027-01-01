"""What every great bridge has on and under its road (task 1035e): asphalt with its lines, kerbs, guard rails, railings, lamps, expansion joints, boxes and beams, piers with
their bearings, abutments, the marks for ships, the gantry its inspectors ride on. No Blender. ``w`` = ``bridge_build.Work``; along the bridge = x, to the left = y."""

from __future__ import annotations

import math

import numpy as np

from . import bridge_close as close
from . import bridge_members as B
from .bridge_members import X, Y, Z, i_beam, rect, tube

FALL = 0.02                      # the road falls to both sides
YELLOW = ("US", "CA", "NO", "MX", "BR", "JP")             # a yellow line between the two ways


def xs(w, a, b, most=None):
    most = most or ((40.0, 10.0, 6.0)[w.fine] if not w.p.spec.bends or len(w.p.line) < 3 else (10.0, 4.0, 3.0)[w.fine])
    return np.linspace(a, b, max(2, int(math.ceil((b - a) / most)) + 1))


def strip(w, m, a, b, prof, mat, x=None, smooth=False, z=None, own=None):
    """A section [(left, up from the road's middle)] carried along from ``a`` to ``b``; one section or one per place ``x``."""
    if x is None and len(w.p.line) == 2 and b - a > 80 and (z is None or z == w.z):
        # Keep the original samples wherever the grade changes. On a straight grade
        # a single sweep gives the identical surface, even on a kilometre of rail.
        x = xs(w, a, b)
        x = x[np.r_[True, np.abs(np.diff(w.z(x), 2)) > 1e-8, True]]
    x = xs(w, a, b) if x is None else np.asarray(x, float)
    P = np.column_stack([x, np.zeros(len(x)), (z or w.z)(x)])
    # Interpolate distance from each kerb to the crown on the paving itself.
    across = .5 * w.p.deck.road - np.abs(np.asarray(prof)[..., 0]) if mat == "asphalt" else None
    m.sweep(P, np.tile([0.0, 1.0], (len(x), 1)), prof, mat, along=x, smooth=smooth, own=own, up=across)


def slab(y0, y1, z0, z1):
    return [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]


def roadway(w, m, a, b, rails=True, lamps=False, foot=True, steel=False, z=None, guard=True, access=()):
    """All that lies and stands on the deck from ``a`` to ``b``."""
    d = w.p.deck
    r = 0.5 * d.road
    k = FALL * r
    if d.water:
        return canal(w, m, a, b)
    strip(w, m, a, b, [(r, -k - 0.09), (r, -k), (0.0, 0.0), (-r, -k), (-r, -k - 0.09)], "asphalt" if d.guard > 0.27 else "walk", z=z)
    inner = r + d.guard + d.plane
    for sg in (1.0, -1.0):
        strip(w, m, a, b, slab(sg * r, sg * inner, -k - 0.09, -k + 0.11), "steel" if steel else "concrete", z=z)
        if d.foot > 0.1:
            strip(w, m, a, b, slab(sg * inner, sg * (inner + d.foot), -k - 0.09, -k + 0.13), "walk", z=z)
        strip(w, m, a, b, slab(sg * (inner + d.foot), sg * d.half, -k - 0.42, -k + 0.22), "steel" if steel else "concrete", z=z)
    lines(w, m, a, b, z)
    if w.fine > 1 and b - a > 14.0 and not steel:          # gullies at the kerbs
        q = np.arange(a + 6.0, b - 3.0, 18.0)
        for sg in (1.0, -1.0):
            c = np.stack([q, np.full(len(q), sg * (r - 0.17)), (z or w.z)(q) - k + FALL * 0.17 + 0.002], 1)
            m.boxes(c, X * 0.25, Y * 0.15, Z * 0.004, "dark")
            v = (np.arange(5) - 2.0) * 0.095
            m.boxes((c[:, None] + v[None, :, None] * X + Z * 0.004).reshape(-1, 3), X * 0.017, Y * 0.13, Z * 0.004, "zinc")
        close.services(w, m, strip, slab, a, b, r, k, z, q)
    if rails:
        for sg in (1.0, -1.0):
            start = a
            for centre in sorted(access):
                railing(w, m, start, centre - .62, sg * (d.half - .5 * d.edge), -k + .22, sg, z=z)
                start = centre + .62
            railing(w, m, start, b, sg * (d.half - .5 * d.edge), -k + .22, sg, z=z)
            if guard and d.guard > 0.5:
                guard_rail(w, m, a, b, sg * (r + 0.32), -k + 0.11, -sg, z=z)
    if d.dual:
        q = 0.32
        strip(w, m, a, b, [(-q, 0.0), (q, 0.0), (0.12, 0.30), (0.08, 0.85), (-0.08, 0.85), (-0.12, 0.30)], "concrete", z=z)
    if lamps:
        lamp_posts(w, m, a, b, z=z)


def canal(w, m, a, b):
    """An iron trough of water instead of a road: the towpath with its railing on one side, on the other only the trough's bare edge."""
    d = w.p.deck
    o = d.half + 0.07
    y0 = -o + 0.10                                         # the water: from the bare edge …
    y1 = y0 + d.road                                       # … to the towpath
    strip(w, m, a, b, slab(y0 - 0.01, y1 + 0.01, -0.36, -0.30), "water")
    strip(w, m, a, b, slab(y0, y1, -1.50, -1.44), "paint")
    x = xs(w, a, b, 1.9)[:-1] + 0.6
    for y, sg, h in ((-o, -1.0, 0.12), (o, 1.0, 0.06)):    # its sides, stiffened
        strip(w, m, a, b, slab(y - sg * 0.10, y - sg * 0.03, -1.50, h), "paint")
        strip(w, m, a, b, slab(y - sg * 0.10, y + sg * 0.09, -1.50, -1.38), "paint")
        strip(w, m, a, b, slab(y - sg * 0.11, y + sg * 0.09, h - 0.10, h + 0.012), "paint")
        if w.fine:
            z = w.z(x)
            m.boxes(np.stack([x, np.full(len(x), y + sg * 0.01), z + 0.5 * (h - 1.48)], 1), X * 0.012, Y * 0.05, Z * 0.5 * (h + 1.28), "paint")
    strip(w, m, a, b, slab(y1, y1 + 0.08, -1.45, 0.12), "paint")
    strip(w, m, a, b, slab(y1 + 0.08, o - 0.03, -0.14, 0.09), "wall")
    strip(w, m, a, b, slab(y1 - 0.06, y1 + 0.34, 0.09, 0.17), "ashlar")
    railing(w, m, a, b, o - 0.12, 0.09, 1.0, old=True, mat="dark")


def lines(w, m, a, b, z=None):
    """The painted lines: edges, lanes, the middle."""
    d = w.p.deck
    z = z or w.z
    if w.fine == 0 or d.guard < 0.3 or b - a < 1.0:
        return
    r = 0.5 * d.road
    mid = "mark2" if w.p.country in YELLOW else "mark"
    at = lambda y: -FALL * abs(y)                                                               # noqa: E731
    sides = [r - 0.25, -r + 0.25] + ([1.30 - 0.20, -1.30 + 0.20] if d.dual else [])
    for y in sides:
        q = 0.075
        strip(w, m, a, b, slab(y - q, y + q, at(y) - 0.01, at(y) + 0.004), "mark", z=z)
    rows = []
    if d.dual:
        n = d.lanes // 2
        out = r - 0.25 - 3.0
        rows = [sg * (out - 3.5 * i) for i in range(n) for sg in (1, -1) if out - 3.5 * i > 1.5]
    elif d.lanes > 1:
        lane = (d.road - 0.6) / d.lanes
        rows = [lane * (i - 0.5 * d.lanes) for i in range(1, d.lanes)]
    s = np.arange(3.0, b - a - 1.5, 9.0 if not d.dual else 12.0) + a
    if not len(s):
        return
    for y in rows:
        middle = abs(y) < 0.3 and not d.dual
        long = 1.5
        c = np.stack([s, np.full(len(s), y), z(s) + at(y) - 0.003], 1)
        t = np.stack([np.full(len(s), long), np.zeros(len(s)), 0.5 * (z(s + long) - z(s - long))], 1)
        m.boxes(c, t, Y * 0.07, Z * 0.008, mid if middle else "mark")


def _posts(w, m, x, y, z0, high, sec, mat, z):
    P = np.stack([x, np.full(len(x), y), z(x) + z0], 1)
    m.bars(P, P + Z * high, sec, X, mat)
    return P


def railing(w, m, a, b, y, z0, sg, z=None, old=None, high=1.10, mat=None):
    """The railing at the edge: by its age upright bars, crossed bars or level tubes."""
    z = z or w.z
    if b - a < 0.8:
        return
    old = w.p.year < 1940 if old is None else old
    mat = mat or ("white" if w.p.v.get("white") else "steel" if old else "zinc")
    if w.fine == 0:
        strip(w, m, a, b, slab(y - 0.02, y + 0.02, z0 + 0.55, z0 + high), mat, z=z)
        return
    e = 0.12
    n = max(2, int(round((b - a) / (2.4 if w.fine > 1 else 4.8))) + 1)
    x = np.linspace(a + e, b - e, n)
    feet = _posts(w, m, x, y, z0, high, rect(0.065, 0.042) if not old else rect(0.065, 0.065), mat, z)
    if w.fine > 1:
        close.posts(w, m, feet, high, sg, mat)
        # Rounded hollow cap, with a different section on Nordic and Dutch paths.
        cycle = w.p.country in ("NL", "DK", "SE", "BE")
        radius = .042 if cycle else .0365
        angle = np.arange(10) * math.pi / 5
        profile = np.column_stack((y + radius * np.cos(angle), z0 + high + .009 + .0365 * np.sin(angle)))
        strip(w, m, a, b, profile, mat, z=z, smooth=True)
    else:
        strip(w, m, a, b, slab(y - .034, y + .034, z0 + high - .02, z0 + high + .05), mat, z=z)
    if w.fine > 1 and b - a < 170.0 and w.p.L < 500:                       # upright bars
        q = np.arange(a + 0.2, b - 0.1, 0.13)
        P = np.stack([q, np.full(len(q), y), z(q) + z0], 1)
        m.bars(P + Z * 0.12, P + Z * (high - 0.02), rect(0.016, 0.030), X, mat)
        strip(w, m, a, b, slab(y - 0.02, y + 0.02, z0 + 0.09, z0 + 0.13), mat, z=z)
    else:
        for h in (0.14, 0.33, 0.52, 0.71, 0.90) if w.fine > 1 else (0.3, 0.7):
            strip(w, m, a, b, slab(y - 0.013, y + 0.013, z0 + h - 0.016, z0 + h + 0.016), mat, z=z)


def guard_rail(w, m, a, b, y, z0, sg, z=None):
    """The steel rail that keeps cars on the road, its face to ``sg``."""
    z = z or w.z
    if b - a < 2.0:
        return
    old = w.p.year < 1940
    if old:                                                # a high kerb was all there was
        strip(w, m, a, b, slab(y - 0.15, y + 0.15, z0, z0 + 0.16), "concrete", z=z)
        return
    if w.fine:
        x = np.linspace(a + 0.3, b - 0.3, max(2, int(round((b - a) / (2.67 if w.fine > 1 else 5.33))) + 1))
        feet = _posts(w, m, x, y, z0, 0.78, rect(0.10, 0.06), "zinc", z)
        if w.fine > 1:
            if w.p.L < 500:
                close.bases(m, feet, False)
            # Spacer between the upright and the folded rail.
            c = feet + .58 * Z
            m.boxes(c + sg * .054 * Y, .044 * X, .036 * Y, .075 * Z, "steel")
            if w.p.L < 1000:
                m.bolts(c + sg * .09 * Y, sg * Y, .024, .022, "zinc")
    f = y + sg * 0.09
    if w.fine > 1:                                         # the folded plate: two ridges
        q = np.array([(0.0, 0.42), (0.05, 0.45), (0.05, 0.50), (0.0, 0.56), (0.0, 0.60), (0.05, 0.66), (0.05, 0.71), (0.0, 0.74), (-0.006, 0.74), (0.044, 0.70), (0.044, 0.66), (-0.006, 0.60),
                      (-0.006, 0.56), (0.044, 0.50), (0.044, 0.46), (-0.006, 0.42)])
        q = np.column_stack([f + sg * q[:, 0], z0 + q[:, 1]])
        strip(w, m, a, b, q, "zinc", z=z)
    else:
        strip(w, m, a, b, slab(f - 0.02, f + 0.02, z0 + 0.42, z0 + 0.74), "zinc", z=z)


def lamp_posts(w, m, a, b, z=None, step=None):
    """Lamps over the road: tall posts with an arm, for old and small bridges short ones on the railing."""
    d = w.p.deck
    z = z or w.z
    if w.p.edits.get("lamps") is False or b - a < 12.0:
        return
    small = d.guard < 0.5 or d.road < 8.0 and w.p.year < 1940
    high = 4.2 if small else 8.0 if d.road < 12 else 11.0
    step = step or (18.0 if small else 3.6 * high)
    n = max(1, int(round((b - a) / step)))
    x = a + (np.arange(n) + 0.5) * (b - a) / n
    both = d.road > 14.0
    y = d.half - 0.5 * d.edge if small else 0.5 * d.road + d.guard - 0.12
    for i, u in enumerate(x):
        for sg in ((1.0, -1.0) if both else ((1.0,) if i % 2 else (-1.0,))):
            c = np.array([u, sg * y, float(z(u)) - FALL * 0.5 * d.road + 0.1])
            if w.fine > 1:
                if w.p.L < 1000:
                    close.bases(m, [c + Z * (.12 if small else .01)], w.p.year < 1945, True)
                    if not small:
                        m.boxes([c - Y * sg * .097 + Z * .65], X * .057, Y * .018, Z * .18, "steel", .012)
                        m.bolts([c - Y * sg * .115 + Z * h for h in (.51, .79)], -sg * Y, .011)
                else:
                    m.boxes([c + .032 * Z], X * .165, Y * .16, Z * .03, "steel")
            if small:
                k = (4, 6, 10)[w.fine]
                B.loft(m, [B.ring(c[0], c[1], c[2] + h, r, r, k) for h, r in ((0.0, 0.13), (0.7, 0.10), (0.75, 0.055), (high - 0.4, 0.045))], "steel", smooth=True)
                B.loft(m, [B.ring(c[0], c[1], c[2] + h, r, r, k) for h, r in ((high - 0.42, 0.09), (high, 0.17))], "lamp" if w.fine else "white")
                B.loft(m, [B.ring(c[0], c[1], c[2] + h, r, r, k) for h, r in ((high, 0.24), (high + 0.16, 0.04))], "steel")
                w.lamps.append((c[0], c[1], c[2] + high - 0.2))
                continue
            k = (4, 6, 10)[w.fine]
            if w.p.year < 1945:                            # a cast post, a bent arm, a hanging lantern
                top = 0.82 * high
                B.loft(m, [B.ring(c[0], c[1], c[2] + h, r, r, k) for h, r in ((0.0, 0.22), (0.25, 0.20), (0.32, 0.13), (1.3, 0.11), (1.36, 0.14), (1.44, 0.14), (1.5, 0.085), (top, 0.055))], "paint", smooth=True)
                B.loft(m, [B.ring(c[0], c[1], c[2] + top + h, r, r, k) for h, r in ((0.0, 0.10), (0.12, 0.10), (0.34, 0.015))], "paint")
                f = np.linspace(0.0, 1.0, (2, 5, 9)[w.fine])
                P = c + np.stack([0 * f, -sg * 1.25 * np.sin(0.5 * math.pi * f), top - 0.55 + 0.75 * f + 0.25 * np.sin(math.pi * f)], 1)
                m.bars(P[:-1], P[1:], tube(0.032, 6), X, "paint")
                E = P[-1]
                B.loft(m, [B.ring(E[0], E[1], E[2] + h, r, r, k) for h, r in ((0.03, 0.05), (-0.10, 0.08), (-0.18, 0.27), (-0.21, 0.28))], "paint")
                B.loft(m, [B.ring(E[0], E[1], E[2] + h, r, r, k) for h, r in ((-0.20, 0.17), (-0.34, 0.16), (-0.46, 0.05))], "lamp" if w.fine else "white", smooth=True)
                w.lamps.append(tuple(E - Z * 0.5))
                continue
            B.loft(m, [B.ring(c[0], c[1], c[2] + h, r, r, k) for h, r in ((0.0, 0.11), (1.2, 0.10), (high - 0.05, 0.05))], "zinc", smooth=True)
            arm = 1.6 if d.road < 12 else 2.4
            A = c + Z * (high - 0.08)
            E = A - Y * sg * arm + Z * 0.22
            m.bars([A], [E], tube(0.04, 6), Z, "zinc")
            B.block(m, E + (-0.16, -0.36, -0.05), E + (0.16, 0.36, 0.05), "zinc", 0.02)
            B.block(m, E + (-0.12, -0.28, -0.062), E + (0.12, 0.28, -0.05), "lamp")
            w.lamps.append(tuple(E - Z * 0.1))


def expansion(w, m, x, big=False, z=None):
    """The joint a deck's end moves in: a steel edge on both sides, on a long bridge two combs of teeth."""
    d = w.p.deck
    z = z or w.z
    if w.fine == 0 or d.water:
        return
    r = 0.5 * d.road
    f = 0.26 if big else 0.07
    # All parts follow the grade as well as the crossfall. With a single
    # height at the centre, even a 3% grade swallows one of the steel strips.
    slope = float(z(x + .5) - z(x - .5))
    along = X + Z * slope
    for sg in (-1, 1):
        across = Y * sg - Z * FALL
        a = np.array([x, 0., float(z(x))]) + .5 * r * across
        m.boxes([a + e * along * (f + .07) for e in (-1, 1)], along * .07, across * .5 * r, .011 * Z, "zinc")
        m.boxes([a - .006 * Z], along * f, across * .5 * r, .012 * Z, "dark")
    if w.fine > 1 and w.p.L < 1200:
        q = np.arange(-r + .2, r, .40)
        seats = np.stack([np.full(len(q), x), q, float(z(x)) - FALL * abs(q) + .011], 1)
        m.bolts(np.vstack([seats + e * along * (f + .07) for e in (-1, 1)]), Z, .023, .004, "dark")
    if big and w.fine > 1:
        n = int(d.road / .16)
        y = np.linspace(-r + .08, r - .08, n)
        u = np.where(np.arange(n) % 2 == 0, -.07, .07)
        c = np.stack([x + u, y, float(z(x)) + slope * u - FALL * np.abs(y) + .006], 1)
        m.boxes(c, along * .196, Y * .034, Z * .009, "zinc")


# ---------------------------------------------------------------------------------------------------------------- what carries it

def box(w, m, x, depth, half=None, mat="concrete", sole=None, top=-0.09):
    """A box girder from ``x[0]`` to ``x[-1]``, ``depth`` deep under the road (one per place): wings that thin out, sloping webs. Wide decks get several boxes."""
    x = np.asarray(x, float)
    depth = np.broadcast_to(np.asarray(depth, float), x.shape)
    half = (w.p.deck.half - 0.02) if half is None else half
    n = max(1, int(math.ceil(half / 11.5)))
    k = FALL * 0.5 * w.p.deck.road
    each = half / n
    for i in range(n):
        c = half - each * (2 * i + 1)
        e = each - (0.02 if n > 1 else 0.0)
        wt = min(0.56 * e, e - 0.5)
        P = np.empty((len(x), 8, 2))
        wb = np.maximum(wt - 0.16 * (depth - 0.6), 0.45 * wt) if sole is None else np.full(len(x), sole)
        d0 = -k + top
        for j, (y, h) in enumerate(((e, d0), (e, d0 - 0.24), (wt, d0 - 0.50), (None, None), (None, None), (-wt, d0 - 0.50), (-e, d0 - 0.24), (-e, d0))):
            P[:, j, 0] = c + (y if y is not None else (wb if j == 3 else -wb))
            P[:, j, 1] = h if h is not None else -np.maximum(depth, 0.66 - d0)
        strip(w, m, x[0], x[-1], P, mat, x=x)
    return n


def seats(w, n, depth, half=None):
    """Where the bearings under ``n`` boxes of ``box`` stand: two to a box, under its walls."""
    half = (w.p.deck.half - 0.02) if half is None else half
    each = half / n
    wt = min(0.56 * each, each - 0.5)
    wb = max(wt - 0.16 * (depth - 0.6), 0.45 * wt) - 0.35
    return np.array([half - each * (2 * i + 1) + e * wb for i in range(n) for e in (1.0, -1.0)])


def plate_girders(w, m, a, b, depth, rows=None, z=None, slab_=True):
    """Riveted or welded steel beams with their stiffeners, cross frames and the slab on them."""
    d = w.p.deck
    z = z or w.z
    k = FALL * 0.5 * d.road
    n = rows or max(2, int(round(2 * d.half / 3.2)))
    y = np.linspace(-0.78 * d.half, 0.78 * d.half, n)
    if slab_:
        strip(w, m, a, b, slab(-d.half + 0.02, d.half - 0.02, -k - 0.36, -k - 0.09), "concrete", z=z)
    t = 0.36
    h = depth - k - t - 0.0
    x = xs(w, a, b, 12.0 if w.fine else 40.0)
    zz = z(x) - k - t - 0.5 * h
    sec = i_beam(0.42, h, 0.035, 0.022) if w.fine else rect(0.10, h)
    for v in y:
        P = np.stack([x, np.full(len(x), v), zz], 1)
        m.bars(P[:-1], P[1:], sec, Z, "steel")
    if w.fine == 2 and w.p.L < 700 and b - a > 9 and h > .50:
        for sg in (-1, 1):
            # Centre the splice between two stiffeners.
            joints = np.arange(a + 6.25, b - 1, 14.4)
            centres = np.stack([joints, np.full(len(joints), sg * (y[-1] + .011)), z(joints) - k - t - .5 * h], 1)
            close.splice(m, centres, sg * Y, w.p.year < 1955, min(.36, h * .37))
    if w.fine:
        s = np.arange(a + 0.25, b, 2.4 if w.fine > 1 else 7.2)
        zs = z(s) - k - t - 0.5 * h
        for v in y:
            for sg in (1.0, -1.0):
                m.boxes(np.stack([s, np.full(len(s), v + sg * 0.105), zs], 1), X * 0.008, Y * 0.09, Z * (0.5 * h - 0.036), "steel")
        s = np.linspace(a + 0.3, b - 0.3, max(2, int(round((b - a) / 7.2)) + 1))
        zs = z(s) - k - t - 0.5 * h
        for v0, v1 in zip(y, y[1:]):
            A, C = np.stack([s, np.full(len(s), v0), zs], 1), np.stack([s, np.full(len(s), v1), zs], 1)
            u = 0.36 * h
            sec2 = B.angle(0.10, 0.011)
            for p, q in ((A - Z * u, C - Z * u), (A + Z * u, C + Z * u), (A - Z * u, C + Z * u), (A + Z * u, C - Z * u)):
                m.bars(p, q, sec2, Z, "steel")
    return y


def floor(w, m, nodes, half, depth, z=None, ribs=True, top=0.36, plate="steel", deep=None):
    """The floor of a steel bridge: a cross beam at every node from one main girder to the other, long ribs under the road's plate between them. ``depth``: how deep the cross
    beams reach under the road; ``deep`` m a beam is high at its ends."""
    d = w.p.deck
    z = z or w.z
    k = FALL * 0.5 * d.road
    x = np.asarray(nodes, float)
    h = depth - k - top
    hw = min(half, d.half - 0.02) if plate else half
    strip(w, m, x[0], x[-1], slab(-d.half + 0.02, d.half - 0.02, -k - (top if plate == "concrete" else 0.12), -k - 0.09), plate, z=z)
    A = np.stack([x, np.full(len(x), -half), z(x) - k - top - 0.5 * h], 1)
    m.bars(A, A * (1, -1, 1), i_beam(0.30, h, 0.028, 0.016) if w.fine else rect(0.14, h), Z, "steel")
    if not (ribs and w.fine):
        return
    if plate == "concrete":
        for v in np.linspace(-0.8, 0.8, max(3, int(round(hw / 1.4)))) * hw:
            strip(w, m, x[0], x[-1], slab(v - 0.12, v + 0.12, -k - top - 0.45, -k - top), "steel", z=z)
    elif w.fine > 1 or x[-1] - x[0] < 80:
        step = 0.62 if x[-1] - x[0] < 400 else 1.24
        for v in np.arange(-hw + 0.4, hw - 0.3, step):     # folded troughs
            strip(w, m, x[0], x[-1], [(v - 0.15, -k - 0.12), (v + 0.15, -k - 0.12), (v + 0.09, -k - 0.37), (v - 0.09, -k - 0.37)], "steel", z=z, own=0.3)
    else:
        for v in np.linspace(-0.8, 0.8, 5) * hw:
            strip(w, m, x[0], x[-1], slab(v - 0.12, v + 0.12, -k - 0.42, -k - 0.12), "steel", z=z)


def approaches(w, m, a, b, joints=True, end=1.2, step=None, mat=None):
    """The spans beside the great part: from its ends ``a`` and ``b`` to the land, with their piers and the two abutments. A bridge before 1960: steel beams, else a box.
    ``end``: how deep the great part is where it ends itself on an abutment; ``step``: how deep it is over its last piers (the smaller beams beside it stand on a step)."""
    p = w.p
    dep = _plan().approach_depth(p)
    old = p.year < 1960
    k = FALL * 0.5 * p.deck.road
    for lo, hi in ((0.0, a), (b, p.L)):
        if hi - lo < 0.6:
            continue
        at = [lo, *[x for x in p.piers if lo < x < hi], hi]
        g = 0.03
        if old and mat:
            ys = concrete_beams(w, m, [lo + 0.03, *at[1:-1], hi - 0.03], dep)
        elif old:
            for s, e in zip(at, at[1:]):
                ys = plate_girders(w, m, s + g, e - g, dep)
        else:
            x = np.unique(np.concatenate([xs(w, lo + g, hi - g), np.array(at[1:-1])]))
            n = box(w, m, x, dep)
            ys = seats(w, n, dep)
        roadway(w, m, lo + g, hi - g, lamps=True)
        for x in at[1:-1]:
            footing(w, m, x, dep, ys)
            if old and joints:
                expansion(w, m, x)
        x, way = (hi, -1.0) if lo < 0.5 else (lo, 1.0)
        if step and step > dep + SHELF:
            q = 0.72 * p.deck.half
            B.block(m, (x + way * 0.25, -q, float(w.z(x)) - step - SHELF), (x + way * 1.35, q, float(w.z(x)) - dep - SHELF), "concrete", 0.04)
            B.bearings(m, x + way * 0.8, ys, float(w.z(x)) - dep - SHELF, float(w.z(x)) - dep)
    abutment(w, m, 0.0, -1.0, dep if a > 0.6 else end)
    abutment(w, m, p.L, 1.0, dep if b < p.L - 0.6 else end)


def _plan():
    from . import bridge_plan
    return bridge_plan


SHELF = 0.42                     # m from a pier's top to the beam on it


def footing(w, m, x, depth, ys=None, thick=None, shape=None, half=None, ground=None, sole=None):
    """A pier with its bearings under a deck ``depth`` deep at ``x``."""
    p = w.p
    zs = float(w.z(x)) - depth if sole is None else sole
    top = zs - SHELF
    g = w.g(x) if ground is None else ground
    water = p.water(x)
    high = top - g
    thick = thick or float(np.clip(high / 14.0, 1.0, 3.4))
    half = half or min(0.62 * p.deck.half, p.deck.half - 0.6)
    if ys is not None and len(ys):
        half = max(half, float(np.max(np.abs(ys))) + 0.7)
    shape = shape or p.v.get("pier_shape") or ("wall" if water is not None else "twin" if high < 12 else "single" if p.deck.half < 9 else "twin")
    B.pier(m, x, half, top, g, thick, shape, water=water)
    B.bearings(m, x, ys if ys is not None else (-0.55 * half, 0.55 * half), top, zs)
    w.stands.append(dict(x=float(x), half=half, thick=thick, top=top, foot=g))
    return top


def plinth(w, m, x, half, a, high=3.6, mat="concrete", c=2.2):
    """The foot of a tower: a block with round ends that stands in the water on piles, or low on land. Returns its top."""
    p = w.p
    wl = p.water(x)
    g = w.g(x)
    k = (4, 8, 14)[w.fine]
    if wl is None:
        top = g + 1.0
        B.loft(m, [B.ring(x, 0, g - 1.5, a + 1.0, half + 1.0, cut=0.6), B.ring(x, 0, top - 0.2, a + 1.0, half + 1.0, cut=0.6), B.ring(x, 0, top, a + 0.8, half + 0.8, cut=0.5)], mat)
        w.stands.append(dict(x=float(x), half=half + 1.0, thick=2 * a + 2.0, top=top, foot=g))
        return top
    top = wl + high
    B.loft(m, [B.nosed(x, 0, min(g, wl - 3.0) - 1.5, a + c + 1.2, half + c + 1.2, k), B.nosed(x, 0, wl - 1.0, a + c + 1.2, half + c + 1.2, k), B.nosed(x, 0, wl - 0.7, a + c, half + c, k),
               B.nosed(x, 0, top - 0.3, a + c, half + c, k), B.nosed(x, 0, top, a + c - 0.3, half + c - 0.3, k)], mat)
    w.stands.append(dict(x=float(x), half=half + c + 1.2, thick=2 * (a + c + 1.2), top=top, foot=g))
    if w.fine:                                             # rubber pads where a boat comes alongside, a rail round its top, a ladder
        q = B.nosed(x, 0, 0, a + c + 0.12, half + c + 0.12, 10)[:, :2]
        n = len(q)
        P = np.column_stack([q, np.zeros(n)])
        m.bars(P + Z * (wl + 0.3), P + Z * (top - 0.6), tube(0.16, 8), X, "rubber", smooth=True)
        q = B.nosed(x, 0, 0, a + c - 0.5, half + c - 0.5, 10)[:, :2]
        P = np.column_stack([q, np.full(n, top)])
        m.bars(P, P + Z * 1.05, rect(0.05, 0.05), X, "zinc")
        for h in (0.55, 1.05):
            m.bars(P + Z * h, np.roll(P, -1, 0) + Z * h, rect(0.045, 0.045), Z, "zinc")
        B.ladder(m, x, half + c + 0.0, wl - 1.5, top + 0.9)
    return top


def abutment(w, m, x, way, depth, ys=None):
    """The wall a bridge ends on, with its seat, its wings into the bank and the railing over them. ``way``: -1 at its start."""
    p, d = w.p, w.p.deck
    k = FALL * 0.5 * d.road
    z = float(w.z(x))
    g = float(np.min([w.g(x), w.g(x - way * 1.2)])) - 1.5
    zs = z - depth - SHELF if depth else z - 1.2
    mat = "wall" if p.year < 1920 else "concrete"
    h = d.half + 0.15
    B.block(m, (x + way * 0.05, -h, g), (x + way * 1.1, h, z - k - 0.12), mat, 0.03)              # the back wall
    B.block(m, (x - way * 1.5, -h, g), (x + way * 0.06, h, max(zs, g + 0.3)), mat, 0.03)            # the seat
    if depth:
        B.bearings(m, x - way * 0.7, np.array([-0.5, 0.5]) * d.half, zs, zs + SHELF)
    long = float(np.clip(1.4 * (z - g - 1.5), 3.0, 11.0))
    for sg in (1.0, -1.0):
        y0, y1 = sg * h, sg * (h - 0.45)
        prof = np.array([(1.05, g), (1.05, z - k + 0.18), (long, z - k + 0.18), (long, z - k - 0.8), (1.05 + 0.15 * long, g)])
        V = [np.column_stack([x + way * prof[:, 0], np.full(5, y), prof[:, 1]]) for y in (y0, y1)]
        B.loft(m, V, mat)
        B.block(m, (x + way * 1.0, sg * (h + 0.06), z - k + 0.18), (x + way * (long + 0.05), sg * (h - 0.51), z - k + 0.30), mat, 0.02)
        if w.fine:
            P = np.stack([np.linspace(x + way * 1.2, x + way * (long - 0.2), max(2, int(long / 2.0) + 1)), np.full(max(2, int(long / 2.0) + 1), sg * (h - 0.22))], 1)
            P = np.column_stack([P, np.full(len(P), z - k + 0.30)])
            m.bars(P, P + Z * 1.0, rect(0.06, 0.05), X, "zinc")
            for e in (0.45, 1.0):
                m.bars([P[0] + Z * e], [P[-1] + Z * e], rect(0.05, 0.05), Z, "zinc")
            if d.foot > .1 and not d.water:
                # The wing starts 1.2 m beyond the deck. Carry the parapet
                # across the end joint, up to the first post on the wing.
                landing = np.array([x-way*.08, sg*(d.half-.5*d.edge), z-k+.22])
                for e, target in ((.45,.7), (1.,1.1)):
                    m.bars([landing+Z*target], [P[0]+Z*e], rect(.05,.05), Z, "zinc")
    w.stands.append(dict(x=float(x + way * 0.5), half=h, thick=1.4, top=z, foot=g, end=True))


# ----------------------------------------------------------------------------------------------------------------- for ships, for keepers

def marks(w, m, x, zlow, zhigh, both=True, y=None):
    """Over the ships' way: the yellow diamonds that show the opening to take, a white lamp over it, radar corners on outriggers at both sides of it."""
    p = w.p
    if p.ships is None or p.edits.get("marks") is False:
        return
    d = p.deck
    a, b = p.way(p.spec.moves)
    for sg in (1.0, -1.0):
        f = sg * ((y or d.half) + 0.10)
        s = 0.62
        zc = 0.5 * (zlow + zhigh) if zhigh - zlow > 1.6 else zhigh + 0.35
        for e in (-0.75, 0.75) if both else (0.0,):
            c = np.array([x + e, f, zc])
            if w.fine == 2:
                m.boxes([c - Y * sg * .063], X * .048, Y * .043, Z * .48, "zinc")
                m.bars([c - Y * sg * .05], [(x + e, f - sg * .32, zhigh - .22)], rect(.062, .08), X, "steel")
                m.bolts([c + Y * sg * .026 + Z * h for h in (-.40, .40)], sg * Y)
            V = np.array([c + X * s, c + Z * s, c - X * s, c - Z * s])
            m.plate(V, Y, 0.03, "mark")
            m.plate(np.array([c + X * s * 0.82, c + Z * s * 0.82, c - X * s * 0.82, c - Z * s * 0.82]) + Y * sg * 0.012, Y, 0.03, "sign")
        if w.fine:
            B.block(m, (x - 0.14, f - 0.14, zlow + 0.04), (x + 0.14, f + 0.14, zlow + 0.34), "dark")
            B.block(m, (x - 0.10, f + sg * 0.12, zlow + 0.08), (x + 0.10, f + sg * 0.17, zlow + 0.30), "white")
        if w.fine and not p.spec.moves:
            for u in (a, b):
                q = np.array([u, f, zlow + 0.92])
                E = q + Y * sg * 2.6
                m.bars([q - Y * sg * 1.0], [E], rect(0.12, 0.16), Z, "zinc")
                m.bars([q + Z * 1.1], [E], tube(0.03, 6), X, "zinc")
                c = E - Z * 0.45
                for n in (X, Y, Z):                         # a radar corner: three plates through each other
                    m.boxes([c], *(np.where(np.abs(n) > 0.5, 0.004, 0.34) * v for v in (X, Y, Z)), "zinc")


def scale_board(w, m, x, y, sg, water, high=6.0, way=1.0):
    """The board on a pier that tells a skipper how much height is left."""
    if w.fine < 2:
        return
    z = np.arange(water + 0.2, water + high, 0.2)
    c = np.stack([np.full(len(z), x), np.full(len(z), y), z + 0.1], 1)
    B.block(m, (x - 0.02, y - 0.26, z[0]), (x + 0.02, y + 0.26, z[-1] + 0.2), "sign")
    i = np.arange(len(z))
    m.boxes(c + X * way * 0.012 + Y * np.where(i % 5 == 0, 0.0, 0.10)[:, None], X * 0.012, Y * np.where(i % 5 == 0, 0.24, 0.13)[:, None], Z * 0.045, "dark")


def cradle(w, m, x, depth, z=None):
    """The gantry that hangs under the deck on rails: inspectors and painters ride on it."""
    p, d = w.p, w.p.deck
    if w.fine == 0:
        return
    z = float(w.z(x)) - depth - 0.35
    h = d.half + 0.7
    a, b = 1.3, 1.1
    row = np.linspace(-h, h, 2 * max(3, int(h / 1.4)) + 1)
    for sg in (1.0, -1.0):
        lo = np.stack([np.full(len(row), x + sg * a), row, np.full(len(row), z - b)], 1)
        m.bars([lo[0]], [lo[-1]], rect(0.10, 0.12), Z, "zinc")
        m.bars([lo[0] + Z * b], [lo[-1] + Z * b], rect(0.08, 0.08), Z, "zinc")
        m.bars(lo, lo + Z * b, rect(0.05, 0.05), X, "zinc")
        m.bars(np.where(np.arange(len(row) - 1)[:, None] % 2 == 0, lo[:-1], lo[:-1] + Z * b), np.where(np.arange(len(row) - 1)[:, None] % 2 == 0, lo[1:] + Z * b, lo[1:]), rect(0.04, 0.04), X, "zinc")
        for e in (1.0, -1.0):                              # up beside the edge to its wheels
            q = np.array([x + sg * a, e * h, z - b])
            m.bars([q], [q + Z * (b + depth + 0.2)], rect(0.10, 0.10), X, "zinc")
            m.bars([q + Z * (b + depth + 0.15)], [q + Z * (b + depth + 0.15) - Y * e * 0.55], rect(0.10, 0.10), Z, "zinc")
    if w.fine == 2:
        for sg in (-1, 1):
            # Wheels ride the lower flange just outside the deck. Insulated
            # stand-offs carry a bird wire along the exposed upper cross bar.
            y = sg * (d.half + .12)
            q = np.array([x, y, z + depth + .15])
            run = min(p.span * .17, 15, x, p.L - x)
            m.bars([q - X * run], [q + X * run], i_beam(.20, .22, .025, .02), Z, "steel")
            feet = q + X * np.linspace(-run, run, 7)[:, None]
            m.boxes(feet, X * .075, Y * .16, Z * .055, "steel")
            rollers = q + X * np.array([[-a], [a]])
            m.bars(rollers + .09 * Y * sg, rollers + .23 * Y * sg, tube(.12, 16), Z, "rubber", smooth=True)
            m.bars(rollers, rollers + .28 * Y * sg, tube(.046, 10), Z, "zinc")
            pins = np.stack([np.full(len(row), x + sg * a), row, np.full(len(row), z)], 1)
            m.bars(pins, pins + .14 * Z, tube(.008, 6), X, "zinc")
            m.bars([pins[0] + .14 * Z], [pins[-1] + .14 * Z], tube(.003, 4), X, "strand")
            rail = np.array([x, sg * h, z])
            m.bars([rail - X * a, rail - X * a - .56 * Z], [rail + X * a, rail + X * a - .56 * Z], tube(.034), Z, "zinc")
            m.boxes([rail - .99 * Z], a * X, .024 * Y, .09 * Z, "sign")
        B.ladder(m, x + a, h - .4, z - b, z + depth + .1, (1., 0.))
    B.block(m, (x - a, -h, z - b - 0.05), (x + a, h, z - b), "walk")


# ------------------------------------------------------------------------------------------------------------- more of what carries it

def slim_box(w, m, x, depth, half=None, mat="steel", nose=0.42):
    """The flat steel box of a hung bridge: sharp at its edges, so the wind slides past."""
    d = w.p.deck
    half = half or d.half
    k = FALL * 0.5 * d.road
    depth = np.broadcast_to(np.asarray(depth, float), np.shape(x))
    P = np.empty((len(x), 6, 2))
    for j, (y, h) in enumerate(((1.0, -k - 0.10), (1.0, -k - 0.40), (0.56, None), (-0.56, None), (-1.0, -k - 0.40), (-1.0, -k - 0.10))):
        P[:, j, 0], P[:, j, 1] = y * (half - 0.02), h if h is not None else -depth
    strip(w, m, x[0], x[-1], P, mat, x=x)
    if w.fine > 1:                                         # the weld where two pieces met, every 12 m, and a hatch
        s = np.arange(x[0] + 6.0, x[-1], 12.0)
        for u, v in (((-0.56, None), (0.56, None)), ((0.56, None), (1.0, -0.40)), ((-1.0, -0.40), (-0.56, None))):
            e = [np.stack([s, np.full(len(s), q[0] * (half - 0.02)), w.z(s) + (-np.interp(s, x, depth) if q[1] is None else -k + q[1])], 1) for q in (u, v)]
            m.bars(e[0], e[1], rect(0.05, 0.014), Z, mat)


def concrete_beams(w, m, at, depth, step=3.0):
    """Concrete beams side by side under a slab, a cross beam over every pier of ``at``."""
    p = w.p
    d = p.deck
    k = FALL * 0.5 * d.road
    n = max(2, int(round(2 * d.half / step)))
    ys = np.linspace(-0.80, 0.80, n) * d.half
    g = 0.03
    for a, b in zip(at, at[1:]):
        strip(w, m, a + g, b - g, slab(-d.half + 0.02, d.half - 0.02, -k - 0.32, -k - 0.09), "concrete")
        if w.fine:
            q = np.array([(0.22, -k - 0.32), (0.22, -k - 0.42), (0.10, -k - 0.56), (0.10, -depth + 0.42), (0.30, -depth + 0.24), (0.30, -depth)])
            q = np.concatenate([q, q[::-1] * (-1, 1)])
        else:
            q = np.array(slab(-0.2, 0.2, -depth, -k - 0.32))
        for y in ys:
            strip(w, m, a + g, b - g, q + (y, 0.0), "concrete")
        if w.fine:
            for x in (a + 0.45, b - 0.45):
                zz = float(w.z(x))
                B.block(m, (x - 0.2, ys[0], zz - depth + 0.30), (x + 0.2, ys[-1], zz - k - 0.3), "concrete")
    return ys


def shields(w, m, a, b, high=2.6, z=None):
    """Clear screens at the edges that keep a storm off the lorries."""
    d = w.p.deck
    if w.fine == 0 or b - a < 8.0:
        return
    z = z or w.z
    k = FALL * 0.5 * d.road
    for sg in (1.0, -1.0):
        y = sg * (d.half + 0.06)
        n = max(2, int(round((b - a) / 4.0)) + 1)
        x = np.linspace(a + 0.1, b - 0.1, n)
        _posts(w, m, x, y, -k - 0.2, high + 0.4, rect(0.12, 0.08), "zinc", z)
        for h in np.arange(0.35, high, 0.75):
            strip(w, m, a, b, slab(y - 0.012, y + 0.012, -k + 0.2 + h, -k + 0.2 + h + 0.55), "glass", z=z)


def gates(w, a, b, start=4.0, end=18.0):
    """In front of an opening bridge, on both sides: a stop line, red lamps and a barrier over the road that comes down before anything moves. ``a``, ``b``: where they stand."""
    p, d = w.p, w.p.deck
    m = w.m()
    r = 0.5 * d.road
    n = 0
    for x, way in ((a, -1.0), (b, 1.0)):
        if not -20.0 < x < p.L + 20.0:
            continue
        z = float(w.z(x)) - FALL * r
        full = d.road < 5.0
        for sg in ((1.0,) if full else (1.0, -1.0)):
            n += 1
            long = (2 * r if full else r) + (0.25 if full else 0.0)
            y = sg * (r + min(0.34, 0.6 * d.guard))
            base = z + 0.11
            q = "red"
            if w.fine:
                B.block(m, (x - 0.17, y - 0.15, base), (x + 0.17, y + 0.15, base + 1.05), "white", 0.02)
                sx = x + way * 0.9                         # the lamps on their post, looking at who comes
                sy = sg * (d.half + 0.20)                   # outside the railing, on a bracket of its own
                B.block(m, (sx - 0.12, sg * (d.half - 0.05), base - 0.32), (sx + 0.12, sg * (d.half + 0.32), base - 0.10), "zinc", 0.02)
                m.bars([(sx, sy, base - 0.12)], [(sx, sy, base + 3.3)], tube(0.055, 8), X, "zinc", smooth=True)
                sx += way * 0.16
                B.block(m, (sx - 0.07, sy - 0.20, base + 2.25), (sx + 0.05, sy + 0.20, base + 3.15), "dark", 0.02)
                for h in (2.40, 3.0):
                    B.block(m, (sx - way * 0.13, sy - 0.04, base + h - 0.03), (sx - way * 0.05, sy + 0.04, base + h + 0.03), "zinc")
                for h in (2.48, 2.92):                      # a hood over each lamp
                    q_ = np.linspace(0.0, math.pi, 7)
                    P = np.stack([np.full(7, sx + way * 0.045), sy + 0.135 * np.cos(q_), base + h + 0.135 * np.sin(q_)], 1)
                    B.loft(m, [np.concatenate([P + X * way * e, (P + (0.0, 0.0, 0.012) + (P - (sx + way * 0.045, sy, base + h)) * 0.05 + X * way * e)[::-1]]) for e in (0.0, 0.17)], "dark")
                m.on = (start / 100.0 * 0.4, 1.0)
                k = (4, 8, 14)[w.fine]
                for h in (2.48, 2.92):
                    m.bars([(sx + way * 0.045, sy, base + h)], [(sx + way * 0.085, sy, base + h)], tube(0.11, k), Z, "redlamp")
                m.on = (0.0, 1.0)
            arm = w.m(f"barrier {n}")
            c = np.array([x + way * 0.25, y, base + 0.86])         # it turns on an axle in its box's face, a weight at its short end
            long += min(0.34, 0.6 * d.guard) - (0.03 if not full else -0.3)
            arm.bars([c - X * way * 0.10], [c + X * way * 0.07], tube(0.10, (6, 10, 16)[w.fine]), Z, "dark", smooth=True)
            B.block(arm, c + (-0.05, -0.10, -0.62), c + (0.05, 0.10, -0.24), "dark", 0.02)
            s = np.arange(0.0, long, 0.55)
            for i, u in enumerate(s):
                v = min(u + 0.55, long)
                B.block(arm, (c[0] - 0.035, c[1] - 0.05, c[2] + u - (0.30 if i == 0 else 0.0)), (c[0] + 0.035, c[1] + 0.05, c[2] + v), "white" if i % 2 else q)
            if w.fine > 1:
                arm.on = (start / 100.0 * 0.4, 1.0)
                for u in np.linspace(0.3 * long, long - 0.08, 3):
                    arm.bars([c + Z * u + X * way * 0.03], [c + Z * u + X * way * 0.09], tube(0.05, 10), Z, "redlamp")
                arm.on = (0.0, 1.0)
            w.move(f"barrier {n}", "ROTATE", c, X * sg, [(0, 0), (start, 0), (end, 90.0)], words="Barrier")
        if w.fine:
            strip(w, m, x + way * 1.6 - 0.2, x + way * 1.6 + 0.2, slab(0.1 if not full else -r, r, -0.02, 0.006) if way > 0 else slab(-r, -0.1 if not full else r, -0.02, 0.006), "mark",
                  x=[x + way * 1.6 - 0.2, x + way * 1.6 + 0.2], z=lambda q_: np.full(np.shape(q_), float(w.z(x)) - 0.5 * FALL * r))


def ship_lights(w, m, x, y, z, way, foot=None):
    """The lamps for ships beside an opening: two reds one over the other, a green."""
    if w.fine == 0:
        return
    z0 = z if foot is None else foot
    m.bars([(x, y, z0)], [(x, y, z + 3.0)], tube(0.06, 8), X, "zinc")
    B.block(m, (x - 0.16, y - 0.16, z0 - 0.02), (x + 0.16, y + 0.16, z0 + 0.03), "zinc")
    y += way * 0.15
    B.block(m, (x - 0.16, y - 0.08, z + 1.9), (x + 0.16, y + 0.05, z + 3.1), "dark", 0.02)
    for h in (2.05, 2.95):
        B.block(m, (x - 0.04, y - way * 0.12, z + h - 0.03), (x + 0.04, y - way * 0.05, z + h + 0.03), "zinc")
    for h in (2.85, 2.5, 2.15):
        B.block(m, (x - 0.13, y + way * 0.04, z + h + 0.115), (x + 0.13, y + way * 0.17, z + h + 0.13), "dark")
    for h, c, on in ((2.85, "redlamp", (0.0, 0.97)), (2.5, "redlamp", (0.0, 0.06)), (2.15, "greenlamp", (0.97, 1.0))):
        m.on = on
        m.bars([(x, y + way * 0.04, z + h)], [(x, y + way * 0.08, z + h)], tube(0.10, 12), Z, c)
    m.on = (0.0, 1.0)
