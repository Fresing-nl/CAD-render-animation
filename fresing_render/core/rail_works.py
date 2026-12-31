"""Where a railway's bridges, tunnels, walls and the like lie, and the ground they need (task 0904g; note ``tasks/0904/WORKS-API.md``). No Blender.

``sites(worked)`` -> one ``Site`` per work of the net: its place along its track, the tracks that run along with it (one bridge carries them all) and
how wide it is. ``Site.ground`` is what ``rail_bed``'s stamp asks for: no dam under a bridge, a hill over a tunnel and a portal's cut before it, the
user's own ground right behind a retaining wall, a ditch at a dam's foot. ``extent`` finds the stretch a new one needs from the ground at a click,
``headroom`` how much too low a track lies to pass over what is under it, ``supports`` where piers may stand.

Lengths along a work are ``u``: metres from its beginning; beside it ``y``: metres to the left of its track. Heights from the rails' tops.
"""

from __future__ import annotations

import math

import numpy as np

from . import rail_net as N
from . import rail_work_kinds as WK
from .rail_line import RailError

STEP = 2.0                       # m between the places looked at along a work
NEXT = 6.5                       # m: a track no further beside its neighbour goes over the same bridge
LEVEL = 0.6                      # m: … and no higher or lower than this
FREE = 0.5                       # m of air at least under a bridge's beams
ROAD_FREE, TRACK_FREE, WATER_FREE = 4.7, 6.0, 2.0      # m of air over a road, a track (its wires too) and water
WAY = 0.85                       # m of walkway beside the tracks on a bridge
UPSTAND = 0.22                   # m: the low wall that holds the stones
SLOPE = 1.5
COVER = 0.8                      # m of ground at least over a tunnel's roof
HEAD = 1.2                       # m a portal's wall stands over the tunnel's crown
SHOULDER = 1.2                   # its top falls beside the tunnel: metres across per metre down
PORTAL = 1.6                     # m a portal's wall goes on beside the tunnel before it falls
TILE = 64                        # points of a terrain's tile (``terrain.TILE``)
DITCH = (0.7, 1.1, 0.55)         # m: from a dam's foot to the ditch, half its width, how deep
PIT_DEEP = 1.45


def thick(step: float) -> float:
    """How thick a wall must be that hides a step in a ground of points ``step`` m apart."""
    return 2.0 * rest(step)


def rest(step: float) -> float:
    """m from a bridge's end to where its beams begin: the wall between hides the ground's step."""
    return 1.05 * min(step, 1.25) + 0.05


