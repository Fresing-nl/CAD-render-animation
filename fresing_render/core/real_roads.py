"""The streets of a real place (task 0863a): the map's lines -> ``core/roads.py``'s roads, joined where they meet. No
Blender.

The map cuts a street in pieces at every crossing. Here the pieces become **runs**: at a place where streets meet the two
arms that carry on in each other (the larger street, the same name, the straighter way) are one run, every other arm
ends on it and joins it – three, four or five arms alike. Two runs never cross each other: that is what the Outdoor
tab's road tool can edit today. Every meeting place is also kept as plain data (``Crossing``) for the crossing pieces
of a later version.

A bridge over a street, a railway or a lake is left open: its road ends at both sides, at the height the bridge needs,
and the gap is listed (``Bridge``) – a bank under it would close the road below. Over a stream or a river of its own the
road runs on. Tunnels are listed and left out.
"""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field

import numpy as np

from . import real_shapes as P
from . import real_tables as TB
from . import roads as R
from . import terrain as T
from .real_water import metres

SHORTEST = 4.0                 # m of a side road beyond the main road's edge that still makes a road
TURN_MOST = -0.17              # (cosine) two arms with a sharper turn than about 100 degrees never run into each other


@dataclass
class Way:
    id: str
    tags: dict
    row: TB.RoadRow
    what: str
    p: np.ndarray
    keys: list
    width: float
    width_from: str
    width_why: str
    slot: str
    town: bool = False
    name: str = ""
    layer: int = 0
    pin: dict = field(default_factory=dict)      # node key -> height its road must have there


@dataclass
class Crossing:
    """A place where roads meet: ``at`` (x, y), ``through`` = the road that runs through, ``arms`` = [(road, end 0 / 1 or
    -1 for the road that runs through, (dx, dy) = the way out)], ``kind`` = "crossing" | "roundabout"."""
    at: tuple
    through: str
    arms: list
    kind: str = "crossing"
    signals: bool = False


@dataclass
class Bridge:
    """A bridge that is left open: its middle line, its width, the height of its deck at both ends, what it crosses."""
    id: str
    name: str
    points: tuple
    width: float
    levels: tuple
    over: str
    rail: bool = False
    path: bool = False                           # a foot or cycle path, painted at both ends (task 1015a)


@dataclass
class Net:
    roads: list = field(default_factory=list)
    crossings: list = field(default_factory=list)
    bridges: list = field(default_factory=list)
    dropped: dict = field(default_factory=dict)   # why -> [count, metres]
    ways: dict = field(default_factory=dict)      # road id -> the map's numbers of its pieces
    ramps: set = field(default_factory=set)       # the roads that lead up to a bridge
    loose: int = 0                                # ends that no road could take
    close: bool = False                           # its roads' ways in stay near the ground (``roads.Road.close``)
    crossed: list = field(default_factory=list)   # places where two roads lie over each other, not joined


def drop(net_or_dict, why: str, p) -> None:
    d = net_or_dict.dropped if isinstance(net_or_dict, Net) else net_or_dict
    e = d.setdefault(why, [0, 0.0])
    e[0] += 1
    e[1] += P.length(p)


def _whole(text, lo: int, hi: int) -> int | None:
    try:
        v = int(float(str(text).split(";")[0]))
    except (TypeError, ValueError, OverflowError):
        return None
    return v if lo <= v <= hi else None


def layer_of(tags) -> int:
    return _whole(tags.get("layer"), -9, 9) or 0


def is_bridge(tags) -> bool:
    return tags.get("bridge", "no") not in ("no", "") or (layer_of(tags) > 0 and not is_tunnel(tags))


def is_tunnel(tags) -> bool:
    return tags.get("tunnel", "no") not in ("no", "") or tags.get("location") == "underground"


def way_of(th, p, keys, town: bool) -> Way:
    """A street of the map with its width and ground: what the map says, else its class (``real_tables.ROADS``)."""
    row = TB.ROADS.get(th.what, TB.ROADS["road"])
    tags = th.tags
    v = metres(tags.get("width") or tags.get("width:carriageway") or tags.get("est_width"))
    lanes = _whole(tags.get("lanes"), 1, 8)
    if v and 0.8 <= v <= 40:
        w, wf, why = v, "map", "the map's width"
    elif lanes and row.kind and th.what not in ("service", "track"):
        w, wf, why = max(lanes * TB.LANE, 3.0), "lanes", f"{lanes} lanes of {TB.LANE:g} m"
    else:
        w, wf, why = row.width, "guess", f"{row.words} ({row.source})"
        if tags.get("oneway") in ("yes", "1", "true", "-1") and row.kind and th.what not in (
                "motorway", "motorway_link", "trunk_link", "primary_link", "secondary_link", "tertiary_link", "service",
                "track"):
            w, why = max(3.5, round(0.6 * w, 2)), why + ", one way"
    s = tags.get("surface", "")
    slot = TB.SURFACES.get(s) or row.slot
    if th.what == "track" and not s:
        slot = {"grade1": "asphalt", "grade2": "gravel", "grade3": "gravel", "grade4": "mud",
                "grade5": "grass"}.get(tags.get("tracktype", ""), slot)
    return Way(th.id, tags, row, th.what, p, keys, w, wf, why, slot, town, tags.get("name", "") or tags.get("ref", ""),
               layer_of(tags))


