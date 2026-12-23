"""More kinds of roof for the workshop maker (task 0820a). Pure Python, no Blender; ``core/workshop.py`` calls it.

A roof here is a **profile** across the room: heights over the eaves at a few places ``v`` (the room's own frame,
``workshop._Frame``), straight in between, the same all along the room. One builder (``build``) turns any profile into
the roof's sheets, its glazed faces, its edge, its ridge caps, its gutters and its downpipes. The kinds
(``Room.roof``):

* ``"barrel"``   – round: an arc in flat pieces of about 5 degrees; ``pitch`` = how steep it starts at the eaves;
* ``"hipped"``   – slopes on all four sides (the profile of a pitched roof, cut down by a slope at both ends);
* ``"monitor"``  – a pitched roof with a raised strip along the ridge, windows in both its sides (``glazing``);
* ``"butterfly"`` – two slopes down to a valley in the middle; the eaves height is the valley's;
* ``"uneven"``   – a ridge off the middle (``ridge_at``: at a third or a quarter of the width, ``saw_flip`` = the other
  side), so its two slopes differ; ``pitch`` = the steep one;

and ``Room.spans`` = 2 … 12 puts that many pitched, round, hipped, monitor or uneven roofs side by side with a valley
gutter between them (1 = one roof, as before). ``Room.gutters``: ``"standard"``, ``"none"``, ``"round"`` (half-round
gutters along the eaves) or ``"hoppers"`` (downpipes with a hopper head, on a flat roof through its parapet too).

The older kinds (flat, pitched in one span, mono-pitch, saw-tooth) are built by ``core/workshop.py`` as before.
"""

from __future__ import annotations

import math
from bisect import bisect_right

from . import workshop as W

KINDS = ("barrel", "hipped", "monitor", "butterfly", "uneven")
SPANNED = ("pitched", "barrel", "hipped", "monitor", "uneven")     # the roofs that can stand side by side
SPANS_MOST = 12
SPAN_MIN = 3.0                  # m: the narrowest span of a roof of several
ARC_STEP = 5.0                  # a round roof's flat pieces: about this many degrees each
RIDGE_AT = {"third": 1.0 / 3.0, "quarter": 0.25}
STRIP = (0.28, 1.2, 8.0)        # a raised strip's width: this share of the span, at least, at most (m)
STRIP_HIGH = (0.30, 0.5, 2.4)   # … and its windows' height: this share of its width, at least, at most
VALLEY = (0.36, 0.05)           # a valley gutter's width, and how high its two lips stand
HOPPER = (0.30, 0.22, 0.28)     # a hopper head: along the wall, out from it, high
PIPE_STEP = 15.0                # downpipes at most this far apart
FAR = 1.0e4


def spans_of(room) -> int:
    """How many roofs stand side by side (1 for a kind that cannot be repeated)."""
    n = room.spans if isinstance(room.spans, int) and not isinstance(room.spans, bool) else 1
    return max(1, min(n, SPANS_MOST)) if room.roof in SPANNED else 1


def takes(room) -> bool:
    """Is this room's roof built here (else by ``core/workshop.py``, as before task 0820a)?"""
    return room.roof in KINDS or (room.roof == "pitched" and spans_of(room) > 1)