class Site:
    """A work as it lies."""

    def __init__(self, w: N.Worked, work: N.Work, ground_step: float = 0.5):
        from . import rail_bed as RB
        self.w, self.work, self.id, self.kind = w, work, work.id, WK.KINDS[work.kind]
        self.make = WK.BRIDGE.get(work.kind)               # task 0904i: the kind's own file
        self.bay = 0.0                                     # its widest opening, once it is known where it rests (``settle``)
        t = self.track = w.tracks[work.on]
        a, b = float(work.a), float(work.b)
        if t.closed:
            b = min(b, a + t.length)
        else:
            a, b = min(max(a, 0.0), t.length), min(max(b, 0.0), t.length)
        self.a, self.b, self.length = a, b, max(b - a, 0.0)
        self.look, self.deck, self.span = WK.look(work.kind, work.look), WK.deck(work.kind, work.deck), WK.span(work.kind, work.span)
        self.sides = (1, -1) if work.side == "both" else (1,) if work.side == "left" else (-1,)
        self.step = ground_step
        n = max(2, int(math.ceil(self.length / STEP)) + 1)
        self.u = np.linspace(0.0, self.length, n)
        m = self.m(self.u)
        p, d, _k = t.line.at(m)
        z = level(t, m)
        left, right, low = np.zeros(n), np.zeros(n), z.copy()
        self.lanes = [(t.id, a, b, 0.0)]                   # (track, from, to (its metres, from < to), how far left of the main one in the middle)
        self.tracks = {t.id: t}
        rows = []
        if self.length > 0.0 and self.kind.group != "hall":
            for i, o in w.tracks.items():
                if i == t.id or "/" in i or o.track.floor != t.track.floor:
                    continue
                q, _o, past = o.line.locate(p[:, 0], p[:, 1], far=45.0)
                P, D, _k = o.line.at(np.where(np.isfinite(past), q, 0.0))
                y = (P[:, 0] - p[:, 0]) * -d[:, 1] + (P[:, 1] - p[:, 1]) * d[:, 0]
                h = level(o, np.where(np.isfinite(past), q, 0.0))
                on = (past <= 0.0) & (np.abs(h - z) <= LEVEL) & (np.abs((D * d).sum(1)) > 0.9)
                if on.any():
                    rows.append((i, o, q, np.where(on, y, np.inf), h, on))
        if rows:
            Y = np.array([r[3] for r in rows])
            use = np.zeros(Y.shape, bool)
            for sg in (1.0, -1.0):
                edge = np.zeros(n)
                for _k in range(len(rows)):                # from one track to the next, outwards
                    v = sg * Y
                    v = np.where((v > edge + 0.3) & (v <= edge + NEXT) & ~use, v, np.inf)
                    j = v.argmin(0)
                    best = v[j, np.arange(n)]
                    ok = np.isfinite(best)
                    if not ok.any():
                        break
                    use[j[ok], np.nonzero(ok)[0]] = True
                    edge = np.where(ok, best, edge)
                if sg > 0:
                    left = edge
                else:
                    right = -edge
            for (i, o, q, y, h, _on), k in zip(rows, use):
                if k.sum() < 2:
                    continue
                low = np.where(k, np.minimum(low, h), low)
                s = q[k]
                if o.closed and np.ptp(s) > 0.5 * o.length:
                    s = np.where(s < 0.5 * o.length, s + o.length, s)
                self.lanes.append((i, float(s.min()), float(s.max()), float(np.median(y[k]))))
                self.tracks[i] = o
        wide = max(1, int(6.0 / STEP))                     # a track that joins or ends on it: the bridge widens calmly
        pad = lambda v, f: f([np.roll(np.pad(v, wide, "edge"), s) for s in range(-wide, wide + 1)], axis=0)[wide:-wide]      # noqa: E731
        self.left, self.right, self.z = pad(left, np.max), pad(right, np.min), low
        self.sec = max((RB.section(o) for o in self.tracks.values()), key=lambda s: s.down)
        self.foot = max(RB.section(o).foot for o in self.tracks.values())
        self.half = max(RB.section(o).half for o in self.tracks.values())
        self.stones = ""                                   # why a deck of open timbers got one with stones
        if self.deck == "timber" and "ballast" in self.kind.decks:
            if self._turnout(w):                           # task 0904d: a turnout lies in stones
                self.stones = "A turnout lies on it: it gets a deck with stones, open timbers do not carry one"
            elif rows and any(np.abs(np.where(k, h - z, 0.0)).max() > 0.04 for (_i, _o, _q, _y, h, _on), k in zip(rows, use)):
                self.stones = "Its tracks do not lie at one height: it gets a deck with stones, open timbers cannot be level under both"
            if self.stones:
                self.deck = "ballast"
        self.stuff = work.stuff or "usual"
        if work.kind == "tunnel":
            a_ = WK.mouth(work.mouth, self.look)
            self.mouths = (a_, WK.mouth(work.mouth2, self.look) if work.mouth2 else a_)
            most = 0.32 * self.length
            self.fronts = tuple(min(WK.MOUTHS[k].front, most) for k in self.mouths)
        else:
            self.mouths, self.fronts = (), (0.0, 0.0)

    @property
    def faces(self) -> tuple:
        """Where a tunnel's two portals stand (what lies before them is a hood, a gallery, a ramp)."""
        return self.fronts[0], self.length - self.fronts[1]

    def _turnout(self, w: N.Worked) -> bool:
        """Whether a turnout or crossing lies on it, or reaches onto it."""
        other = {p.id: p.other for p in w.net.points}
        for i, a, b, _y in self.lanes:
            t = self.tracks[i]
            if not t.closed and (a < t.lead[0] or b > t.length - t.lead[1]):
                return True
            for k, q in w.nodes.items():
                if q.row is None or q.shape == "buffer" or i not in (q.track, other.get(k) if q.mid else ""):
                    continue
                m = (q.m, q.m2) if i == q.track else (q.mid[1], q.mid[1])
                lo, hi = min(m) - 2.0, max(m) + 2.0
                if (t.within(np.linspace(lo, hi, 9), a, b).any() or t.within(np.array([a, b]), lo, hi).any()) if t.closed else (a < hi and b > lo):
                    return True
        return False

    # ---- places -------------------------------------------------------------------------------------------------------
    def m(self, u):
        """The track's own metre."""
        m = self.a + np.asarray(u, float)
        return np.mod(m, self.track.length) if self.track.closed else m

    def at(self, u):
        """(places on the rails' tops (n, 3), ahead (n, 2), left (n, 2)) – level across, also where the track leans."""
        u = np.asarray(u, float)
        p, d, _k = self.track.line.at(self.m(np.clip(u, 0.0, self.length)))
        past = u - np.clip(u, 0.0, self.length)
        p = p + d * past[..., None]
        return np.concatenate([p, self.height(u)[..., None]], -1), d, np.stack([-d[..., 1], d[..., 0]], -1)

    def height(self, u):
        return np.interp(u, self.u, self.z)

    def beyond(self, X, Y):
        """(whether each place lies along it, how far it lies outside the outermost track's middle there, the rails' tops, the way
        out (n, 2)): for what lies on its deck."""
        m, o, past = self.track.line.locate(X, Y, far=45.0)
        u = np.mod(m - self.a, self.track.length) if self.track.closed else m - self.a
        on = (u > 0.0) & (u < self.length) & (past <= 0.0) & np.isfinite(o)
        u, o = np.where(on, u, 0.0), np.where(on, o, 0.0)
        left, right = self.edges(u)
        if self.kind.id == "wall":                         # an open side has its slope
            on &= np.isin(np.where(o - left > right - o, 1, -1), self.sides)
        n = self.at(u)[2]
        return on, np.maximum(o - left, right - o), self.height(u), n * np.where(o - left > right - o, 1.0, -1.0)[..., None]

    def edges(self, u):
        return np.interp(u, self.u, self.left), np.interp(u, self.u, self.right)

    def lane_offsets(self, u):
        """Per lane: how far left of the main track its middle lies at ``u`` (nan where it is not there)."""
        P, _d, n = self.at(u)
        out = []
        for i, a, b, _y in self.lanes:
            if i == self.track.id:
                out.append(np.zeros(len(P)))
                continue
            o = self.tracks[i]
            q, _o, past = o.line.locate(P[:, 0], P[:, 1], far=45.0)
            Q = o.line.at(np.where(np.isfinite(past), q, 0.0))[0]
            y = ((Q - P[:, :2]) * n).sum(1)
            out.append(np.where((past <= 0.0) & o.within(q, a - 0.6, b + 0.6), y, np.nan))
        return out

    # ---- how high it is -------------------------------------------------------------------------------------------------
    @property
    def base(self) -> float:
        """How far under the rails' tops the deck's upper side lies (under stones) or the timbers' underside."""
        if self.deck == "timber":
            t = self.track
            return t.rail.height + 0.01 + PLATE + TIMBER
        return self.sec.down

    @property
    def opening(self) -> float:
        """The span its beams are made for: its widest opening once that is known, else the chosen one."""
        return self.bay or self.span or self.length

    def beam(self, span: float | None = None) -> float:
        """How high a bridge's beams are."""
        return self.make.beam(self, self.opening if span is None else span)

    def under(self, span: float | None = None) -> float:
        """How far a bridge's lowest edge lies under the rails' tops."""
        if hasattr(self.make, "under"):
            return self.make.under(self, self.opening if span is None else span)
        return self.base + (0.0 if not self.kind.decks or self.deck == "timber" else 0.18) + self.beam(span)

    @property
    def beside(self) -> float:
        """From the outermost track's middle to the outer edge: of the deck, of the tunnel's inside, to the wall's face."""
        k = self.kind.id
        if self.kind.group == "bridge":
            if hasattr(self.make, "beside"):
                return self.make.beside(self)
            return (self.foot + 0.12 + UPSTAND + WAY) if self.deck != "timber" else 2.35
        if k == "tunnel":
            return max(self.foot + 0.10, 2.9)
        return self.half + 0.05

    @property
    def crown(self) -> float:
        """m of air over the rails' tops in a tunnel: wires, and rounder the wider it is."""
        return 6.2 + 0.24 * float(max((self.left - self.right).max(), 0.0))

    # ---- the ground ---------------------------------------------------------------------------------------------------
    @property
    def opens(self) -> bool:
        return self.kind.id in WK.OPEN

    @property
    def shapes(self) -> bool:
        return self.kind.id in WK.OPEN or self.kind.id in WK.NEED_GROUND or self.kind.id == "culvert"

    @property
    def wide(self) -> float:
        """m beside the track the ground may be another one."""
        e = float(max(self.left.max(), -self.right.min()))
        return e + (26.0 if self.kind.id != "bank" else 30.0)

    def key(self) -> tuple:
        """Changes when the ground does."""
        return (self.kind.id, self.a, self.b, self.sides, self.under(self.span or self.length) if self.kind.group == "bridge" else 0.0, self.beside, self.mouths, self.left.tobytes(),
                self.right.tobytes(), self.z.tobytes(), self.look if self.kind.id == "none" else "")

    def ground(self, m, o, past, reach, H, out, taken, fill, cut):
        """The ground's heights with this work: ``H`` without the railway, ``out`` with its dams and cuttings so far; ``taken``: under a track of
        its own bed. ``m``, ``o``, ``past``: the places by the work's track."""
        k = self.kind.id
        u = np.mod(m - self.a, self.track.length) if self.track.closed else m - self.a
        on = (u > 0.0) & (u < self.length) & (past <= 0.0) & np.isfinite(o)
        if not on.any():
            return out
        q = np.where(on, u, 0.0)
        y = np.where(on, o, 0.0)
        left, right = self.edges(q)
        z = self.height(q)
        f = z - self.sec.down                              # the formation
        into = np.minimum(q, self.length - q)
        off = np.maximum(y - left, right - y)              # beyond the outermost track's middle
        d = np.maximum(off - self.half, 0.0)
        if k == "culvert":
            return self.make.ground(self, q, y, off, on, z, H, out, cut)
        if self.kind.group == "bridge":
            s = z - self.under(self.span or self.length) - FREE
            rise = np.maximum(off - self.beside - 0.6, 0.0) / cut
            new = np.minimum(H, s + rise)                  # the land as it was, dug away where the train or the beams need it: nothing of the dam stays beside the bridge
            if not upright(self.kind.id):                  # (else its end is a wall down to the ground)
                new = np.maximum(new, s - into / fill)
            new = np.minimum(out, new)
            return np.where(on, new, out)
        from . import terrain as T
        fade = T.smoothstep(reach, reach - 3.0, d)
        if k == "tunnel":
            f0, f1 = self.faces
            for i, (front, u_) in enumerate(zip(self.fronts, (f0 - q, q - f1))):
                g = getattr(WK.MOUTH[self.mouths[i]], "ground", None)
                if front > 0.0 and g is not None and (on & (u_ >= 0.0)).any():
                    way = 1.0 if i else -1.0                       # looking out of the hill, the left is the track's left at its end
                    out = np.where(on & (u_ >= 0.0) & ~taken, g(self, way, u_, y, left, right, z, H, out, fill, cut, fade), out)
            on = on & (q > f0) & (q < f1)
            into = np.minimum(q - f0, f1 - q)
            half = self.beside + self.wall
            c = z + self.crown + self.wall
            top = c + HEAD
            cover = c + COVER - np.maximum(off - half, 0.0) / SLOPE
            open_ = np.maximum(top - 0.12 - np.maximum(off - half - PORTAL, 0.0) / SHOULDER + into / SLOPE, f + np.hypot(d, into) / cut)
            new = np.maximum(cover, np.minimum(H, open_))
            new = H + (new - H) * np.where(new < H, fade, 1.0)
            return np.where(on & ~taken, new, out)
        side = np.isin(np.where(y - left > right - y, 1, -1), self.sides) & on
        if k == "wall":
            far = d + into
            new = np.minimum(np.maximum(H, f - far / fill), f + far / cut)
            beyond = off > self.beside + 0.5 * thick(self.step)
            return np.where(side & beyond & ~taken, H + (new - H) * fade, np.where(side & ~beyond & (off > self.half) & ~taken, f, out))
        # a ditch at the dam's foot: ``g`` m over where the dam would be = about SLOPE·g m beyond its foot
        away, half, deep = DITCH
        x = (H - (f - d / fill)) * fill
        cut_ = deep * T.smoothstep(half, 0.35 * half, np.abs(x - away - half)) * T.smoothstep(0.0, 4.0, into)
        return np.where(side & (d > 0.0) & (H < f) & ~taken, out - cut_, out)

    @property
    def wall(self) -> float:
        """A tunnel's lining, m."""
        return 0.45