# ------------------------------------------------------------------------------------------ what a map only nearly says

NEAR_END = 1.0                 # m: a street that ends this near another one's line was meant to end on it
DOUBLE = 0.8                   # m: a street this near another one along its length is the same street, drawn twice
STUB = 3.5                     # m past half the widest street: a tail beyond a crossing that is no street of its own


def _one_key(ways: list) -> None:
    """Points at one place get one key, also when the map numbers them twice."""
    root: dict = {}

    def find(a):
        while root.setdefault(a, a) != a:
            a = root[a]
        return a

    for w in ways:
        for k, q in zip(w.keys, w.p):
            a, b = find(k), find(("at", round(float(q[0]), 1), round(float(q[1]), 1)))
            if a != b:
                root[b] = a
    for w in ways:
        keys = [find(k) for k in w.keys]
        use = [0] + [n for n in range(1, len(keys)) if keys[n] != keys[n - 1]]
        w.p, w.keys = w.p[use], [keys[n] for n in use]
        w.pin = {find(k): z for k, z in w.pin.items()}


def _no_doubles(ways: list, net) -> list:
    """Stretches of a street that lie on another street go; the more important (then the longer) one stays."""
    if len(ways) < 2:
        return ways
    order = sorted(range(len(ways)), key=lambda k: (-ways[k].row.rank, -P.length(ways[k].p), ways[k].id))
    prio = np.empty(len(ways), int)
    prio[order] = np.arange(len(ways))
    A, B, own = [], [], []
    for k, w in enumerate(ways):
        a, b = P.cut_segments(w.p[:-1], w.p[1:], 4.0)
        A.append(a)
        B.append(b)
        own.append(np.full(len(a), k))
    A, B, own = np.vstack(A), np.vstack(B), np.concatenate(own)
    pairs = P.close_pairs(np.minimum(A, B) - DOUBLE / 2, np.maximum(A, B) + DOUBLE / 2, 60.0)
    if not len(pairs):
        return ways
    pairs = np.vstack([pairs, pairs[:, ::-1]])
    a, b = pairs[:, 0], pairs[:, 1]
    k = prio[own[b]] < prio[own[a]]
    a, b = a[k], b[k]
    r, v = B[a] - A[a], B[b] - A[b]
    Lr, Lv = np.sqrt((r * r).sum(1)), np.sqrt((v * v).sum(1))
    d = (A[a] + B[a]) / 2 - A[b]
    with np.errstate(divide="ignore", invalid="ignore"):
        across = np.abs(r[:, 0] * v[:, 1] - r[:, 1] * v[:, 0]) / (Lr * Lv)
        t = (d * v).sum(1) / (Lv * Lv)
        off = np.abs(d[:, 0] * v[:, 1] - d[:, 1] * v[:, 0]) / Lv
    on = np.zeros(len(A), bool)
    on[a[(across < 0.12) & (t >= 0) & (t <= 1) & (off < DOUBLE)]] = True
    if not on.any():
        return ways
    out = []
    for k, w in enumerate(ways):
        n = np.nonzero(own == k)[0]
        f = on[n]
        if not f.any():
            out.append(w)
            continue
        q = np.vstack([A[n], B[n[-1:]]])
        at = {}                                            # which of the cut points are the map's own
        m = 0
        for i in range(len(q)):
            if m < len(w.p) and ((q[i] - w.p[m]) ** 2).sum() < 1e-12:
                at[i] = w.keys[m]
                m += 1
        edges = np.flatnonzero(np.diff(np.r_[False, f, False].astype(int)))
        gone = [(i, e) for i, e in zip(edges[::2], edges[1::2])
                if P.length(q[i:e + 1]) >= 6.0 or i == 0 and e == len(f)]
        if not gone:
            out.append(w)
            continue
        start = 0
        for i, e in gone + [(len(f), len(f))]:
            if e > i:
                drop(net, "drawn twice in the map", q[i:e + 1])
            if i > start:
                idx = [x for x in range(start, i + 1) if x in at or x in (start, i)]
                keys = [at.get(x, ("cut", round(float(q[x, 0]), 2), round(float(q[x, 1]), 2))) for x in idx]
                part = copy.copy(w)
                part.p, part.keys = q[idx], keys
                part.pin = {key: z for key, z in w.pin.items() if key in keys}
                out.append(part)
            start = e
    return out


