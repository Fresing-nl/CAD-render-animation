"""The overhead line along the tracks of a net (task 0904f): where its posts stand, where its wires hang. No Blender.

``Overhead(worked, Wire(...))`` works out a whole net at once: tracks side by side get posts together, a turnout's two wires
meet where a bow can change from one to the other, long wires are cut into pieces that overlap. What is drawn of it:
``rail_wire_parts.py``.

**A bow on the wire:** ``Overhead.at(track, m)`` -> (metres to the left, metres above the rails' tops) of the wire a bow touches at any metre, in the track's own
leaning frame; NaN where there is none. The bow's own height is worked out from it, nothing has to be searched.

Metres, radians; + = to the left (``tasks/0904/RAIL-API.md``). Only ``Wire`` – the choices – is saved. **It looks right; it is no design tool.**"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from . import rail_net as N
from . import rail_wire_fixed as FX
from . import rail_wire_types as WT
from .rail_line import RailError

VERSION = 3
BOW = 0.35                  # m the wire may lie beside the track's middle between two posts
BOW_MOST = 0.55             # … and from here on it is said: a usual bow is about 0.8 m to either side with its horns, 0.55 without
PART = 0.35                 # m between a main and a branch line's middle where both wires hang at one post
NEAR = 9.5                  # m between two tracks side by side that share a gate
SKEW = math.cos(math.radians(22.0))
REACH = 48.0                # m a post looks to either side for other tracks
CLEAR = 2.50                # m nothing stands nearer to a track's middle (REF 4.5)
WIRE_MOST = 1400.0          # m of wire in one piece
RAISED = 0.50               # m a wire that ends has gone up one post before its end
BEAM_MOST = 40.0            # m a gate goes in one go when there is room for a post between
STEP = 8.0                  # m between the places a track is looked at first
RANK = {u: i for i, u in enumerate(("high_speed", "main", "metro", "side", "mountain", "rack", "tram", "yard", "port", "industry"))}
PAST = 0.6                  # m a gate may stand past a track's end and still hold its wire
WISHED = 25.0               # m beside a gate the user moved: the tracks there get none of their own instead
SAME = 4.1                  # m two gates never stand nearer to each other
ARM_MOST = 5.6               # m an arm reaches at most from its post; further away a gate goes over
ONE_POST = 0.8              # m two gates' posts so near are one
STOP = 2.5                  # m behind a buffer the last post stands


def _nums(v, n, what):
    try:
        out = tuple(float(x) for x in v)
    except (TypeError, ValueError):
        raise RailError(f"{what}: {v!r} is not a list of numbers") from None
    if len(out) != n or not all(map(math.isfinite, out)):
        raise RailError(f"{what} needs {n} numbers")
    return out


def _listed(v, n, what):
    """((track, number × n), …) checked."""
    out = []
    for row in v:
        row = tuple(row)
        if not row or not isinstance(row[0], str):
            raise RailError(f"{what} needs a track's name first")
        out.append((row[0], *_nums(row[1:], n, what)))
    return tuple(out)


@dataclass(frozen=True)
class Wire:
    """The choices (saved). ``kind`` "" = the usual one of the country and the track's use (a guess), "none" = no wire;
    ``tracks`` = ((track, kind), …) for tracks that are to have another one. A post is named by its track and the metre the app
    gave it (``Frame.track``, ``Frame.auto``): ``gone`` ((track, m), …), ``moved`` ((track, m, to), …), ``own`` ((track, m), …)
    = one more. ``given`` ((track, (m, …)), …): the posts of a real place instead of the app's. ``sides`` ((track, 1 left | -1 right), …).
    ``low`` ((track, from, to, height), …): the wire comes down under a bridge. ``age``: NEW | SLIGHT | WORN; ``colour``
    "" = the kind's."""
    kind: str = ""
    tracks: tuple = ()
    gone: tuple = ()
    moved: tuple = ()
    own: tuple = ()
    given: tuple = ()
    sides: tuple = ()
    low: tuple = ()
    age: str = "SLIGHT"
    colour: str = ""

    def __post_init__(self):
        put = lambda k, v: object.__setattr__(self, k, v)                                            # noqa: E731
        for k in (self.kind, *(row[1] for row in self.tracks)):
            if k not in ("", WT.NONE) and k not in WT.KINDS:
                raise RailError(f"There is no overhead line '{k}'")
        put("tracks", tuple((str(a), b) for a, b in self.tracks))
        put("gone", _listed(self.gone, 1, "A post taken away"))
        put("moved", _listed(self.moved, 2, "A moved post"))
        put("own", _listed(self.own, 1, "A post"))
        put("sides", _listed(self.sides, 1, "A side"))
        put("low", _listed(self.low, 3, "A low wire"))
        put("given", tuple((str(t), _nums(m, len(tuple(m)), "Real posts")) for t, m in self.given))
        if self.age not in ("NEW", "SLIGHT", "WORN") or self.colour not in ("", "zinc", "green", "grey"):
            raise RailError(f"No such look: {self.age}, {self.colour}")


@dataclass
class Hold:
    """One wire held at a post: which path, its metre there, m to the left of the frame's middle, and the points."""
    path: int
    s: float
    b: float
    off: float = 0.0                    # m the wire lies left of its track's middle
    post: int = 0                       # which of the frame's posts holds it
    wires: list = field(default_factory=list)       # [(contact xyz, bearer xyz, "hold" | "raised")]
    mid: np.ndarray | None = None
    left: np.ndarray | None = None
    up: np.ndarray | None = None
    ahead: np.ndarray | None = None
    k: float = 0.0
    fixed: float | None = None          # it hangs from a tunnel's or a bridge's roof, whose underside is at this z (``rail_wire_fixed``)