TIMBER = 0.26                    # m: a bridge timber's height
PLATE = 0.016                    # m of steel between it and the rail


def level(t: N.Laid, m):
    """The middle between the rails' tops."""
    return t.height(m)[0] + 0.0005 * np.abs(t.cant(m))


def sites(w: N.Worked, ground_step: float = 0.5) -> list:
    """The works of a net as they lie; one whose stretch its track no longer has is left out."""
    had = getattr(w, "_works", None)
    if had is not None and had[0] == ground_step:
        return had[1]
    out = [s for s in (Site(w, k, ground_step) for k in w.net.works if k.on in w.tracks) if s.length >= 1.0]
    w._works = (ground_step, out)
    return out


def gaps(w: N.Worked) -> list:
    """(track, from, to) without a dam or cutting of their own."""
    out = []
    for s in sites(w):
        if not s.opens:
            continue
        for i, a, b, _y in s.lanes:
            if any(s.fronts):                              # task 0904i: before a tunnel's portal the track has its cutting still
                f0, f1 = _metres(s, i, a, b)
                if f1 - f0 > 0.5:
                    out.append((i, f0, f1))
            else:
                out.append((i, a, b))
    return out


def _metres(s, i, a, b) -> tuple:
    """The metres of a tunnel's lane between its two portals."""
    if i == s.track.id:
        return a + s.fronts[0], b - s.fronts[1]
    P, d, _n = s.at(np.array(s.faces))
    t = s.tracks[i]
    m, _o, _p = t.line.locate(P[:, 0], P[:, 1], far=45.0)
    m = [v + t.length if t.closed and v < a - 0.5 else v for v in m]
    return max(a, min(m)), min(b, max(m))