def _insert(ways: list, extra: dict) -> None:
    """New points on the ways: ``extra`` = {way: [(piece, share along it, key, place)]}."""
    for wi, adds in extra.items():
        w = ways[wi]
        p, keys = list(w.p), list(w.keys)
        done = set()
        for i, _v, key, at in sorted(adds, key=lambda e: (-e[0], -e[1])):
            if (key, i) not in done:
                done.add((key, i))
                p.insert(i + 1, np.asarray(at, float))
                keys.insert(i + 1, key)
        w.p, w.keys = np.array(p), keys


def _snap_ends(ways: list) -> None:
    """A street that ends a hand beside another one's line ends on it."""
    used: dict = {}
    for w in ways:
        for k in w.keys:
            used[k] = used.get(k, 0) + 1
    ends = [(k, e) for k, w in enumerate(ways) for e in (0, -1) if used[w.keys[e]] == 1
            and w.keys[e] not in w.pin and not (isinstance(w.keys[e], tuple) and w.keys[e][0] == "edge")]
    if not ends:
        return
    E = np.array([ways[k].p[e] for k, e in ends])
    A, B = np.vstack([w.p[:-1] for w in ways]), np.vstack([w.p[1:] for w in ways])
    own = np.concatenate([np.full(len(w.p) - 1, k) for k, w in enumerate(ways)])
    seg = np.concatenate([np.arange(len(w.p) - 1) for w in ways])
    lo, hi = np.vstack([E - NEAR_END, np.minimum(A, B)]), np.vstack([E + NEAR_END, np.maximum(A, B)])
    pairs = P.close_pairs(lo, hi, 60.0)
    if not len(pairs):
        return
    pairs = np.sort(pairs, 1)
    pairs = pairs[(pairs[:, 0] < len(E)) & (pairs[:, 1] >= len(E))]
    best: dict = {}
    for n, m in pairs.tolist():
        m -= len(E)
        if own[m] == ends[n][0]:
            continue
        v = B[m] - A[m]
        t = min(max(float((E[n] - A[m]) @ v) / max(float(v @ v), 1e-12), 0.0), 1.0)
        q = A[m] + v * t
        d = math.sqrt(float(((E[n] - q) ** 2).sum()))
        if d <= NEAR_END and (n not in best or d < best[n][0]):
            best[n] = (d, m, t, q)
    extra: dict = {}
    for n, (_d, m, t, q) in sorted(best.items()):
        k, e = ends[n]
        w, o, i = ways[k], ways[own[m]], int(seg[m])
        key = None
        for c in (i, i + 1):
            if ((o.p[c] - q) ** 2).sum() < 0.25:
                key, q = o.keys[c], o.p[c]
        if key is None:
            key = ("on", round(float(q[0]), 2), round(float(q[1]), 2))
            extra.setdefault(int(own[m]), []).append((i, t, key, q))
        if key in w.keys or ((w.p[-1 if e == 0 else 0] - q) ** 2).sum() < 0.04:
            continue
        w.p = w.p.copy()
        w.p[e] = q
        w.keys[e] = key
    _insert(ways, extra)


def _meet(ways: list) -> None:
    """Streets on one level that cross without a common point in the map get one there."""
    A, B, W, S = [], [], [], []
    for k, w in enumerate(ways):
        A.append(w.p[:-1])
        B.append(w.p[1:])
        W.append(np.full(len(w.p) - 1, k))
        S.append(np.arange(len(w.p) - 1))
    if not A:
        return
    A, B, W, S = np.vstack(A), np.vstack(B), np.concatenate(W), np.concatenate(S)
    lo, hi = np.minimum(A, B), np.maximum(A, B)
    pairs = P.close_pairs(lo, hi, 60.0)
    if not len(pairs):
        return
    a, b = pairs[:, 0], pairs[:, 1]
    ok = (W[a] != W[b]) | (np.abs(S[a] - S[b]) > 1)
    a, b = a[ok], b[ok]
    r, s, q = B[a] - A[a], B[b] - A[b], A[b] - A[a]
    den = r[:, 0] * s[:, 1] - r[:, 1] * s[:, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        t = (q[:, 0] * s[:, 1] - q[:, 1] * s[:, 0]) / den
        u = (q[:, 0] * r[:, 1] - q[:, 1] * r[:, 0]) / den
    hit = np.nonzero((np.abs(den) > 1e-9) & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1))[0]
    extra: dict = {}
    for n in hit.tolist():
        wa, wb = ways[W[a[n]]], ways[W[b[n]]]
        sa, sb = int(S[a[n]]), int(S[b[n]])
        ends = {wa.keys[sa], wa.keys[sa + 1]} & {wb.keys[sb], wb.keys[sb + 1]}
        if ends:
            continue
        at = A[a[n]] + t[n] * r[n]
        key = None                                         # a corner that lies on the other street: that corner
        for w, i, v in ((wa, sa, float(t[n]) * math.sqrt(float(r[n] @ r[n]))),
                        (wb, sb, float(u[n]) * math.sqrt(float(s[n] @ s[n])))):
            L = math.sqrt(float(((w.p[i + 1] - w.p[i]) ** 2).sum()))
            for e, dist in ((i, v), (i + 1, L - v)):
                if dist < 0.5 and key is None:
                    key, at = w.keys[e], w.p[e]
        key = key or ("x", round(float(at[0]), 2), round(float(at[1]), 2))
        for w, wi, i, v in ((wa, int(W[a[n]]), sa, float(t[n])), (wb, int(W[b[n]]), sb, float(u[n]))):
            if key not in (w.keys[i], w.keys[i + 1]):
                extra.setdefault(wi, []).append((i, v, key, at))
    _insert(ways, extra)


