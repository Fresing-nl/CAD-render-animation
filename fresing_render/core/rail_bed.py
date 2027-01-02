"""The bed of railway tracks in the terrain (task 0904a; note ``tasks/0904/RAIL-API.md``). No Blender.

``put(terrain, net)`` lays every track of a net into the ground as ONE stamp ("rails"): per track the ballast's shape on a
level strip (the formation), from its edges a dam down or a cutting up to the user's ground, gravel painted, plants kept
off. The ground under it is never changed: take the stamp away and it is as it was. Tracks side by side share their
ballast; where one passes high over another its dam stops at both sides (a bridge is 0904f's); ``open`` = stretches with
no ground of their own that the caller names (a bridge, a tunnel).

How far each stretch's banks reach is worked out from the ground (``on_ground``), so ``areas`` stay small boxes along the
line. The numbers are the same on every computer.
"""

from __future__ import annotations

import math
import weakref
from dataclasses import dataclass

import numpy as np

from . import rail_line as L
from . import rail_net as N
from . import rail_works as RW
from . import terrain as T

AREA_LEN = 24.0             # m of track per box
REACH_MAX = 40.0            # m a bank goes past the formation at most; its last metres run into the ground
REACH_STEP = 1.0            # m between the places looked at across the track
FADE = 3.0                  # m
EDGE = 6.0                  # m of ground a bank must have met before it ends (more than its last metres)
PATH = 0.6                  # m of level strip beyond the ballast's foot
BALLAST_LOW = 0.03          # m the ballast lies under the sleepers' tops
BALLAST_SLOPE = 1.5         # metres across per metre down
PAD = 0.01                  # m between rail and sleeper
SLAB_HALF, SLAB_HIGH = 1.55, 0.30          # m: half a slab's width, how high it stands
STREET_HALF = 1.30          # m beside the middle that lies level with the rails
STREET_LOW = 0.018          # m the ground lies under the rails' tops: the paving (rail_track) stands on it, also a panel that sank
STREET_DUG = 0.95           # m beside the middle that ``sink`` lowers under a paved track (its paving is wider: rail_track.PAVED)
CLEAR = 0.5                 # m beyond the formation where nothing grows
SAME = 0.30                 # m: tracks nearer in height than this share their ballast
SOFT = 0.4                  # m of soft edge of the gravel


@dataclass(frozen=True)
class Section:
    """A track's bed across, in metres from its middle and down from the middle between its rails' tops."""
    crown: float            # half the ballast's (slab's, paving's) level top
    top: float              # how far down that is
    foot: float             # where its side reaches the formation
    down: float             # how far down the formation lies
    half: float             # half the formation


def section(track: N.Laid) -> Section:
    r, s, t = track.rail, track.sleeper, track.type
    if t.bed == "street":
        return Section(STREET_HALF, STREET_LOW, STREET_HALF, STREET_LOW, STREET_HALF + 0.5)
    if t.bed == "slab" or not s.long:
        top = r.height + PAD
        return Section(SLAB_HALF, top, SLAB_HALF + 0.1, top + SLAB_HIGH, SLAB_HALF + 0.1 + PATH)
    crown = 0.5 * s.long + t.shoulder
    top, down = r.height + PAD + BALLAST_LOW, r.height + PAD + s.high + t.ballast
    foot = crown + BALLAST_SLOPE * (down - top)
    return Section(crown, top, foot, down, foot + PATH)