def bare(w: N.Worked) -> dict:
    """{track: [(from, to)]} without stones and sleepers: open bridge timbers lie there (``rail_track`` leaves them out)."""
    out: dict = {}
    for s in sites(w):
        if s.deck == "timber":
            for i, a, b, _y in s.lanes:
                out.setdefault(i, []).append((a + rest(s.step) - 0.22, b - rest(s.step) + 0.22))
        elif s.kind.id == "pit":                           # the rails stand on its walls
            out.setdefault(s.track.id, []).append((s.a, s.b))
    return out


def mouth_faces(t, tx: int, ty: int):
    """The faces of a terrain's tile that stand like a curtain in a tunnel's mouth, between the cutting's floor and the hill over the roof: a mask
    (row = y, column = x), None when there are none. The portal's wall is thick enough to hide the ground's edge round them."""
    st = t.stamp("rails")
    all_ = sites(st.worked(), t.step) if '"tunnel"' in st.net or '"culvert"' in st.net else []
    tunnels = [s for s in all_ if s.kind.id == "tunnel"]
    out = None
    for s in all_:
        if s.kind.id != "culvert":
            continue
        p, d, n = (v[0] for v in s.at(np.array([0.5 * s.length])))
        far, size = s.wide, t.step * TILE
        if not (tx * size - far <= p[0] <= (tx + 1) * size + far and ty * size - far <= p[1] <= (ty + 1) * size + far):
            continue
        X, Y = t.grid(t.tile_window(tx, ty))
        u, y = (X - p[0]) * d[0] + (Y - p[1]) * d[1], (X - p[0]) * n[0] + (Y - p[1]) * n[1]
        left, right = (float(v[0]) for v in s.edges(np.array([0.5 * s.length])))
        near = np.abs(np.maximum(y - left, right - y) - s.make.out_to(s))      # from its headwalls
        c = lambda v, f: f([v[:-1, :-1], v[1:, :-1], v[:-1, 1:], v[1:, 1:]], axis=0)      # noqa: E731
        side = np.maximum(y - left, right - y) - s.make.out_to(s)
        on = (c(np.abs(u), np.min) < 0.5 * s.make.wide(s) + 0.10) & (c(side, np.min) <= 1e-6) & (c(side, np.max) >= -1e-6) & (c(near, np.min) < 2.0 * t.step)
        if on.any():
            out = on if out is None else out | on
    for s in tunnels:
        X = None
        for u0 in s.faces:
            p = s.at(np.array([u0]))[0][0]
            far = s.wide
            size = t.step * TILE
            if not (tx * size - far <= p[0] <= (tx + 1) * size + far and ty * size - far <= p[1] <= (ty + 1) * size + far):
                continue
            if X is None:
                X, Y = t.grid(t.tile_window(tx, ty))
            _P, d, n = s.at(np.array([u0]))
            u = (X - p[0]) * d[0, 0] + (Y - p[1]) * d[0, 1]                     # (square to the track at the mouth, as the wall stands)
            y = (X - p[0]) * n[0, 0] + (Y - p[1]) * n[0, 1]
            left, right = (float(v[0]) for v in s.edges(np.array([u0])))
            off = np.maximum(y - left, right - y)
            c = lambda v, f: f([v[:-1, :-1], v[1:, :-1], v[:-1, 1:], v[1:, 1:]], axis=0)      # noqa: E731
            on = (c(u, np.min) <= 1e-6) & (c(u, np.max) >= -1e-6) & (c(off, np.min) < s.beside)
            if on.any():
                out = on if out is None else out | on
    return out