# ----------------------------------------------------------------------------------------------------------- the runs

@dataclass
class _Edge:
    way: Way
    p: np.ndarray
    keys: list


class _Run:
    """A street from end to end: points with the map's keys, and per piece the way it came from."""

    def __init__(self, edges):
        self.p, self.keys, self.of = [], [], []            # of[i] = the way of the piece from point i to i + 1
        for e, back in edges:
            p, k = (e.p[::-1], e.keys[::-1]) if back else (e.p, e.keys)
            if self.p:
                p, k = p[1:], k[1:]
            self.p += list(p)
            self.keys += list(k)
            self.of += [e.way] * (len(e.keys) - 1)
        self.join = [None, None]                           # the key of the place its ends join another run at
        self.seam = [None, None]                           # an end that carries on in another run: their common key

    @property
    def points(self):
        return np.array(self.p)

    def lengths(self):
        d = np.diff(self.points, axis=0)
        return np.sqrt((d * d).sum(1))

    def main(self):
        """The way most of it came from."""
        w: dict = {}
        for way, L in zip(self.of, self.lengths()):
            k = (way.what, way.width, way.slot)
            e = w.setdefault(k, [0.0, way])
            e[0] += float(L)
        return max(w.values(), key=lambda e: e[0])[1]

    def cut(self, i: int, at=None) -> "_Run":
        """Cut in two at point i (or at ``at`` between point i and i + 1): this run keeps the first part."""
        if at is not None:
            key = ("seam", round(float(at[0]), 3), round(float(at[1]), 3))
            self.p.insert(i + 1, np.asarray(at, float))
            self.keys.insert(i + 1, key)
            self.of.insert(i + 1, self.of[i])
            i += 1
        other = _Run([])
        other.p, other.keys, other.of = self.p[i:], self.keys[i:], self.of[i:]
        self.p, self.keys, self.of = self.p[:i + 1], self.keys[:i + 1], self.of[:i]
        other.join = [None, self.join[1]]
        other.seam = [self.keys[-1], self.seam[1]]
        self.join = [self.join[0], None]
        self.seam = [self.seam[0], self.keys[-1]]
        return other

    def halve(self, a: int, b: int, stops=()) -> "_Run | None":
        """Cut between points a and b (a < b): in the middle of the longest stretch without a meeting place."""
        at = [a] + [i for i in range(a + 1, b) if self.keys[i] in stops] + [b]
        L = self.lengths()
        a, b = max(zip(at[:-1], at[1:]), key=lambda e: float(L[e[0]:e[1]].sum()))
        half, run = float(L[a:b].sum()) / 2, 0.0
        for k, v in enumerate(L[a:b].tolist()):
            if run + v >= half and v > 1e-6:
                u = (half - run) / v
                i = a + k
                return self.cut(i, self.p[i] + (self.p[i + 1] - self.p[i]) * u)
            run += v
        return None


def _arms(edges) -> dict:
    at: dict = {}
    for k, e in enumerate(edges):
        at.setdefault(e.keys[0], []).append((k, 0))
        at.setdefault(e.keys[-1], []).append((k, 1))
    return at


def _out(e: _Edge, end: int, far: float = 12.0):
    """The way an arm leaves its meeting place (unit), read some metres on."""
    p = e.p if end == 0 else e.p[::-1]
    run = 0.0
    q = p[-1]
    for a, b in zip(p[:-1], p[1:]):
        L = math.sqrt(float(((b - a) ** 2).sum()))
        if run + L >= far:
            q = a + (b - a) * min((far - run) / L, 1.0) if L > 0 else b
            break
        run += L
    d = q - p[0]
    n = math.sqrt(float(d @ d))
    return d / n if n > 1e-9 else np.array([1.0, 0.0])


def _no_stubs(edges: list, net) -> list:
    """The few metres some streets are drawn past their last crossing go: the others could not join them there."""
    while True:
        at = _arms(edges)
        gone = set()
        for k, e in enumerate(edges):
            for end, other in ((0, -1), (-1, 0)):
                arms = at[e.keys[other]]
                if len(at[e.keys[end]]) == 1 and len(arms) > 2 and e.keys[end] not in e.way.pin and not any(
                        i in gone for i, _e in arms) and P.length(e.p) < STUB + max(
                        edges[i].way.width for i, _e in arms if i != k) / 2:
                    gone.add(k)
        if not gone:
            return edges
        for k in gone:
            drop(net, "shorter than the street it joins is wide", edges[k].p)
        edges = [e for k, e in enumerate(edges) if k not in gone]