@dataclass(frozen=True)
class Table:
    """A turntable or a traverser: the bridge's middle at its first track (``z`` = its rails' tops), the way that track runs, the
    bridge's length and where it stands for every track (radians, or metres to the left)."""
    id: str
    kind: str
    x: float
    y: float
    z: float
    h: float
    long: float
    where: tuple

    WALL = 0.06             # m from the bridge's end to the pit's wall
    RIM = 1.0               # m of coping round it
    DEEP = {"table": 1.62, "traverser": 0.86}
    BESIDE = 3.4            # m a traverser's pit goes on beside its outermost tracks
    LEVEL = 2.5             # m of level ground round the rim

    def out(self, X, Y):
        """m outside the pit's wall (below 0 inside)."""
        dx, dy = X - self.x, Y - self.y
        if self.kind == "table":
            return np.hypot(dx, dy) - 0.5 * self.long - self.WALL
        c, s = math.cos(self.h), math.sin(self.h)
        u, v = np.abs(dx * c + dy * s) - 0.5 * self.long - self.WALL, dy * c - dx * s
        lo, hi = min(self.where) - self.BESIDE, max(self.where) + self.BESIDE
        v = np.maximum(lo - v, v - hi)
        return np.where((u > 0) & (v > 0), np.hypot(u, v), np.maximum(u, v))

    def box(self, more: float) -> tuple:
        if self.kind == "table":
            q = 0.5 * self.long + more
            return self.x - q, self.y - q, self.x + q, self.y + q
        c, s, e = math.cos(self.h), math.sin(self.h), 0.5 * self.long + more
        p = [(self.x + u * c - v * s, self.y + u * s + v * c) for u in (-e, e)
             for v in (min(self.where) - self.BESIDE - more, max(self.where) + self.BESIDE + more)]
        return min(q[0] for q in p), min(q[1] for q in p), max(q[0] for q in p), max(q[1] for q in p)


def tables(w: N.Worked) -> list:
    out = []
    for i, n in w.nodes.items():
        if n.shape not in ("table", "traverser") or not n.ports:
            continue
        ways = [w.tracks[f"{i}/{k}"] for k in range(len(n.ports))]
        mids = np.array([t.at(np.array([0.5 * t.length])).mid[0] for t in ways])
        h = float(ways[0].line.start[2])
        if n.shape == "table":
            x, y = n.at[:2]
            where = tuple(float(L.wrap(t.line.start[2] - h)) for t in ways)
        else:
            x, y = mids[0, :2]
            where = tuple(float((q[1] - y) * math.cos(h) - (q[0] - x) * math.sin(h)) for q in mids)
        out.append(Table(i, "table" if n.shape == "table" else "traverser", float(x), float(y), float(mids[:, 2].mean()), h, float(n.row.long), where))
    return out