# --------------------------------------------------------------------------------------------------------------------
# what is under a bridge

class Under:
    """Something a bridge passes over: points (n, 2) of its surface, its height there, what it is and the air it needs."""

    def __init__(self, xy, z, what: str, free: float):
        self.xy, self.z, self.what, self.free = np.asarray(xy, float).reshape(-1, 2), np.asarray(z, float).ravel(), what, free


def tracks_under(w: N.Worked, site: Site) -> list:
    """The tracks that pass under a bridge."""
    out = []
    P, _d, _n = site.at(site.u)
    lo, hi = P[:, :2].min(0) - 12.0, P[:, :2].max(0) + 12.0
    for i, t in w.tracks.items():
        if i in site.tracks or "/" in i:
            continue
        x0, y0, x1, y1 = t.line.box()
        if x1 < lo[0] or x0 > hi[0] or y1 < lo[1] or y0 > hi[1]:
            continue
        m = np.arange(0.0, t.length, 1.0)
        p, d, _k = t.line.at(m)
        on = ((p > lo - 3.0) & (p < hi + 3.0)).all(1)
        if not on.any():
            continue
        z = level(t, m[on])
        n = np.stack([-d[on][:, 1], d[on][:, 0]], 1)
        out.append(Under(np.concatenate([p[on] + n * y for y in (-2.2, 0.0, 2.2)]), np.tile(z, 3), "track", TRACK_FREE))
    return out