def runs(ways: list, net) -> tuple:
    """(runs, meeting places {key: [(way, direction)]}) from the ways."""
    _one_key(ways)
    ways = [w for w in ways if len(w.p) > 1]
    ways = _no_doubles(ways, net)
    _snap_ends(ways)
    _meet(ways)
    used: dict = {}
    for w in ways:
        for k in w.keys:
            used[k] = used.get(k, 0) + 1
    edges = []
    for w in ways:
        cut = [0] + [i for i in range(1, len(w.keys) - 1) if used[w.keys[i]] > 1] + [len(w.keys) - 1]
        for a, b in zip(cut[:-1], cut[1:]):
            if P.length(w.p[a:b + 1]) > 0.05:
                edges.append(_Edge(w, w.p[a:b + 1], w.keys[a:b + 1]))
    edges = _no_stubs(edges, net)
    at = _arms(edges)
    link: dict = {}
    for key, arms in at.items():
        if len(arms) < 2:
            continue
        best = None
        dirs = [_out(edges[k], e) for k, e in arms]
        for i in range(len(arms)):
            for j in range(i + 1, len(arms)):
                (ka, _ea), (kb, _eb) = arms[i], arms[j]
                if ka == kb:
                    continue
                a, b = edges[ka].way, edges[kb].way
                c = -float(dirs[i] @ dirs[j])              # 1 = straight on
                if len(arms) == 2:
                    if a.slot != b.slot and (a.row.rank <= 3) != (b.row.rank <= 3):
                        continue                           # a farm track goes on where the road ends: two roads
                    if c < -0.9:
                        continue
                elif c < TURN_MOST:
                    continue
                s = (min(a.row.rank, b.row.rank) + (1.5 if a.name and a.name == b.name else 0.0)
                     + (0.5 if a.id == b.id else 0.0) + 2.0 * c - 0.3 * abs(a.row.rank - b.row.rank), -i, -j)
                if best is None or s > best[0]:
                    best = (s, arms[i], arms[j])
        if best:
            link[best[1]] = best[2]
            link[best[2]] = best[1]
    out, seen = [], set()
    starts = [(k, e) for k in range(len(edges)) for e in (0, 1) if (k, e) not in link]
    for k, e in starts + [(k, 0) for k in range(len(edges))]:
        if k in seen:
            continue
        chain, cur = [], (k, e)
        while cur is not None and cur[0] not in seen:
            seen.add(cur[0])
            chain.append((edges[cur[0]], cur[1] == 1))
            cur = link.get((cur[0], 1 - cur[1]))
        out.append(_Run(chain))
    meets = {key: [(edges[k].way, _out(edges[k], e)) for k, e in arms] for key, arms in at.items() if len(arms) > 2}
    return _untangled(out, meets), meets


def _untangled(out: list, meets: dict) -> list:
    """Runs whose ends join another run at every meeting place; one that would join itself, or a ring of runs that each
    join the next, is cut in two (the parts carry on in each other)."""
    todo = list(out)
    out = []
    while todo:                                            # closed streets first: two halves, away from their arms
        r = todo.pop(0)
        if r.keys[0] == r.keys[-1] and len(r.keys) > 2:
            L, n = r.lengths(), len(r.p) - 1
            stops = [i for i in range(n) if r.keys[i] in meets]
            run = np.concatenate([[0.0], np.cumsum(L)])
            third = None
            if len(stops) > 1:                             # it starts in the middle of its longest stretch between arms …
                a, b = max(zip(stops, stops[1:] + [stops[0] + n]),
                           key=lambda e: (run[e[1] % n] - run[e[0]] + (run[-1] if e[1] >= n else 0.0), -e[0]))
                half = (run[a] + run[b % n] + (run[-1] if b >= n else 0.0)) / 2
                span = 2.0 * (half - run[a])
                if len(stops) > 2 and span > 0.4 * run[-1] and run[-1] < 60.0:
                    third = 0.4 * span                     # a small roundabout: both cuts there, away from its arms
                    half += third / 2
            else:                                          # … or opposite its only one
                half = (run[stops[0]] if stops else 0.0) + run[-1] / 2
            half %= run[-1]
            i = min(int(np.searchsorted(run, half, side="right")) - 1, n - 1)
            mid = r.p[i] + (r.p[i + 1] - r.p[i]) * ((half - run[i]) / max(L[i], 1e-9))
            key = ("seam", round(float(mid[0]), 3), round(float(mid[1]), 3))
            r.p = [mid] + r.p[i + 1:] + r.p[1:i + 1] + [mid]
            r.keys = [key] + r.keys[i + 1:] + r.keys[1:i + 1] + [key]
            r.of = r.of[i:] + r.of[:i + 1]
            r.seam = [key, key]
            if third is not None:
                m = np.cumsum(r.lengths())
                i = min(int(np.searchsorted(m, m[-1] - third)), len(m) - 1)
                q, v = r.p[i], r.p[i + 1] - r.p[i]
                u = (m[-1] - third - (m[i - 1] if i else 0.0)) / max(m[i] - (m[i - 1] if i else 0.0), 1e-9)
                out += [r, r.cut(i, q + v * min(max(u, 0.01), 0.99))]
                continue
            m = np.cumsum(r.lengths())                     # … and is cut again in the middle half of its length
            m = m / m[-1]
            a = int(np.searchsorted(m, 0.2))
            b = int(np.searchsorted(m, 0.8)) + 1
            other = r.halve(a, max(min(b, len(r.p) - 1), a + 1), meets)
            if other is not None:
                out += [r, other]
                continue
        out.append(r)
    where: dict = {}

    def note(r):
        for i, k in enumerate(r.keys):
            if 0 < i < len(r.keys) - 1:
                where[k] = r

    for r in out:
        note(r)
    for r in out:
        for e in (0, 1):
            k = r.keys[0 if e == 0 else -1]
            r.join[e] = k if k in where else None
    # a run that ends on itself
    todo = list(out)
    out = []
    while todo:
        r = todo.pop(0)
        for e in (0, 1):
            k = r.join[e]
            if k is not None and where.get(k) is r:
                i = r.keys.index(k, 1) if e == 1 else len(r.keys) - 1 - r.keys[::-1].index(k, 1)
                other = r.halve(i, len(r.p) - 1, meets) if e == 1 else r.halve(0, i, meets)
                if other is not None:
                    note(r)
                    note(other)
                    todo.insert(0, other)
                    todo.insert(0, r)
                    break
        else:
            out.append(r)
    # rings of runs
    for _ in range(len(out) + 10):
        ring = _ring(out, where)
        if ring is None:
            break
        r, e, inner = ring                                 # r's end e joins on; the ring comes back at r's point inner
        i = r.keys.index(inner)
        other = r.halve(i, len(r.p) - 1, meets) if e == 1 else r.halve(0, i, meets)
        if other is None:
            r.join[e] = None
            continue
        note(r)
        note(other)
        out.append(other)
    return out