class Profile:
    """A roof's heights across the room. ``pts`` = (v, height over the eaves), straight between; ``sl`` = the slope of
    each piece; ``bays`` = each span (from, to); ``valleys`` / ``ridges`` = the low and high lines between; ``glazed``
    = the pieces that are windows; ``runs`` = (low end, high end) of each slope that takes roof lights."""

    def __init__(self, fr, room):
        self.fr, self.kind = fr, room.roof
        n, w = spans_of(room), fr.vmax - fr.vmin
        w1 = w / n
        tp = fr.tp
        self.hip = room.roof == "hipped"
        self.bays = [(fr.vmin + i * w1, fr.vmin + (i + 1) * w1) for i in range(n)]
        self.valleys = [a for a, _b in self.bays[1:]]
        self.ridges, self.glazed, self.runs = [], [], []
        self.ends_low = True                     # both outer edges are eaves
        self.steep = tp                          # the steepest sheet (the roof's upright thickness follows it)
        pts = []
        for a, b in self.bays:
            c = (a + b) / 2
            if room.roof == "barrel":
                th = math.radians(max(fr.pitch, 1.0))
                R = (w1 / 2) / math.sin(th)
                m = max(3, int(math.ceil(math.degrees(th) / ARC_STEP)))
                pts += [(c + R * math.sin(th * i / m), R * (math.cos(th * i / m) - math.cos(th)))
                        for i in range(-m, m + 1)]
            elif room.roof == "butterfly":
                pts += [(a, tp * w1 / 2), (c, 0.0), (b, tp * w1 / 2)]
                self.valleys, self.ends_low = [c], False
                self.runs += [(c, a), (c, b)]
            elif room.roof == "uneven":
                k = RIDGE_AT.get(room.ridge_at, 1.0 / 3.0)
                r = b - k * w1 if room.saw_flip else a + k * w1
                pts += [(a, 0.0), (r, tp * k * w1), (b, 0.0)]
                self.ridges.append(r)
                self.runs += [(a, r), (b, r)]
            elif room.roof == "monitor":
                s = min(min(max(STRIP[0] * w1, STRIP[1]), STRIP[2]), 0.6 * w1)
                g = min(max(room.glazing, W.GLAZING_RANGE[0]), W.GLAZING_RANGE[1])
                tg = math.tan(math.radians(g))
                gw = min(min(max(STRIP_HIGH[0] * s, STRIP_HIGH[1]), STRIP_HIGH[2]) / tg, 0.3 * s)
                z0 = tp * (w1 - s) / 2
                z1 = z0 + gw * tg
                pts += [(a, 0.0), (c - s / 2, z0), (c - s / 2 + gw, z1), (c, z1 + tp * (s / 2 - gw)),
                        (c + s / 2 - gw, z1), (c + s / 2, z0), (b, 0.0)]
                self.ridges.append(c)
                self.glazed += [(c - s / 2, c - s / 2 + gw), (c + s / 2 - gw, c + s / 2)]
                self.runs += [(a, c - s / 2), (b, c + s / 2)]
            else:                                # pitched (several spans), hipped
                pts += [(a, 0.0), (c, tp * w1 / 2), (b, 0.0)]
                self.ridges.append(c)
                self.runs += [(a, c), (b, c)]
        out = []
        for v, z in pts:                         # a span's last point is the next one's first
            if out and v - out[-1][0] < 1e-9:
                continue
            out.append((v, z))
        out[0], out[-1] = (fr.vmin, out[0][1]), (fr.vmax, out[-1][1])
        self.pts = out
        self.vs = [v for v, _z in out]
        self.sl = [(z1 - z0) / (v1 - v0) for (v0, z0), (v1, z1) in zip(out[:-1], out[1:])]
        self.breaks = self.vs[1:-1]
        self.top = max(z for _v, z in out)

    # -- heights ---------------------------------------------------------------------------------------------------
    def _piece(self, v: float) -> int:
        return min(max(bisect_right(self.vs, v) - 1, 0), len(self.sl) - 1)

    def height(self, v: float) -> float:
        """Over the eaves at v; past the room's edges the outer slope goes on."""
        i = self._piece(v)
        v0, z0 = self.pts[i]
        if self.sl[i] < 0:                       # from the low end, so both sides of a ridge come out alike
            v0, z0 = self.pts[i + 1]
        return z0 + self.sl[i] * (v - v0)

    def end(self, u: float) -> float:
        """A hipped roof: the height its two end slopes allow at u along the room."""
        fr = self.fr
        return fr.tp * min(u - fr.umin, fr.umax - u)

    def at(self, u: float, v: float) -> float:
        z = self.height(v)
        return min(z, self.end(u)) if self.hip else z

    def knots(self, u0: float, du: float, v0: float, dv: float) -> list:
        """Where along the line (u0 + du k, v0 + dv k) the roof bends."""
        ks = [(b - v0) / dv for b in self.breaks] if abs(dv) > 1e-9 else []
        if self.hip:
            fr = self.fr
            if abs(du) > 1e-9:
                ks.append(((fr.umin + fr.umax) / 2 - u0) / du)
            ks.sort()
            f = lambda k: self.height(v0 + dv * k) - self.end(u0 + du * k)      # noqa: E731
            more = []
            for k0, k1 in zip([-FAR] + ks, ks + [FAR]):       # straight in each piece: at most one crossing
                a, b = f(k0), f(k1)
                if (a > 1e-9 and b < -1e-9) or (a < -1e-9 and b > 1e-9):
                    more.append(k0 + (k1 - k0) * a / (a - b))
            ks = sorted(ks + more)
        return ks

    def is_glass(self, v: float) -> bool:
        return any(a < v < b for a, b in self.glazed)

    def strips(self) -> list:
        """Each straight piece: (from, to, slope, is it glass, where its sheet starts at the low end – (v, metres of
        sheet below that)); the outer two reach out for ever (the overhangs)."""
        n = len(self.sl)
        out = []
        ln = [math.hypot(1.0, s) * (self.vs[i + 1] - self.vs[i]) for i, s in enumerate(self.sl)]
        for i, s in enumerate(self.sl):
            low, done = (self.vs[i], 0.0) if s >= 0 else (self.vs[i + 1], 0.0)
            k = i - 1 if s >= 0 else i + 1
            while 0 <= k < n and self.sl[k] * s > 0:
                done += ln[k]
                k += -1 if s >= 0 else 1
            out.append((-math.inf if i == 0 else self.vs[i], math.inf if i == n - 1 else self.vs[i + 1], s,
                        self.is_glass((self.vs[i] + self.vs[i + 1]) / 2), (low, done)))
        return out