class _Bed:
    """One track as the stamp uses it: its section, boxes, their reach, the stretches without ground."""

    def __init__(self, track: N.Laid, gaps, wide=()):
        self.track, self.id = track, track.id
        self.wide = tuple(wide)                            # task 0904f2: ((from, to, side, m beside the middle), …) level ground for a platform
        self.sec = section(track)
        self.gaps = tuple(gaps)
        self.sites = ()                                    # task 0904g: bridges, tunnels, walls … that lie on this track
        n = max(1, math.ceil(track.length / AREA_LEN))
        self.cuts = np.linspace(0.0, track.length, n + 1)
        self.reach = np.full(n, 6.0)
        m = np.unique(np.concatenate([self.cuts, np.linspace(0.0, track.length, max(2, math.ceil(track.length / 6.0) + 1))]))
        p = track.line.at(m)[0]
        a = np.searchsorted(m, self.cuts)
        # (between two of those places, 6 m apart, a bend bulges less than 0.3 m)
        self.plain = np.array([[*p[i:j + 1].min(0), *p[i:j + 1].max(0)] for i, j in zip(a, a[1:])]) + \
            np.array([-0.3, -0.3, 0.3, 0.3])

    @property
    def most(self) -> float:
        """The widest half of its formation."""
        return max([self.sec.half, *(q[3] for q in self.wide)])

    def half(self, m, o):
        """Half the formation at places ``m`` along, ``o`` beside: wider under a platform, over 4 m of track into the usual."""
        h = self.sec.half
        if not self.wide:
            return h
        m, o = np.asarray(m, float), np.asarray(o, float)
        out = np.full(np.broadcast_shapes(m.shape, o.shape), h)
        for a, b, side, far in self.wide:
            u = np.where(np.isfinite(m), m, -1e9)
            if self.track.closed:
                u = a - 5.0 + np.mod(u - a + 5.0, self.track.length)
            on = np.clip(np.minimum(u - a, b - u) / 4.0 + 1.0, 0.0, 1.0) * (o * side > 0.0)
            out = np.maximum(out, h + max(far - h, 0.0) * on)
        return out

    def boxes(self):
        r = (self.most + self.reach + 1.0)[:, None]
        return self.plain + r * np.array([[-1.0, -1.0, 1.0, 1.0]])

    def key(self) -> tuple:
        t = self.track
        return (t.type.id, t.gauge, self.gaps, self.wide, *(s.key() for s in self.sites), *(a.tobytes() for a in (
            t.line.x, t.line.y, t.line.h, t.line.s, t.line.k0, t.line.k1, *t.rise, *t.cant_at)))

    def level(self, m) -> tuple:
        """(height of the middle between the rails' tops, how much it falls per metre to the right) at metres ``m``."""
        z, _g = self.track.height(m)
        c = self.track.cant(m) * 0.001
        return z + 0.5 * np.abs(c), c / self.track.apart

    def off_gap(self, m):
        """How far inside a stretch without ground the metres lie (0 = on ground)."""
        out = np.zeros(np.shape(m))
        for a, b in self.gaps:
            if self.track.closed:                          # (it may lie over the ring's beginning)
                u = np.mod(m - a, self.track.length)
                out = np.maximum(out, np.minimum(u, b - a - u) if b - a < self.track.length else math.inf)
                continue
            a = -math.inf if a <= 0.0 else a
            b = math.inf if b >= self.track.length else b
            out = np.maximum(out, np.minimum(m - a, b - m))
        return out