def crossed(site: Site, things) -> list:
    """[(from u, to u, highest z, what, free)] of the things that lie under a bridge's deck."""
    out = []
    for q in things:
        if not len(q.xy):
            continue
        m, o, past = site.track.line.locate(q.xy[:, 0], q.xy[:, 1], far=30.0)
        u = np.mod(m - site.a, site.track.length) if site.track.closed else m - site.a
        left, right = site.edges(np.where(np.isfinite(past), u, 0.0))
        on = (past <= 0.0) & (u >= 0.0) & (u <= site.length) & (o <= left + site.beside) & (o >= right - site.beside)
        on &= q.z < site.height(np.where(np.isfinite(past), u, 0.0)) + (-1.0 if q.what == "track" else 1.0)
        if on.any():
            u_, z_ = u[on], q.z[on]
            order = np.argsort(u_)
            u_, z_ = u_[order], z_[order]
            for part in np.split(np.arange(len(u_)), np.nonzero(np.diff(u_) > 6.0)[0] + 1):
                out.append((float(u_[part[0]]), float(u_[part[-1]]), float(z_[part].max()), q.what, q.free))
    return sorted(out)


def supports(site: Site, busy=()) -> np.ndarray:
    """Where a bridge rests: its two ends and the piers between, as even as what is under it allows. ``busy``: [(from, to)] where none may stand. The widest opening
    that comes out is ``site.bay``: its beams are as high as that asks for, not as the wished distance (task 0904i)."""
    if hasattr(site.make, "supports"):
        out = np.asarray(site.make.supports(site), float)
        site.bay = float(np.diff(out).max())
        return out
    most = site.kind.span_range[1] or site.length
    own = 1.6
    rows = [(a - own, b + own) for a, b, *_ in busy]
    best = None
    for more in range(4):                                  # an opening came out too wide for the kind: more piers
        n = max(1, int(round(site.length / site.span)), int(math.ceil(site.length / most - 1e-6))) + more
        u = np.linspace(0.0, site.length, n + 1)
        least = 0.25 * min(site.span, site.length / n)
        keep = [0.0]
        for v in u[1:-1]:
            for _k in range(6):
                hit = next(((a, b) for a, b in rows if a < v < b), None)
                if hit is None:
                    break
                v = hit[0] - 1e-3 if v - hit[0] <= hit[1] - v else hit[1] + 1e-3
            free = not any(a < v < b for a, b in rows)
            if free and v - keep[-1] > least and site.length - v > least:
                keep.append(float(v))
        got = np.array([*keep, site.length])
        if best is None or np.diff(got).max() < np.diff(best).max() - 0.5:
            best = got
        if np.diff(best).max() <= most * 1.02:
            break
    site.bay = float(np.diff(best).max())
    return best


def soffit(site: Site, u, at) -> np.ndarray:
    """How far its lowest edge lies under the rails' tops at ``u`` (an arch: far more at its feet)."""
    u = np.asarray(u, float)
    f = getattr(site.make, "soffit", None)
    return f(site, u, at) if f is not None else np.full(u.shape, site.under())


def upright(kind: str) -> bool:
    """A bridge that ends in walls down to the ground, not on the dam's slope."""
    k = WK.BRIDGE.get(kind)
    return getattr(k, "STEEP", False) or getattr(k, "UPRIGHT", False)


def cannot(site: Site, busy=(), hard: bool = False) -> str:
    """Why this kind cannot stand here, in a sentence ("" = it can). ``hard``: only what no such bridge can carry, which is refused."""
    k = site.kind
    if k.group != "bridge":
        return ""
    if k.most and site.length > k.most + 0.5:
        return f"{k.name}: {k.most:.0f} m is the most one can be long, this is {site.length:.0f} m"
    at = supports(site, busy)
    most = k.span_range[1]
    if most and k.span_words == "Between piers" and site.bay > 1.05 * most:
        return f"{k.name}: it carries {most:.0f} m from pier to pier, and here {site.bay:.0f} m have to stay free. Take a lattice bridge or an arch, or make it shorter"
    if hasattr(site.make, "soffit") and not hard:          # an arch: what passes under it must fit between its feet
        for a, b, _z, what, _free in busy:
            u = np.linspace(a, b, 9)
            if what != "water" and (soffit(site, u, at) > BLOCKED).any():
                return f"{k.name}: the {what} runs into its piers. Make it longer, or its arches wider"
    return ""


BLOCKED = 50.0                   # ``soffit``: m that mean "solid down to the ground"


def headroom(site: Site, things) -> tuple:
    """(how many metres higher the track must lie to pass over what is under it, over what, at which u) – (0, "", 0) when it does."""
    best = (0.0, "", 0.0)
    rows = crossed(site, things)
    if not rows or site.kind.id == "culvert":
        return best
    at = supports(site, rows)
    for a, b, z, what, free in rows:
        u = np.array([a, 0.5 * (a + b), b]) if what != "water" else np.array([0.5 * (a + b)])
        under = soffit(site, u, at)
        under = np.where(under > BLOCKED, site.under(), under)                     # (a pier stands there: ``cannot`` says so)
        need = float((z + free + under - site.height(u)).max())
        if need > best[0]:
            best = (need, what, 0.5 * (a + b))
    return best