# ----------------------------------------------------------------------------------------------------------------------
# roof lights
# ----------------------------------------------------------------------------------------------------------------------

def light_room(P: Profile) -> float:
    """How wide a slope is that takes roof lights (a round roof: the whole span)."""
    if P.kind == "barrel":
        return P.bays[0][1] - P.bays[0][0]
    return min(abs(b - a) for a, b in P.runs)


def lights(sh) -> list:
    """The strips of roof light: (v0, v1, u0, u1) in the room's own frame."""
    room, fr = sh.r, sh.frame
    P = fr.prof
    n = max(0, min(int(room.roof_lights), 6))
    if n == 0:
        return []
    inset = min(max(0.08 * (fr.umax - fr.umin), 0.5), 2.0)
    runs = P.bays if P.kind == "barrel" else P.runs
    out = []
    for low, high in runs:
        span = abs(high - low)
        lw = room.light_width if room.light_width else min(max(0.6, 0.14 * span), 2.0)
        lw = min(lw, 0.7 * span / n)
        if lw < 0.2:
            continue
        for i in range(n):
            c = low + (high - low) * (i + 1) / (n + 1)
            far = abs(c - low) + lw / 2 if P.hip else 0.0          # under the end slopes no light
            u0, u1 = fr.umin + inset + far, fr.umax - inset - far
            if u1 - u0 >= 1.0:
                out.append((c - lw / 2, c + lw / 2, u0, u1))
    return sorted(out)


# ----------------------------------------------------------------------------------------------------------------------
# the roof
# ----------------------------------------------------------------------------------------------------------------------

def _half(piece, nx, ny, lim):
    """The part of a convex polygon with p·n >= lim, and the rest."""
    k = math.hypot(nx, ny)
    nx, ny, lim = nx / k, ny / k, lim / k
    return W._clip(piece, nx, ny, lim, math.inf), W._clip(piece, nx, ny, -math.inf, lim)