@T.stamp_kind("rails")
@dataclass
class Rails(T.Stamp):
    """Every field is a saved setting. ``net``: the net's text (``rail_net.to_text``) – the one place it is kept.
    ``open``: ((track, from metre, to metre), …) without ground of their own. ``wide``: ((track, from, to, side, metres beside its middle), …)
    where the level ground reaches further: under a platform (task 0904f2 puts it there). ``sink``: how much lower the ballast is made
    (m) where a finer mesh lies on it."""
    net: str = ""
    open: tuple = ()
    sink: float = 0.0
    fill: float = 1.5                # banks: metres across per metre up
    cut: float = 1.5
    slot: int = 1                    # gravel
    slab_slot: int = 4               # concrete
    wide: tuple = ()
    id: str = "rails"
    order = 36                       # after the roads and their junctions, before bumps, yards, water and the pad
    keep_near = True
    ROUND = 14.0                     # m round a turntable's pit that may change

    def __post_init__(self):
        self._text, self._worked, self._beds, self._tables, self._ground = None, None, [], [], None
        self._last = None

    # ---- worked out ----------------------------------------------------------------------------------------------------
    def worked(self) -> N.Worked:
        self._ready()
        return self._worked

    def _ready(self, worked=None):
        key = (self.net, self.open, self.wide)
        if self._text == key:
            return
        w = worked if worked is not None else N.work(N.from_text(self.net) if self.net else N.Net(""))
        self._tidy()
        gaps = {}
        for tid, a, b in self.open:
            gaps.setdefault(tid, []).append((float(min(a, b)), float(max(a, b))))
        sites = [s for s in RW.sites(w) if s.shapes]
        spans = RW.gaps(w)
        for tid, a, b in (*_passes(w), *spans):
            gaps.setdefault(tid, []).append((a, b))
        for i, t in w.tracks.items():                       # task 0904c: on a floor
            if t.track.floor:
                gaps[i] = [(-1.0, t.length + 1.0)]
        self._beds = [_Bed(t, sorted(gaps.get(i, ())), sorted(q[1:] for q in self.wide if q[0] == i)) for i, t in w.tracks.items() if "/" not in i]
        self._tables = tables(w)
        for b in self._beds:
            b.sites = tuple(s for s in sites if s.track.id == b.id)
        self._worked, self._text = w, key
        t = self._ground() if self._ground else None
        if t is not None:
            for b in self._beds:
                self._measure(t, b)

    def _measure(self, t, bed, only=None) -> bool:
        """How far the banks go to meet the ground, per box. -> whether any changed."""
        tr, sec, t0 = bed.track, bed.sec, t
        k = np.arange(len(bed.reach)) if only is None else np.asarray(only)
        m = (bed.cuts[k][:, None] + (bed.cuts[k + 1] - bed.cuts[k])[:, None] * np.linspace(0.0, 1.0, 5)).ravel()
        p, d, _k = tr.line.at(m)
        z = bed.level(m)[0] - sec.down
        o = np.arange(0.0, REACH_MAX + 0.5 * REACH_STEP, REACH_STEP)
        far = np.zeros(len(m))
        for side in (1.0, -1.0):
            q = side * (np.reshape(bed.half(m, np.full(len(m), side)), (-1, 1)) + o)
            x, y = p[:, 0, None] - q * d[:, 1, None], p[:, 1, None] + q * d[:, 0, None]
            h = t._bilinear(t.base, x, y)
            far = np.maximum(far, self._meets(h, z[:, None], o))
        far = far.reshape(len(k), 5).max(1)
        for i, m, d in ((0, 0.0, -1.0), (len(bed.reach) - 1, tr.length, 1.0)):
            q = np.nonzero(k == i)[0]
            if not len(q) or tr.closed or (bed.gaps and bed.off_gap(np.array(m)) > 0.0):
                continue
            p, t, _k = tr.line.at(m)                       # a track's end: ahead of it too, from its middle and both corners
            t, z = d * t, float(bed.level(m)[0]) - sec.down
            for side in (-1.0, 0.0, 1.0):
                for turn in (0.0,) if not side else (0.0, 0.4, 0.8, 1.2):
                    sn, cs = L.sc(side * turn)
                    x = p[0] - side * sec.half * t[1] + o * (cs * t[0] - sn * t[1])
                    y = p[1] + side * sec.half * t[0] + o * (cs * t[1] + sn * t[0])
                    h = t0._bilinear(t0.base, x, y)
                    far[q] = max(far[q][0], self._meets(h[None], z, o)[0])
        self._last = None
        r = np.minimum(far + FADE + 1.0, REACH_MAX)
        for s in bed.sites:                                # (a portal, a ditch beyond the foot)
            a, b = s.a - 2.0, s.b + 2.0
            on = [(bed.cuts[j] <= b + u) & (bed.cuts[j + 1] >= a + u) for j in (k,) for u in ((0.0, -tr.length) if tr.closed else (0.0,))]
            r = np.where(np.any(on, 0), np.clip(np.maximum(r, s.wide - sec.half) + 4.0, 0.0, REACH_MAX), r)
        other = bool((r != bed.reach[k]).any())
        bed.reach[k] = r
        return other

    def _meets(self, h, z, o):
        """Per row of ground heights ``h`` at ``o`` metres from the formation (at ``z``): where a bank meets the ground
        and has it for ``EDGE`` metres more (a ground that drops or rises just behind is still the bank's)."""
        off = (h > z + o / self.cut) | (h < z - o / self.fill)
        bad = off.copy()
        for w in range(1, int(EDGE / REACH_STEP) + 1):
            bad[:, :-w] |= off[:, w:]
        return np.where(bad.all(1), REACH_MAX, o[(~bad).argmax(1)])

    def on_ground(self, t) -> None:
        self._ground = weakref.ref(t)
        self._ready()
        for b in self._beds:
            self._measure(t, b)

    def _tidy(self):
        if not isinstance(self.open, (tuple, list)) or not all(
                isinstance(v, (tuple, list)) and len(v) == 3 and isinstance(v[0], str) for v in self.open):
            raise T.TerrainError("An open stretch needs a track, and the metres from and to")
        self.open = tuple((a, T._number(b, "An open stretch"), T._number(c, "An open stretch")) for a, b, c in self.open)
        try:
            self.wide = tuple((str(q[0]), *(T._number(v, "The ground under a platform") for v in q[1:5])) for q in self.wide)
        except (TypeError, IndexError):
            raise T.TerrainError("The ground under a platform needs a track, metres from and to, a side and a width") from None

    def check(self):
        self._tidy()
        for name in ("sink", "fill", "cut"):
            setattr(self, name, T._number(getattr(self, name), "The track bed's settings"))
        if not 0.0 <= self.sink <= 0.5 or not 0.2 <= self.fill <= 10.0 or not 0.2 <= self.cut <= 10.0:
            raise T.TerrainError("A track bed's banks have a slope of 0.2 to 10 metres across per metre up")
        for s in (self.slot, self.slab_slot):
            if isinstance(s, bool) or not (isinstance(s, int) and -1 <= s < T.SLOTS):
                raise T.TerrainError(f"A track bed's ground slots are 0 to {T.SLOTS - 1}, or -1 for no paint")
        if not isinstance(self.net, str):
            raise T.TerrainError("The tracks of a terrain are one text")
        try:
            self._ready()
        except L.RailError as e:
            raise T.TerrainError(str(e)) from None

    # ---- the stamp -----------------------------------------------------------------------------------------------------
    def bounds(self):
        self._ready()
        if not self._beds:
            return (0.0, 0.0, 0.0, 0.0)
        b = np.concatenate([b.boxes() for b in self._beds] + [np.array([q.box(self.ROUND)]) for q in self._tables])
        return (float(b[:, 0].min()), float(b[:, 1].min()), float(b[:, 2].max()), float(b[:, 3].max()))

    def areas(self):
        self._ready()
        return [tuple(map(float, r)) for b in self._beds for r in b.boxes()] + [q.box(self.ROUND) for q in self._tables]

    def _near(self, X, Y, more: float = 0.0):
        """The tracks whose boxes (made ``more`` wider) hold some of the points: (bed, metre, beside, past the end, how
        far the banks reach there)."""
        self._ready()
        if self._last is not None and self._last[0] is X and self._last[1] is Y and self._last[2] == (more, self._text):
            return self._last[3]                             # (``paint`` asks for the points ``shape`` just had)
        out = list(self._find(X, Y, more))
        self._last = (X, Y, (more, self._text), out)
        return out

    def _find(self, X, Y, more):
        if not X.size:
            return
        x0, y0, x1, y1 = float(X.min()) - more, float(Y.min()) - more, float(X.max()) + more, float(Y.max()) + more
        for b in self._beds:
            r = b.boxes()
            k = (r[:, 0] <= x1) & (r[:, 2] >= x0) & (r[:, 1] <= y1) & (r[:, 3] >= y0)
            if not k.any():
                continue
            m, o, past = b.track.line.locate(X, Y, far=b.most + float(b.reach[k].max()) + 1.0 + more)
            i = np.clip(np.searchsorted(b.cuts, m, "right") - 1, 0, len(b.reach) - 1)
            yield b, m, o, past, b.reach[i]

    def shape(self, X, Y, H):
        X, Y, H = np.asarray(X, float), np.asarray(Y, float), np.asarray(H, float)
        lo, hi = np.full(X.shape, -np.inf), np.full(X.shape, np.inf)
        best, surf, high = np.full(X.shape, np.inf), np.zeros(X.shape), np.zeros(X.shape)
        found = []
        near = self._near(X, Y)
        for b, m, o, past, reach in near:
            s = b.sec
            z, fall = b.level(m)
            gap = b.off_gap(m) if b.gaps else 0.0
            d = np.maximum(np.abs(o) - b.half(m, o), 0.0)
            end = np.maximum(past, gap)
            out = np.where(np.isfinite(end), np.sqrt(d * d + end * end), np.inf)
            f = z - s.down
            fade = T.smoothstep(reach, reach - FADE, out)           # the last metres run into the ground
            on = fade > 0.0
            q = np.where(on, out, 0.0)
            low, up = f - q / self.fill, f + q / self.cut
            lo = np.where(on, np.maximum(lo, np.where(low < H, low, H + (low - H) * fade)), lo)
            hi = np.where(on, np.minimum(hi, np.where(up > H, up, H + (up - H) * fade)), hi)
            inside = out <= 0.0
            if inside.any():
                a = np.minimum(np.abs(o), 1e6)               # (far off it is infinite)
                c = z + np.clip(o, -s.crown, s.crown) * fall - s.top - self.sink * ((s.down > s.top) | (a <= STREET_DUG))
                side = c - (a - s.crown) * ((s.down - s.top) / max(s.foot - s.crown, 1e-9))
                top = np.where(a <= s.crown, c, np.maximum(side, f))
                found.append((inside, a, top, z, s.down <= s.top))
                closer = inside & (a < best)
                best, surf, high = np.where(closer, a, best), np.where(closer, top, surf), np.where(closer, z, high)
        dug = np.full(X.shape, np.inf)
        for q in self._tables:                               # level ground round its rim, banks from there; the pit itself
            d = q.out(X, Y)
            on = d < self.ROUND - 0.5
            fade = T.smoothstep(self.ROUND - 0.5, self.ROUND - 0.5 - FADE, d)
            g = np.maximum(d - q.LEVEL, 0.0)
            low, up = q.z - 0.22 - g / self.fill, q.z - 0.22 + g / self.cut
            lo = np.where(on, np.maximum(lo, np.where(low < H, low, H + (low - H) * fade)), lo)
            hi = np.where(on, np.minimum(hi, np.where(up > H, up, H + (up - H) * fade)), hi)
            dug = np.where(d < 0.42 * q.RIM, np.minimum(dug, q.z - q.DEEP[q.kind] - 0.08), dug)
        if not np.isfinite(lo).any() and not np.isfinite(hi).any() and not found:
            return H if not any(b.sites for b, *_ in near) else self._works(near, H, H, np.zeros(X.shape, bool))
        for inside, _a, top, z, _p in found:                          # beside it at the same height: one ballast
            surf = np.where(inside & (np.abs(z - high) <= SAME), np.maximum(surf, top), surf)
        for inside, a, top, z, paved in found:                        # … but under any paved track it stays dug: its grooves
            if paved:
                surf = np.where(inside & (a <= STREET_DUG) & (np.abs(z - high) <= SAME), np.minimum(surf, top), surf)
        out = np.minimum(np.where(np.isfinite(best), surf, np.minimum(np.maximum(H, lo), hi)), dug)
        return self._works(near, H, out, np.isfinite(best))

    def _works(self, near, H, out, taken):
        """Task 0904g: the ground of the bridges, tunnels, walls … on it."""
        for b, m, o, past, reach in near:
            for s in b.sites:
                out = s.ground(m, o, past, reach, H, out, taken, self.fill, self.cut)
        return out

    def paint(self, X, Y, W):
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        give = {}
        for b, m, o, past, _r in self._near(X, Y):
            slot = {"street": -1, "slab": self.slab_slot}.get(b.track.type.bed, self.slot)
            if slot < 0:
                continue
            end = np.maximum(past, b.off_gap(m)) if b.gaps else past
            a = T.smoothstep(b.sec.half + SOFT, b.sec.half - 0.5 * SOFT, np.abs(o)) * T.smoothstep(SOFT, 0.0, end)
            give[slot] = np.maximum(give[slot], a) if slot in give else a
        if not any(a.any() for a in give.values()):
            return None
        for slot in sorted(give):
            W = T._give(W, slot, give[slot])
        return W

    def keep(self, X, Y, reach: float = 0.0):
        X, Y = np.broadcast_arrays(np.asarray(X, float), np.asarray(Y, float))
        out = np.ones(X.shape)
        for b, m, o, past, _r in self._near(X, Y, reach):
            d = np.maximum(np.abs(o) - b.half(m, o), 0.0)
            end = np.maximum(past, b.off_gap(m)) if b.gaps else past
            far = np.sqrt(np.where(np.isfinite(end), d * d + end * end, 1e12))
            out = np.minimum(out, T.smoothstep(CLEAR + reach, CLEAR + reach + 1.0, far))
        return out

    def base_changed(self, rect):
        t = self._ground() if self._ground else None
        if t is None:
            return None
        grown = []                                         # (also where the banks reach less far now: what lay beyond)
        for b in self._beds:
            r = b.plain + (b.most + REACH_MAX) * np.array([-1.0, -1.0, 1.0, 1.0])
            k = np.nonzero((r[:, 0] <= rect[2]) & (r[:, 2] >= rect[0]) & (r[:, 1] <= rect[3]) & (r[:, 3] >= rect[1]))[0]
            was = b.boxes()[k]
            if len(k) and self._measure(t, b, k):
                grown += [was, b.boxes()[k]]
        if not grown:
            return None
        g = np.concatenate(grown)
        return (float(g[:, 0].min()), float(g[:, 1].min()), float(g[:, 2].max()), float(g[:, 3].max()))