# --------------------------------------------------------------------------------------------------------------------
# a new one

BRIDGE_HIGH = 3.0                # m of dam from which a bridge stands in its place
MOST = {"bridge": 250.0, "tunnel": 1500.0, "bank": 200.0}
USUAL = {"bridge": 30.0, "tunnel": 60.0, "bank": 50.0, "hall": 25.0, "port": 80.0}
LONG = {"truss": 60.0, "warren": 60.0, "bow": 72.0, "steel_arch": 110.0, "concrete_arch": 70.0, "viaduct": 98.0, "stayed": 220.0, "lift": 80.0, "swing": 54.0, "culvert": 3.8,
        "half_through": 24.0}            # m a bridge is long where nothing asks for a length


def extent(w: N.Worked, kind: str, tid: str, m: float, ground=None, busy=None) -> tuple:
    """(from, to) metres of the track for a new work at a click: where the ground asks for it, else its usual length round the click. ``ground(x, y)``:
    heights without the tracks; ``busy(x, y)``: where water, a road or another track lies."""
    from . import rail_bed as RB
    t, k = w.tracks[tid], WK.KINDS[kind]
    round_ = t.closed
    if t.length < k.least and not round_:
        raise RailError(f"The track is too short for this: {t.length:.0f} m, {k.least:.0f} m is the least")
    s = np.arange(math.floor(m) - 1500.0, math.floor(m) + 1501.0, 1.0)
    s = s[(np.abs(s - m) < 0.5 * t.length)] if round_ else s[(s >= 0.0) & (s <= t.length)]
    q = np.mod(s, t.length) if round_ else s
    p, _d, _k = t.line.at(q)
    z, f = level(t, q), RB.section(t).down
    if kind == "culvert":                                  # (it is as wide as the brook, not as the dam is long)
        a, b = m - 0.5 * LONG[kind], m + 0.5 * LONG[kind]
        return _inside(t, a, b)
    want = np.zeros(len(s), bool)
    join = 12.0
    if ground is not None:
        g = np.asarray(ground(p[:, 0], p[:, 1]), float)
        if k.group == "bridge":
            want = z - f - g > BRIDGE_HIGH
            if busy is not None:
                i = np.nonzero(np.asarray(busy(p[:, 0], p[:, 1]), bool))[0]
                parts = np.split(i, np.nonzero(np.diff(s[i]) > 15.0)[0] + 1) if len(i) else []
                near = [r for r in parts if s[r[0]] - 20.0 <= m <= s[r[-1]] + 20.0]
                if near:                                   # over what lies there, with room for the slopes at both ends
                    r = min(near, key=lambda r: abs(0.5 * (s[r[0]] + s[r[-1]]) - m))
                    pad = [2.0 + SLOPE * max(float(z[j] - f - g[j]) - 1.2, 0.0) if not hasattr(WK.BRIDGE[k.id], "UPRIGHT") else 4.0 for j in (r[0], r[-1])]
                    a, b = float(s[r[0]]) - pad[0], float(s[r[-1]]) + pad[1]
                    more = 0.5 * max(k.least - (b - a), 0.0)
                    return _inside(t, a - more, b + more)
        elif k.group == "tunnel":
            c = z + Site(w, N.Work("?", kind, tid, max(0.0, m - 1.0), m + 1.0)).crown
            want = g > c + 0.4 + COVER
            join = 20.0
        elif k.group == "bank":
            want = np.abs(z - f - g) > 1.2
            join = 8.0
    i = np.nonzero(want)[0]
    if len(i):
        parts = np.split(i, np.nonzero(np.diff(s[i]) > join)[0] + 1)
        near = min(parts, key=lambda r: max(s[r[0]] - m, m - s[r[-1]], 0.0))
        far = max(s[near[0]] - m, m - s[near[-1]], 0.0)
        a, b = float(s[near[0]]), float(s[near[-1]])
        if far <= (150.0 if k.group == "tunnel" else 10.0) and b - a >= k.least:
            most = MOST[k.group]
            if b - a > most:                               # (one click makes no work of a kilometre: its ends are dragged on)
                a = min(max(m - 0.5 * most, a), b - most)
                b = a + most
            return _inside(t, a, b)
    if k.group == "tunnel":
        near = np.abs(s - m) <= 150.0
        over = float((g - z)[near].max()) if ground is not None and near.any() else 0.0
        need = float((c - z).max()) + 0.4 + COVER if ground is not None else 8.0
        raise RailError(f"A tunnel needs a hill of {need:.0f} m over the rails. The most near here is {max(over, 0.0):.0f} m: raise a hill over the track, or lay the track lower")
    half = 0.5 * max(k.least, LONG.get(k.id, USUAL[k.group]))
    a, b = m - half, m + half
    if not round_:
        a, b = (0.0, min(2 * half, t.length)) if a < 0.0 else (max(0.0, t.length - 2 * half), t.length) if b > t.length else (a, b)
    return _inside(t, a, b)