def build(T, sh, full: bool, roof, trim, Q: list, pieces: list, reach: list, spans: list):
    """The roof part and the trim part of a room whose roof is a profile. ``Q`` = the roof's outline (the room's, grown
    by its overhang), ``pieces`` = Q in convex pieces, ``spans`` / ``reach`` as ``workshop._offset`` gives them."""
    room, fr = sh.r, sh.frame
    P, m, th = fr.prof, room.roof_material, fr.th
    ux, uy, vx, vy = fr.ux, fr.uy, fr.vx, fr.vy
    lit_at = lights(sh)

    def z_at(x, y):
        return fr.base + P.at(x * ux + y * uy, x * vx + y * vy)

    def sheet(poly, kind, uv, mm=m):
        if len(poly) < 3:
            return
        co = [uv(x, y) for x, y in poly]
        roof.poly([(x, y, z_at(x, y) + th) for x, y in poly], co, kind, mm)
        if kind != "glass":                                   # a window is one pane
            roof.poly([(x, y, z_at(x, y)) for x, y in poly][::-1], co[::-1],
                      "roof_in" if kind == "roof_out" else kind, mm)

    def kerb(poly, on):
        """The roof's thickness round a hole: along the polygon's edges for which ``on(v, v, u, u)`` holds."""
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            va, vb = a[0] * vx + a[1] * vy, b[0] * vx + b[1] * vy
            ua, ub = a[0] * ux + a[1] * uy, b[0] * ux + b[1] * uy
            if on(va, vb, ua, ub):
                za, zb = z_at(*a), z_at(*b)
                roof.auto(((b[0], b[1], zb), (a[0], a[1], za), (a[0], a[1], za + th), (b[0], b[1], zb + th)),
                          "roof_edge", m)

    for v0, v1, s, glass, (low, done) in P.strips():
        cs = 1.0 / math.hypot(1.0, s)
        uv = lambda x, y, cs=cs, low=low, done=done, sg=(1.0 if s >= 0 else -1.0): (           # noqa: E731
            x * ux + y * uy, done + sg * (x * vx + y * vy - low) / cs)
        cuts = sorted({v0, v1} | {c for lt in lit_at for c in lt[:2] if v0 < c < v1})
        for c0, c1 in zip(cuts[:-1], cuts[1:]):
            mid = (max(c0, fr.vmin - 1e3) + min(c1, fr.vmax + 1e3)) / 2
            lit = next((lt for lt in lit_at if lt[0] <= mid <= lt[1]), None)
            bands = [b for b in (W._clip(piece, vx, vy, c0, c1) for piece in pieces) if b]
            if P.hip:                                         # the two end slopes take their share first
                bands = [b for band in bands for b in _cut_ends(P, band, (low, P.height(low), s), sheet)]
            for band in bands:
                if glass:
                    sheet(band, "glass", uv, "")
                    kerb(band, lambda va, vb, ua, ub: any(abs(va - c) < 1e-6 and abs(vb - c) < 1e-6 for c in (c0, c1)))
                    continue
                if lit is None:
                    sheet(band, "roof_out", uv)
                    continue
                l0, l1, lu0, lu1 = lit
                sheet(W._clip(band, ux, uy, -math.inf, lu0), "roof_out", uv)
                hole = W._clip(band, ux, uy, lu0, lu1)
                sheet(hole, "roof_light", uv)
                kerb(hole, lambda va, vb, ua, ub: any(
                    abs(p - c) < 1e-6 and abs(q - c) < 1e-6
                    for p, q, c in ((va, vb, l0), (va, vb, l1), (ua, ub, lu0), (ua, ub, lu1))))
                sheet(W._clip(band, ux, uy, lu1, math.inf), "roof_out", uv)
    for i in range(len(Q)):                                   # the edge all round, kinked where the roof bends
        p, q = Q[i], Q[(i + 1) % len(Q)]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < W.EPS:
            continue
        u0, v0 = p[0] * ux + p[1] * uy, p[0] * vx + p[1] * vy
        ks = [k for k in P.knots(u0, q[0] * ux + q[1] * uy - u0, v0, q[0] * vx + q[1] * vy - v0) if 1e-9 < k < 1 - 1e-9]
        ks = [0.0] + sorted(ks) + [1.0]
        for k0, k1 in zip(ks[:-1], ks[1:]):
            if (k1 - k0) * L < W.EPS:
                continue
            a = (p[0] + (q[0] - p[0]) * k0, p[1] + (q[1] - p[1]) * k0)
            b = (p[0] + (q[0] - p[0]) * k1, p[1] + (q[1] - p[1]) * k1)
            za, zb = z_at(*a), z_at(*b)
            roof.poly([(a[0], a[1], za), (b[0], b[1], zb), (b[0], b[1], zb + th), (a[0], a[1], za + th)],
                      [(L * k0, za), (L * k1, zb), (L * k1, zb + th), (L * k0, za + th)], "roof_edge", m)
    if full:
        _caps(sh, trim, Q)
        _mullions(sh, trim, Q)
        gutters(T, sh, trim, Q, reach, spans)
    return roof, trim


def _cut_ends(P: Profile, band: list, slope: tuple, sheet) -> list:
    """A hipped roof: draws the part of ``band`` that lies on the end slopes (each up to the middle of the room) and
    gives what is left for its own slope (= (v, height there, slope))."""
    fr = P.fr
    ux, uy, vx, vy = fr.ux, fr.uy, fr.vx, fr.vy
    vr, zr, s = slope
    um = (fr.umin + fr.umax) / 2
    left = []
    for sg, edge, side in ((1.0, fr.umin, W._clip(band, ux, uy, -math.inf, um)),
                           (-1.0, fr.umax, W._clip(band, ux, uy, um, math.inf))):
        if not side:
            continue
        # the band's own slope lies lower where tp * sg * (u - edge) >= zr + s * (v - vr)
        keep, end = _half(side, sg * fr.tp * ux - s * vx, sg * fr.tp * uy - s * vy, sg * fr.tp * edge + zr - s * vr)
        sheet(end, "roof_out", lambda x, y, sg=sg, edge=edge: (
            -(x * vx + y * vy) * sg, sg * (x * ux + y * uy - edge) / fr.cos))
        if keep:
            left.append(keep)
    return left