def _passes(w: N.Worked) -> list:
    """Where a track passes high over another: (its id, from metre, to metre) without a dam."""
    out = []
    ids = [i for i in w.tracks if "/" not in i]
    boxes = {i: w.tracks[i].line.box() for i in ids}
    for n, i in enumerate(ids):
        for j in ids[n + 1:]:
            A, B = boxes[i], boxes[j]
            if A[2] < B[0] or B[2] < A[0] or A[3] < B[1] or B[3] < A[1]:
                continue
            a, b = w.tracks[i], w.tracks[j]
            for ma, mb, turn in L.cross(a.line, b.line):
                dz = float(a.height(ma)[0]) - float(b.height(mb)[0])
                if abs(dz) < N.APART_HIGH:
                    continue
                up, m, low = (a, ma, b) if dz > 0 else (b, mb, a)
                su, sl = section(up), section(low)
                fall = max(abs(dz) - su.down + sl.down, 0.0)
                sn, cs = L.sc(turn)
                half = (sl.half + 0.5 + 1.5 * fall + su.half * abs(cs)) / max(abs(sn), 0.15)
                out.append((up.id, m - half, m + half))
    return out


def put(t: T.Terrain, net, **settings) -> Rails:
    """All tracks of ``net`` (a ``Net``, or a ``Worked`` where you have one) in the terrain; again after a change: only
    the ground of the tracks that changed is worked out again. ``settings``: the stamp's other fields."""
    w = net if isinstance(net, N.Worked) else N.work(net)
    text = N.to_text(w.net)
    old = t.stamp("rails")
    new = Rails(net=text, **{**({k: getattr(old, k) for k in old.settings() if k != "net"} if old else {}), **settings})
    new._ready(w)
    T._checked(new)
    new.on_ground(t)
    if old is None:
        return t.add_stamp(new)
    was, now = {b.id: b for b in old._beds}, {b.id: b for b in new._beds}
    same = all(getattr(old, k) == getattr(new, k) for k in old.settings() if k not in ("net", "open", "wide"))
    rects = []
    for i in {**was, **now}:
        a, b = was.get(i), now.get(i)
        if same and a is not None and b is not None and a.key() == b.key():
            continue
        rects += [tuple(map(float, r)) for q in (a, b) if q is not None for r in q.boxes()]
    if set(old._tables) != set(new._tables) or not same:
        rects += [q.box(new.ROUND) for q in {*old._tables, *new._tables}]
    t.stamps[t.stamps.index(old)] = new
    t.refresh_areas(rects)
    return new


def take_out(t: T.Terrain) -> None:
    """The ground without the tracks."""
    t.remove_stamp("rails")