def _ring(out, where):
    """The first ring found: (a run, the end it leaves by, the key where the ring comes back to it), or None."""
    state: dict = {}
    for first in out:
        if id(first) in state:
            continue
        stack = [(first, iter((0, 1)))]
        state[id(first)] = 1
        path = {id(first): None}                           # run -> the end it was left by
        while stack:
            r, it = stack[-1]
            for e in it:
                k = r.join[e]
                m = where.get(k) if k is not None else None
                if m is None or m is r:
                    continue
                path[id(r)] = e
                if state.get(id(m)) == 1:
                    return m, path[id(m)], k
                if id(m) not in state:
                    state[id(m)] = 1
                    path[id(m)] = None
                    stack.append((m, iter((0, 1))))
                    break
            else:
                state[id(r)] = 2
                stack.pop()
    return None


# ----------------------------------------------------------------------------------------------------- onto the terrain

def _settings(way: Way, step: float) -> tuple:
    """(the road tool's kind, its settings) of a street of this class."""
    row, tags = way.row, way.tags
    kind = row.town if way.town else row.kind
    walk = tags.get("sidewalk", tags.get("sidewalk:both", ""))
    if walk in ("both", "left", "right", "yes") and kind in ("road", "lane"):
        kind = "street"
    elif walk in ("no", "none", "separate") and kind == "street":
        kind = "lane" if way.width < 5.0 else "road"
    if way.slot in ("gravel", "mud", "sand", "grass") and kind not in ("farm", "track"):
        kind = "track"
    s = {"width": float(way.width), "slot": T_SLOTS[way.slot]}
    if kind not in ("farm",) or way.width < 1.5:
        s["middle"] = 0.0
    lanes = _whole(tags.get("lanes"), 1, 8)
    oneway = tags.get("oneway") in ("yes", "1", "true", "-1") or way.what in ("motorway", "motorway_link")
    s["lanes"] = lanes or (1 if way.width < 4.5 or oneway and way.what not in ("motorway", "trunk") else 2)
    if kind in ("road", "street"):
        if way.what in ("motorway", "motorway_link") and s["lanes"] == 2:
            s["markings"] = "edges_centre"
        elif oneway or way.width < 5.0:
            s["markings"] = "edges" if way.what in ("motorway", "trunk", "primary", "motorway_link") else "none"
        elif way.what in ("residential", "unclassified", "living_street"):
            s["markings"] = "none"
    if kind == "street":
        s["walk"] = 1.8 if way.what not in ("primary", "secondary") else 2.2
    if kind == "road" and way.width < 6.0:
        s["shoulder"] = 0.75
    if s.get("slot") == T_SLOTS["mud"]:
        s["shoulder_slot"] = T_SLOTS["grass"]
    s["max_grade"] = {"motorway": 0.05, "trunk": 0.06, "primary": 0.07, "secondary": 0.08}.get(way.what, 0.12)
    if kind in ("road", "lane") and step > 1.0:
        s["camber"] = 0.02
    return kind, s