def _along(Q: list, p, q) -> list:
    """The pieces of the line p -> q (floor points) that lie inside the outline Q: [(k0, k1)], 0 … 1 along it."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    n = (-dy, dx)
    ks = []
    for i in range(len(Q)):
        a, b = Q[i], Q[(i + 1) % len(Q)]
        fa = (a[0] - p[0]) * n[0] + (a[1] - p[1]) * n[1]
        fb = (b[0] - p[0]) * n[0] + (b[1] - p[1]) * n[1]
        if (fa > 0) != (fb > 0):
            t = fa / (fa - fb)
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            ks.append(((x - p[0]) * dx + (y - p[1]) * dy) / (dx * dx + dy * dy))
    ks.sort()
    out = []
    for k0, k1 in zip(ks[::2], ks[1::2]):
        k0, k1 = max(k0, 0.0), min(k1, 1.0)
        if k1 > k0:
            out.append((k0, k1))
    return out


def _xy(fr, u: float, v: float) -> tuple:
    return (u * fr.ux + v * fr.vx, u * fr.uy + v * fr.vy)


def _cap(sh, trim, Q, a, b, sides) -> None:
    """A ridge cap over the line a -> b ((u, v) points): two strips of sheet, ``sides`` = ((du, dv) to go sideways,
    metres) – each lies on the roof there."""
    fr = sh.frame
    P = fr.prof
    pa, pb = _xy(fr, *a), _xy(fr, *b)
    L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
    if L < 0.1:
        return
    for k0, k1 in _along(Q, pa, pb):
        if (k1 - k0) * L < 0.1:
            continue
        for du, dv in sides:
            pts = []
            for k, out in ((k0, 0.0), (k1, 0.0), (k1, 1.0), (k0, 1.0)):
                u, v = a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k
                # the slope beside the line, read half way out and drawn on from the line (it may end at the roof's edge)
                z0 = P.at(u, v)
                z = z0 + (P.at(u + du * 0.5, v + dv * 0.5) - z0) * 2.0 * out
                x, y = _xy(fr, u + du * out, v + dv * out)
                pts.append((x, y, fr.base + z + fr.th + 0.012))
            nz = (pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1]) - (pts[1][1] - pts[0][1]) * (pts[2][0] - pts[0][0])
            W._quad(trim, *(pts if nz > 0 else pts[::-1]), "trim")


def _caps(sh, trim, Q) -> None:
    fr = sh.frame
    P = fr.prof
    lo, hi, um = fr.umin - FAR, fr.umax + FAR, (fr.umin + fr.umax) / 2
    for r in P.ridges:
        i = P._piece(r - 1e-6)
        wd = min(0.22, 0.03 + 0.06 * min(P.vs[i + 1] - P.vs[i], P.vs[i + 2] - P.vs[i + 1]))
        u0, u1 = lo, hi
        if P.hip:
            back = P.height(r) / fr.tp
            u0, u1 = fr.umin + back, fr.umax - back
        if u1 > u0:
            _cap(sh, trim, Q, (u0, r), (u1, r), ((0.0, wd), (0.0, -wd)))
    if not P.hip:
        return
    for a, b in P.bays:                                       # the four hips of each span
        c = (a + b) / 2
        run = min((b - a) / 2, um - fr.umin)
        wd = min(0.22, 0.03 + 0.06 * (b - a) / 2)
        for edge, sg in ((fr.umin, 1.0), (fr.umax, -1.0)):
            for v, sv in ((a, 1.0), (b, -1.0)):
                out = 0.0 if (v in P.valleys) else 3.0        # an outer corner's cap goes on over the overhang
                _cap(sh, trim, Q, (edge - sg * out, v - sv * out), (edge + sg * run, v + sv * run),
                     ((sg * wd * 0.7071, -sv * wd * 0.7071), (-sg * wd * 0.7071, sv * wd * 0.7071)))
        if (b - a) / 2 > um - fr.umin + 1e-6:                 # wider than long: the ridge runs across
            _cap(sh, trim, Q, (um, a + run), (um, b - run), ((wd, 0.0), (-wd, 0.0)))


def _mullions(sh, trim, Q) -> None:
    """The bars of a raised strip's windows: one about every 2 m, and a rail along top and bottom."""
    fr = sh.frame
    P = fr.prof
    for a, b in P.glazed:
        z0, z1 = fr.base + P.height(a) + fr.th, fr.base + P.height(b) + fr.th
        pa, pb = _xy(fr, fr.umin - FAR, a), _xy(fr, fr.umax + FAR, a)
        L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        for k0, k1 in _along(Q, pa, pb):
            u0, u1 = fr.umin - FAR + k0 * L, fr.umin - FAR + k1 * L
            n = max(1, int(round((u1 - u0) / 2.0)))
            for i in range(n + 1):
                u = min(max(u0 + (u1 - u0) * i / n, u0 + 0.03), u1 - 0.03)
                trim.beam((*_xy(fr, u, a), z0), (*_xy(fr, u, b), z1), 0.05, 0.05, "frame", ends=False)
            for v, z in ((a, z0), (b, z1)):
                trim.beam((*_xy(fr, u0, v), z), (*_xy(fr, u1, v), z), 0.05, 0.05, "frame")