@dataclass
class Frame:
    """What stands at one place: posts, and what goes across. ``p`` the lead track's middle there, ``a`` along, ``n`` to the
    left (level). ``track`` / ``auto``: how the choices name it."""
    track: str
    auto: float
    path: int
    s: float
    p: np.ndarray
    a: np.ndarray
    n: np.ndarray
    kind: WT.Line
    holds: list = field(default_factory=list)
    posts: list = field(default_factory=list)       # m to the left of ``p``, from left to right
    over: str = ""                                  # "" each track its own post | "beam" | "lattice" | "ropes" | "half"
    stop: bool = False
    ends: list = field(default_factory=list)        # [(post, contact end xyz, bearer end xyz, direction the wire comes from)]
    others: list = field(default_factory=list)      # m to the left of every track here
    same: dict = field(default_factory=dict)        # a post of it -> (frame, post) that stands there already
    foot: dict = field(default_factory=dict)        # a post on a bridge -> (z it stands at, "deck" | "raised" | "bracket", 1 | -1 the way out along ``n``)
    flats: list = field(default_factory=list)       # platforms here: (from, to) m to the left of ``p``


@dataclass
class Run:
    """One wire from end to end: ``frames`` it touches, points of the contact wire(s') middle and of the bearer, and per
    point "hold" | "raised" | "end"."""
    path: int
    kind: WT.Line
    frames: list
    contact: np.ndarray
    bearer: np.ndarray
    state: list


class Path:
    """Tracks joined end to end, as one line of metres ``s``."""

    def __init__(self, i: int, pieces: list, kind: str):
        self.i, self.kind = i, kind
        self.pieces = []                                   # (laid, s0, way, length)
        s = 0.0
        for laid, way in pieces:
            self.pieces.append((laid, s, way, laid.length))
            s += laid.length
        self.length = s
        self.closed = len(pieces) == 1 and pieces[0][0].closed
        n = max(2, int(math.ceil(s / STEP)) + 1)
        self.S = np.linspace(0.0, s, n)
        w = self.at(self.S)
        self.P, self.T, self.K = w["mid"][:, :2], w["ahead"][:, :2], w["k"]
        self.box = (self.P.min(0), self.P.max(0))
        self.lo, self.hi = 0.0, s
        self.ends = ["cut", "cut"]                         # "cut" | "turnout" | "stop" | "table"
        self.parent = [None, None]                         # (path, its s there, way back along it, hand) of a turnout
        self.musts: list = []
        self.sup: list = []                                # [(s, frame)] sorted at the end

    @property
    def line(self) -> WT.Line | None:
        return WT.LINES.get(self.kind)

    def where(self, s: float) -> tuple:
        """(track, its metre) of a metre of the path."""
        s = s % self.length if self.closed else s
        for laid, s0, way, long in self.pieces:
            if s <= s0 + long or laid is self.pieces[-1][0]:
                return laid.id, (s - s0) if way > 0 else long - (s - s0)
        raise AssertionError

    def at(self, s) -> dict:
        s = np.asarray(s, float)
        if len(self.pieces) == 1 and self.pieces[0][2] > 0:
            w = self.pieces[0][0].at(np.mod(s, self.length) if self.pieces[0][0].closed else s)
            return dict(mid=w.mid, ahead=w.ahead, left=w.left, up=w.up, k=w.k, cant=w.cant)
        out = dict(mid=np.zeros((*s.shape, 3)), ahead=np.zeros((*s.shape, 3)), left=np.zeros((*s.shape, 3)), up=np.zeros((*s.shape, 3)),
                   k=np.zeros(s.shape), cant=np.zeros(s.shape))
        starts = np.array([q[1] for q in self.pieces])
        j = np.clip(np.searchsorted(starts, s, "right") - 1, 0, len(starts) - 1)
        for i, (laid, s0, way, long) in enumerate(self.pieces):
            on = j == i
            if on.any():
                w = laid.at(s[on] - s0 if way > 0 else long - (s[on] - s0))
                for key in out:
                    out[key][on] = getattr(w, key) * (way if key in ("ahead", "left", "k", "cant") else 1)
        return out

    def around(self, s: float, d: float) -> float:
        """m from ``s`` to ``d`` along it (round a ring the short way)."""
        if self.closed:
            return abs((s - d + 0.5 * self.length) % self.length - 0.5 * self.length)
        return abs(s - d)

    def cast(self, p, a) -> tuple:
        """Where lines square to ``a`` through the points ``p`` (n x 2) meet this path: (frame numbers, metres s, m to the left)."""
        p, a = np.atleast_2d(p), np.atleast_2d(a)
        lo, hi = self.box[0] - REACH, self.box[1] + REACH
        near = np.flatnonzero(((p >= lo) & (p <= hi)).all(1))
        P = self.P
        if not self.closed and len(P) > 1:                 # a bit past its ends: a gate at the very end belongs to it
            P = P.copy()
            P[0] += (P[0] - P[1]) * PAST / max(float(np.linalg.norm(P[0] - P[1])), 1e-9)
            P[-1] += (P[-1] - P[-2]) * PAST / max(float(np.linalg.norm(P[-1] - P[-2])), 1e-9)
        F, G, B = [], [], []
        for part in np.array_split(near, max(1, math.ceil(len(near) * len(self.S) / 2e6))):
            if not len(part):
                continue
            D = P[None] - p[part][:, None]
            u = (D * a[part][:, None]).sum(-1)
            b = a[part][:, None, 0] * D[..., 1] - a[part][:, None, 1] * D[..., 0]
            i, j = np.nonzero((u[:, :-1] <= 0) != (u[:, 1:] <= 0))
            t = u[i, j] / (u[i, j] - u[i, j + 1])
            bb = b[i, j] + t * (b[i, j + 1] - b[i, j])
            ok = np.abs(bb) < REACH
            F.append(part[i[ok]])
            G.append(self.S[j[ok]] + t[ok] * (self.S[1] - self.S[0]))
            B.append(bb[ok])
        if not F or not sum(map(len, F)):
            return np.zeros(0, int), np.zeros(0), np.zeros(0)
        f, s = np.concatenate(F), np.concatenate(G)
        for _ in range(3):                                 # onto the true line
            w = self.at(s)
            d = w["mid"][:, :2] - p[f]
            run = (w["ahead"][:, :2] * a[f]).sum(-1)
            s = s - (d * a[f]).sum(-1) / np.where(np.abs(run) < 0.3, 1.0, run)
        end = np.zeros(len(s), bool) if self.closed else (s < 0) | (s > self.length)
        if not self.closed:
            s = np.clip(s, 0.0, self.length)
        w = self.at(s)
        d = w["mid"][:, :2] - p[f]
        ok = (np.abs((w["ahead"][:, :2] * a[f]).sum(-1)) > SKEW) & (np.abs((d * a[f]).sum(-1)) < np.where(end, PAST, 0.05))
        return f[ok], s[ok], (a[f, 0] * d[:, 1] - a[f, 1] * d[:, 0])[ok]


