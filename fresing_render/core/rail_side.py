"""Where things stand beside a railway (task 0904f2): signals, boards, beacons, cabinets, cable troughs, platforms, fences, noise walls. No Blender.

``Side`` = the choices, all that is saved. ``Beside(worked, side)`` works them out: ``strips`` (platforms, fences, walls as they lie beside
their track), ``flats`` – handed to ``rail_wire.Overhead``, so that no post stands in a platform –, then ``place(posts, busy)`` ->
``things``. The app puts things down by what a track is for; a user moves one, takes it away or adds one, each named by ``Thing.key``.

**In this order, so that nothing stands in something else:** platforms and walls, the overhead line's posts, then signals, boards, cabinets and
the rest. A thing with no room moves a few metres along its track, else to the other side; where there is no room at all it is left out and
``problems`` says so (only what a user put there himself). Beside a track ``off`` = metres to its left; ``way`` = +1 for trains that drive to higher metres."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from . import rail_net as N
from . import rail_side_types as ST
from . import rail_works as RK
from .rail_line import RailError

CLEAR = 2.45                 # m from another track's middle to a thing's edge
LOW_CLEAR = 1.60             # m … for what stays lower than a train's steps: low signals, troughs, lids
WIDE = {"platform": 4.0, "tram": 2.6}
STAIR = 0.17, 0.29           # m a step rises and goes
TROUGH = 2.0                 # m a piece of cable trough is long
WIRED_USE = ("high_speed", "main", "side", "mountain", "metro")
SLOW_USE = ("yard", "port", "industry", "side")


@dataclass(frozen=True)
class Long:
    """Something from metre ``a`` to ``b`` of a track, ``side`` +1 left | -1 right of it. 0 = the usual one: ``wide`` (platform: from its edge to
    its back; between two tracks as wide as there is room), ``high`` (platform: over the rails; fence: over the ground; noise wall: over the
    rails), ``off`` (fence, wall: from the track's middle). ``ends``: how a platform ends, ("ramp" | "wall", …). ``without``: what a
    platform is not to have ("lamps", "shelter", "benches", "guide", "stairs", "fence", "signs")."""
    id: str
    kind: str
    on: str
    a: float
    b: float
    side: int = 1
    wide: float = 0.0
    high: float = 0.0
    off: float = 0.0
    ends: tuple = ("ramp", "wall")
    without: tuple = ()
    number: int = 0             # on a platform's sign, 0 = counted

    def __post_init__(self):
        put = lambda k, v: object.__setattr__(self, k, v)                                            # noqa: E731
        k = ST.KINDS.get(self.kind)
        if k is None or k.group == "thing":
            raise RailError(f"'{self.kind}' does not go along a track")
        for n in ("a", "b", "wide", "high", "off"):
            v = float(getattr(self, n))
            if not math.isfinite(v):
                raise RailError("A length beside a track is a number of metres")
            put(n, v)
        if self.a > self.b:
            put("a", self.b), put("b", float(self.a))
        put("side", 1 if self.side >= 0 else -1)
        put("wide", min(max(self.wide, 0.0), 30.0))
        put("high", min(max(self.high, 0.0), 8.0))
        put("off", min(max(self.off, 0.0), 60.0))
        put("ends", tuple(e if e in ("ramp", "wall") else "wall" for e in (*self.ends, "wall", "wall")[:2]))
        put("without", tuple(str(v) for v in self.without))


@dataclass(frozen=True)
class Side:
    """The choices (saved). ``by_itself``: the app puts things down by the tracks' use; ``without``: groups it leaves out (``ST.GROUPS``).
    ``longs``: platforms, fences, walls. ``gone`` (key, …), ``moved`` ((key, metre), …), ``own`` ((kind, track, metre, side, way), …).
    ``lit`` ((signal's key, ((frame, aspect), …)), …): what a signal shows from a frame on. ``km0``: the kilometre the tracks begin at."""
    by_itself: bool = True
    without: tuple = ()
    longs: tuple = ()
    gone: tuple = ()
    moved: tuple = ()
    own: tuple = ()
    lit: tuple = ()
    km0: float = 0.0

    def __post_init__(self):
        put = lambda k, v: object.__setattr__(self, k, v)                                            # noqa: E731
        put("without", tuple(str(v) for v in self.without))
        put("longs", tuple(v if isinstance(v, Long) else Long(**{k: x for k, x in dict(v).items() if k in Long.__dataclass_fields__}) for v in self.longs))
        put("gone", tuple(dict.fromkeys(str(v) for v in self.gone)))
        put("moved", tuple(sorted((str(k), float(m)) for k, m in dict(self.moved).items())))
        own = []
        for row in self.own:
            k, t, m, side, way = (*row, 1, 1)[:5]
            if k not in ST.THINGS:
                raise RailError(f"There is no '{k}' to put beside a track")
            one = (str(k), str(t), round(float(m), 2), 1 if side >= 0 else -1, 1 if way >= 0 else -1)
            if not any(q[0] == one[0] and q[1] == one[1] and abs(q[2] - one[2]) < 0.5 and q[3:] == one[3:] for q in own):
                own.append(one)                            # the same one twice is one
        put("own", tuple(own))
        lit = []
        for k, rows in self.lit:
            rows = sorted({int(round(f)): str(a) for f, a in rows}.items())
            if any(a not in ST.ASPECTS for _f, a in rows):
                raise RailError(f"A signal shows one of: {', '.join(ST.ASPECTS)}")
            keep = [r for i, r in enumerate(rows) if i == 0 or rows[i - 1][1] != r[1]]
            if keep:
                lit.append((str(k), tuple(keep)))
        put("lit", tuple(sorted(dict(lit).items())))
        if not math.isfinite(float(self.km0)):
            raise RailError("The first kilometre is a number")


def to_dict(v: Side) -> dict:
    """Only what differs from the usual."""
    def lean(x, base):
        return {k: getattr(x, k) for k in x.__dataclass_fields__ if not hasattr(base, k) or getattr(x, k) != getattr(base, k)}
    out = lean(v, Side())
    if v.longs:
        plain = Long("", "platform", "", 0.0, 0.0)
        out["longs"] = [{"id": x.id, "kind": x.kind, "on": x.on, "a": round(x.a, 3), "b": round(x.b, 3),
                         **{k: w for k, w in lean(x, plain).items() if k not in ("id", "kind", "on", "a", "b")}} for x in v.longs]
    return out


def from_dict(d: dict) -> Side:
    """Unknown names, and rows of kinds a newer app has, are left out."""
    d = {k: v for k, v in d.items() if k in Side.__dataclass_fields__}
    d["longs"] = tuple(x for x in d.get("longs", ()) if isinstance(x, dict) and x.get("kind") in ST.KINDS)
    d["own"] = tuple(x for x in d.get("own", ()) if x and x[0] in ST.THINGS)
    return Side(**d)


@dataclass
class Thing:
    kind: str
    key: str
    track: str
    m: float                    # where it stands
    auto: float                 # where the app put it (names it)
    off: float                  # m to the left of its track's middle
    way: int
    at: np.ndarray              # on the level of the rails' tops, beside the track
    ahead: np.ndarray           # level; the way a train it speaks to drives
    left: np.ndarray            # level, to the left of ``ahead``
    text: str = ""
    lit: tuple = ()             # a signal: ((frame, aspect), …)
    own: bool = False
    turn: float = 0.0
    up: np.ndarray | None = None


@dataclass
class Strip:
    """A ``Long`` as it lies: along ``m`` (every ``STEP`` m of its track) ``lo`` … ``hi`` m beside it (both > 0, on side ``sg``)."""
    long: Long
    kind: ST.Kind
    track: N.Laid
    sg: int
    m: np.ndarray
    lo: np.ndarray
    hi: np.ndarray
    type: ST.Platform | None = None
    high: float = 0.0
    other: tuple = ()           # an island: (the other track, m from its middle to the edge there)
    number: int = 0
    by_app: bool = False
    box: tuple | None = None

    STEP = 1.0

    def at(self, m, off):
        """(places on the rails' level (n, 3), ahead (n, 2), out: away from the track (n, 2)) ``off`` m beside the track's middle."""
        m = np.asarray(m, float)
        w = self.track.at(np.mod(m, self.track.length) if self.track.closed else m)
        d = w.ahead[..., :2] / np.linalg.norm(w.ahead[..., :2], axis=-1)[..., None]
        out = np.stack([-d[..., 1], d[..., 0]], -1) * self.sg
        p = w.mid.copy()
        p[..., :2] += out * np.asarray(off, float)[..., None]
        return p, d, out

    def covers(self, X, Y, more: float = 0.0):
        """Whether places lie in it (``more`` m round it)."""
        X, Y = np.asarray(X, float), np.asarray(Y, float)
        if self.box is None:
            p = np.concatenate([self.at(self.m, self.lo)[0], self.at(self.m, self.hi)[0]])
            self.box = (*(p[:, :2].min(0) - 0.5), *(p[:, :2].max(0) + 0.5))
        x0, y0, x1, y1 = self.box
        if not X.size or X.max() < x0 - more or X.min() > x1 + more or Y.max() < y0 - more or Y.min() > y1 + more:
            return np.zeros(X.shape, bool)
        m, o, past = self.track.line.locate(X, Y, far=float(self.hi.max()) + more + 1.0)
        ok = np.isfinite(o)
        m, o = np.where(ok, m, 0.0), np.where(ok, o, 1e9) * self.sg
        if self.track.closed:
            m = self.m[0] + np.mod(m - self.m[0], self.track.length)
        lo, hi = np.interp(m, self.m, self.lo), np.interp(m, self.m, self.hi)
        return ok & (past <= more) & (m >= self.m[0] - more) & (m <= self.m[-1] + more) & (o >= lo - more) & (o <= hi + more)


class _Room:
    """What stands where already."""

    def __init__(self):
        self.grid: dict = {}

    def add(self, x, y, r):
        self.grid.setdefault((int(x // 4), int(y // 4)), []).append((x, y, r))

    def free(self, x, y, r) -> bool:
        i, j = int(x // 4), int(y // 4)
        return all(math.hypot(a - x, b - y) >= r + q for u in (-1, 0, 1) for v in (-1, 0, 1) for a, b, q in self.grid.get((i + u, j + v), ()))


class Beside:
    def __init__(self, worked: N.Worked, side: Side = Side()):
        self.w, self.side = worked, side
        self.problems: list = []
        self.things: list = []
        self.lids: list = []                               # cable troughs: [(track, off, metres of the pieces' middles)]
        self.country = worked.net.country
        self.T = {i: t for i, t in worked.tracks.items() if "/" not in i}
        self.strips = [s for s in (self._strip(v) for v in self._longs()) if s is not None]
        n = 0
        for s in self.strips:
            if s.type is not None:
                s.number = s.long.number or n + 1
                n = max(n, s.number)
        self.placed = None                                 # what ``place`` was last asked with (its caller's note)
        self.flats = [(s.track, float(s.m[0]), float(s.m[-1]), s.sg, float(s.lo.min()), float(s.hi.max())) for s in self.strips if s.kind.group == "platform"]

    @property
    def flats_key(self) -> tuple:
        return tuple((t.id, *(round(v, 3) for v in q)) for t, *q in self.flats)

    # ---------------------------------------------------------------------------------------------- platforms, fences, walls

    def _say(self, kind, t, m, words):
        p = t.at(np.array([float(m)])).mid[0]
        self.problems.append(N.Problem(kind, t.id, float(m), float(p[0]), float(p[1]), 0.0, 0.0, words))

    def country_of(self, t):
        return t.track.style or self.country

    def _platform(self, t):
        country = self.country_of(t)
        p = ST.platform(country, t.use.id)
        if t.use.id in ("metro", "tram"):
            from .vehicles.city_fleet import for_line
            fleet = for_line(country, t.track, t.use.id)
            return replace(p, edge=fleet.wide / 2 + .09, high=fleet.floor if t.use.id == "metro" else min(.30, fleet.floor))
        return p

    def _longs(self) -> list:
        out = [v for v in self.side.longs if v.on in self.T]
        if self.side.by_itself and "fences" not in self.side.without:
            for i, t in self.T.items():                    # fast lines are fenced in on both sides
                if t.use.id != "high_speed" or t.length < 200.0:
                    continue
                for sg in (1, -1):
                    key = f"fence|{i}|{'left' if sg > 0 else 'right'}"
                    if key not in self.side.gone and self.beside(t, 0.5 * t.length, sg, 7.0) is None:
                        out.append(Long(key, "fence_mesh", i, 0.0, t.length, sg))
        return out

    def beside(self, t: N.Laid, m: float, sg: int, far: float = 6.5):
        """The nearest track within ``far`` m on side ``sg`` that runs along there: (it, m to its middle), None = none."""
        w = t.at(np.array([m]))
        p, d = w.mid[0, :2], w.ahead[0, :2] / np.linalg.norm(w.ahead[0, :2])
        best = None
        for i, o in self.T.items():
            if o is t:
                continue
            q, off, past = (float(v[0]) for v in o.line.locate(p[:1], p[1:], far=far + 1.0))
            if past > 0.0 or not math.isfinite(off) or abs(off) > far:
                continue
            P, D, _k = (v[0] for v in o.line.at(np.array([q])))
            b = d[0] * (P[1] - p[1]) - d[1] * (P[0] - p[0])
            if abs(D @ d) > 0.985 and b * sg > 1.0 and (best is None or b * sg < best[1]):
                best = (o, float(b * sg))
        return best

    def _strip(self, v: Long) -> Strip | None:
        t, k, sg = self.T[v.on], ST.KINDS[v.kind], v.side
        if k.id == "wall_local":
            from .rail_country import of
            k = ST.KINDS["wall_" + of(self.country_of(t)).wall]
        a, b = (v.a, min(v.b, v.a + t.length)) if t.closed else (min(max(v.a, 0.0), t.length), min(max(v.b, 0.0), t.length))
        if b - a < (10.0 if k.group == "platform" else 2.0):
            self._say("short", t, 0.5 * (a + b), f"{k.words}: too short here; it needs at least {10 if k.group == 'platform' else 2} m of track")
            return None
        n = max(3, int(math.ceil((b - a) / Strip.STEP)) + 1)
        m = np.linspace(a, b, n)
        one = np.ones(n)
        if k.group != "platform":
            off = v.off or k.off
            high = v.high or k.high
            return Strip(v, k, t, sg, m, one * (off - 0.10), one * (off + 0.10), high=high, by_app=v.id.startswith("fence|"))
        p = self._platform(t)
        K = np.abs(t.at(np.mod(m, t.length) if t.closed else m).k)
        edge = p.edge + np.minimum(36.0 * K, 0.35)         # a wagon's ends and middle swing out in a bend
        wide = v.wide or WIDE.get(t.use.id, WIDE["platform"])
        next_ = self.beside(t, 0.5 * (a + b), sg, max(16.0, (v.wide or 0.0) + 6.0))
        other = ()
        hi = edge + wide
        if next_ is not None:
            o, gap = next_
            q = self._platform(o)
            P, _d, out = Strip(v, k, t, sg, m, one, one).at(m, 0.0 * m)
            s, off, past = o.line.locate(P[:, 0], P[:, 1], far=40.0)
            Q = o.line.at(np.where(np.isfinite(off), s, 0.0))[0]
            far = ((Q - P[:, :2]) * out).sum(1)
            far = np.where(np.isfinite(off) & (past <= 0.0) & (far > 0), far, np.inf)
            back = far - q.edge - np.minimum(36.0 * np.abs(o.line.at(np.where(np.isfinite(off), s, 0.0))[2]), 0.35)
            if v.wide == 0.0 and gap < 16.0 or (hi > back - 1.0).any():        # between two tracks: as wide as there is room
                if (back - edge).min() < 2.2:
                    self._say("room", t, 0.5 * (a + b), f"No room for a platform here: the next track is {gap:.1f} m away, it needs at least {edge.max() + q.edge + 2.2:.1f} m")
                    return None
                other = (o, q.edge)
                hi = np.where(np.isfinite(back), back, edge + (back - edge)[np.isfinite(back)].min())
        return Strip(v, k, t, sg, m, edge, hi, p, v.high or p.high, other)

    # ---------------------------------------------------------------------------------------------- what stands at one place

    def place(self, posts=(), busy=None) -> list:
        """``posts`` ((x, y, m round it), …): what stands there already; ``busy(X, Y)`` -> where nothing may stand (roads, water)."""
        self.room, self.busy, self.things, self.lids = _Room(), busy, [], []
        for x, y, r in posts:
            self.room.add(float(x), float(y), float(r))
        self.cover = {}
        for s in RK.sites(self.w):
            if s.kind.group in ("bridge", "hall", "port") or s.kind.id == "tunnel":
                for i, a, b, _y in s.lanes:
                    self.cover.setdefault(i, []).append((a - 1.0, b + 1.0))
        for k, t, m, side, way in self.side.own:
            if t in self.T:
                self._own(k, self.T[t], m, side, way)
        if self.side.by_itself:
            for g, fn in (("signals", self._signals), ("boards", self._ends), ("beacons", self._beacons), ("cabinets", self._cabinets), ("boards", self._boards),
                          ("trough", self._troughs)):
                if g not in self.side.without:
                    fn()
        lit = dict(self.side.lit)
        for q in self.things:
            if q.kind in ("signal", "low_signal"):
                q.lit = lit.get(q.key, ((0, "stop" if q.kind == "low_signal" or q.text == "home" else "go"),))
        return self.things

    def _where(self, t, m, off):
        w = t.at(np.array([m]))
        d = w.ahead[0, :2] / np.linalg.norm(w.ahead[0, :2])
        n = np.array([-d[1], d[0]])
        p = w.mid[0].copy()
        p[:2] += n * off
        return p, np.array([*d, 0.0]), np.array([*n, 0.0]), w.up[0]

    def _on_work(self, t, m) -> bool:
        return any(t.within(np.array([m]), a, b)[0] for a, b in self.cover.get(t.id, ()))

    def _free(self, p, r, clear, t=None) -> bool:
        x, y = float(p[0]), float(p[1])
        if not self.room.free(x, y, r):
            return False
        X, Y = np.array([x]), np.array([y])
        for o in self.T.values():
            _s, off, past = o.line.locate(X, Y, far=clear + r + 1.0)
            if math.isfinite(off[0]) and math.hypot(off[0], past[0]) < clear + (0.0 if o is t else r):
                return False
        if any(s.covers(X, Y, r)[0] for s in self.strips):
            return False
        return self.busy is None or not bool(np.asarray(self.busy(X, Y)).any())

    def _put(self, kind, t, m, off, way, text="", auto=None, sides=None, hunt=(0, 2, -2, 4, -4, 7, -7, 11, -11), clear=CLEAR, own=False, name=None) -> Thing | None:
        """Set down at metre ``m`` or a few further, on the wished side or the other; None where there is no room."""
        k = ST.KINDS[kind]
        auto = m if auto is None else auto
        key = name or f"{kind}|{t.id}|{auto:.1f}|{'+' if way > 0 else '-'}"
        if not own and key in self.side.gone:
            return None
        to = dict(self.side.moved).get(key)
        if to is not None:
            m, hunt = to, (0,)
        wish = [off] if sides is None else sides
        spot = None
        for o in wish:
            for h in hunt:
                q = m + h * (-way if kind == "signal" else 1)
                if not t.closed and not 0.0 <= q <= t.length:
                    continue
                p, d, n, up = self._where(t, q, o)
                if not self._on_work(t, q) and self._free(p, k.round, min(clear, abs(o)), t):
                    spot = (q, o, p, d, n, up)
                    break
            if spot:
                break
        if spot is None:
            if not own and to is None:
                return None
            q = min(max(m, 0.0), t.length) if not t.closed else m              # the user put it there: it stays, with a word
            p, d, n, up = self._where(t, q, wish[0])
            spot = (q, wish[0], p, d, n, up)
            self._say("side", t, q, f"{k.words}: it stands in something else here; move it a little")
        q, o, p, d, n, up = spot
        out = Thing(kind, key, t.id, float(q), float(auto), float(o), int(way), p, d * way, n * way, text, own=own, up=up)
        self.things.append(out)
        self.room.add(p[0], p[1], k.round)
        return out

    def _own(self, kind, t, m, side, way):
        k = ST.KINDS[kind]
        text = ""
        if kind == "speed":
            text = ST.board_number(self.country_of(t), t.speed)
        elif kind == "km":
            text = self._km(m)
        off = 0.0 if kind in ("balise", "end_board") else side * k.off
        name = f"own|{kind}|{t.id}|{m:.2f}|{'left' if side > 0 else 'right'}|{'+' if way > 0 else '-'}"
        if name in self.side.gone:
            return
        self._put(kind, t, m, off, way, text, auto=m, hunt=(0,), own=True, name=name, clear=LOW_CLEAR if kind in ("low_signal", "trough") else CLEAR if off else 0.0)

    def _km(self, m) -> str:
        v = int(round((self.side.km0 + m / 1000.0) * 10))
        return f"{v // 10}/{v % 10}"

    def ways(self, t, m) -> tuple:
        """Which ways trains run on a track there: of two side by side each has one, by the country's hand; one alone has both."""
        l, r = (self.beside(t, m, sg) for sg in (1, -1))
        l, r = l is not None and l[0].use.id in WIRED_USE, r is not None and r[0].use.id in WIRED_USE
        if l == r:
            return (1, -1)
        return (1,) if l != ST.left_hand(self.country_of(t)) else (-1,)

    def _toes(self, t) -> list:
        """[(where a turnout begins on it, where it ends)]."""
        return [(min(n.m, n.m2), max(n.m, n.m2)) for n in self.w.nodes.values() if n.track == t.id and n.shape not in ("buffer", "table", "traverser") and n.m is not None]

    def _signals(self):
        off = ST.KINDS["signal"].off
        for t in self.T.values():
            if t.use.id not in ("main", "side", "mountain", "metro") or t.length < 250.0:
                continue
            side = ST.signal(self.country_of(t)).side
            toes = self._toes(t)
            for way in self.ways(t, 0.5 * t.length):
                wish = [-side * way * off, side * way * off]
                spots = []
                for a, b in toes:                          # before a turnout: "home", as near as a train may stop
                    spots.append(((a - 45.0) if way > 0 else (b + 45.0), "home"))
                for s in self.strips:                      # at the end of a platform: trains leave there
                    if s.type is not None and s.track is t:
                        spots.append(((s.m[-1] + 12.0) if way > 0 else (s.m[0] - 12.0), "home"))
                n = max(1, round(t.length / 1000.0))
                spots += [((i + 0.5) * t.length / n, "") for i in range(n)]
                had = []
                for m, what in spots:
                    if not 20.0 < m < t.length - 20.0 and not t.closed or any(abs(m - q) < (120.0 if what else 420.0) for q in had) or \
                            any(a - 3.0 < m < b + 3.0 for a, b in toes):
                        continue
                    if self._put("signal", t, m, wish[0], way, what, sides=wish) is not None:
                        had.append(m)
        for i, n in self.w.nodes.items():                  # a slow track that joins: a low one where a train waits clear of the others
            for tid, m in n.clear.items():
                t = self.T.get(tid)
                if t is None or t.use.id not in SLOW_USE or t.length < 40.0 or not 5.0 < m < t.length - 5.0:
                    continue
                way = -1 if m < 0.5 * t.length else 1
                side = ST.signal(self.country_of(t)).side
                lo = ST.KINDS["low_signal"].off
                self._put("low_signal", t, m, -side * way * lo, way, sides=[-side * way * lo, side * way * lo], clear=LOW_CLEAR, hunt=(0, *(-way * h for h in (3, 6, 10, 15))))

    def _ends(self):
        for i, n in self.w.nodes.items():
            t = self.T.get(n.track)
            if n.shape != "buffer" or t is None:
                continue
            end = 1 if n.way > 0 else -1
            m = t.length if end > 0 else 0.0
            key = f"end_board|{t.id}|{m:.1f}|{'+' if end > 0 else '-'}"
            if key in self.side.gone:
                continue
            p, d, left, up = self._where(t, m, 0.0)
            for far in (1.6, 2.4, 3.2, 4.0):
                q = p + d * end * far
                if self.room.free(q[0], q[1], 0.3) and not any(s.covers(q[:1], q[1:2], 0.3)[0] for s in self.strips):
                    self.things.append(Thing("end_board", key, t.id, m, m, 0.0, end, q, d * end, left * end, up=up))
                    self.room.add(q[0], q[1], 0.3)
                    break

    def _beacons(self):
        rows = [(self.T[q.track], q.m - q.way * d, q.way, q.key) for q in list(self.things) if q.kind == "signal" for d in (14.0, 17.0)]
        for t in self.T.values():
            if t.use.id == "high_speed":
                for i in range(max(1, round(t.length / 1000.0))):
                    m = (i + 0.5) * t.length / max(1, round(t.length / 1000.0))
                    rows += [(t, m, 1, ""), (t, m + 3.0, 1, "")]
        ties: dict = {}
        for t, m, way, _k in rows:
            if t.id not in ties:
                ties[t.id] = self.w.own_sleepers(t.id)
            s = ties[t.id]
            if not len(s):
                continue
            q = float(s[np.abs(s - m).argmin()])
            key = f"balise|{t.id}|{q:.1f}|+"
            if abs(q - m) > 2.0 or self._on_work(t, q) or key in self.side.gone or any(x.key == key for x in self.things[-2:]):
                continue
            to = dict(self.side.moved).get(key)
            if to is not None:
                q = float(s[np.abs(s - to).argmin()])
            p, d, left, up = self._where(t, q, 0.0)
            self.things.append(Thing("balise", key, t.id, q, float(key.split("|")[2]), 0.0, 1, p, d, left, up=up))

    def _cabinets(self):
        off = ST.KINDS["cabinet"].off
        for q in [q for q in self.things if q.kind == "signal"]:
            t = self.T[q.track]
            sg = 1.0 if q.off > 0 else -1.0
            self._put("cabinet", t, q.m - q.way * 1.5, sg * off, 1, hunt=(0, 3, -3, 6, -6, 9, -9))
        groups = []
        for i, n in sorted(self.w.nodes.items()):
            t = self.T.get(n.track)
            if t is None or n.shape in ("buffer", "table", "traverser") or not n.drives or t.use.id in ("yard", "port", "industry", "tram") or n.m is None:
                continue
            m = n.m - 3.0 * n.way
            sides = [off, -off] if self.beside(t, min(max(m, 0.0), t.length), 1) is None else [-off, off]
            if self._put("cabinet", t, m, sides[0], 1, sides=sides, hunt=(0, -3, 3, -6, 6, 10, -10, 15, -15)) is not None:
                p = self._where(t, min(max(m, 0.0), t.length), 0.0)[0]
                g = next((g for g in groups if math.hypot(*(g[0] - p[:2])) < 400.0), None)
                if g is None:
                    groups.append([p[:2], t, m, 1])
                else:
                    g[3] += 1
        o = ST.KINDS["house"].off
        for _p, t, m, n in groups:
            if n >= 2:
                self._put("house", t, m - 12.0, o, 1, sides=[o, -o, o + 5.0, -o - 5.0], hunt=(0, 8, -8, 16, -16, 30, -30))

    def _boards(self):
        off = ST.KINDS["speed"].off
        for t in self.T.values():
            hand = ST.signal(self.country_of(t)).side
            if t.use.id not in WIRED_USE or t.length < 200.0:
                continue
            for way in self.ways(t, 0.5 * t.length):
                m = 60.0 if way > 0 else t.length - 60.0
                self._put("speed", t, m, -hand * way * off, way, ST.board_number(self.country_of(t), t.speed), sides=[-hand * way * off, hand * way * off])
        off = ST.KINDS["km"].off
        for t in self.T.values():
            if t.use.id not in WIRED_USE or t.length < 200.0 or t.track.beside:
                continue
            sg = -1 if self.beside(t, 0.5 * t.length, 1) is not None else 1
            first = math.ceil(self.side.km0 * 10 - 1e-6) / 10.0 - self.side.km0
            for m in np.arange(first * 1000.0, t.length + 0.1, 100.0):
                self._put("km", t, float(m), sg * off, 1, self._km(m), sides=[sg * off, -sg * off], hunt=(0, 1, -1, 2, -2, 3, -3))

    def _troughs(self):
        off = ST.KINDS["trough"].off
        for t in self.T.values():
            if t.use.id not in ("high_speed", "main") or t.length < 200.0:
                continue
            r = self.beside(t, 0.5 * t.length, -1)
            if r is not None and r[0].use.id in ("high_speed", "main"):
                continue                                   # one along two tracks is enough: beside the right one of them
            sg = -1
            key = f"trough|{t.id}|{'left' if sg > 0 else 'right'}"
            if key in self.side.gone:
                continue
            n = int(t.length / TROUGH)
            m = (np.arange(n) + 0.5) * t.length / n
            on = np.ones(n, bool)
            for a, b in self.cover.get(t.id, ()):
                on &= ~t.within(m, a, b)
            w = t.at(m)
            d = w.ahead[:, :2] / np.linalg.norm(w.ahead[:, :2], axis=1)[:, None]
            P = w.mid[:, :2] + np.stack([-d[:, 1], d[:, 0]], 1) * sg * off
            for o in self.T.values():
                _s, y, past = o.line.locate_near(P[:, 0], P[:, 1], LOW_CLEAR + 1.5)
                on &= ~(np.hypot(np.where(np.isfinite(y), y, 1e9), np.where(np.isfinite(past), past, 1e9)) < LOW_CLEAR + 0.9)
            for s in self.strips:
                on &= ~s.covers(P[:, 0], P[:, 1], 1.0)
            if self.busy is not None:
                on &= ~np.asarray(self.busy(P[:, 0], P[:, 1]), bool)
            for i in np.flatnonzero(on):
                on[i] = self.room.free(P[i, 0], P[i, 1], 0.16)
            self.lids.append((t, sg * off, m[on], t.length / n))


def near(things, x: float, y: float, within: float = 4.0):
    """The thing nearest to a place, for a click; None when there is none within ``within`` m."""
    best = min(((math.hypot(q.at[0] - x, q.at[1] - y), i) for i, q in enumerate(things)), default=None)
    return things[best[1]] if best is not None and best[0] <= within else None


# ---------------------------------------------------------------------------------------------------- the choices changed

def moved(v: Side, q: Thing, to: float) -> Side:
    if q.own:
        _o, kind, track, m, side, way = q.key.split("|")
        row = (kind, track, float(m), 1 if side == "left" else -1, 1 if way == "+" else -1)
        return replace(v, own=(*(r for r in v.own if r != row), (*row[:2], float(to), *row[3:])), lit=_renamed(v.lit, q.key, row, to))
    return replace(v, moved=tuple({**dict(v.moved), q.key: float(to)}.items()))


def _renamed(lit, key, row, to):
    new = f"own|{row[0]}|{row[1]}|{round(float(to), 2):.2f}|{'left' if row[3] > 0 else 'right'}|{'+' if row[4] > 0 else '-'}"
    return tuple((new if k == key else k, r) for k, r in lit)


def removed(v: Side, q: Thing) -> Side:
    lit = tuple(r for r in v.lit if r[0] != q.key)
    if q.own:
        _o, kind, track, m, side, way = q.key.split("|")
        row = (kind, track, float(m), 1 if side == "left" else -1, 1 if way == "+" else -1)
        return replace(v, own=tuple(r for r in v.own if r != row), lit=lit)
    return replace(v, gone=(*v.gone, q.key), moved=tuple(r for r in v.moved if r[0] != q.key), lit=lit)


def added(v: Side, kind: str, track: str, m: float, side: int = 1, way: int = 1) -> Side:
    return replace(v, own=(*v.own, (kind, track, float(m), side, way)))


def new_id(v: Side, kind: str) -> str:
    had = {x.id for x in v.longs}
    return next(f"{kind}{i}" for i in range(1, len(had) + 2) if f"{kind}{i}" not in had)


# ---------------------------------------------------------------------------------------------------- signals and trains

def by_trains(b: Beside, rides, frames_after: float = 3.0) -> dict:
    """What every signal shows while trains drive: {key: ((frame, aspect), …)}. ``rides``: [(ride, second -> frame), …] – all trains of the
    film at once (``rail_drive.Ride``). A signal shows stop from the moment a train's nose passes it until its tail has passed the next
    signal of that track and way; then careful while that next one shows stop, else go."""
    rows: dict = {}
    for q in b.things:
        if q.kind == "signal":
            rows.setdefault((q.track, q.way), []).append(q)
    out = {}
    for (track, way), qs in rows.items():
        qs.sort(key=lambda q: q.m * way)
        t = b.T[track]
        shut = []                                          # per signal: [(from, to frame)] behind which a train is
        for i, q in enumerate(qs):
            end = qs[i + 1].m if i + 1 < len(qs) else (t.length if way > 0 else 0.0)
            lo, hi = sorted((q.m, end))
            spans = [(when(t0), when(t1) + frames_after) for ride, when in rides for t0, t1 in ride.over(track, lo, hi)]
            shut.append(_joined(spans))
        for i, q in enumerate(qs):
            next_ = shut[i + 1] if i + 1 < len(qs) else []
            marks = sorted({0.0, *(f for s in (shut[i], next_) for ab in s for f in ab)})
            row = []
            for f in marks:
                g = f + 1e-6
                state = "stop" if any(a <= g < c for a, c in shut[i]) else "caution" if any(a <= g < c for a, c in next_) else "go"
                row.append((int(round(f)), state))
            out[q.key] = tuple(row)
    return out


def _joined(spans) -> list:
    out: list = []
    for a, b in sorted(spans):
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out