# ----------------------------------------------------------------------------------------------------------------------
# gutters and downpipes
# ----------------------------------------------------------------------------------------------------------------------

def _outer(T, sh, i: int) -> bool:
    """Does edge i of the room's outline look outdoors (where a gutter's water can go down)?"""
    j, fwd = sh.hedges[i]
    return T.side.get((j, not fwd)) in (None, sh) and T.cover((j, not fwd)) is None and not sh.under


def _free(T, wid: str, s: float) -> float:
    """The place nearest ``s`` along the wall ``wid`` where a pipe crosses no door or window."""
    gaps = sorted((o.at - o.width / 2 - 0.2, o.at + o.width / 2 + 0.2) for o in T.openings
                  if o.wall == wid and W._is_num(o.at) and W._is_num(o.width) and o.kind in W.OPENINGS)
    if any(o.wall == wid and o.more for o in T.openings):
        from . import workshop_outside as OUT
        gaps = sorted(gaps + OUT.pipe_at(T, wid)[0])          # … nor a canopy, a dock's shelter, outside steps
    joined = []
    for a, b in gaps:
        if joined and a <= joined[-1][1]:
            joined[-1][1] = max(joined[-1][1], b)
        else:
            joined.append([a, b])
    for a, b in joined:
        if a < s < b:
            return a if s - a <= b - s else b
    return s


def foot(T, wid: str, s: float) -> float:
    """Where a downpipe at ``s`` along the wall ends: at the floor's height, or lower over a loading dock's ground."""
    if any(o.wall == wid and o.more for o in T.openings):
        from . import workshop_outside as OUT
        if any(a < s < b for a, b in OUT.pipe_at(T, wid)[1]):
            return -OUT.DOCK
    return 0.0


def _aside(T, sh, i: int, p) -> float:
    """How far along edge i a gutter's outlet at p moves so its pipe runs straight down beside a door or window."""
    j, fwd = sh.hedges[i]
    s = T.segs[j]
    if len(T.of_wall.get(s.wall.id, ())) != 1:
        return 0.0
    k = (p[0] - s.ax) * s.dx + (p[1] - s.ay) * s.dy
    return (_free(T, s.wall.id, k) - k) * (1.0 if fwd else -1.0)


def _pipe(T, sh, trim, i: int, p, z: float, hopper: bool = False) -> None:
    """A downpipe down the wall under edge i from the gutter point p (height z): back to the wall, beside a door or
    window that is in the way, and down to the ground."""
    j, fwd = sh.hedges[i]
    s = T.segs[j]
    ox, oy = (s.dy, -s.dx) if fwd else (-s.dy, s.dx)          # outwards (the room lies on the piece's left when fwd)
    off = s.h + W.DOWNPIPE + 0.025                            # the pipe's middle from the wall's centre line
    k = (p[0] - s.ax) * s.dx + (p[1] - s.ay) * s.dy
    straight = len(T.of_wall.get(s.wall.id, ())) == 1
    free = min(max(_free(T, s.wall.id, k) if straight else k, 0.15), max(s.L - 0.15, 0.15))
    wx, wy = s.ax + s.dx * free + ox * off, s.ay + s.dy * free + oy * off
    if hopper:
        a, b, h = HOPPER
        hx, hy = s.ax + s.dx * k + ox * (s.h + b / 2), s.ay + s.dy * k + oy * (s.h + b / 2)
        trim.box((hx, hy), (s.dx, s.dy), a, b, z - h, z, "gutter")
        p, z = (hx, hy), z - h
    d = math.hypot(wx - p[0], wy - p[1])
    drop = min(max(0.1, d * 0.6), 1.2)
    if z - drop < 0.2:
        return
    if d > 0.03:
        trim.tube((p[0], p[1], z), (wx, wy, z - drop), W.DOWNPIPE, "gutter", 6, caps=False)
    else:
        drop = 0.0
    trim.tube((wx, wy, foot(T, s.wall.id, free)), (wx, wy, z - drop), W.DOWNPIPE, "gutter", 6, caps=False)