class Overhead:
    """Everything of the overhead line of a net. ``frames``, ``runs``, ``problems``; ``at``, ``kind_of``, ``third`` (tracks
    with a third rail: ``rail_wire_parts`` lays it). ``flats``: platforms ((track, from, to, side, m beside it to its edge, to its back), …)
    – no post stands in one (task 0904f2). The rests give the support positions by bridge id (0904i)."""

    def __init__(self, worked: N.Worked, wire: Wire = Wire(), flats=(), rests=None):
        self.w, self.wire, self.flats = worked, wire, tuple(flats)
        self.problems: list = []
        self.frames: list = []
        self.runs: list = []
        self.wished: list = []                             # places (x, y) where the user moved a gate or took one away
        self.kinds = {i: self._kind(t) for i, t in worked.tracks.items() if "/" not in i}
        self.third = {i: WT.THIRDS[k] for i, k in self.kinds.items() if k in WT.THIRDS}
        self.paths = self._chain()
        self.of = {laid.id: (p, s0, way) for p in self.paths for laid, s0, way, _l in p.pieces}
        self.works = FX.Zones(self, rests)
        self._ends()
        for p in sorted((p for p in self.paths if p.line), key=lambda p: (RANK.get(p.pieces[0][0].use.id, 9), -p.length, p.i)):
            self._lay(p)
        for p in self.paths:
            p.sup.sort(key=lambda q: q[0])
        for p in self.paths:
            self._offsets(p)
        self._joins()
        for i, f in enumerate(self.frames):
            self._posts(i, f)
        self._room()
        for f in self.frames:
            self.works.stand(f)
        self.spans = {p.i: self._hang(p) for p in self.paths if len(p.sup) >= 2}
        self._look()

    # ------------------------------------------------------------------------------------------------ what has a wire

    def _kind(self, t: N.Laid) -> str:
        own = dict(self.wire.tracks).get(t.id)
        if own:
            return own
        if self.wire.kind:                                  # a wish goes for every track of a use that can have a wire
            return self.wire.kind if t.use.id in WT.WIRED else WT.NONE
        country = t.track.style or self.w.net.country
        if t.use.id == "metro":
            from .vehicles.city_fleet import for_line
            if for_line(country, t.track, "metro").power == "wire":
                return "jp_main" if country == "JP" else "tram_arm"
            return "third_covered"
        return WT.usual(country, t.use.id)

    def _chain(self) -> list:
        """Tracks that go on in each other, of one kind, as paths."""
        T = self.w.tracks
        ids = [i for i in self.kinds]
        link: dict = {}

        def join(a, b):
            if a not in link and b not in link and a[0] != b[0] and self.kinds[a[0]] == self.kinds[b[0]]:
                link[a], link[b] = b, a
        for i in ids:
            for e in ("start", "end"):
                to = getattr(T[i].track, e)
                if "." in to and to.split(".")[0] in self.kinds:
                    join((i, e), tuple(to.split(".")[:2]))
                elif to.endswith(":left") and self.w.nodes[to.split(":")[0]].shape == "wye":
                    n = self.w.nodes[to.split(":")[0]]                      # the left way goes on from the track that ends there
                    if n.track in self.kinds:
                        join((n.track, "end" if n.way > 0 else "start"), (i, e))
        paths, seen = [], set()
        for i in ids:
            if i in seen:
                continue
            at, e = i, "start"
            for _ in range(len(ids)):                                       # back to where the chain begins
                q = link.get((at, e))
                if q is None or q[0] == i:
                    break
                at, e = q[0], "end" if q[1] == "start" else "start"
            row, used = [], set()
            while at not in used:
                used.add(at)
                row.append((T[at], 1 if e == "start" else -1))
                q = link.get((at, "end" if e == "start" else "start"))
                if q is None:
                    break
                at, e = q
            seen |= used
            paths.append(Path(len(paths), row, self.kinds[i]))
        return paths

    def _ends(self):
        """How each path begins and ends, and where a branch's wire leaves the main one's."""
        w = self.w
        stops = {(n.track, "end" if n.way > 0 else "start") for n in w.nodes.values() if n.shape == "buffer"}
        for p in self.paths:
            if p.line is None or p.closed:
                continue
            for q, (laid, _s0, way, _l) in ((0, p.pieces[0]), (1, p.pieces[-1])):
                e = "start" if (way > 0) == (q == 0) else "end"
                to = getattr(laid.track, e)
                node = w.nodes.get(to.split(":")[0]) if to and "." not in to else None
                if (laid.id, e) in stops:
                    p.ends[q] = "stop"
                    v = -STOP if q == 0 else p.length + STOP
                elif node is not None and node.shape in ("simple", "wye", "three_way"):
                    r = self._parting(p, q, node)
                    if r is None:
                        continue
                    v, p.parent[q] = r
                    p.ends[q] = "turnout"
                elif node is not None:
                    p.ends[q] = "table"
                    v = 1.5 if q == 0 else p.length - 1.5
                else:
                    continue
                if q == 0:
                    p.lo = v
                else:
                    p.hi = v
            if p.hi - p.lo < 4.0:                                            # nothing left of it between two turnouts
                p.lo = p.hi = 0.5 * (p.lo + p.hi)
        for p in self.paths:
            for q, v in ((0, p.lo), (1, p.hi)):
                if p.parent[q] is not None:
                    main, s, _back, _hand = p.parent[q]
                    self.paths[main].musts.append(s)
        own = [(p, sorted(p.musts)) for p in self.paths if p.line and p.musts]
        for p, ms in own:                                                    # the tracks beside it share that gate
            w = p.at(np.array(ms))
            a = w["ahead"][:, :2] / np.linalg.norm(w["ahead"][:, :2], axis=1)[:, None]
            for o in self.paths:
                if o is not p and o.kind == p.kind:
                    for _f, so, b in zip(*o.cast(w["mid"][:, :2], a)):
                        if 2.0 < abs(b) < NEAR and o.lo <= so <= o.hi and all(o.around(so, x) > 4.0 for x in o.musts):
                            o.musts.append(float(so))

    def _to_gates(self, p: Path):
        """A branch begins at a gate of its main track that stands near by already, not at a second one beside it."""
        for q in (0, 1):
            if p.parent[q] is None:
                continue
            main, s, back, hand = p.parent[q]
            m = self.paths[main]
            both = [x for x in m.sup if any(f == x[1] and abs(so - (p.lo, p.hi)[q]) < 2 * SAME for so, f in p.sup)]
            near = min(both or m.sup, key=lambda x: m.around(x[0], s), default=None)     # one both hang at already, else the main's
            if near is None or not 0.05 < m.around(near[0], s) < SAME * (2 if both else 1):
                continue
            f = self.frames[near[1]]
            for _i, so, b in zip(*p.cast(f.p[None, :2], f.a[None, :2])):
                if abs(so - (p.lo, p.hi)[q]) < SAME * (2 if both else 1) + 1.0:
                    p.parent[q] = (main, near[0], back, hand)
                    if q == 0:
                        p.lo = float(so)
                    else:
                        p.hi = float(so)

    def _parting(self, p: Path, q: int, node: N.Node):
        """(the branch's metre, (main path, its metre, way back along it, +1 the branch goes off to the main path's left))."""
        if node.track not in self.of:
            return None
        main, s0, way = self.of[node.track]
        if main is p or main.line is None:
            return None
        u = np.arange(0.0, min(0.7 * p.length, 90.0), 0.5)
        P = p.at(u if q == 0 else p.length - u)["mid"][:, :2]
        long = main.pieces[[x[1] for x in main.pieces].index(s0)][3]
        s = s0 + (node.m if way > 0 else long - node.m) + node.way * way * u
        for _ in range(3):
            m = main.at(s)
            s = s + ((P - m["mid"][:, :2]) * m["ahead"][:, :2]).sum(-1)
        m = main.at(s)
        d = P - m["mid"][:, :2]
        b = m["ahead"][:, 0] * d[:, 1] - m["ahead"][:, 1] * d[:, 0]
        far = np.flatnonzero(np.abs(b) >= PART)
        if not len(far):
            return None
        i = int(far[0])
        return float(u[i] if q == 0 else p.length - u[i]), (main.i, float(s[i]), -node.way * way, 1 if b[i] > 0 else -1)

    # ------------------------------------------------------------------------------------------------ posts along a path

    def _lay(self, p: Path):
        k = p.line
        self._to_gates(p)
        if p.hi - p.lo <= 0 and not p.closed:
            want = [(p.lo, p.lo)] if not p.sup else []
        else:
            want = self._places(p, k)
        if not want:
            return
        s = np.array([q[1] for q in want])
        w = p.at(s)
        a = w["ahead"][:, :2] / np.linalg.norm(w["ahead"][:, :2], axis=1)[:, None]
        first = len(self.frames)
        for (auto, m), mid, d in zip(want, w["mid"], a):
            t, tm = p.where(auto)
            stop = "stop" in p.ends and (m < 0 or m > p.length)
            self.frames.append(Frame(t, tm, p.i, m, mid, np.array([d[0], d[1], 0.0]), np.array([-d[1], d[0], 0.0]), k, stop=stop))
        there = [[] for _ in want]                                          # (m to the left, path, s)
        for o in self.paths:
            for f, so, b in zip(*o.cast(w["mid"][:, :2], a)):
                if o is not p or abs(b) > 1.0:
                    there[f].append((float(b), o, float(so)))
        for i, (auto, m) in enumerate(want):
            f = self.frames[first + i]
            f.others = sorted([0.0] + [b for b, _o, _s in there[i]])
            f.over = "fixed" if self.works.roof(p, m) is not None else ""
            self._take(first + i, p, m, 0.0)
            if f.stop:
                continue
            for way in (1, -1):
                last = 0.0
                for b, o, so in sorted((q for q in there[i] if q[0] * way > 0), key=lambda q: q[0] * way):
                    if (b - last) * way > NEAR:
                        break
                    if o.kind != p.kind or not (o.closed or o.lo - 1.0 <= so <= o.hi + 1.0):
                        continue
                    if abs(b) > 1.6 and (f.over == "fixed" or not self.works.free(o, so)):       # (under a roof each wire has its own hangers)
                        continue
                    least = 0.35 * self._most(o, k, so)
                    must = any(o.around(so, x) < 5.0 for x in (*o.musts, *(v for v, e in zip((o.lo, o.hi), o.ends) if e == "turnout")))
                    if all(o.around(so, x) > (4.0 if must else least) for x, _f in o.sup):
                        self._take(first + i, o, so, b)
                        last = b

    def _take(self, i: int, p: Path, s: float, b: float):
        self.frames[i].holds.append(Hold(p.i, s, b))
        p.sup.append((s, i))

    @staticmethod
    def _most(p: Path, k: WT.Line, s) -> np.ndarray:
        """The longest way to the next post round ``s``: shorter in a bend, so that the wire stays over the track."""
        c = np.interp(s, p.S, np.abs(p.K))
        return np.clip(np.sqrt(8.0 * BOW / np.maximum(c, 1e-9)), 8.0, k.span)

    def _places(self, p: Path, k: WT.Line) -> list:
        """[(the metre the app gives a new post, the metre it stands)]: what is there already, what must be, then the gaps."""
        have = sorted(s for s, _f in p.sup)
        W = self.wire
        there = {laid.id: (s0, way, long) for laid, s0, way, long in p.pieces}

        def mine(rows):
            out = []
            for t, m, *more in rows:
                if t in there:
                    s0, way, long = there[t]
                    out.append([s0 + (x if way > 0 else long - x) for x in (m, *more)])
            return out
        given = [x for t, ms in W.given for (x,) in mine([(t, m) for m in ms])]
        fixed = list(have)
        lo, hi = (0.0, p.length) if p.closed else (p.lo, p.hi)
        for s in ([] if p.closed else [lo, hi]) + sorted(p.musts) + given:
            if (p.closed or lo - 0.1 <= s <= hi + 0.1) and all(p.around(s, x) > 4.0 for x in fixed):
                fixed.append(s)
        if p.closed and not fixed:
            fixed = [0.0]
        roofs = [s for s in self.works.held(p) if all(p.around(s, x) > 2.0 for x in fixed)]
        fixed += roofs
        fixed += [s for s in self.works.beside(p) if (p.closed or lo < s < hi) and all(p.around(s, x) > SAME for x in fixed)]
        fixed.sort()
        out = [s for s in fixed if s not in have]
        gaps = list(zip(fixed, fixed[1:])) + ([(fixed[-1], fixed[0] + p.length)] if p.closed else [])
        wished = self._beside(p)
        gaps = [(a, b) for a, b in gaps if not (a in have and any(a - 1.0 <= x <= b + 1.0 for x in wished))]
        if not given:
            for a, b in gaps:
                x = np.linspace(a, b, max(3, int((b - a) / 4.0) + 2))
                q = 1.0 / self._most(p, k, np.mod(x, p.length) if p.closed else x)
                c = np.concatenate([[0.0], np.cumsum(0.5 * (q[1:] + q[:-1]) * np.diff(x))])
                n = max(1, math.ceil(c[-1] - 0.06))
                out += [float(v) % p.length if p.closed else float(v) for v in np.interp(c[-1] * np.arange(1, n) / n, c, x)]
        must = {*roofs, *p.musts, lo, hi}
        rows = [(s, s if s in must else self.works.shift(p, s)) for s in sorted(out) if s in must or self.works.free(p, s)]

        def nearest(s):
            i = min(range(len(rows)), key=lambda j: p.around(rows[j][0], s), default=None)
            return i if i is not None and p.around(rows[i][0], s) < 0.4 * k.span else None
        for s, to in mine(W.moved):
            i = nearest(s)
            if i is not None:
                self.wished += [p.at(np.array([v]))["mid"][0, :2] for v in (s, min(max(to, 0.0), p.length))]
                rows[i] = (rows[i][0], to % p.length if p.closed else min(max(to, p.lo), p.hi))
        for (s,) in mine(W.gone):
            i = nearest(s)
            if i is not None:
                self.wished.append(p.at(np.array([s]))["mid"][0, :2])
                rows.pop(i)
        rows += [(s, s) for (s,) in mine(W.own) if p.closed or p.lo <= s <= p.hi]
        one = []                                           # moved onto another post, or past the end where one stands: one post, not two
        for q in sorted(rows, key=lambda q: (not p.closed and q[0] not in (p.lo, p.hi), q[0] == q[1], q[1])):
            if all(p.around(q[1], x) > 1.0 for x in (*have, *(r[1] for r in one))):
                one.append(q)
        return sorted(one, key=lambda q: q[1])

    def _beside(self, p: Path) -> list:
        """The metres of ``p`` beside which the user moved a gate or took one away: no post is put there instead."""
        out = []
        for q in self.wished:
            d = np.linalg.norm(p.P - q, axis=1)
            i = int(np.argmin(d))
            if d[i] < WISHED:
                out.append(float(p.S[i]))
        return out

    # ------------------------------------------------------------------------------------------------ where the wire hangs

    def height(self, p: Path, s: float) -> float:
        h = p.line.height
        for t, a, b, low in self.wire.low:
            tr, m = p.where(s)
            if tr == t:
                a, b = min(a, b), max(a, b)
                h = min(h, low + max(a - m, m - b, 0.0) / 300.0)
        return self.works.low(p, s, h)

    def hold(self, i: int, path: int) -> Hold | None:
        return next((h for h in self.frames[i].holds if h.path == path), None)

    def _offsets(self, p: Path):
        """Left and right in turn on straight track; in a bend outwards, so that the wire between two posts stays over it."""
        if not p.sup:
            return
        s = np.array([q[0] for q in p.sup])
        w = p.at(s)
        k = p.line
        if p.closed:
            gap = np.diff(np.append(s, s[0] + p.length))
            long = np.maximum(gap, np.roll(gap, 1))
        else:
            gap = np.diff(s)
            long = np.maximum(np.append(gap, 0.0), np.append(0.0, gap)) if len(gap) else np.zeros(len(s))
        for i, (_s, f) in enumerate(p.sup):
            h = self.hold(f, p.i)
            c = float(np.interp(s[i], p.S, p.K))
            arrow = abs(c) * long[i] ** 2 / 8.0
            zig = k.zig * (1 if i % 2 else -1)
            t = min(max((arrow - 0.08) / 0.12, 0.0), 1.0)
            top = self.works.roof(p, _s)
            if top is not None:                             # a stiff rail does not go from side to side at every hanger but slowly
                zig = k.zig * math.sin(math.pi * _s / k.span)
                h.fixed = float(w["mid"][i][2]) + top
            h.off = (1 - t) * zig - t * math.copysign(min(k.zig + 0.05, max(0.5 * arrow, 0.1)), c)
            h.mid, h.ahead, h.left, h.up, h.k = w["mid"][i], w["ahead"][i], w["left"][i], w["up"][i], c

    def _joins(self):
        """Where a branch begins both wires hang close together, over both tracks."""
        for p in self.paths:
            for q in (0, 1):
                if p.parent[q] is None or not p.sup:
                    continue
                _s, f = p.sup[0 if q == 0 else -1]
                a, b = self.hold(f, p.i), self.hold(f, p.parent[q][0])
                if b is None:
                    continue
                side = 1.0 if (a.mid - b.mid) @ b.left > 0 else -1.0
                d = abs(float((a.mid - b.mid) @ b.left))
                b.off = side * min(0.20, 0.5 * d)
                same = 1.0 if a.left @ b.left > 0 else -1.0
                a.off = same * (b.off + side * 0.12 - side * d)

    def _point(self, h: Hold, p: Path, off: float, more: float = 0.0) -> tuple:
        k = p.line
        c = h.mid + h.left * off + h.up * (self.height(p, h.s) + more)
        return c, c + np.array([0.0, 0.0, FX.RAIL_UP if h.fixed is not None else self.works.above(p, h.s, k) if k.bearer else 0.0])

    # ------------------------------------------------------------------------------------------------ what stands there

    def _posts(self, i: int, f: Frame):
        k = f.kind
        if f.over == "fixed":
            return
        f.flats = self._flats(f)
        if f.stop and not any(abs(b) < CLEAR for b in f.others if b) and not any(a - 0.3 < 0.0 < b + 0.3 for a, b in f.flats):
            f.posts, f.over = [0.0], ""
            return
        f.holds.sort(key=lambda h: -h.b)
        b = [h.b for h in f.holds]
        groups = 1 + sum(1 for x, y in zip(b, b[1:]) if x - y > 1.6)
        room = [k.out + (45.0 * abs(h.k) if abs(h.k) > 1e-6 else 0.0) for h in (f.holds[0], f.holds[-1])]

        def free(x, way):
            for lo, hi in sorted([(t - CLEAR + 0.05, t + CLEAR + 0.1) for t in f.others] + [(a - 0.30, b + 0.45) for a, b in f.flats],
                                 key=lambda q: q[0] if way > 0 else -q[1]):
                if lo < x < hi:
                    x = hi if way > 0 else lo
            return x
        left, right = free(b[0] + room[0], 1), free(b[-1] - room[1], -1)
        far = min(left - b[0], b[-1] - right)
        if groups < k.beam and f.flats and k.bearer and (far > ARM_MOST or groups > 1 and max(left - b[0], b[-1] - right) > ARM_MOST):
            f.over = k.wide                                 # a platform is in the way of an arm: a gate over it all
            f.posts = [left, right]
        elif groups < k.beam:
            f.over = "" if k.hold != "drop" else "half"
            if groups > 1:
                f.posts = [left, right]
                f.over = "" if k.hold != "drop" else k.wide
            else:
                side = dict(self.wire.sides).get(f.track, 0.0)
                far = left - b[0] - (b[-1] - right)                     # the side with room; else outside of the bend, else right
                c = sum(h.k for h in f.holds)
                if abs(far) > 0.6:
                    way = -1 if far > 0 else 1
                elif side:
                    way = 1 if side > 0 else -1
                else:
                    way = (-1 if c > 0 else 1) if abs(c) > 1 / 900 else -1
                f.posts = [left if way > 0 else right]
                if k.hold == "drop" and abs(f.posts[0] - (b[0] if way > 0 else b[-1])) > 5.5:
                    f.posts, f.over = [left, right], k.wide
        else:
            f.over = k.wide
            f.posts = [left, right]
            if k.hold == "ropes" and groups == 1:                        # a tram's ropes go from side to side of the street
                f.over = "ropes"
            if left - right > BEAM_MOST:                                # room for a post between two tracks: there
                t = sorted(x for x in f.others if right < x < left)
                gaps = [(y - x, 0.5 * (x + y)) for x, y in zip(t, t[1:]) if y - x >= 2 * CLEAR - 0.6 and
                        not any(a - 0.3 < 0.5 * (x + y) < b + 0.3 for a, b in f.flats)]                     # (nor on a platform)
                if gaps:
                    f.posts.append(min(gaps, key=lambda q: abs(q[1] - 0.5 * (left + right)))[1])
            if f.over == "beam" and max(-np.diff(sorted(f.posts, reverse=True))) > 21.0:
                f.over = "lattice"
        f.posts.sort(reverse=True)
        for h in f.holds:
            h.post = min(range(len(f.posts)), key=lambda j: abs(f.posts[j] - h.b))

    def _flats(self, f: Frame) -> list:
        """The platforms a gate crosses, in metres to the left of its middle."""
        out = []
        for t, a, b, sg, near, back in self.flats:
            m, off, past = (float(v[0]) for v in t.line.locate(f.p[:1], f.p[1:2], far=REACH))
            if not math.isfinite(off) or past > 1.5 or not (a - 1.0 <= m <= b + 1.0 or t.closed and a - 1.0 <= m + t.length <= b + 1.0):
                continue
            d = t.line.at(np.array([m]))[1][0]
            way = 1.0 if float(d @ f.a[:2]) > 0 else -1.0
            x = sorted((way * (sg * near - off), way * (sg * back - off)))
            out.append((float(x[0]), float(x[1])))
        return out

    def _room(self):
        """Posts that would stand too near to a track that comes in at a slant go further out; a post that would stand where
        another gate has one is that one (``Frame.same``)."""
        at = [(i, j) for i, f in enumerate(self.frames) for j in range(len(f.posts))]
        if not at:
            return
        a = np.concatenate([p.P[:-1] for p in self.paths])
        b = np.concatenate([p.P[1:] for p in self.paths])
        d = b - a
        dd = np.maximum((d * d).sum(1), 1e-9)

        def near(p):
            u = np.clip(((p - a) * d).sum(1) / dd, 0.0, 1.0)
            return float(np.linalg.norm(a + u[:, None] * d - p, axis=1).min())
        for i, j in at:
            f = self.frames[i]
            n, x = len(f.posts), f.posts[j]
            if f.stop or near((f.p + f.n * x)[:2]) > CLEAR - 0.25:
                continue
            ways = (1.0, -1.0) if 0 < j < n - 1 else (1.0,) if j == 0 and (n > 1 or x > 0) else (-1.0,)
            for go in np.arange(0.25, 9.0, 0.25):
                w = next((w for w in ways if near((f.p + f.n * (x + w * go))[:2]) > CLEAR and
                          not any(p - 0.3 < x + w * go < q + 0.3 for p, q in f.flats)), None)
                if w is not None:
                    f.posts[j] = x + w * go
                    break
            else:
                self.problems.append(N.Problem("post", f.track, f.auto, float(f.p[0]), float(f.p[1]), near((f.p + f.n * x)[:2]), CLEAR,
                                               "A post stands too near to a track: there is no room for it here. Move it or take it away"))
        P = np.array([self.post_at(self.frames[i], j)[:2] for i, j in at])
        grid: dict = {}
        for (i, j), p in zip(at, P):
            f = self.frames[i]
            cell = (int(p[0] // 2), int(p[1] // 2))
            for q in (q for x in (-1, 0, 1) for y in (-1, 0, 1) for q in grid.get((cell[0] + x, cell[1] + y), ())):
                if q[0] != i and np.linalg.norm(q[2] - p) < ONE_POST and f.kind is self.frames[q[0]].kind:
                    f.same[j] = (q[0], q[1])
                    f.posts[j] = float((q[2] - f.p[:2]) @ f.n[:2])
                    break
            else:
                grid.setdefault(cell, []).append((i, j, p))

    def post_at(self, f: Frame, j: int) -> np.ndarray:
        return f.p + f.n * f.posts[j]

    # ------------------------------------------------------------------------------------------------ wires

    def _hang(self, p: Path) -> tuple:
        """The path's wires as runs; returns per span (from which metre, contact point at its beginning and end)."""
        k, n = p.line, len(p.sup)
        long = (p.length if p.closed else p.sup[-1][0] - p.sup[0][0])
        cuts = []
        if n >= 9:
            many = max(1 if p.closed else 0, math.ceil(long / WIRE_MOST) - (0 if p.closed else 1))
            S = np.array([q[0] for q in p.sup])
            bad = np.array([any(self.works.on(p, S[(i + v) % n if p.closed else min(max(i + v, 0), n - 1)]) for v in (-2, -1, 0, 1, 2)) for i in range(n)])
            for q in range(many):                           # (never on a bridge or in a tunnel: its weights would hang there)
                at = S[0] + long * ((q / many) if p.closed else (q + 1) / (many + 1))
                j = int(np.argmin(np.abs(S - at) + 1e6 * bad))
                if bad[j]:
                    continue
                if p.closed or 3 <= j <= n - 4:
                    if j not in cuts:
                        cuts.append(j)
        holds = [self.hold(f, p.i) for _s, f in p.sup]
        A, B = np.zeros((n, 3)), np.zeros((n, 3))                           # of the span that begins, and that ends there
        for j, h in enumerate(holds):
            A[j] = B[j] = self._point(h, p, h.off)[0]
        for j in cuts:
            h = holds[j]
            B[j], A[j] = self._point(h, p, h.off + 0.12)[0], self._point(h, p, h.off - 0.12)[0]
        if p.closed:
            pairs = [(c, d if d > c else d + n) for c, d in zip(cuts, cuts[1:] + cuts[:1])] or [(0, n)]
        else:
            pairs = list(zip([0, *cuts], [*cuts, n - 1]))
        for a, b in pairs:
            r = Run(p.i, k, [], [], [], [])
            if a % n in cuts:
                self._tail(r, p, holds, a, -1, n)
            elif not p.closed:
                self._begin(r, p, holds, 0)
            for j in range(a, b + 1):
                if j == n - 1 and not p.closed and p.ends[1] == "stop":
                    break
                if j == 0 and p.ends[0] == "stop" and not p.closed:
                    continue
                q = j % n
                off = holds[q].off + (0.0 if q not in cuts else 0.12 if j == b else -0.12)
                self._add(r, p.sup[q][1], holds[q], *self._point(holds[q], p, off), "hold")
            if b % n in cuts:
                self._tail(r, p, holds, b, 1, n)
            elif not p.closed:
                self._begin(r, p, holds, 1)
            r.contact, r.bearer = np.array(r.contact), np.array(r.bearer)
            if len(r.frames) >= 2:
                self.runs.append(r)
        S = np.array([q[0] for q in p.sup])
        if p.closed:
            return S, A, np.roll(B, -1, 0)
        for q, j in ((0, 0), (1, n - 1)):                                    # at a buffer the wire goes to the post behind it
            if p.ends[q] == "stop":
                A[j] = B[j] = holds[j].mid + holds[j].up * (self.height(p, holds[j].s) + 0.10)
        return S, A[:-1], B[1:]

    def _add(self, r: Run, f: int, h: Hold | None, c, b, state: str, first: bool = False):
        i = 0 if first else len(r.frames)
        r.frames.insert(i, f)
        r.contact.insert(i, c)
        r.bearer.insert(i, b)
        r.state.insert(i, state)
        if h is not None:
            h.wires.append((c, b, state))

    def _end_at(self, r: Run, f: int, near: np.ndarray, before, first: bool):
        """The wire goes to a post of frame ``f`` and is pulled there."""
        F = self.frames[f]
        if not F.posts:
            return
        lat = float((near - F.p) @ F.n)
        j = min(range(len(F.posts)), key=lambda q: abs(F.posts[q] - lat))
        at = self.post_at(F, j)
        come = np.asarray(before, float) - at
        come[2] = 0.0
        come /= max(float(np.linalg.norm(come)), 1e-6)
        z = float(near[2])
        c = np.array([at[0], at[1], z]) + come * 0.35
        b = c + np.array([0.0, 0.0, 0.55 if r.kind.bearer else 0.0])
        F.ends.append((j, c, b, come))
        self._add(r, f, None, c, b, "end", first)

    def _tail(self, r: Run, p: Path, holds, j: int, way: int, n: int):
        """A wire that ends after post ``j``: raised at the next one, then to the post after that."""
        def ok(q):
            return p.closed or 0 <= q < n
        if not ok(j + 2 * way):
            return
        h = holds[(j + way) % n]
        off = h.off + (0.34 if way > 0 else -0.34)
        c, b = self._point(h, p, off, RAISED)
        self._add(r, p.sup[(j + way) % n][1], h, c, b, "raised", way < 0)
        g = holds[(j + 2 * way) % n]
        near = g.mid + g.up * (self.height(p, g.s) + RAISED + 0.25)
        self._end_at(r, p.sup[(j + 2 * way) % n][1], near, c, way < 0)

    def _begin(self, r: Run, p: Path, holds, q: int):
        """What comes before the first (``q`` 0) or after the last post of a path."""
        first = q == 0
        if p.ends[q] in ("stop", "table"):
            h = holds[0 if first else -1]
            other = holds[1 if first else -2]
            self._end_at(r, p.sup[0 if first else -1][1], h.mid + h.up * (self.height(p, h.s) + 0.10), other.mid, first)
            return
        if p.parent[q] is None:
            return
        main, _s, back, hand = p.parent[q]
        m = self.paths[main]
        f = p.sup[0 if first else -1][1]
        j = next((i for i, (_x, g) in enumerate(m.sup) if g == f), None)
        if j is None:
            return
        n, last = len(m.sup), None
        for step in (1, 2):
            i = j + back * step
            if not m.closed and not 0 <= i < n:
                break
            _x, g = m.sup[i % n]
            if self.frames[g].stop or self.frames[g].over == "fixed":
                break
            last = (i % n, g)
            if step == 1 and (m.closed or 0 <= i + back < n):
                h = self.hold(g, main)
                c, b = self._point(h, m, h.off + hand * 0.34, RAISED)
                self._add(r, g, h, c, b, "raised", first)
        if last is not None:
            h = self.hold(last[1], main)
            before = self.hold(f, main).mid
            self._end_at(r, last[1], h.mid + h.left * hand * 0.5 + h.up * (self.height(m, h.s) + RAISED + 0.25), before, first)

    # ------------------------------------------------------------------------------------------------ asked by a train

    def _on(self, p: Path, s: np.ndarray, mid, ahead) -> np.ndarray:
        """The point of the path's wire in the planes (``mid``, ``ahead``), looked for round its metres ``s``."""
        out = np.full((len(s), 3), np.nan)
        got = self.spans.get(p.i)
        if got is None:
            return out
        S, A, B = got
        n = len(A)
        if p.closed:
            i = (np.searchsorted(S, np.mod(s, p.length), "right") - 1) % n
            ok = np.ones(len(s), bool)
        else:
            i = np.clip(np.searchsorted(S, s, "right") - 1, 0, n - 1)
            ok = (s >= S[0] - SAME) & (s <= S[-1] + SAME)
        D = B[i] - A[i]
        run = (D * ahead).sum(-1)
        run = np.where(np.abs(run) < 0.2, np.nan, run)
        u = ((mid - A[i]) * ahead).sum(-1) / run
        P = A[i] + u[:, None] * D
        P[:, 2] -= sag(p.line, np.linalg.norm(D, axis=1)) * 4.0 * u * (1.0 - u)
        ok &= (u > -0.2) & (u < 1.2)
        out[ok] = P[ok]
        return out

    def at(self, track: str, m) -> tuple:
        """(m the wire lies left of the track's middle, m above the rails' tops) at the metres ``m`` of a track, as arrays;
        NaN where there is no wire. In a turnout the wire of whichever track is over the bow."""
        m = np.atleast_1d(np.asarray(m, float))
        nothing = np.full(m.shape, np.nan), np.full(m.shape, np.nan)
        tid = track.split("/")[0]
        if tid != track or tid not in self.of:
            return nothing
        p, s0, way = self.of[tid]
        if p.line is None:
            return nothing
        long = self.w.tracks[tid].length
        s = s0 + (m if way > 0 else long - m)
        w = p.at(s)
        P = self._on(p, s, w["mid"], w["ahead"])
        for q in (0, 1):                                                    # still under the main track's wire
            if p.parent[q] is None:
                continue
            on = s < p.lo if q == 0 else s > p.hi
            if on.any():
                main = self.paths[p.parent[q][0]]
                back = p.lo - s[on] if q == 0 else s[on] - p.hi
                P[on] = self._on(main, p.parent[q][1] + p.parent[q][2] * back, w["mid"][on], w["ahead"][on])
        d = P - w["mid"]
        return (d * w["left"]).sum(-1) * way, (d * w["up"]).sum(-1)

    def has(self, track: str) -> bool:
        """Whether a train finds a wire there (``consist.Track.wire``)."""
        q = self.of.get(track)
        return q is not None and q[0].line is not None and q[0].i in self.spans

    # ------------------------------------------------------------------------------------------------ what does not fit

    def _look(self):
        for p in self.paths:
            if p.i not in self.spans:
                continue
            for laid, _s0, _way, long in p.pieces:
                m = np.arange(0.5, long, 2.0)
                if not len(m):
                    continue
                off, _h = self.at(laid.id, m)
                off = np.where(np.isfinite(off), np.abs(off), 0.0)
                j = int(np.argmax(off))
                if off[j] > BOW_MOST:
                    x, y = laid.line.at(m[j])[0]
                    name = laid.track.name or laid.id
                    self.problems.append(N.Problem("wire", laid.id, float(m[j]), float(x), float(y), float(off[j]), BOW_MOST,
                                                   f"{name}: the wire lies {off[j]:.2f} m beside the track's middle at {m[j]:.0f} m; "
                                                   f"a train's bow could lose it. One more post there helps"))
        for f in self.frames:
            for h in f.holds if f.posts else ():
                b = f.posts[h.post] - h.b
                if abs(b) > 9.0 and f.over in ("", "half"):
                    self.problems.append(N.Problem("post", f.track, f.auto, float(f.p[0]), float(f.p[1]), abs(b), 9.0,
                                                   f"A post stands {abs(b):.0f} m beside its track: there is no room nearer"))


def sag(k: WT.Line, span) -> np.ndarray:
    """m the contact wire hangs through in the middle of a span: hardly anything where a second wire carries it."""
    span = np.asarray(span, float)
    return 0.00045 * span if k.bearer else 1.15e-4 * span * span


def bearer_sag(span) -> np.ndarray:
    """m the carrying wire hangs through: 0.9 m at 60 m."""
    return 2.5e-4 * np.asarray(span, float) ** 2


# ---------------------------------------------------------------------------------------------------- the choices as text

def to_dict(v: Wire) -> dict:
    """Only what differs from the usual."""
    base = Wire()
    return {k: getattr(v, k) for k in Wire.__dataclass_fields__ if getattr(v, k) != getattr(base, k)}


def from_dict(d: dict) -> Wire:
    """Unknown names (of a newer app) are left out."""
    return Wire(**{k: tuple(tuple(r) for r in v) if isinstance(v, list) else v for k, v in d.items() if k in Wire.__dataclass_fields__})