def _inside(t, a, b) -> tuple:
    if not t.closed:
        a, b = max(a, 0.0), min(b, t.length)
    elif a < 0.0:
        a, b = a + t.length, b + t.length
    return round(a, 2), round(min(b, a + t.length) if t.closed else b, 2)


def standing(w: N.Worked, tid: str, but: str = "") -> list:
    """[(work, from, to)] the bridges and tunnels the track ``tid`` runs over or through, its own and those of the tracks beside it."""
    return [(s.work, a, b) for s in sites(w) if s.opens and s.id != but for i, a, b, _y in s.lanes if i == tid]


def clear(w: N.Worked, work: N.Work) -> None:
    """Refuses, in words, a bridge or tunnel where another one of them stands."""
    if work.kind not in WK.OPEN:
        return
    for i, a, b, _y in Site(w, work).lanes:
        for k, c, d in standing(w, i, work.id):
            if c < b - 0.3 and d > a + 0.3:
                raise RailError(f"{k.name or 'Another one'} stands there already")


def carry(old: N.Worked, net: N.Net) -> N.Net:
    """The works after their tracks changed shape: each stays where it stood in the world. One whose track now ends before it goes along with
    what is left of it; one that no track passes any more is taken away."""
    if not net.works:
        return net
    now = N.work(net)
    works = []
    for k in net.works:
        was, new = old.tracks.get(k.on), now.tracks.get(k.on)
        if was is not None and new is not None and was.track == new.track and was.length == new.length and np.array_equal(was.line.at(np.array([k.a, k.b]))[0], new.line.at(np.array([k.a, k.b]))[0]):
            works.append(k)
            continue
        if was is None:
            works.append(k)
            continue
        ends = was.line.at(np.mod([k.a, 0.5 * (k.a + k.b), k.b], was.length) if was.closed else np.clip([k.a, 0.5 * (k.a + k.b), k.b], 0.0, was.length))[0]
        best = None
        for i, t in now.tracks.items():
            if "/" in i:
                continue
            m, o, past = t.line.locate(ends[:, 0], ends[:, 1])
            far = abs(float(o[1])) + float(past[1])
            if past[1] <= 0.0 and far <= (30.0 if i == k.on else 3.0) and (best is None or far + (i != k.on) < best[0]):
                a, b = float(m[0]), float(m[2])
                if t.closed and b <= a:
                    b += t.length
                best = (far + (i != k.on), i, min(a, b), max(a, b))
        if best is None or best[3] - best[2] < 1.0:
            continue
        works.append(N.replace(k, on=best[1], a=round(best[2], 2), b=round(best[3], 2)))
        rest_ = _other_half(now, k, best, ends)            # task 0904i: the track was cut in two on it: the other half keeps its part of the bridge
        if rest_ is not None:
            i = now.net.free_id("w")
            while any(q.id == i for q in works):
                i += "b"
            works.append(N.replace(k, id=i, name="", on=rest_[0], a=rest_[1], b=rest_[2]))
    return N.replace(net, works=tuple(works))


def _other_half(now: N.Worked, k: N.Work, best, ends):
    """(track, from, to) of a work's stretch that lies on another track than most of it does since its own was cut; None when there is none."""
    if (best[3] - best[2]) > abs(k.b - k.a) - 1.0:
        return None
    for i, t in now.tracks.items():
        if "/" in i or i == best[1]:
            continue
        m, o, past = t.line.locate(ends[:, 0], ends[:, 1])
        on = (past <= 0.0) & (np.abs(o) < 0.05)
        if on[0] == on[2]:
            continue
        end = float(m[0] if on[0] else m[2])
        cut = 0.0 if end < 0.5 * t.length else t.length
        if abs(end - cut) > 1.0 and abs(end - cut) < abs(k.b - k.a):
            return i, round(min(end, cut), 2), round(max(end, cut), 2)
    return None


def problems(w: N.Worked, site: Site, ground=None, things=()) -> list:
    """What is odd about a work, in plain words (it is drawn all the same)."""
    out = []
    if site.length < site.kind.least - 0.05:
        out.append(f"Only {site.length:.0f} m long: {site.kind.least:.0f} m is the least that looks right")
    if site.kind.group == "bridge":
        if site.stones:
            out.append(site.stones)
        why = cannot(site, crossed(site, things))
        if why:
            out.append(why)
        need, what, u = headroom(site, things)
        if need > 0.05:
            out.append(f"{need:.1f} m too low over the {what} at {site.a + u:.0f} m")
        if site.kind.posts == "roof" and site.length > 2.0:
            k = np.abs(site.track.line.at(site.m(site.u))[2]).max()
            if k > 1.0 / 400.0:
                out.append("A lattice bridge is straight: in this bend the train touches its sides")
    if site.kind.id == "tunnel" and ground is None:
        out.append("A tunnel needs ground over it: make a terrain first")
    return out