def _trough(trim, a, b, w: float, h: float, round_: bool) -> None:
    """A gutter from a to b (its middle): a box, or a half-round channel (inside and outside)."""
    if not round_:
        trim.beam(a, b, w, h, "gutter")
        return
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    dx, dy = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, ny = dy, -dx
    r, top = w / 2, h / 2
    ring = [(r * math.cos(math.pi * k / 6), -r * math.sin(math.pi * k / 6)) for k in range(7)]
    A = [(a[0] + nx * c, a[1] + ny * c, a[2] + top + s) for c, s in ring]
    B = [(b[0] + nx * c, b[1] + ny * c, b[2] + top + s) for c, s in ring]
    for k in range(6):
        trim.auto((A[k], A[k + 1], B[k + 1], B[k]), "gutter")
        trim.auto((B[k], B[k + 1], A[k + 1], A[k]), "gutter")
    trim.auto(A, "gutter")
    trim.auto(B[::-1], "gutter")


def _eaves(T, sh) -> list:
    """The edges of the room's outline that a gutter hangs along: outdoors, at the foot of a slope."""
    fr = sh.frame
    kind = sh.r.roof
    out = []
    for i, (j, fwd) in enumerate(sh.hedges):
        s = T.segs[j]
        if not _outer(T, sh, i):
            continue
        du, dv = s.dx * fr.ux + s.dy * fr.uy, s.dx * fr.vx + s.dy * fr.vy
        u, v = s.ax * fr.ux + s.ay * fr.uy, s.ax * fr.vx + s.ay * fr.vy
        if abs(du) >= 0.999:
            low = abs(v - fr.vmin) < 1e-3 and kind != "butterfly" or \
                abs(v - fr.vmax) < 1e-3 and kind not in ("butterfly", "mono")
            if kind == "flat" or kind == "sawtooth":
                low = False
        else:
            low = kind == "hipped" and abs(dv) >= 0.999 and (abs(u - fr.umin) < 1e-3 or abs(u - fr.umax) < 1e-3)
        if low:
            out.append(i)
    return out


def gutters(T, sh, trim, Q: list, reach: list, spans: list) -> None:
    """The gutters and downpipes of a room's roof by its setting ``gutters`` (every kind of roof; the older kinds'
    ``"standard"`` is ``core/workshop.py``'s own)."""
    room, fr = sh.r, sh.frame
    style = room.gutters
    if style == "none" or sh.under:
        return
    gw, gh = W.GUTTER
    hopper = style == "hoppers"
    for i in _eaves(T, sh):
        p, q = Q[spans[i][0]], Q[spans[i][1]]
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        if L < 0.5:
            continue
        dx, dy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = dy, -dx
        zg = min(fr.under_at(*p), fr.under_at(*q)) + 0.02 - gh / 2
        a = (p[0] + nx * gw / 2, p[1] + ny * gw / 2, zg)
        b = (q[0] + nx * gw / 2, q[1] + ny * gw / 2, zg)
        _trough(trim, a, b, gw, gh, style == "round")
        n = 1 if L < 3.0 else max(2, int(math.ceil(L / PIPE_STEP)) + 1)
        for k in range(n):
            d = L / 2 if n == 1 else 0.4 + (L - 0.8) * k / (n - 1)
            d = min(max(d + _aside(T, sh, i, (a[0] + dx * d, a[1] + dy * d)), 0.1), L - 0.1)
            _pipe(T, sh, trim, i, (a[0] + dx * d, a[1] + dy * d), zg - (gw / 2 - gh / 2 if style == "round" else gh / 2),
                  hopper)
    lows = []
    if fr.prof is not None:
        lows = [(v, VALLEY) for v in fr.prof.valleys]
    elif room.roof == "sawtooth":                             # its valley gutters are drawn there (task 0624)
        lows = [(min(max(fr.vmin + i * fr.tw, fr.vmin + gw / 2), fr.vmax - gw / 2), None) for i in range(fr.teeth + 1)]
    for v, size in lows:
        pa, pb = _xy(fr, fr.umin - FAR, v), _xy(fr, fr.umax + FAR, v)
        L = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
        for k0, k1 in _along(Q, pa, pb):
            e0 = (pa[0] + (pb[0] - pa[0]) * k0, pa[1] + (pb[1] - pa[1]) * k0)
            e1 = (pa[0] + (pb[0] - pa[0]) * k1, pa[1] + (pb[1] - pa[1]) * k1)
            zv = fr.under(v)
            if size is not None:
                # an open channel down between the slopes: its floor where they are as far apart as it is wide
                b = size[0] / 2
                ex, ey = (0.02 * (e1[i] - e0[i]) / max((k1 - k0) * L, 1e-6) for i in (0, 1))       # … 2 cm past the edge
                e0_, e1_ = (e0[0] - ex, e0[1] - ey), (e1[0] + ex, e1[1] + ey)
                z = max(fr.under(v - b), fr.under(v + b)) + fr.th + 0.004
                deep = max(z - zv - fr.th, 0.012)
                trim.beam((*e0_, z - deep / 2), (*e1_, z - deep / 2), size[0], deep, "gutter")
                for sg in (-1.0, 1.0):
                    ox, oy = fr.vx * sg * (b - 0.01), fr.vy * sg * (b - 0.01)
                    trim.beam((e0_[0] + ox, e0_[1] + oy, z + size[1] / 2), (e1_[0] + ox, e1_[1] + oy, z + size[1] / 2), 0.02,
                              size[1], "gutter")
            for e in (e0, e1):                                # its water goes down outside, at a hopper head
                i = _edge_at(sh, Q, spans, e)
                if i is not None and _outer(T, sh, i):
                    _pipe(T, sh, trim, i, e, zv - 0.02, True)
    if room.roof == "flat" and hopper:
        for i, (j, fwd) in enumerate(sh.hedges):
            s = T.segs[j]
            if not _outer(T, sh, i) or abs(s.dx * fr.ux + s.dy * fr.uy) < 0.7 or s.L < 2.0:
                continue
            n = 1 if s.L < 6.0 else max(2, int(math.ceil(s.L / PIPE_STEP)) + 1)
            for k in range(n):
                d = s.L / 2 if n == 1 else 1.0 + (s.L - 2.0) * k / (n - 1)
                _pipe(T, sh, trim, i, (s.ax + s.dx * d, s.ay + s.dy * d), room.eaves - 0.03, True)