T_SLOTS = {s.kind: i for i, s in enumerate(T.default_slots())}


def lay(t: T.Terrain, base: np.ndarray, ways: list, facts, name_of, close: bool = False) -> Net:
    """The ways as roads on the ground ``base`` (their stamps in ``Net.roads``, in the order they go on the terrain; not
    yet put on it). ``facts`` / ``name_of``: see ``core/real_place.py``."""
    net = Net(close=close)
    chains, meets = runs(ways, net)
    where = {}
    for r in chains:
        for k in r.keys[1:-1]:
            where[k] = r
    lite = copy.copy(t)
    lite.base = base.astype(np.float32)
    lite.stamps = []
    done: dict = {}                                        # id(run) -> its road (None: could not be laid)
    boxes: list = []

    def order(r):
        m = r.main()
        return (-m.row.rank, -float(r.lengths().sum()), str(r.keys[0]), str(r.keys[-1]))

    left = sorted(chains, key=order)
    pins_at: dict = {}
    while left:
        now = [r for r in left if all(k is None or id(where[k]) in done for k in r.join)]
        if not now:                                        # (never: rings were cut) – let their joins go
            left[0].join = [None, None]
            now = [left[0]]
        gone = {id(r) for r in now}
        left = [r for r in left if id(r) not in gone]
        for r in now:
            done[id(r)] = road = _lay_one(r, lite, boxes, done, where, pins_at, facts, name_of, net, t.step)
            if road is not None:
                net.roads.append(road)
                boxes.append((road.bounds(), road))
    net.roads.sort(key=lambda r: (r.order, r.id not in net.ramps))      # a ramp first: the road under it stays open
    net.crossed = _crossed(net.roads)
    for key in meets:
        through = where.get(key)
        road = done.get(id(through)) if through is not None else None
        if road is None:
            continue
        at = through.p[through.keys.index(key)]
        out = []
        for r in chains:
            for e in (0, 1):
                if r.join[e] == key and done.get(id(r)) is not None and done[id(r)].joins[e] == road.id:
                    q = done[id(r)].points
                    a, b = (np.array(q[0]), np.array(q[1])) if e == 0 else (np.array(q[-1]), np.array(q[-2]))
                    d = b - a
                    out.append((done[id(r)].id, e, tuple((d / math.sqrt(float(d @ d))).tolist())))
        if out:
            ring = through.main().tags.get("junction") in ("roundabout", "circular")
            net.crossings.append(Crossing(tuple(map(float, at)), road.id, [(road.id, -1, (0.0, 0.0))] + out,
                                          "roundabout" if ring else "crossing"))
    return net


def _crossed(roads: list) -> list:
    """Places where two roads' middle lines still cross: too near another crossing, or at too sharp an angle, to be joined."""
    if len(roads) < 2:
        return []
    boxes = np.array([r.bounds() for r in roads])
    lines = [xy[P.simplify(xy, 0.03)] for xy in (r.line().xy for r in roads)]
    out = []
    for i, j in P.close_pairs(boxes[:, :2], boxes[:, 2:], 200.0).tolist():
        a, b = lines[i], lines[j]
        if ((a[[0, 0, -1, -1]] - b[[0, -1, 0, -1]]) ** 2).sum(1).min() < 0.01:
            continue                                       # they carry on in each other
        ii, _j, t, _u = P.crossings(a[:-1], a[1:], b[:-1], b[1:])
        out += [tuple((a[k] + v * (a[k + 1] - a[k])).round(1).tolist()) for k, v in zip(ii.tolist(), t.tolist())]
    return out