def _edge_at(sh, Q: list, spans: list, e):
    """The edge of the room's outline whose grown edge in Q holds the point e."""
    for i in range(len(sh.hedges)):
        p, q = Q[spans[i][0]], Q[spans[i][1]]
        if W._seg_dist(e[0], e[1], p[0], p[1], q[0], q[1]) < 1e-3:
            return i
    return None


def has_trim(T, sh) -> bool:
    """Does the room's trim part hold anything (for a roof built here, or gutters that are not the standard)?"""
    kind = sh.r.roof
    if kind in ("pitched", "uneven", "hipped", "monitor"):
        return True                                           # a ridge cap at least
    if kind == "sawtooth":
        return True if sh.r.gutters != "none" else False
    if sh.r.gutters == "none" or sh.under:
        return False
    if kind == "flat":
        return sh.r.gutters == "hoppers" and any(
            _outer(T, sh, i) and T.segs[j].L >= 2.0
            and abs(T.segs[j].dx * sh.frame.ux + T.segs[j].dy * sh.frame.uy) >= 0.7
            for i, (j, _f) in enumerate(sh.hedges))
    return bool(kind == "butterfly" or spans_of(sh.r) > 1 or _eaves(T, sh))


# ----------------------------------------------------------------------------------------------------------------------
# what to say
# ----------------------------------------------------------------------------------------------------------------------

def check(sh, name: str) -> list:
    """The problems of a room's new roof settings, in words (``workshop._check`` adds them to its own)."""
    r, fr, out = sh.r, sh.frame, []
    raw = sh.room
    where = ("room", r.id)
    bad = getattr(r, "bad", ())
    for key, choices, what in (("ridge_at", W.RIDGES_AT, "a place for the ridge"),
                               ("gutters", W.GUTTERS, "a kind of gutter")):
        v = getattr(raw, key, None)
        if isinstance(v, str) and v not in choices:
            out.append(W.Problem("roof", f"{name}: \"{W._q(v)}\" is not {what} – use {', '.join(choices)}.", where))
    if "spans" not in bad and r.roof in SPANNED:
        w = fr.vmax - fr.vmin
        most = max(1, min(SPANS_MOST, int(w / SPAN_MIN + W.EPS)))
        if r.spans < 1 or r.spans > most:
            out.append(W.Problem("spans", f"{name}: a roof {{wide}} wide takes 1 to {most} spans side by side (each at "
                                          f"least {{least}}) – it has {r.spans}.", where,
                                 {"wide": (w, "distance"), "least": (SPAN_MIN, "distance")}))
    if r.roof == "monitor" and "glazing" not in bad:
        lo, hi = W.GLAZING_RANGE
        if not lo - W.EPS <= r.glazing <= hi + W.EPS:
            out.append(W.Problem("roof_angle", f"{name}: the windows' angle in its raised strip is {{angle}} – use "
                                               f"{{low}} to {{high}}.", where,
                                 {"angle": (r.glazing, "angle"), "low": (lo, "angle"), "high": (hi, "angle")}))
    return out