def _lay_one(r: _Run, lite, boxes, done, where, pins_at, facts, name_of, net: Net, step: float, onto=None):
    """One run as a road (None: it could not be laid). ``onto`` = {end: the road to join there} when the one it meets could
    not take it."""
    onto = onto or {}
    way = r.main()
    kind, s = _settings(way, step)
    p, keys = r.points, list(r.keys)
    probe = R.new(kind, [(0.0, 0.0), (1.0, 0.0)], **s)
    joins, mains, near = ["", ""], {}, {}
    lo, hi = 0, len(p)
    for e in (0, 1):
        main = onto[e] if e in onto else done.get(id(where[r.join[e]])) if r.join[e] is not None else None
        if main is None:
            continue
        mains[e] = main
        # its points inside the main road go: the end is set on that road's edge by the road tool
        q = p if e == 0 else p[::-1]
        A, B = P.cut_segments(q[:-1], q[1:], 2.0)          # (looked at every 2 m: it may end on the same road again)
        m = np.vstack([A, B[-1:]])
        _s, o, _a, _n = main.locate(m[:, 0], m[:, 1], far=1e9)
        out = np.nonzero(np.abs(o) >= main.half + 1.5)[0]
        if not len(out):
            drop(net, "shorter than the street it joins is wide", p)
            return None
        run = np.concatenate([[0.0], np.cumsum(np.sqrt((np.diff(m, axis=0) ** 2).sum(1)))])[out[0]]
        at = np.concatenate([[0.0], np.cumsum(np.sqrt((np.diff(q, axis=0) ** 2).sum(1)))])
        k = int(np.searchsorted(at, run - 1e-6))           # the first of its own points beyond that road's edge
        joins[e] = main.id
        if e == 0:
            lo = k
        else:
            hi = len(p) - k
        # its next point may lie past a bend of that road, on the other side of it: a point just outside says the side
        _s, o2, _a, _n = main.locate(q[k:k + 1, 0], q[k:k + 1, 1], far=1e9)
        if k < len(q) and float(o2[0]) * float(o[out[0]]) < 0:
            near[e] = m[out[0]]
    idx = sorted({*([0] if joins[0] else []), *range(lo, hi), *([len(p) - 1] if joins[1] else [])})
    q, k2 = p[idx], [keys[i] for i in idx]
    if 0 in near:
        q, k2 = np.insert(q, 1, near[0], 0), k2[:1] + [("beside", 0)] + k2[1:]
    if 1 in near:
        q, k2 = np.insert(q, len(q) - 1, near[1], 0), k2[:-1] + [("beside", 1)] + k2[-1:]
    own = q
    pin_keys = {k: z for w in r.of for k, z in w.pin.items()}
    keep = [i for i, k in enumerate(k2) if k in pin_keys or k in (("beside", 0), ("beside", 1))]
    sel = P.simplify(q, 0.5 if way.row.rank > 3 else 0.8, keep=keep)
    q = P.round_corners(q[sel], way.row.radius, 1.5, probe.outer + 0.75)
    room = sum(m.half for m in mains.values())
    if P.length(q) - room < SHORTEST:
        drop(net, "shorter than the street it joins is wide" if room else "too short to draw", p)
        return None
    pins = {}
    for i, k in enumerate(k2):
        z = pin_keys.get(k)
        if z is None:
            z = pins_at.get(k)
        if z is not None:
            d = ((q - own[i]) ** 2).sum(1)
            j = int(d.argmin())
            if d[j] < 9.0:
                pins[j] = float(z)
    st = R._settings(R.new(kind, q.tolist(), id="new road", joins=tuple(joins), pins=tuple(sorted(pins.items())), **s,
                           **({"close": True} if net.close else {})))
    try:
        T._checked(R.Road(**st))
        b = R.Road(**st).bounds()
        g = R.REACH_MAX
        lite.stamps = [o for bb, o in boxes if not (bb[2] < b[0] - g or bb[0] > b[2] + g or bb[3] < b[1] - g
                                                    or bb[1] > b[3] + g)]
        st = R._with_joins(lite, st, False)
        for e in (0, 1):
            if joins[e] and not st["joins"][e]:            # refused: too near that road's own end – another one there?
                other = _other_main(p[0 if e == 0 else -1], mains[e], onto.get(("not", e), ()), boxes, probe.outer)
                no = (*onto.get(("not", e), ()), mains[e].id)
                if other is None:
                    net.loose += 1
                return _lay_one(r, lite, boxes, done, where, pins_at, facts, name_of, net, step,
                                {**onto, e: other, ("not", e): no})
        st["id"] = rid = name_of(way.name, "road")
        trial = R.Road(**st)
        T._checked(trial)
        st = {**st, **R.fit(lite, trial)}
        road = R.Road(**st)
        T._checked(road)
    except T.TerrainError:
        drop(net, "a line the road tool cannot follow", p)
        return None
    L = road.line().length
    for e in (0, 1):                                       # where it carries on in another run they meet at one height
        k = r.seam[e]
        if k is not None and k not in pins_at:
            pins_at[k] = float(road.z_centre(np.array([0.0 if e == 0 else L]))[0])
    if pin_keys:
        net.ramps.add(rid)
    net.ways[rid] = list(dict.fromkeys(w.id for w in r.of))
    src = "map" if way.width_from == "map" else way.width_from
    facts(rid, "width", f"{way.width:g} m", src, way.width_why, way.id)
    if len({w.width for w in r.of}) > 1:
        facts(rid, "one width", f"{way.width:g} m", "guess", f"its pieces in the map are {min(w.width for w in r.of):g} to "
              f"{max(w.width for w in r.of):g} m wide", way.id)
    return road


def _other_main(at, main, no, boxes, outer: float):
    """Another road laid already whose carriageway holds this place, away from its ends; the nearest middle line first."""
    best = None
    for b, o in boxes:
        if o.id == main.id or o.id in no or not (b[0] <= at[0] <= b[2] and b[1] <= at[1] <= b[3]):
            continue
        s, d, past, _n = o.locate(np.array([at[0]]), np.array([at[1]]), far=1e9)
        s, d = float(s[0]), abs(float(d[0]))
        if d <= o.half + outer and past[0] <= 0 and outer <= s <= o.line().length - outer and (best is None or d < best[0]):
            best = (d, o)
    return None if best is None else best[1]
