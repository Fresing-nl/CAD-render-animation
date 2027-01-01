"""The railway of a real place: from the map's lines to tracks (task 0906a; note ``tasks/0906/REAL-RAILS.md``). No Blender,
no network.

``make(lines, points, rect, …)`` -> ``Rails``: ``net`` = the tracks as ``core/rail_net.py`` keeps them – the same tracks,
turnouts and crossings one draws by hand, so everything can be changed afterwards – and beside it what the map says about
them (platforms, signals, level crossings, bridges, tunnels), how far each track lies from the map's line, where every
number comes from (``facts``) and what was left out, in words.

The steps:

1. ``_Clean``: the map's lines cut at the square, joined where they were meant to meet, those drawn twice taken once;
2. ``_Graph``: at every place where lines meet: which way runs straight on, which one branches off, what crosses;
   from it the **runs** – a track from one end to the other;
3. ``_ideal``: each run as straights, arcs and transitions near the map's points (``core/rail_fit.py``); one that runs beside
   another one becomes its exact parallel;
4. ``_Build``: the runs laid one after the other, each between the turnouts it begins and ends at: a turnout lies where the
   branch leaves, its angle is that of a real one;
5. crossings, slips, buffers, turntables; ``real_rail_heights.py`` gives the heights.

The same map gives the same tracks, on every computer.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace

import numpy as np

from . import rail_fit as RF
from . import rail_line as L
from . import rail_make as MK
from . import rail_net as N
from . import rail_points as RP
from . import rail_types as RT
from . import real_rails_given as GV
from . import real_shapes as P
from . import real_tables as TB
from .rail_line import RailError
from .real_roads import is_bridge, is_tunnel, layer_of
from .words import plural

WITHIN = 1.5                # m a track may lie from the map's points (the map itself is good to 0.5 – 2 m)
LOOK = {"rail": 30.0, "metro": 30.0, "tram": 12.0}        # m from a meeting place: which way a line leaves it
SHARP = {"rail": 38.0, "metro": 38.0, "tram": 105.0}      # degrees: more is no turnout
FOLD = {"rail": 75.0, "metro": 75.0, "tram": 130.0}       # … and no bend in a line
SPIKE = 145.0               # degrees at one point of a line: it turns back there, no train goes round that
KINK = {"rail": 150.0, "metro": 100.0, "tram": 0.0}       # m: a kink drawn sharper gets this bend, up to KINK_OFF beside the map
KINK_OFF = 8.0
APART = {"rail": 4.0, "metro": 3.7, "tram": 3.0}          # m between two tracks at least, when the map draws them nearer
TWICE = 1.6                 # m: a line this near to another one all along is the same track drawn twice
NEARER = 0.4                # of APART: a line nearer to another one than this is no track beside it
BESIDE_FAR = 13.0           # m to a neighbour a track is laid parallel to
BESIDE_LONG = {"rail": 60.0, "metro": 60.0, "tram": 35.0}
BESIDE_DRIFT = 1.7          # m the distance to it may vary along the way (the map's own error on both lines)
JOIN_END, JOIN_LINE = 1.2, 1.2       # m: ends / an end and a line that were meant to meet
SHORT = 12.0                # m: a shorter piece that ends at the square's edge is not drawn
OFF_SAID = 3.0              # m: a track further than this from the map's line is named
LEAVES = 0.12               # m (and 1 : 250) a said turnout may bring its branch beside the branch's own given line
OVER = 2.5                  # m between the given heights of two tracks from which on one passes over the other
GIVEN_ON = 10.0             # m past the end of what is given that its heights and cant still count (the app's turnouts are not to
                            # the metre as long as the real ones)
CROSSING_NEAR = 30.0        # m a known level crossing may lie from where the street of the map crosses the track
FOOT = ("footway", "path", "cycleway", "steps", "pedestrian", "bridleway", "corridor")
DEG = 180.0 / math.pi


@dataclass
class Drawn:
    """What a track was made from. ``things``: the map's numbers; ``off`` / ``mean``: m it lies from the map's line at
    most / on average; ``family`` "rail" | "tram" | "metro"; ``spans``: [(from metre, to metre, "bridge" | "tunnel" |
    "cutting" | "embankment", the map's layer, its number)]; ``street``: it lies in a street; ``power``: how its trains get
    their current – (kind, volts, hertz), kind "wire" | "third rail" | "none" | "" = the map does not say; volts 0 = not said."""
    id: str
    things: tuple
    off: float = 0.0
    mean: float = 0.0
    family: str = "rail"
    spans: list = field(default_factory=list)
    street: bool = False
    power: tuple = ("", 0.0, 0.0)


@dataclass
class Beside:
    """Something of the railway the map gives a place (a signal, a platform, a milestone, a stop): ``track`` and ``m`` =
    the nearest track and its metre there ("" = none within 30 m), ``points`` = where it lies. ``area``: ``rings`` = its
    outlines, the largest first; a ring inside another one is an opening in it (stairs, a lift). ``points`` are the first
    ring's."""
    what: str
    track: str
    m: float
    points: tuple
    tags: dict
    thing: str
    area: bool = False
    rings: tuple = ()


@dataclass
class LevelCrossing:
    """A street or path over a track at its height. ``road`` = the street's number in the map, ``foot``: only for people
    on foot or bicycles; ``turn`` = degrees between them; ``source`` "map" or "guess" (they cross in the map without a
    common point)."""
    track: str
    m: float
    at: tuple
    road: str
    name: str
    foot: bool
    turn: float
    tags: dict
    source: str = "map"


@dataclass
class Pass:
    """A place where a street crosses a track at another height: ``over`` = the track lies above it."""
    track: str
    m: float
    at: tuple                   # (x, y)
    road: str                   # the map's thing
    name: str
    foot: bool
    over: bool
    low: bool                   # the street is said to go down there (a tunnel, a cutting)


@dataclass
class Rails:
    """The railway of a place. ``net``: the tracks (choices only); ``worked``: the same worked out; ``open``: stretches
    without ground of their own (``rail_bed.put``)."""
    net: N.Net
    worked: N.Worked | None = None
    drawn: dict = field(default_factory=dict)              # track id -> Drawn
    open: list = field(default_factory=list)
    level_crossings: list = field(default_factory=list)    # LevelCrossing: a street crosses at the track's height
    passes: list = field(default_factory=list)             # Pass: a street crosses over or under it
    high: list = field(default_factory=list)               # (upper track, its metre, lower track, its metre)
    bridges: list = field(default_factory=list)            # (track, from, to, over, (height at both ends)) – with the heights
    pins: list = field(default_factory=list)               # (street, (x, y), height it must have there) – with the heights
    beside: list = field(default_factory=list)             # Beside: signals, platforms, milestones, stops
    tunnels: list = field(default_factory=list)            # left out: (name, points, width)
    left_out: dict = field(default_factory=dict)           # words -> [count, metres]
    facts: list = field(default_factory=list)              # (piece, what, value, source, words, the map's number)
    notes: list = field(default_factory=list)
    country: str = ""
    country_from: str = "guess"
    given: dict = field(default_factory=dict)              # tracks whose line is known exactly: for ``given_height``

    @property
    def metres(self) -> float:
        return sum(w.length for i, w in self.worked.tracks.items() if "/" not in i) if self.worked else 0.0

    @property
    def summary(self) -> str:
        """What was found, in one line: "5 tracks (3.3 km), 1,500 V overhead line, 5 turnouts, 6 level crossings; …"."""
        n = [i for i in self.drawn if i in {t.id for t in self.net.tracks}]
        if not n:
            return "no railway"
        out = [f"{plural(sum(1 for f in self.facts if f[1] == 'use'), 'track')} ({self.metres / 1000.0:.1f} km)"]
        out += list(dict.fromkeys(power_words(self.drawn[i].power) for i in n if self.drawn[i].power[0] not in ("", "none")))
        t = sum(RT.POINTS[p.row].shape in ("simple", "three_way", "wye", "single_slip", "double_slip") for p in self.net.points)
        for k, what in ((t, "turnout"), (len(self.level_crossings), "level crossing"), (len(self.bridges), "bridge")):
            if k:
                out.append(plural(k, what))
        return ", ".join(out) + "; rails and sleepers: the usual ones (a guess)"

    def of(self, what: str) -> list:
        return [b for b in self.beside if b.what == what]


def power_words(power) -> str:
    kind, volts, hz = power
    if kind == "none":
        return "no wire"
    v = f"{volts:,.0f} V " if volts else ""
    return v + (f"{hz:g} Hz " if hz else "") + {"wire": "overhead line", "third rail": "third rail"}.get(kind, "")


def _amount(tags: dict, key: str) -> float:
    try:
        v = float(tags.get(key, "").partition(";")[0].strip())
    except ValueError:
        return 0.0
    return v if 0.0 < v < 1e5 else 0.0


def _power(tags: dict) -> tuple:
    kind = {"contact_line": "wire", "yes": "wire", "rail": "third rail", "4th_rail": "third rail", "third_rail": "third rail",
            "no": "none"}.get(tags.get("electrified", "").partition(";")[0].strip(), "")
    return (kind, _amount(tags, "voltage"), _amount(tags, "frequency")) if kind in ("wire", "third rail") else (kind, 0.0, 0.0)


def given_height(rails: Rails, track: str, p, d) -> float | None:
    """The height above the sea the owner of the railway gives for a track's rails at a place (None = not known)."""
    return _given_at(*rails.given[track], p, d, "heights") if track in rails.given else None


def _unit(v):
    d = math.sqrt(float(v[0] * v[0] + v[1] * v[1]))
    return np.array([v[0] / d, v[1] / d]) if d > 1e-12 else np.zeros(2)


def _turn(a, b) -> float:
    """Degrees from direction ``a`` to ``b``, + = to the left."""
    return math.atan2(float(a[0] * b[1] - a[1] * b[0]), float(a @ b)) * DEG


def _metres(p) -> np.ndarray:
    d = np.diff(p, axis=0)
    return np.concatenate([[0.0], np.cumsum(np.sqrt((d * d).sum(1)))])


def _along(p, step: float) -> np.ndarray:
    """The points of a chain of straights, and places between them no further apart than ``step``."""
    s = _metres(p)
    m = [np.linspace(a, b, max(1, math.ceil((b - a) / step)) + 1)[:-1] for a, b in zip(s, s[1:])]
    m = np.concatenate([*m, s[-1:]])
    return np.column_stack([np.interp(m, s, p[:, 0]), np.interp(m, s, p[:, 1])])


def _number(text) -> float | None:
    m = re.match(r"\s*([0-9]+(?:[.,][0-9]+)?)", str(text or ""))
    return float(m[1].replace(",", ".")) if m else None


def _speed(tags) -> float:
    """km/h of the tags (0 = not said)."""
    v = max((_number(tags.get(k)) or 0.0 for k in ("maxspeed", "maxspeed:forward", "maxspeed:backward")), default=0.0)
    if "mph" in str(tags.get("maxspeed", "")):
        v *= 1.609344
    return min(float(round(v)), 400.0) if v >= 5.0 else 0.0


# --------------------------------------------------------------------------------------------------------------------
# 1. the map's lines
# --------------------------------------------------------------------------------------------------------------------

def _incline(said: str) -> float:
    """"5%", "-35 per mille sign" … -> a share without its sign (0: nothing a number can be read from)."""
    m = re.fullmatch(r"\s*[-+]?\s*(\d{1,3}(?:[.,]\d{1,3})?)\s*([%‰])\s*", said)
    v = float(m.group(1).replace(",", ".")) / (100.0 if m.group(2) == "%" else 1000.0) if m else 0.0
    return v if v <= 0.5 else 0.0


class _Way:
    """One piece of the map's railway inside the square."""
    __slots__ = ("th", "p", "keys", "family", "gauge", "type", "use", "use_from", "speed", "rank", "span", "layer", "street",
                 "gauge_from", "given")

    def __init__(self, th, p, keys):
        self.th, self.p, self.keys = th, p, keys
        self.given = None                                  # its own line (``real_rails_given.Given``), taken as it is

    def like(self, p, keys) -> "_Way":
        w = _Way(self.th, np.asarray(p, float), list(keys))
        for k in self.__slots__[3:]:
            setattr(w, k, getattr(self, k))
        return w


class _Clean:
    def __init__(self, out: Rails, lines, rect, port, roads, given=None, gauge=1435):
        self.gauge = gauge
        self.out, self.rect = out, rect
        self.pieces = given.pieces if given is not None else {}
        self.ways: list = []
        self.road_keys = {}
        road_lines = []
        for th, p in roads:
            if is_tunnel(th.tags) or is_bridge(th.tags):
                continue
            for k in th.nodes:
                if k is not None:
                    self.road_keys.setdefault(k, th)
            if th.what not in ("footway", "path", "cycleway", "steps", "pedestrian", "track", "bridleway"):
                road_lines.append(p)
        self.road_a = np.vstack([p[:-1] for p in road_lines]) if road_lines else np.zeros((0, 2))
        self.road_b = np.vstack([p[1:] for p in road_lines]) if road_lines else np.zeros((0, 2))
        seen: set = set()
        twice = 0
        self.gauges_said: dict = {}
        for th, p in sorted(lines, key=lambda e: _order(e[0].id)):
            if th.what in TB.RAIL_NOT:
                _leave(out, TB.RAIL_NOT[th.what], 1, P.length(p))
                continue
            for q, own in P.clip_line(np.asarray(p, float), rect):
                keys = [(th.nodes[k] if k < len(th.nodes) and th.nodes[k] is not None else
                         ("p", round(float(a[0]), 2), round(float(a[1]), 2))) if k >= 0
                        else ("edge", round(float(a[0]), 2), round(float(a[1]), 2)) for k, a in zip(own, q)]
                # pieces that another line has too are drawn once
                cur, ids = [q[0]], [keys[0]]
                parts = []
                for i in range(1, len(q)):
                    pair = frozenset((keys[i - 1], keys[i]))
                    if len(pair) < 2:
                        continue
                    if pair in seen:
                        twice += 1
                        if len(cur) > 1:
                            parts.append((cur, ids))
                        cur, ids = [q[i]], [keys[i]]
                        continue
                    seen.add(pair)
                    cur.append(q[i])
                    ids.append(keys[i])
                if len(cur) > 1:
                    parts.append((cur, ids))
                for cur, ids in parts:
                    self._take(th, np.array(cur), ids, port)
        if twice:
            out.notes.append(f"{plural(twice, 'piece')} of railway {'is' if twice == 1 else 'are'} drawn twice in the map: taken "
                             "once.")
        for g, n in sorted(self.gauges_said.items()):
            out.notes.append(f"A gauge of {g} mm has no kind of track of its own: drawn as {n}.")
        self._join()
        self._more_tracks()

    def _take(self, th, p, keys, port):
        w = _Way(th, p, keys)
        w.given = self.pieces.get(th.id)
        tags = th.tags
        w.family, _words = TB.RAIL_FAMILY[th.what]
        for i in range(1, len(p) - 1) if w.given is None else ():                     # there and back again on one line: two pieces
            if abs(_turn(p[i] - p[i - 1], p[i + 1] - p[i])) > SPIKE:
                self._take(th, p[:i + 1], keys[:i + 1], port)
                self._take(th, p[i:], keys[i:], port)
                return
        w.layer = layer_of(tags)
        tunnel = is_tunnel(tags) and tags.get("tunnel") not in ("building_passage", "covered")
        if w.family == "metro" and (tunnel or (w.layer < 0 and not is_bridge(tags))):
            self.out.tunnels.append((tags.get("name", ""), tuple(map(tuple, p.tolist())), 4.0))
            _leave(self.out, "metro tunnels", 1, P.length(p))
            return
        w.span = "tunnel" if tunnel else "bridge" if is_bridge(tags) else \
            "embankment" if tags.get("embankment", "no") != "no" else "cutting" if tags.get("cutting", "no") != "no" else ""
        said = sorted({int(v) for v in re.findall(r"\d{3,4}", tags.get("gauge", ""))}, reverse=True)
        usual = self.gauge if th.what == "rail" and tags.get("highspeed") != "yes" else 1435
        w.gauge = said[0] if said else TB.GAUGE_USUAL.get(th.what, usual)
        near = min(TB.RAIL_GAUGES, key=lambda g: (abs(g - w.gauge), g))
        w.type = TB.RAIL_GAUGES[near]
        if abs(near - w.gauge) > TB.GAUGE_NEAR or (abs(near - w.gauge) > 12 and said):
            self.gauges_said[w.gauge] = f"{near:,} mm"
        if 1435 in said and 1000 in said:
            w.type, near = "two_gauges", 1435
        w.gauge = near
        w.gauge_from = "map" if any(abs(near - v) <= 12 for v in said) else "guess"
        w.speed = _speed(tags)
        self._use(w, port)
        self.ways.append(w)

    def _use(self, w: _Way, port):
        """What the track is for, and which kind lies there where that follows from it."""
        tags, th = w.th.tags, w.th
        service, usage = tags.get("service", ""), tags.get("usage", "")
        w.rank, w.use_from = 3, "map"
        w.street = False
        if w.family != "rail":
            w.use = "metro" if w.family == "metro" else "tram"
            w.rank = 1 if service else 3
            if w.family == "tram":
                w.street = not w.span and self._in_street(w)
                if not w.type:
                    w.type = "tram_street" if w.street else "tram_ballast"
            return
        fast = tags.get("highspeed") == "yes" or w.speed >= 250
        if service:
            w.rank = {"crossover": 2, "siding": 1}.get(service, 0)
            w.use = {"crossover": "side", "spur": "industry" if usage == "industrial" else "yard"}.get(service, "yard")
        elif fast:
            w.use, w.rank = "high_speed", 5
        elif usage == "main" and not 0 < w.speed < 100:
            w.use, w.rank = "main", 4
        elif usage in ("main", "branch"):
            w.use = "side"
        elif usage in ("industrial", "military", "test"):
            w.use, w.rank = "industry", 1
        else:
            w.use, w.use_from = "main" if w.speed >= 100 and w.gauge >= 1435 else "side", "guess"
        if w.gauge < 1435 and w.use in ("side", "yard"):
            w.use = "industry"
        if tags.get("rack", "no") != "no":
            w.use = "rack"
        elif w.use in ("side", "industry", "yard") and _incline(tags.get("incline", "")) > 0.03:
            w.use = "mountain"
        if port is not None and w.use in ("yard", "industry") and bool(np.mean(port(w.p[:, 0], w.p[:, 1])) >= 0.5):
            w.use, w.use_from = "port", "guess"
        if w.use in ("port", "industry", "yard") and not w.span and not w.type:
            w.street = tags.get("embedded") == "yes" or tags.get("embedded_rails", "no") != "no" or (
                w.use != "yard" and self._in_street(w))
            if w.street:
                w.type = "port_paved"

    def _in_street(self, w: _Way) -> bool:
        tags = w.th.tags
        if tags.get("highway") or tags.get("embedded") == "yes" or tags.get("embedded_rails", "no") != "no" \
                or tags.get("surface") in TB.SURFACES and tags.get("surface") not in ("grass", "gravel", "ballast", "ground"):
            return True
        if tags.get("surface") in ("grass", "gravel", "ballast") or not len(self.road_a):
            return False
        q = _along(w.p, 10.0)
        lo, hi = q.min(0) - 5.0, q.max(0) + 5.0
        k = (np.minimum(self.road_a, self.road_b) <= hi).all(1) & (np.maximum(self.road_a, self.road_b) >= lo).all(1)
        if not k.any():
            return False
        return float(np.mean(_far(q, self.road_a[k], self.road_b[k]) < 4.0)) > 0.5

    # ---- ends that were meant to meet
    def _join(self):
        count: dict = {}
        for w in self.ways:
            for k in w.keys:
                count[k] = count.get(k, 0) + 1
        ends = [(w, e) for w in self.ways for e in (0, -1) if w.given is None and count[w.keys[e]] == 1 and
                not (isinstance(w.keys[e], tuple) and w.keys[e][0] == "edge")]
        done = 0
        for w, e in ends:
            q, key = w.p[e], w.keys[e]
            best = None
            for o in self.ways:
                lo, hi = o.p.min(0) - JOIN_LINE, o.p.max(0) + JOIN_LINE
                if (q < lo).any() or (q > hi).any() or o.gauge != w.gauge or o.layer != w.layer:
                    continue
                d = np.sqrt(((o.p - q) ** 2).sum(1))
                for i in np.nonzero(d <= JOIN_END)[0].tolist():
                    if o.keys[i] != key and not (o is w and abs(i - (len(o.p) - 1 if e else 0)) < 3) and (
                            best is None or d[i] < best[0]):
                        best = (float(d[i]), o, i, None)
                if o is w:
                    continue
                a, b = o.p[:-1], o.p[1:]
                v = b - a
                t = np.clip(((q - a) * v).sum(1) / np.maximum((v * v).sum(1), 1e-12), 0.0, 1.0)
                far = np.sqrt(((a + t[:, None] * v - q) ** 2).sum(1))
                i = int(far.argmin())
                if far[i] <= JOIN_LINE and 0.0 < t[i] < 1.0 and (best is None or far[i] < best[0] - JOIN_END):
                    best = (float(far[i]), o, i, a[i] + t[i] * v[i])
            if best is None:
                continue
            _d, o, i, at = best
            done += 1
            if at is None:
                old, new = key, o.keys[i]
                for x in self.ways:
                    x.keys = [new if k == old else k for k in x.keys]
                w.p[e] = o.p[i]
            else:
                o.p = np.insert(o.p, i + 1, at, 0)
                o.keys = [*o.keys[:i + 1], key, *o.keys[i + 1:]]
                w.p[e] = at
        self.ways = [w for w in self.ways if len(set(w.keys)) > 1]
        if done:
            self.out.notes.append(f"{plural(done, 'track')} {'ends' if done == 1 else 'end'} in the map less than "
                                  f"{JOIN_LINE:.0f} m from another one without being joined to it: joined.")

    # ---- "tracks=2" on one line
    def _more_tracks(self):
        many = {}
        for n, w in enumerate(self.ways):
            v = _number(w.th.tags.get("tracks") or w.th.tags.get("passenger_lines"))
            if v and 2 <= v <= 8 and w.family != "metro":
                many[n] = int(v)
        if not many:
            return
        # each track drawn by itself: the number tells of its neighbours. Judged for all lines that are joined to each other
        # together – between turnouts a short line has its neighbours too near or too far to tell by itself
        group = {n: n for n in many}

        def top(n):
            while group[n] != n:
                n = group[n]
            return n
        first: dict = {}
        for n in many:
            for key in self.ways[n].keys:
                group[top(n)] = top(first.setdefault(key, n))
        seen: dict = {}
        for n in many:
            w = self.ways[n]
            q = _along(w.p, 15.0)
            others = [o for k, o in enumerate(self.ways) if k != n and (o.p.min(0) <= q.max(0) + 9).all() and
                      (o.p.max(0) >= q.min(0) - 9).all()]
            share = 0.0
            if others:
                d = _far(q, np.vstack([o.p[:-1] for o in others]), np.vstack([o.p[1:] for o in others]))
                share = float(np.mean((d > 2.0) & (d < 9.0)))
            long, beside = seen.get(top(n), (0.0, 0.0))
            here = float(_metres(w.p)[-1])
            seen[top(n)] = (long + here, beside + share * here)
        many = {n: v for n, v in many.items() if seen[top(n)][1] <= 0.4 * seen[top(n)][0]}
        if not many:
            return
        ends: dict = {}
        for n in many:
            for e in (0, -1):
                ends.setdefault(self.ways[n].keys[e], []).append((n, e))
        sign: dict = {}
        for n in sorted(many):
            if n in sign:
                continue
            sign[n], todo = 1, [n]
            while todo:
                a = todo.pop()
                for e in (0, -1):
                    for b, f in ends[self.ways[a].keys[e]]:
                        if b not in sign:
                            sign[b] = sign[a] if e != f else -sign[a]
                            todo.append(b)
        extra, place = [], {}
        for n, count in sorted(many.items()):
            w = self.ways[n]
            d = np.diff(w.p, axis=0)
            d = d / np.maximum(np.sqrt((d * d).sum(1)), 1e-9)[:, None]
            t = np.vstack([d[:1], d[:-1] + d[1:], d[-1:]])
            t = t / np.maximum(np.sqrt((t * t).sum(1)), 1e-9)[:, None]
            side = np.column_stack([-t[:, 1], t[:, 0]]) * sign[n]
            s = _metres(w.p)
            for k in range(1, count):
                q, keys = w.p + side * k * RT.USES[w.use].apart, [("n", k, key) for key in w.keys]
                keep = np.ones(len(q), bool)
                for e in (0, -1):
                    key = w.keys[e]
                    if any(b != n and many[b] > k for b, _f in ends[key]) or (isinstance(key, tuple) and key[0] == "edge"):
                        q[e] = place.setdefault(keys[e], q[e])
                        continue
                    if sum(key in o.keys for o in self.ways) > 1:        # it goes on as one track: they come together
                        keep &= np.abs(s - s[e]) > 45.0 * k
                        keep[e] = True
                        q[e], keys[e] = w.p[e], key
                if keep.sum() >= 2:
                    extra.append(w.like(q[keep], [key for key, v in zip(keys, keep) if v]))
        self.ways += extra
        self.out.notes.append(f"{plural(len(many), 'line')} of the map {'stands' if len(many) == 1 else 'stand'} for several "
                              "tracks beside each other: the others are drawn beside it, their places are a guess.")


def _far(q, A, B) -> np.ndarray:
    """m from every point ``q`` to the nearest of the straight pieces A-B."""
    v = B - A
    n2 = np.maximum((v * v).sum(1), 1e-12)
    out = np.empty(len(q))
    for i in range(0, len(q), 500):
        w = q[i:i + 500, None] - A[None]
        t = np.clip((w * v[None]).sum(2) / n2, 0.0, 1.0)
        e = w - t[..., None] * v[None]
        out[i:i + 500] = np.sqrt((e * e).sum(2).min(1))
    return out


def _leave(out: Rails, words: str, n: int = 1, metres: float = 0.0) -> None:
    e = out.left_out.setdefault(words, [0, 0.0])
    e[0] += n
    e[1] += metres


def _order(i: str) -> tuple:
    return tuple(int(v) if v.isdigit() else v for v in re.split(r"(\d+)", str(i)))


# --------------------------------------------------------------------------------------------------------------------
# 2. what meets where
# --------------------------------------------------------------------------------------------------------------------

@dataclass
class _Run:
    """One track to be: the map's points from end to end. ``ends``: per end what it is ("free", "edge", "loose" = it lies
    on another track without a turnout, ("points", joint), ("wye", joint, side), ("table", number))."""
    n: int
    steps: list                 # [(way number, from point, to point)]
    keys: list
    p: np.ndarray
    closed: bool = False
    ends: list = field(default_factory=lambda: ["free", "free"])
    family: str = "rail"
    gauge: int = 1435
    use: str = "side"
    use_from: str = "map"
    type: str = ""
    speed: float = 0.0
    speed_from: str = "guess"
    rank: float = 0.0
    name: str = ""
    street: bool = False
    things: tuple = ()
    spans: list = field(default_factory=list)              # [(first point, last point, what, layer, thing)]
    ideal: "_Ideal | None" = None
    length: float = 0.0
    slower: tuple = ()                                     # (the speed asked for, what its bends are made for)
    hosts: list = field(default_factory=list)              # the runs it leaves
    cut: list = field(default_factory=lambda: [0.0, 0.0])  # m taken off its ends on purpose
    twin: int | None = None                                # the run it was only drawn twice of
    given: bool = False                                    # (most of) its line is given: nothing of it is fitted


@dataclass
class _Joint:
    """A turnout to be: ``host`` = the run that goes straight on (its number, None = a wye), ``branches`` = [(run, end)]."""
    key: object
    at: np.ndarray
    kind: str                   # "simple" | "three_way" | "wye"
    host: int | None = None
    stem: tuple = ()            # a wye's: (run, end)
    branches: list = field(default_factory=list)
    tags: dict = field(default_factory=dict)
    thing: str = ""
    # when it is laid:
    row: str = ""
    row_from: str = "guess"
    pid: str = ""
    way: int = 1
    hand: str = "left"
    m: float = 0.0


class _Graph:
    def __init__(self, out: Rails, ways: list, marks: dict, tables: list):
        self.out, self.ways, self.marks = out, ways, marks
        self.at: dict = {}                                 # key -> [(way, point)]
        for n, w in enumerate(ways):
            for i, k in enumerate(w.keys):
                self.at.setdefault(k, []).append((n, i))
        self.mate: dict = {}
        self.joints: list = []
        self.slips: dict = {}                              # key -> ("single" | "double", "map" | "guess")
        self.table_at = {}
        for n, (_c, _r, keys) in enumerate(tables):
            for k in keys:
                self.table_at[k] = n
        waiting = []
        self.loose: set = set()
        for key in sorted(self.at, key=str):
            arms = self._arms(key)
            if key in self.table_at or len(arms) < 2:
                continue
            waiting += self._meet(key, arms)
        self.runs: list = []
        self._trace()
        for r in self.runs:
            r.given = any(ways[n].given is not None for n, _i, _j in r.steps)
        for key, kind, host, stem, branches, tags, thing in waiting:
            self._joint(key, kind, host, stem, branches, tags, thing)

    def _arms(self, key) -> list:
        out = []
        for n, i in self.at[key]:
            if i < len(self.ways[n].keys) - 1:
                out.append((n, i, 1))
            if i > 0:
                out.append((n, i, -1))
        return out

    def _look(self, arm, far: float) -> np.ndarray:
        """The direction a line leaves in: towards its place ``far`` metres on."""
        n, i, d = arm
        a = here = self.ways[n].p[i]
        left = far
        for _ in range(60):
            w = self.ways[n]
            j = i + d
            q = w.p[j]
            v = q - here
            long = math.sqrt(float(v @ v))
            if long >= left:
                return _unit(here + v * (left / long) - a)
            left -= long
            here, i = q, j
            if 0 < i < len(w.keys) - 1 and len(self.at[w.keys[i]]) == 1:
                continue
            u = _unit(v)
            best = None
            for m, k, e in self._arms(w.keys[i]):          # past another meeting place: the straightest way on
                if (m, k, e) == (n, i, -d):
                    continue
                x = _unit(self.ways[m].p[k + e] - q)
                g = abs(_turn(u, x))
                if g < 60 and (best is None or g < best[0]):
                    best = (g, m, k, e)
            if best is None:
                break
            _g, n, i, d = best
        return _unit(here - a)

    def _meet(self, key, arms) -> list:
        W = [self.ways[a[0]] for a in arms]
        family = "tram" if all(w.family == "tram" for w in W) else "rail"
        look, sharp, fold = LOOK[family], SHARP[family], FOLD[family]
        D = [self._look(a, look) for a in arms]
        thing, tags = self.marks.get(key, ("", {}))
        n = len(arms)
        bend = np.full((n, n), 999.0)                      # degrees a train would turn from arm i into arm j
        for i in range(n):
            for j in range(n):
                if i != j and W[i].gauge == W[j].gauge:
                    bend[i, j] = abs(_turn(-D[i], D[j]))

        def pair(i, j):
            self.mate[arms[i]], self.mate[arms[j]] = arms[j], arms[i]

        if n == 2:
            near = [W[i].p[a[1] + a[2]] - W[i].p[a[1]] for i, a in enumerate(arms)]      # (a tight ring: only point to point)
            if bend[0, 1] <= fold or bend[0, 1] < 999.0 and abs(_turn(-near[0], near[1])) <= 0.6 * fold:
                pair(0, 1)
            else:
                self.loose |= {arms[0], arms[1]}
            return []
        switch = tags.get("railway:switch", "")
        if n == 4:                                         # two lines that cross
            o = sorted(range(4), key=lambda i: math.atan2(D[i][1], D[i][0]))
            if max(bend[o[0], o[2]], bend[o[1], o[3]]) <= sharp:
                pair(o[0], o[2])
                pair(o[1], o[3])
                if W[0].gauge == W[1].gauge == W[2].gauge == W[3].gauge and tags.get("railway") == "switch":
                    self.slips[key] = ("single" if switch == "single_slip" else "double",
                                       "map" if switch in ("single_slip", "double_slip") else "guess")
                return []
        # the way all others leave from, and the one that runs on straight from it
        stem = min(range(n), key=lambda i: (round(max(v for j, v in enumerate(bend[i]) if j != i), 3), arms[i]))
        out = []
        left = set(range(n))
        if n == 3 and max(v for j, v in enumerate(bend[stem]) if j != stem) <= sharp:
            a, b = [j for j in range(3) if j != stem]
            side = tags.get("railway:turnout_side", "")
            if switch == "wye" or side == "wye":
                left_, right = (a, b) if _turn(-D[stem], D[a]) > _turn(-D[stem], D[b]) else (b, a)
                return [(key, "wye", None, arms[stem], [arms[left_], arms[right]], tags, thing)]

            def score(j):
                s = bend[stem, j] + 4.0 * min(abs(W[j].rank - W[stem].rank), 3) - 10.0 * (W[j].th.id == W[stem].th.id)
                if side in ("left", "right"):
                    other = a if j == b else b
                    is_left = _turn(-D[stem], D[j]) > _turn(-D[stem], D[other])
                    s += 1000.0 * (is_left == (side == "left"))
                return (s, arms[j])
            on = min((a, b), key=score)
            pair(stem, on)
            left -= {stem, on}
        else:
            while len(left) >= 2:
                i, j = min(((i, j) for i in left for j in left if i < j), key=lambda e: (bend[e], arms[e[0]], arms[e[1]]))
                if bend[i, j] > (sharp if n > 3 or len(left) < n else fold):
                    break
                pair(i, j)
                left -= {i, j}
        more: dict = {}
        for x in sorted(left, key=lambda i: arms[i]):
            hosts = [i for i in range(n) if arms[i] in self.mate and bend[x, i] <= sharp]
            if not hosts:
                self.loose.add(arms[x])
                continue
            s = min(hosts, key=lambda i: (bend[x, i], arms[i]))
            more.setdefault(s, []).append(x)
        for s, xs in more.items():
            sides = [_turn(-D[s], D[x]) for x in xs]
            on = _turn(-D[s], D[arms.index(self.mate[arms[s]])])
            if len(xs) == 2 and family == "rail" and min(sides) < on < max(sides) and (
                    switch in ("three_way", "") and n == 4):
                xs = [x for _v, x in sorted(zip(sides, xs), reverse=True)]
                out.append((key, "three_way", arms[s], (), [arms[x] for x in xs], tags, thing))
                continue
            out += [(key, "simple", arms[s], (), [arms[x]], tags, thing) for x in xs]
        return out

    # ---- from end to end
    def _trace(self):
        self.of: dict = {}                                 # arm -> (run, how many of its points come before)
        arms = [(n, i, d) for n, w in enumerate(self.ways) for i in range(len(w.keys)) for d in (1, -1)
                if 0 <= i + d < len(w.keys)]
        single = {(n, i, d) for n, i, d in arms if 0 < i < len(self.ways[n].keys) - 1 and
                  len(self.at[self.ways[n].keys[i]]) == 1}
        todo = [a for a in arms if a not in self.mate and a not in single] + [a for a in arms if a in self.mate]
        for first in todo:
            if first in self.of:
                continue
            closed = first in self.mate
            run = len(self.runs)
            n, i, d = first
            keys, pts, steps = [self.ways[n].keys[i]], [self.ways[n].p[i]], []
            self.of[first] = (run, 0)
            start = i
            end = None
            while True:
                w = self.ways[n]
                i += d
                keys.append(w.keys[i])
                pts.append(w.p[i])
                back = (n, i, -d)
                self.of[back] = (run, len(keys) - 1)
                if 0 < i < len(w.keys) - 1 and len(self.at[w.keys[i]]) == 1:
                    self.of[(n, i, d)] = (run, len(keys) - 1)
                    continue
                steps.append((n, start, i))
                go = self.mate.get(back)
                if go is None:
                    end = back
                    break
                if go in self.of:
                    break
                n, i, d = go
                start = i
                self.of[go] = (run, len(keys) - 1)
            r = _Run(run, steps, keys, np.array(pts), closed)
            if not closed:
                r.ends = [self._end(first), self._end(end)]
            self.runs.append(r)
        for r in self.runs:
            self._name(r)

    def _end(self, arm):
        key = self.ways[arm[0]].keys[arm[1]]
        if key in self.table_at:
            return ("table", self.table_at[key])
        if isinstance(key, tuple) and key[0] == "edge":
            return "edge"
        return "loose" if arm in self.loose else "free"

    def _name(self, r: _Run):
        """What most of a run is, becomes the run."""
        r.length = P.length(r.p)
        by: dict = {}
        at = 0
        for n, i, j in r.steps:
            w = self.ways[n]
            a, b = sorted((i, j))
            m = P.length(w.p[a:b + 1])
            for what, v in (("use", (w.use, w.use_from)), ("speed", w.speed), ("type", (w.type, w.street)), ("rank", w.rank),
                            ("gauge", w.gauge), ("family", w.family),
                            ("name", (w.th.tags.get("railway:track_ref") or "", w.th.tags.get("name") or ""))):
                e = by.setdefault(what, {})
                e[v] = e.get(v, 0.0) + m
            if w.span or w.layer:
                r.spans.append((at, at + b - a, w.span, w.layer, w.th.id))
            at += b - a

        def most(what):
            return max(by[what].items(), key=lambda e: (e[1], str(e[0])))[0]
        r.use, r.use_from = most("use")
        said = {v: m for v, m in by["speed"].items() if v}
        if said:
            r.speed, r.speed_from = max(said.items(), key=lambda e: (e[1], e[0]))[0], "map"
        r.type, r.street = most("type")
        r.gauge, r.family = most("gauge"), most("family")
        # Choose the regional design after the run's use and gauge are known.
        # Leave specific choices (dual gauge, embedded rails) alone.
        if r.type == TB.RAIL_GAUGES[r.gauge]:
            local = RT.COUNTRIES[self.out.country].type_of(r.use)
            if round(RT.TYPES[local].gauge * 1000) == r.gauge:
                r.type = ""  # the country's usual track
            elif not r.type:
                r.type = "plain"  # standard gauge on a normally narrow line
        r.rank = sum(v * m for v, m in by["rank"].items()) / max(r.length, 1e-9)
        ref, name = most("name")
        r.name = f"Track {ref}" if ref else name
        r.things = tuple(dict.fromkeys(self.ways[n].th.id for n, _i, _j in r.steps))

    def _joint(self, key, kind, host, stem, branches, tags, thing):
        j = _Joint(key, None, kind, tags=tags, thing=thing)
        a = host or stem
        j.at = self.ways[a[0]].p[a[1]]
        if host:
            j.host = self.of[host][0]
        else:
            j.stem = self._which(stem)
        n = len(self.joints)
        self.joints.append(j)
        for k, b in enumerate(branches):
            run, e = self._which(b)
            j.branches.append((run, e))
            self.runs[run].ends[e] = ("points", n, ("" if kind == "simple" else ("left", "right")[k]))
        if stem:
            run, e = j.stem
            self.runs[run].ends[e] = ("stem", n, "")

    def _which(self, arm) -> tuple:
        """(the run that begins or ends with this arm, which end)."""
        run, before = self.of[arm]
        return run, 0 if before == 0 else 1


# --------------------------------------------------------------------------------------------------------------------
# 3. a run as a railway line
# --------------------------------------------------------------------------------------------------------------------

@dataclass
class _Ideal:
    """A line by its corners: ``P`` = [start, corner …, end] (closed: corners only), a radius and (before, after) per corner."""
    P: list
    R: list
    T: list
    closed: bool = False
    line: L.Line | None = None

    def __post_init__(self):
        if self.line is None:
            self.line = L.from_corners(self.P, self.R, self.T, None, self.closed)

    def turned(self) -> "_Ideal":
        return _Ideal(self.P[::-1], self.R[::-1], [t[::-1] for t in self.T[::-1]])

    def part(self, a: float, b: float) -> "_Ideal":
        return _of_line(self.line.part(a, b))


def _of_line(ln: L.Line) -> _Ideal:
    C, R, T = MK._corners_of(ln)
    return _Ideal([ln.start[:2], *C, ln.end[:2]], R, T)


def _of_fit(f: RF.Fit) -> _Ideal:
    by = {b.corner: b for b in f.line.bends}
    first = 0 if f.closed else 1
    R, T = [], []
    for i in range(len(f.radii)):
        b = by.get(i + first)
        R.append(b.r if b else f.radii[i])
        T.append((b.into, b.out) if b else (0.0, 0.0))
    return _Ideal(list(f.points), R, T, f.closed, f.line)


def _off(line: L.Line, q) -> np.ndarray:
    """m from the line to each of the points (past an end: from the end)."""
    _m, o, past = line.locate_near(q[:, 0], q[:, 1], 60.0)
    a, b = (np.where(np.isfinite(v), v, 0.0) for v in (o, past))
    d = np.where(np.isfinite(o), np.sqrt(a ** 2 + b ** 2), 60.0)
    return np.minimum(d, 60.0)


def _really_off(lines, q) -> np.ndarray:
    """m from the nearest of the lines to each of the points, however far."""
    d = np.min([_off(ln, q) for ln in lines], 0)
    far = np.nonzero(d > 55.0)[0]
    if len(far):
        c = [ln.at(np.linspace(0.0, ln.length, max(2, int(ln.length / 5.0) + 1)))[0] for ln in lines]
        d[far] = np.min([_far(q[far], a[:-1], a[1:]) for a in c], 0)
    return d


def _connect(a, b, rule):
    """(corners, radii, transitions) of the bends from place ``a`` (x, y, direction) to ``b``."""
    ln = L.connect(a, b, rule)
    return [ln.corners[v.corner] for v in ln.bends], [v.r for v in ln.bends], [(v.into, v.out) for v in ln.bends], ln


def _fit(p, use: str, speed: float, within: float = WITHIN) -> _Ideal:
    if len(p) == 2:
        return _Ideal([tuple(p[0]), tuple(p[1])], [], [])
    return _of_fit(RF.fit(p, within, use, speed, False, (False, False)))


def _place_of(r) -> list:
    """Where a run lies, whichever way it was drawn: decides between two that are as good."""
    return min(np.round(r.p, 3).tolist(), np.round(r.p[::-1], 3).tolist())


class _Lines:
    """Every run's own line, one after the other: the important and long ones first, the others beside them."""

    def __init__(self, runs: list, use_of, ways=()):
        self.done: list = []                               # (run, line, box)
        self.twice: list = []
        self.kept: set = set()                             # corners that go with a neighbour's: never eased by themselves
        order = sorted(runs, key=lambda r: (r.family != "rail", -(r.rank >= 3), -round(r.length), _place_of(r)))
        for r in [r for r in order if r.given and not r.closed and len(r.p) > 1]:
            try:
                r.ideal = _given_line(r, ways)
                self.done.append((r, r.ideal.line, r.ideal.line.box(BESIDE_FAR)))
            except RailError:
                r.given = False
        for r in order:
            if r.ideal is not None:
                continue
            rule = N.rule_for(RT.USES[r.use], use_of(r))
            p, back = _same_way(_clean_points(r.p), r.closed)
            self.kept = set()
            G = self._one(r, p, use_of(r), rule)
            if G is not None:
                G = _to_its_ends(_eased(G, _along(p, 6.0), rule, KINK[r.family], self.kept), p)
                r.ideal = G.turned() if back else G
                self.done.append((r, r.ideal.line, r.ideal.line.box(BESIDE_FAR)))

    def _one(self, r: _Run, p, speed: float, rule) -> _Ideal | None:
        if len(p) < 2:
            return None
        if r.closed:
            try:
                got = _of_fit(RF.fit(p, WITHIN, r.use, speed, True))
                if got.closed:
                    return got
            except RailError:
                pass
            return None
        try:
            got = self._beside(r, p, speed, rule)
            if got is not None:
                return got
            if self.twice and self.twice[-1] is r:
                return None
        except RailError:
            pass
        try:
            return _fit(p, r.use, speed)
        except RailError:
            return None

    def _beside(self, r: _Run, p, speed: float, rule) -> _Ideal | None:
        """The line of a run that lies beside others for a good part of its way (None: it does not)."""
        q = _along(p, 10.0)
        s = _metres(q)
        n = len(q)
        need = min(BESIDE_LONG[r.family], max(0.5 * s[-1], 25.0))
        if s[-1] < 25.0:
            return None
        lo, hi = q.min(0), q.max(0)
        O = np.full(n, np.inf)
        who = np.full(n, -1)
        M = np.zeros(n)
        found = []
        t = np.gradient(q, axis=0)
        t /= np.maximum(np.sqrt((t * t).sum(1)), 1e-9)[:, None]
        for k, (_r, ln, box) in enumerate(self.done):
            if box[0] > hi[0] or box[2] < lo[0] or box[1] > hi[1] or box[3] < lo[1]:
                continue
            m, o, past = ln.locate_near(q[:, 0], q[:, 1], BESIDE_FAR)
            ok = np.isfinite(o) & (np.abs(np.where(np.isfinite(o), o, 99.0)) < BESIDE_FAR) & (past <= 0.0)
            if not ok.any():
                continue
            _p, d, _k = ln.at(m)
            c = (d * t).sum(1)
            ok &= np.abs(c) > 0.985
            o = np.where(c > 0, o, -o)                     # + = this run lies to the left of the other track
            found.append((k, m, np.where(ok, o, np.inf)))
            near = ok & (np.abs(np.where(ok, o, 99.0)) < np.abs(O) - 1e-9)
            O[near], who[near], M[near] = o[near], k, m[near]
        if not found:
            return None
        # drawn twice: on another one from end to end
        if s[-1] > 30.0 and r.family != "tram":
            on = max((float((np.abs(o) < TWICE).mean()), -k) for k, _m, o in found)
            for k, _m, o in found:                         # (or it touches the other one, joined to nothing: no two tracks do)
                near = float((np.abs(o) < 0.8 * APART[r.family]).mean())
                v = o[np.isfinite(o)]
                if near > 0.75 and (np.abs(v).min() < 0.4 or v.min() < 0.0 < v.max()) and \
                        not any(isinstance(e, tuple) for e in r.ends):
                    on = max(on, (1.0 + near, -k))
            if on[0] > 0.9:
                self.twice.append(r)
                r.twin = self.done[-on[1]][0].n
                return None
        parts = self._stretches(q, s, found, need)
        if not parts:
            return None
        P_, R_, T_ = [], [], []
        last = None                                        # the place and direction the line has reached
        at = 0
        for i, j, k, o, m0, m1 in parts:
            base = self.done[k][1]
            ln = base.part(m0, m1).beside(o)
            C, R, T = MK._corners_of(ln)
            self.kept |= {_spot(c) for c in C}
            free = q[at:i + 1]
            if last is None:
                if i > 0:
                    c0, r0, t0 = self._approach(free, ln.start, r.use, speed, rule)
                    P_ += c0
                    R_ += r0
                    T_ += t0
                else:
                    P_.append(ln.start[:2])
            else:
                c0, r0, t0, got = _connect(last, ln.start, rule)
                inner = free[1:-1]
                if len(inner) and float(_off(got, inner).max()) > 1.6 * WITHIN and _metres(free)[-1] > 60.0:
                    f = _of_fit(RF.fit(np.vstack([[last[:2]], inner, [ln.start[:2]]]), WITHIN, r.use, speed, False, (True, True)))
                    c0, r0, t0 = [last[:2], *f.P[1:-1], ln.start[:2]], [0.0, *f.R, 0.0], [(0.0, 0.0), *f.T, (0.0, 0.0)]
                P_ += c0
                R_ += r0
                T_ += t0
            P_ += C
            R_ += R
            T_ += T
            last, at = ln.end, j
        if at < n - 1:
            x, y, h = last
            c0, r0, t0 = self._approach(q[at:][::-1], (x, y, h + math.pi), r.use, speed, rule)
            P_ += c0[::-1]
            R_ += r0[::-1]
            T_ += [v[::-1] for v in t0[::-1]]
        else:
            P_.append(last[:2])
        got = _Ideal(*_laid_out(P_, R_, T_, rule))
        if float(_off(got.line, q).max()) > 3.0 * WITHIN:
            return None
        return got

    def _stretches(self, q, s, found, need) -> list:
        """[(first place, last place, which line, m to the left of it, from its metre, to its metre)] along the run."""
        n = len(q)
        least = {k: APART[self.done[k][0].family] for k, _m, _o in found}
        free = np.ones(n, bool)
        out = []
        while True:
            best = None
            for k, m, o in found:
                i = 0
                while i < n:
                    if not free[i] or not np.isfinite(o[i]) or abs(o[i]) < NEARER * least[k]:
                        i += 1
                        continue
                    lo = hi = o[i]
                    j = i
                    while j + 1 < n and free[j + 1] and np.isfinite(o[j + 1]) and max(hi, o[j + 1]) - min(lo, o[j + 1]) <= \
                            BESIDE_DRIFT and abs(o[j + 1]) > NEARER * least[k] and abs(m[j + 1] - m[j]) < 40.0:
                        j += 1
                        lo, hi = min(lo, o[j]), max(hi, o[j])
                    if s[j] - s[i] >= need:
                        mean = abs(float(np.median(o[i:j + 1])))
                        key = (s[j] - s[i]) - 12.0 * mean        # (the nearer neighbour, when both go as far)
                        if best is None or key > best[0]:
                            best = (key, i, j, k)
                        i = j
                    i += 1
            if best is None:
                break
            _key, i, j, k = best
            m, o = next((m, o) for a, m, o in found if a == k)
            free[max(i - 3, 0):j + 4] = False
            bent = np.abs(self.done[k][1].k(m[i:j + 1])) > 1e-9
            if not bent.all():                             # not from the middle of the other one's bend on
                a, b = int(np.argmin(bent)), int(np.argmin(bent[::-1]))
                most = 0.3 * (s[j] - s[i])
                a = 0 if i <= 2 or s[i + a] - s[i] > most else a          # (to its own end it goes with the other one)
                b = 0 if j >= n - 3 or s[j] - s[j - b] > most else b
                if s[j - b] - s[i + a] >= 0.5 * need:
                    i, j = i + a, j - b
            v = float(np.median(o[i:j + 1]))
            v = self._room(v, k, found, i, j, least)
            out.append((i, j, k, v, float(m[i]), float(m[j])))
        got: list = []
        for e in sorted(out):                              # twice beside the same one, as far off: all along
            last = got[-1] if got else None
            if last and last[2] == e[2] and abs(last[3] - e[3]) < 0.6 and s[e[0]] - s[last[1]] < 80.0 and \
                    (last[5] - last[4]) * (e[4] - last[5]) > 0.0:
                v = last[3] if last[1] - last[0] >= e[1] - e[0] else e[3]
                got[-1] = (last[0], e[1], e[2], v, last[4], e[5])
            else:
                got.append(e)
        return [(i, j, k, v, a, b) for i, j, k, v, a, b in got if abs(b - a) > 5.0]

    def _room(self, v, k, found, i, j, least) -> float:
        """The distance ``v`` rounded to 5 cm, and far enough from the tracks on both sides."""
        side = 1.0 if v > 0 else -1.0
        v = side * max(abs(round(v * 20.0) / 20.0), least[k])
        for a, _m, o in found:
            if a == k:
                continue
            w = o[i:j + 1]
            w = w[np.isfinite(w)]
            if len(w) < 0.5 * (j + 1 - i):
                continue
            gap = float(np.median(w))
            if gap * v < 0:                                # between the two
                wide = abs(v) + abs(gap)
                if abs(gap) < least[a] or abs(v) < least[k]:
                    v = side * max(min(abs(v), wide - least[a]), 0.5 * wide if wide < least[a] + least[k] else least[k])
        return v

    @staticmethod
    def _approach(free, to, use, speed, rule) -> tuple:
        """From the free points to a place (x, y, direction) where the line is given: ([start, corner …], radii,
        transitions)."""
        a, u = np.array(to[:2]), L.unit(to[2])
        v = free - a
        along, beside = v @ u, u[0] * v[:, 1] - u[1] * v[:, 0]
        if np.abs(beside).max() <= WITHIN and along[0] < -0.5:
            return [tuple(a + along[0] * u)], [], []
        best = None
        far = -float(along[0])
        for b in np.linspace(0.0, max(0.95 * far, 0.0), 24)[1:]:
            c = a - b * u
            d = free[0] - c
            if d @ u >= 0:
                continue
            off = float(_far(free, np.array([free[0], c]), np.array([c, a])).max())
            if best is None or off < best[0]:
                best = (off, c)
        if best is not None and best[0] <= WITHIN:
            turn = abs(float(L.wrap(L.direction(*(best[1] - free[0])) - to[2])))
            rr, i, o = rule(turn, min(math.sqrt(float(((best[1] - free[0]) ** 2).sum())),
                                      math.sqrt(float(((a - best[1]) ** 2).sum()))), 0.0)
            return [tuple(free[0]), tuple(best[1])], [rr], [(i, o)]
        f = _of_fit(RF.fit(np.vstack([free[:-1], [to[:2]]]), WITHIN, use, speed, False, (False, True)))
        return [*f.P[:-1], to[:2]], [*f.R, 0.0], [*f.T, (0.0, 0.0)]


def _laid_out(C, R, T, rule) -> tuple:
    """Corners without the ones that are none (on each other, straight through); radii still open get the rule's."""
    P_ = [np.array(c, float) for c in C]
    keep, r, t = [P_[0]], [], []
    for i in range(1, len(P_)):
        end = i == len(P_) - 1
        d = P_[i] - keep[-1]
        if float(d @ d) < 1e-4:
            if end and len(keep) > 1:
                keep[-1] = P_[i]
                r, t = r[:-1], t[:-1]
            continue
        keep.append(P_[i])
        if not end:
            r.append(R[i - 1])
            t.append(T[i - 1])
    out, rr, tt = [keep[0]], [], []
    for i in range(1, len(keep) - 1):
        a, b = keep[i] - out[-1], keep[i + 1] - keep[i]
        turn = float(L.wrap(L.direction(*b) - L.direction(*a)))
        if abs(turn) < 2e-6:
            continue
        if not r[i - 1]:
            r[i - 1], u, v = rule(turn, 0.5 * min(math.sqrt(float(a @ a)), math.sqrt(float(b @ b))), 0.0)
            t[i - 1] = (u, v)
        out.append(keep[i])
        rr.append(r[i - 1])
        tt.append(t[i - 1])
    return [tuple(map(float, c)) for c in [*out, keep[-1]]], rr, tt


def _eased(G: _Ideal, q, rule, kink: float = 0.0, kept=()) -> _Ideal:
    """The same line with its bends as wide as the use asks, where there is room and the map's points allow it: a map shows
    a corner's place, hardly ever its radius."""
    limit = max(float(_off(G.line, q).max()), 0.7 * WITHIN) + 0.05
    n = len(G.P)
    if kink and not G.closed:
        for c in [c for c in range(len(G.R)) if G.R[c] < 0.98 * kink and _spot(G.P[c + 1]) not in kept]:
            turn = abs(float(L.wrap(L.direction(*np.subtract(G.P[c + 2], G.P[c + 1])) -
                                    L.direction(*np.subtract(G.P[c + 1], G.P[c])))))
            if turn > 1.0:
                continue                                   # (a hook is a hook)
            try:
                new = _Ideal(G.P, [*G.R[:c], kink, *G.R[c + 1:]], [*G.T[:c], (0.0, 0.0), *G.T[c + 1:]])
            except RailError:
                continue
            off = float(_off(new.line, q).max())
            if all(v.share > 0.999 for v in new.line.bends) and off <= KINK_OFF:
                G, limit = new, max(limit, off + 0.05)
    for c in range(len(G.R)):
        a, i, b = G.P[(c - 1) % n if G.closed else c], G.P[c if G.closed else c + 1], G.P[(c + 1) % n if G.closed else c + 2]
        if _spot(i) in kept:
            continue
        turn = float(L.wrap(L.direction(*np.subtract(b, i)) - L.direction(*np.subtract(i, a))))
        want, into, out = rule(turn, 0.0, 0.0)
        if G.R[c] >= 0.98 * want or abs(turn) < 1e-5:
            continue
        for r, t in ((want, (into, out)), (want, (0.0, 0.0)), (0.7 * want + 0.3 * G.R[c], (0.0, 0.0)),
                     (0.4 * want + 0.6 * G.R[c], (0.0, 0.0))):
            try:
                new = _Ideal(G.P, [*G.R[:c], r, *G.R[c + 1:]], [*G.T[:c], t, *G.T[c + 1:]], G.closed)
            except RailError:
                continue
            if all(v.share > 0.999 for v in new.line.bends) and float(_off(new.line, q).max()) <= limit:
                G = new
                break
    return G


def _spot(p) -> tuple:
    return round(float(p[0]), 4), round(float(p[1]), 4)


def _one_bend(a: tuple, b: tuple, R) -> list:
    """The widest single bend from one turnout's way out to another one's, no wider than the map's (a leg of a triangle):
    [(corners, radii, transitions)] with short transitions and without."""
    u, v = L.unit(a[2]), L.unit(b[2])
    w = np.subtract(b[:2], a[:2])
    den = float(v[0] * u[1] - v[1] * u[0])
    if abs(den) < 0.05 or not R:
        return []
    s, x = float(v[0] * w[1] - v[1] * w[0]) / den, float(u[0] * w[1] - u[1] * w[0]) / den
    if min(s, x) < 5.0:
        return []
    half = math.tan(0.5 * abs(float(L.wrap(L.direction(*-v) - L.direction(*u)))))
    if half < 0.02:
        return []
    wide = min((min(s, x) - 0.5) / half, 1.05 * max(R))
    if wide < 0.8 * min(R):
        return []
    P_ = [tuple(map(float, np.array(a[:2]) + s * u))]
    ramp = float(math.floor(min(30.0, 0.15 * min(s, x))))
    return [(P_, [wide], [(0.0, 0.0)]), (P_, [min(wide, (min(s, x) - 0.5 - 0.5 * ramp) / half)], [(ramp, ramp)])]


def _shared(before, P_, R, T, after, low: float) -> tuple:
    """Radii and transitions where two bends want the same piece of straight: the tight one keeps its own, the wide one gives
    way (first its transitions). ``before`` / ``after`` = the places the line comes from and goes to (None: P_ has them)."""
    C = [*([before] if before is not None else []), *P_, *([after] if after is not None else [])]
    if len(C) != len(R) + 2:
        return R, T
    C = np.array(C, float)
    d = np.diff(C, axis=0)
    long = np.sqrt((d * d).sum(1))
    if (long < 1e-6).any():
        return R, T
    h = np.arctan2(d[:, 1], d[:, 0])
    tan = np.abs(np.tan(0.5 * np.remainder(np.diff(h) + math.pi, 2.0 * math.pi) - 0.5 * math.pi))
    R, T = [r if r else low for r in R], [t if t else (0.0, 0.0) for t in T]

    def need(c):
        return R[c] * tan[c] + 0.5 * max(T[c])
    for c in sorted(range(len(R)), key=lambda c: -R[c]):
        room = min(long[c] - (need(c - 1) if c else 0.0), long[c + 1] - (need(c + 1) if c + 1 < len(R) else 0.0))
        if need(c) > room - 0.01:
            T[c] = (0.0, 0.0)
            if need(c) > room - 0.01 and tan[c] > 1e-9:
                R[c] = min(R[c], max((room - 0.01) / tan[c], min(R[c], 1.05 * low)))
    return R, T


def _room_at(G: _Ideal, e: int, least: float = 12.0):
    """The straight at end ``e`` (0 / -1) of a fitted line leaves some metres for the little turn where it meets a given one: its
    bend is made that much tighter, where it reaches too far."""
    a, b, c = (np.array(v, float) for v in (G.P[:3] if e == 0 else G.P[-1:-4:-1]))
    long = math.dist(a, b)
    half = math.tan(0.5 * abs(float(L.wrap(L.direction(*(c - b)) - L.direction(*(b - a))))))
    r, t = G.R[e], G.T[e]
    room = long - min(least, 0.3 * long)
    if half > 1e-9 and r * half + 0.5 * max(t) > room:
        G.T[e] = t = tuple(min(v, 0.5 * room) for v in t)
        G.R[e] = max((room - 0.5 * max(t)) / half, 0.25 * r)


def _given_line(r: _Run, ways: list) -> _Ideal:
    """The line of a run whose pieces are given; a piece of it that is the map's own is fitted and joined on."""
    parts = []
    for n, i, j in r.steps:
        w = ways[n]
        if w.given is None:
            q = _clean_points(w.p[min(i, j):max(i, j) + 1])
            G = _fit(q[::-1] if j < i else q, r.use, 0.0)
            for e in (0, -1) if G.R else ():
                nb = r.steps.index((n, i, j)) + (-1 if e == 0 else 1)
                if 0 <= nb < len(r.steps) and ways[r.steps[nb][0]].given is not None:
                    _room_at(G, e)
            ln = _Ideal(G.P, G.R, G.T).line
            s, x = ln.s, [ln.at(float(m)) for m in ln.s]
            h = [float(ln.heading(float(m))) for m in s]
            parts.append(GV.Given([GV.Row(float(ln.L[k]), float(ln.k0[k]), float(ln.k1[k]), (*map(float, x[k][0]), h[k]),
                                          (*map(float, x[k + 1][0]), h[k + 1])) for k in range(len(ln.L))]))
            continue
        a, b = sorted((w.given.metre(w.p[i]), w.given.metre(w.p[j])))
        part = w.given.cut(a, b)
        parts.append(part.turned() if j < i else part)
    return _Ideal(*GV.corners(parts))


def _room_for_turnouts(runs: list, joints: list, at):
    """Bends of a corner's kind keep off the places where turnouts lie (a turnout is made for a straight track): their
    radius gets smaller for it, never below what a turnout itself has. ``at(joint)`` -> where it begins, which way it goes."""
    for r in runs:
        mine = [j for j in joints if j.host == r.n and j.branches]
        G = r.ideal
        if G is None or r.given or G.closed or not mine or not G.R or len(G.P) != len(G.R) + 2:
            continue
        low, long = (25.0, 14.0) if r.family == "tram" else (190.0, 30.0)
        spots = []
        for j in mine:
            m, way = at(j, G.line)
            spots.append(tuple(sorted((m - way * 0.4 * 0.5 * long, m + way * long))))
        R, T = list(G.R), list(G.T)
        for c in range(len(R)):
            d0, d1 = L.direction(*np.subtract(G.P[c + 1], G.P[c])), L.direction(*np.subtract(G.P[c + 2], G.P[c + 1]))
            tan = math.tan(0.5 * abs(float(L.wrap(d1 - d0))))
            t = R[c] * tan + 0.5 * max(T[c] or (0.0, 0.0))
            if tan < 1e-6 or R[c] * tan > 60.0:
                continue
            mc = float(G.line.locate(*G.P[c + 1])[0])
            room = min([t, *((mc - b) if 0.5 * (a + b) < mc else (a - mc) for a, b in spots)])
            if room < t - 0.01:
                R[c], T[c] = max(room / tan, min(R[c], low)), (0.0, 0.0)
        if R != G.R:
            try:
                r.ideal = _Ideal(G.P, R, T)
            except RailError:
                pass


def _same_way(p, closed: bool) -> tuple:
    """(the points in an order that does not ask which way round the map drew the line, whether that is backwards)."""
    if len(p) < 2:
        return p, False
    if not closed:
        back = p[::-1].tolist() < p.tolist()
        return (p[::-1], True) if back else (p, False)
    ring = p[:-1] if float(((p[0] - p[-1]) ** 2).sum()) < 1e-9 else p
    x, y = ring[:, 0], ring[:, 1]
    back = float((x * np.roll(y, -1) - np.roll(x, -1) * y).sum()) < 0.0
    ring = ring[::-1] if back else ring
    k = min(range(len(ring)), key=lambda i: tuple(ring[i].tolist()))
    ring = np.roll(ring, -k, 0)
    return np.vstack([ring, ring[:1]]), back


def _to_its_ends(G: _Ideal, p) -> _Ideal:
    """The line as long as the map's: from its first point to its last one."""
    if G.closed:
        return G
    long = G.line.length
    first, last = (G.line.locate(*map(float, q)) for q in (p[0], p[-1]))
    a, b = float(first[0]), float(last[0])
    try:
        if a > 0.3 or b < long - 0.3:
            if b - a < 5.0:
                return G
            G = G.part(a if a > 0.3 else 0.0, b if b < long - 0.3 else long)
        P_ = [np.array(q, float) for q in G.P]
        for e, q, i, j in ((first, p[0], 0, 1), (last, p[-1], -1, -2)):
            if float(e[2]) > 0.01:                         # it ends before the map does: straight on
                u = P_[i] - P_[j]
                u = u / max(math.sqrt(float(u @ u)), 1e-9)
                P_[i] = P_[i] + u * max(float((q - P_[i]) @ u), 0.0)
        return _Ideal([tuple(map(float, q)) for q in P_], G.R, G.T)
    except RailError:
        return G


def _clean_points(p) -> np.ndarray:
    d = np.diff(p, axis=0)
    return p[np.concatenate([[True], (d * d).sum(1) > 0.0025])]


# --------------------------------------------------------------------------------------------------------------------
# 4. laid, with their turnouts
# --------------------------------------------------------------------------------------------------------------------

class _Build(N.Worked):
    """A net that grows track by track (``rail_net.Worked``'s own lines, nothing else of it)."""

    def __init__(self, country: str):
        self.net = N.Net(country)
        self.tracks = N._Known("track")
        self.nodes = N._Known("turnout")
        self.pts: dict = {}
        self._said, self._gear, self._refs, self.exits = [], {}, {}, {}

    def line_of(self, t: N.Track) -> tuple:
        U = RT.USES[t.use]
        return self._line(t, U, t.speed or U.speed)

    def add(self, t: N.Track, got: tuple) -> N.Laid:
        U = RT.USES[t.use]
        kind = RT.TYPES[t.type or RT.COUNTRIES[self.net.country].type_of(t.use)]
        w = self.tracks[t.id] = N.Laid(t, got[0], kind, U, t.speed or U.speed)
        w.lead = got[1]
        self.net = self.net.put(t)
        return w


def _branch_from(build: _Build, w: N.Laid, row, m: float, way: int, hand: str, side: str = "") -> tuple:
    """(x, y, direction) where a branch comes out of a turnout, without the turnout being in the net."""
    h = 1 if (side or hand) == "left" else -1
    _t, long, _r = RP.sizes(row, w.gauge)
    late = row.shift if row.shape == "three_way" and side == "right" else 0.0
    if row.shape == "wye":
        x, y, d = w.line.end if way > 0 else w.line.turned().end
        return L.Line(x, y, d, RP.branch_pieces(row, h, 0.5, w.gauge)).end
    add = ([(late, 0.0, 0.0)] if late else []) + RP.branch_pieces(row, h, 1.0, w.gauge)
    return w.line.part(m, m + way * (long + late + 10.0)).bent(add).end


class _Layer:
    def __init__(self, out: Rails, runs: list, joints: list, tables: list, marks, country: str, slips: dict, given=None):
        self.out, self.runs, self.joints, self.tables, self.marks = out, runs, joints, tables, marks
        self.given = given or GV.Known()
        self.country, self.slips = country, slips
        self.build = _Build(country)
        self.laid: dict = {}                               # run number -> track id (the part that holds its turnouts)
        self.also: dict = {}                               # run number -> ids of its short links
        self.free_ends = 0
        self.lost = 0

    def speed(self, r: _Run) -> float:
        return _run_speed(r)

    # ---- the order -----------------------------------------------------------------------------------------------------
    def hosts(self, r: _Run) -> set:
        out = set()
        for e in r.ends:
            if isinstance(e, tuple) and e[0] == "points":
                j = self.joints[e[1]]
                out.add(j.host if j.host is not None else j.stem[0])
        return out

    def go(self):
        for t, (c, _far, _k) in enumerate(self.tables):
            self.build.net = self.build.net.put(N.Points(f"d{t + 1}", c[3], at=(float(c[0]), float(c[1]), float(c[2]))))
        self.number = {}
        names = sorted((r for r in self.runs if r.ideal is not None),
                       key=lambda r: (r.family != "rail", -(r.rank >= 3), -round(r.length, 1), r.n))
        for k, r in enumerate(names):
            self.number[r.n] = f"t{k + 1}"
        todo = [r for r in names]
        gone = {r.n for r in self.runs if r.ideal is None}
        for r in names:                                    # what branched off a line that is not there ends by itself
            for e in (0, 1):
                v = r.ends[e]
                if isinstance(v, tuple) and v[0] == "points":
                    j = self.joints[v[1]]
                    if (j.host if j.host is not None else j.stem[0]) in gone:
                        r.ends[e] = "loose"
        while todo:
            ready = [r for r in todo if not (self.hosts(r) - self.laid.keys())]
            if not ready:                                  # they wait for each other: one is laid without its waiting ends
                r = max(todo, key=lambda r: (min(self._cuts(r).values(), default=0.0) >= 32.0, r.rank >= 3, r.length, -r.n))
                self._cut(r)
                todo.remove(r)
                continue
            for r in ready:
                todo.remove(r)
                self._lay(r)
        for r, e, base in getattr(self, "links", []):
            self._link(r, e, base)

    # ---- turnouts on a line that lies ----------------------------------------------------------------------------------
    def _rows(self, family: str) -> list:
        """The country's turnouts for a family of tracks."""
        if family == "tram":
            return [p for p in RT.POINTS.values() if p.shape == "simple" and p.street]
        head = {"NL": "NL ", "GB": "UK ", "US": "US "}.get(self.country, "")
        return [p for p in RT.POINTS.values() if p.shape == "simple" and not p.street and
                (p.id.startswith(head) if head else p.id[0].isdigit())]

    def _row_for(self, j: _Joint, w: N.Laid, r: _Run, end: int) -> tuple:
        """(row, where that comes from): the map's radius, else what the angle in the map says, else the usual one."""
        host = self.runs[j.host]
        rows = self._rows(host.family)
        said = _number(j.tags.get("railway:turnout_radius") or j.tags.get("railway:radius"))
        if said and said > 15:
            row = min(rows, key=lambda p: (abs(math.log(p.r / said)), p.n))
            return row.id, "map", f"the map's radius of {said:g} m"
        order = ("industry", "port", "yard", "tram", "side", "metro", "main", "high_speed")
        use = min((host.use, r.use), key=order.index)
        usual = RT.POINTS[RT.usual_points(use, self.country)]
        if host.family == "tram":
            usual = RT.POINTS["tram 50"]
        mate = r.ends[1 - end]
        if isinstance(mate, tuple) and mate[0] == "points" and r.length < 160.0:
            k = self.joints[mate[1]]                       # a link between two tracks: the same turnout at both ends
            if k.pid and k.kind == "simple" and RT.POINTS[k.row] in rows:
                return k.row, k.row_from, k.why
        # the angle, only where the map's line runs on straight after its first point: a point far along cuts the corner
        q = _clean_points(r.p if end == 0 else r.p[::-1])[:4]
        if len(q) > 2:
            m, o, past = w.line.locate_near(q[:, 0], q[:, 1], 40.0)
            if np.isfinite(o[:3]).all() and float(past[:3].max()) <= 0.0:
                x, y = np.abs(m[:3] - m[0]), np.abs(o[:3] - o[0])
                if x[1] > 18.0 and x[2] > x[1] + 12.0 and y[1] > 1.6:
                    one, two = y[1] / x[1], (y[2] - y[1]) / (x[2] - x[1])
                    slope = y[2] / x[2]
                    if two > 0 and abs(one / two - 1.0) < 0.2 and abs(math.log(slope * usual.n)) > 0.42:
                        near = min(rows, key=lambda p: (abs(math.log(slope * p.n)), p.r))
                        if near.id != usual.id and x[2] > 0.8 * RP.sizes(near, w.gauge)[1]:
                            return near.id, "map", f"the angle in the map (1 : {1.0 / slope:.0f})"
        return usual.id, "guess", "the usual one for such a track"

    def _aim(self, w: N.Laid, j: _Joint, r: _Run, end: int, side: str) -> float:
        """The metre of ``w`` where turnout ``j`` begins, so that its branch comes out on the run's own line."""
        row = RT.POINTS[j.row]
        t, long, _rest = RP.sizes(row, w.gauge)
        alpha = RP.angle(row)
        G = r.ideal if end == 0 else r.ideal.turned()
        q = None
        s = np.arange(0.0, min(G.line.length, 220.0), 1.0)
        p = G.line.at(s)[0]
        m, o, _past = w.line.locate_near(p[:, 0], p[:, 1], 14.0)
        o = np.abs(np.where(np.isfinite(o), o, 14.0))
        sn, cs = L.sc(alpha)
        more = 1.0
        for _ in range(2):                                 # past the turnout, and room for the bend that follows
            at = np.nonzero(o >= min((long - t + more) * sn / cs, 12.0))[0]
            if not len(at):
                break
            q = p[int(at[0])]
            if not np.isfinite(m[at[0]]):
                break
            _a, d, _k = w.line.at(float(m[at[0]]))
            _b, u, _k = G.line.at(float(s[at[0]]))
            turn = abs(abs(math.atan2(float(d[0] * u[1] - d[1] * u[0]), abs(float(d @ u)))) - alpha)
            more = 1.0 + min(max(RT.USES[r.use].r_min, row.r) * math.tan(0.5 * turn), 40.0)
        m0 = float(w.line.locate(j.at[0], j.at[1])[0])
        guess = m0 - j.way * 0.4 * t
        to = self._out_of(r.ends[1 - end]) if r.length < 160.0 and self._placed(r.ends[1 - end]) else None
        if to is not None:                                 # straight towards the turnout at its other end, if that lies
            far = math.dist(to[:2], j.at)
            q = np.array(to[:2]) + max(0.5 * far - 0.3 * long, 0.5) * L.unit(to[2])
        if q is None or not math.isfinite(float(q[0])):
            return guess
        mq, oq, _p = w.line.locate(q[0], q[1])
        x = float(mq) - j.way * (abs(float(oq)) * cs / sn + t)
        if abs(x - guess) > 2.5 * long:
            return guess
        if to is not None or float(np.abs(w.line.k(np.linspace(x, x + j.way * long * 1.5, 7))).max()) > 1e-7:
            for _ in range(7):                             # along a bent track: until its way out runs through that place
                e = _branch_from(self.build, w, row, x, j.way, j.hand, side)
                u = L.unit(e[2])
                v = q - np.array(e[:2])
                miss = float(u[0] * v[1] - u[1] * v[0]) * (1 if (side or j.hand) == "left" else -1)
                x -= j.way * max(min(miss * cs / sn, 25.0), -25.0)
                if abs(miss) < 1e-8:
                    break
            if abs(x - guess) > 3.0 * long:
                return guess
        return x

    def _onto(self, w: N.Laid, j: _Joint, r: _Run, end: int, m: float) -> float:
        """A turnout whose place is known (it begins at metre ``m``), moved the little it takes for its branch to come out on
        the branch's own given line (on a bent track the app's turnout and the real one differ by some cm)."""
        if not r.given:
            return m
        G = r.ideal if end == 0 else r.ideal.turned()
        x = m
        for _ in range(6):
            e = _branch_from(self.build, w, RT.POINTS[j.row], x, j.way, j.hand)
            u, (_p, d, _k) = L.unit(e[2]), w.line.at(x)
            _m, o, past = G.line.locate(e[0], e[1])
            turn = float(u[0] * d[1] - u[1] * d[0])
            if float(past) > 0.5 or abs(turn) < 0.01:
                return m
            x -= max(min(float(o) / turn, 1.0), -1.0)
            if abs(x - m) > 2.0:
                return m
            if abs(float(o)) < 1e-5:
                break
        return x

    def _leaves(self, w: N.Laid, j: _Joint, r: _Run, end: int, row: str, m: float) -> float:
        """How far a turnout's way out lies from the branch's own given line, in metres (a turn of 0.01 counts as 0.3 m)."""
        G = r.ideal if end == 0 else r.ideal.turned()
        e = _branch_from(self.build, w, RT.POINTS[row], m, j.way, j.hand)
        s, o, past = G.line.locate(e[0], e[1])
        turn = float(L.wrap(e[2] - float(G.line.heading(float(s)))))
        return abs(float(o)) + max(float(past), 0.0) + 30.0 * abs(turn)

    def _as_it_leaves(self, w: N.Laid, j: _Joint, r: _Run, end: int):
        """A turnout that is said with another place or angle than its two tracks have: the kind that fits them, where they part."""
        was = self._leaves(w, j, r, end, j.row, j.m)
        if was < LEAVES:
            return
        at = float(w.line.locate(j.at[0], j.at[1])[0])
        said, best = j.row, (was, j.row, j.m)
        for row in self._rows("rail"):
            j.row = row.id
            for m in (at, self._aim(w, j, r, end, "")):
                m = self._onto(w, j, r, end, m)
                off = self._leaves(w, j, r, end, row.id, m)
                if off < best[0] - 0.02:
                    best = (off, row.id, m)
        _off, j.row, j.m = best
        if j.row != said or best[0] < was:
            j.why = f"the one that fits {self.given.by}'s two tracks: its list says another place or angle"

    def begins(self, j: _Joint, line) -> tuple:
        """(the metre of ``line`` where the map has joint ``j``, which way its branch goes: 1 / -1)."""
        b, end = j.branches[0]
        G = _along(self.runs[b].p if end == 0 else self.runs[b].p[::-1], 5.0)
        m0 = float(line.locate(j.at[0], j.at[1])[0])
        return m0, 1 if float((G[min(len(G) - 1, 8)] - j.at) @ line.at(m0)[1]) >= 0 else -1

    def _points_on(self, n: int, w: N.Laid):
        """The turnouts of run ``n``, on its track ``w``: their kind, place and side; pushed apart where two would lie on
        each other."""
        mine = [j for j in self.joints if j.host == n and j.branches]
        for j in mine:
            r, end = self.runs[j.branches[0][0]], j.branches[0][1]
            _m0, j.way = self.begins(j, w.line)
            G = _along(r.p if end == 0 else r.p[::-1], 5.0)
            far = G[min(len(G) - 1, 8)]
            m1, o, _past = w.line.locate(far[0], far[1])
            j.hand = "left" if float(o) * j.way > 0 else "right"
            if j.kind == "simple" and j.thing in self.given.turnouts:
                j.row, at, j.why = self.given.turnouts[j.thing]
                j.row_from = "map"
                j.m = self._onto(w, j, r, end, float(w.line.locate(at[0], at[1])[0]) - j.way * RP.sizes(RT.POINTS[j.row], w.gauge)[0])
                if r.given and r.ends[end] != "cut":       # (cut: that end's piece is laid later)
                    self._as_it_leaves(w, j, r, end)
                continue
            j.row, j.row_from, j.why = ("three-way", "map", "two tracks leave there, one to each side") \
                if j.kind == "three_way" else self._row_for(j, w, r, end)
            j.m = self._aim(w, j, r, end, "left" if j.kind == "three_way" else "")
        lay = []
        for j in mine:
            row = RT.POINTS[j.row]
            long = RP.sizes(row, w.gauge)[1] + (row.shift if row.shape == "three_way" else 0.0)
            lay.append((j, min(j.m, j.m + j.way * long), long + 0.05))
        if not lay:
            return
        lay.sort(key=lambda e: (e[1] + 0.5 * e[2], _order(str(e[0].key))))
        a, b = w.lead[0], w.length - w.lead[1]
        before = np.concatenate([[0.0], np.cumsum([e[2] for e in lay])])
        want = [e[1] - c for e, c in zip(lay, before)]
        blocks = []                                        # the nearest places without an overlap (pool adjacent violators)
        for v in want:
            blocks.append([v, 1])
            while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
                v2, n2 = blocks.pop()
                v1, n1 = blocks.pop()
                blocks.append([(v1 * n1 + v2 * n2) / (n1 + n2), n1 + n2])
        got = [v for v, k in blocks for _ in range(k)]
        if not w.closed and b - a >= before[-1]:
            got = [min(max(v, a), b - before[-1]) for v in got]
        for (j, lo, long), v, c in zip(lay, got, before):
            j.m = v + c + (0.0 if j.way > 0 else long - 0.05)
            if w.closed:
                j.m %= w.length
            j.pid = self.build.net.free_id("w")
            self.build.net = self.build.net.put(N.Points(j.pid, j.row, w.id, float(j.m), j.way, j.hand if j.kind == "simple"
                                                         else "left"))

    # ---- one run -------------------------------------------------------------------------------------------------------
    def _track(self, r: _Run, tid: str, P_=(), R=(), T=(), start="", end="", closed=False) -> N.Track:
        return N.Track(tid, tuple(tuple(map(float, q)) for q in P_), tuple(map(float, R)), tuple(T), use=r.use, type=r.type,
                       speed=self.speed(r) if self.speed(r) != RT.USES[r.use].speed else 0.0, start=start, end=end, closed=closed,
                       name=r.name)

    def _settled(self, r: _Run, t: N.Track, got) -> tuple:
        """The track with the radii it really got, and with a speed (and a use) its bends are made for."""
        ln, lead = got
        U = RT.USES[t.use]
        own = [b for b in ln.bends if b.a >= lead[0] - 1e-6 and b.b <= ln.length - lead[1] + 1e-6]
        if r.given:
            return t, got
        ends = 0 if t.closed else (not t.start) + (not t.end)
        if len(own) == len(t.points) - ends and any(b.want and b.share < 0.999 for b in own):
            got_ = [(math.floor(b.r * 1000.0) / 1000.0, (b.into, b.out)) if b.share < 0.999 else (x, y)
                    for b, x, y in zip(own, t.radii, t.transitions)]
            t = replace(t, radii=tuple(x for x, _y in got_), transitions=tuple(y for _x, y in got_))
        if own and U.cant:
            low = min(b.r for b in own)
            short = [b.r for b in own if b.b - b.a < 90.0 or b.into + b.out < 1e-6]    # (no ramps: a bend without cant)
            if t.use in ("high_speed", "main") and low < U.r_min and self.speed(r) < 100.0:
                U = RT.USES["side"]
                t = replace(t, use="side", type=t.type or RT.COUNTRIES[self.country].type_of(t.use), speed=self.speed(r))
            v = t.speed or U.speed
            while v > 10.0 and (RT.CANT_BASE * v * v / low - RT.cant_for(low, v) > RT.CANT_SHORT or
                                short and RT.CANT_BASE * v * v / min(short) > RT.CANT_SHORT):
                v -= 5.0
            if v < (t.speed or U.speed):
                r.slower = (t.speed or U.speed, v)
                t = replace(t, speed=v)
        try:
            return t, self.build.line_of(t)
        except RailError:
            return t, got

    def _keep(self, r: _Run, t: N.Track, got) -> N.Laid:
        t, got = self._settled(r, t, got)
        w = self.build.add(t, got)
        self.laid.setdefault(r.n, t.id)
        self._points_on(r.n, w)
        if w.use.cant and not r.given:                     # a turnout lies flat: a bend beside one gets no cant when it can do
            flat = [None] * len(t.points)                  # without
            at = [p.m for p in self.build.net.points if p.on == t.id and p.m is not None]
            for b in w.bends:
                if 0 <= b.corner < len(flat) and RT.CANT_BASE * w.speed ** 2 / b.r <= RT.CANT_SHORT and \
                        any(b.a - 60.0 < m < b.b + 60.0 for m in at):
                    flat[b.corner] = 0.0
            if any(v is not None for v in flat):
                w.track = replace(t, cants=tuple(flat))
                self.build.net = self.build.net.put(w.track)
        for n, j in enumerate(self.joints):                # a wye at its end
            if j.kind == "wye" and j.stem and j.stem[0] == r.n:
                j.way = -1 if j.stem[1] == 0 else 1
                j.row, j.row_from, j.why = "wye 1:9", "map", "the map calls it a wye"
                j.pid = self.build.net.free_id("w")
                self.build.net = self.build.net.put(N.Points(j.pid, j.row, t.id, None, j.way))
        return w

    def _end_name(self, e) -> str:
        if isinstance(e, tuple) and e[0] == "points":
            j = self.joints[e[1]]
            return j.pid + (f":{e[2]}" if e[2] else "")
        if isinstance(e, tuple) and e[0] == "table":
            return f"d{e[1] + 1}"
        return ""

    def _placed(self, e) -> bool:
        return isinstance(e, tuple) and e[0] == "points" and bool(self.joints[e[1]].pid)

    def _out_of(self, e) -> tuple | None:
        """Where the line comes out of what its end is joined to: (x, y, direction)."""
        if isinstance(e, tuple) and e[0] == "points":
            j = self.joints[e[1]]
            return self.build._branch(self.build.net.point(j.pid), e[2]).end
        return None

    def _body(self, r: _Run) -> _Ideal:
        """The run's own line, with its ends moved: back from a wye's blades, off a track it only lies on."""
        G = r.ideal
        if r.closed:
            return G
        a, b = 0.0, G.line.length
        for e in (0, 1):
            v = r.ends[e]
            cut = 0.0
            if isinstance(v, tuple) and v[0] == "stem":
                cut = 0.6 * RP.sizes(RT.POINTS["wye 1:9"], 1.435)[0]
            elif v in ("loose", "edge"):
                cut = self._clear(r, e)
                r.cut[e] = max(cut + 2.0 if cut else 0.0, r.cut[e])
            if cut:
                a, b = (a + cut, b) if e == 0 else (a, b - cut)
        if (a, b) == (0.0, G.line.length):
            return G
        if b - a < 8.0:
            raise RailError("too short")
        return G.part(a, b)

    def _clear(self, r: _Run, e: int) -> float:
        """How much shorter a run must be at an end that lies on another track, to stand clear of it."""
        G = r.ideal if e == 0 else r.ideal.turned()
        s = np.arange(0.0, min(G.line.length, 150.0), 1.0)
        p = G.line.at(s)[0]
        d = np.full(len(s), 99.0)
        for i in {v for v in self.laid.values() if v}:
            w = self.build.tracks[i]
            box = w.line.box(6.0)
            if box[0] > p[:, 0].max() or box[2] < p[:, 0].min() or box[1] > p[:, 1].max() or box[3] < p[:, 1].min():
                continue
            d = np.minimum(d, _off(w.line, p))
        need = 3.2 if r.family == "tram" else 3.9
        at = np.nonzero(d >= need)[0]
        if d[:5].min() >= need:
            return 0.0
        if not len(at):
            return 1e9 if G.line.length < 100.0 else 0.0
        first = int(at[at > int(np.argmax(d < need))][0]) if (at > int(np.argmax(d < need))).any() else 0
        return float(s[first]) if 0 < s[first] < 110.0 else 0.0

    def _lay(self, r: _Run):
        r.hosts = sorted(set(r.hosts) | self.hosts(r))
        try:
            if r.length < 8.0 and not any(isinstance(e, tuple) for e in r.ends):
                raise RailError("too short")
            G = self._body(r)
        except RailError:
            self.lost += 1
            _leave(self.out, "pieces of track too short to lay", 1, r.length)
            self.laid.setdefault(r.n, None)
            for e in (0, 1):
                if isinstance(r.ends[e], tuple):
                    v, r.ends[e] = r.ends[e], "gone"
                    self._drop(v)
            return
        tid = self.number[r.n]
        if r.closed:
            t = self._track(r, tid, G.P, G.R, G.T, closed=True)
            self._keep(r, t, self.build.line_of(t))
            return
        ends = [e if isinstance(e, tuple) and e[0] in ("points", "table") else None for e in r.ends]
        for e in (0, 1):                                   # what it should have branched off was not laid
            if ends[e] and ends[e][0] == "points" and not self.joints[ends[e][1]].pid:
                ends[e] = None
        got = self._between(r, tid, G, ends)
        if got is None and any(ends):
            for keep in ([ends[0], None], [None, ends[1]], [None, None]):
                if keep == ends:
                    continue
                was = list(r.ends)
                r.ends = ["loose" if a and not b else v for a, b, v in zip(ends, keep, was)]
                try:
                    got = self._between(r, tid, self._body(r), keep)
                except RailError:
                    got = None
                r.ends = was
                if got is not None:
                    self.free_ends += sum(1 for a, b in zip(ends, keep) if a and not b)
                    for e in (0, 1):
                        if ends[e] and not keep[e]:
                            r.ends[e] = "loose"
                            self._drop(ends[e])
                    break
        if got is None:
            self.lost += 1
            _leave(self.out, "pieces of track that could not be laid", 1, r.length)
            self.laid.setdefault(r.n, None)
            for e in (0, 1):
                if isinstance(r.ends[e], tuple):
                    v, r.ends[e] = r.ends[e], "gone"
                    self._drop(v)
            return
        self._keep(r, *got)

    def _on_hosts(self, r: _Run, q) -> np.ndarray:
        """m from the tracks it leaves: a map lets a track begin on the other's middle line, long before it is one of its
        own – what lies there is no mistake of this one."""
        d = np.full(len(q), 60.0)
        for n in r.hosts:
            for i in ([self.laid[n]] if self.laid.get(n) else []):
                d = np.minimum(d, _off(self.build.tracks[i].line, q))
        return d

    def shorten(self, tid: str, end: int, m: float) -> bool:
        """The track ends at metre ``m`` of its line instead of at its free ``end``; False = it cannot."""
        w = self.build.tracks[tid]
        t = w.track
        if t.closed or (t.end if end else t.start) or (m < 12.0 if end else w.length - m < 12.0):
            return False
        while abs(float(w.line.k(m))) > 1e-9:
            m += -1.0 if end else 1.0
            if not w.lead[0] < m < w.length - w.lead[1]:
                return False
        mine = [p for p in self.build.net.points if p.on == tid and p.m is not None]
        if any((p.m > m - 25.0 if end else p.m < m + 25.0) for p in mine) or \
                any(p.other == tid or (p.on == tid and p.m is None) for p in self.build.net.points):
            return False
        if any(e.partition(".")[0] == tid and "." in e for o in self.build.net.tracks for e in (o.start, o.end)):
            return False
        ln = w.line.part(0.0, m) if end else w.line.part(m, w.length)
        at = tuple(map(float, w.line.at(m)[0]))
        kept = [(b.b < m) if end else (b.a > m) for b in w.line.bends]
        own = [k for k, b in enumerate(w.line.bends) if w.lead[0] - 1e-6 <= b.a and b.b <= w.length - w.lead[1] + 1e-6]
        off = 0 if t.start else 1                          # the first of its points that is a bend
        if len(own) != len(t.points) - off - (0 if t.end else 1) or len(t.points) < 2 - bool(t.start or t.end):
            return False                                   # (a point without a bend of its own: left as it is)
        use = [i for i, k in enumerate(own) if kept[k]]
        P_ = [*([] if t.start else [t.points[0] if end else at]), *(t.points[i + off] for i in use),
              *([] if t.end else [at if end else t.points[-1]])]
        pick = lambda v: tuple(v[i] for i in use) if len(v) == len(own) else v        # noqa: E731
        new = replace(t, points=tuple(P_), radii=pick(t.radii), transitions=pick(t.transitions))
        try:
            got = self.build.line_of(new)
        except RailError:
            return False
        if abs(got[0].length - ln.length) > 0.5:
            return False
        moved = 0.0 if end else m
        self.build.add(new, got)
        for p in mine:
            self.build.net = self.build.net.put(replace(p, m=float(p.m - moved)))
        return True

    def take_out(self, tid: str) -> bool:
        """A short piece nothing hangs on goes; False = something does."""
        w = self.build.tracks[tid]
        net = self.build.net
        if w.length > 80.0 or w.track.start or w.track.end or any(tid in (p.on, p.other) for p in net.points) or \
                any(e.partition(".")[0] == tid for t in net.tracks for e in (t.start, t.end)):
            return False
        del self.build.tracks[tid]
        self.build.net = replace(net, tracks=tuple(t for t in net.tracks if t.id != tid))
        for n, i in list(self.laid.items()):
            if i == tid:
                self.laid[n] = None
        for n, more in self.also.items():
            self.also[n] = [i for i in more if i != tid]
        _leave(self.out, "ends of track at the edge of the square, too short for their crossing", 1, w.length)
        return True

    def _drop(self, e):
        """A turnout no track leaves any more."""
        if e[0] != "points":
            return
        j = self.joints[e[1]]
        j.branches = [b for b in j.branches if not isinstance(self.runs[b[0]].ends[b[1]], str)]
        if not j.branches and j.pid:
            self.build.net = replace(self.build.net, points=tuple(p for p in self.build.net.points if p.id != j.pid))
            j.pid = ""

    def _between(self, r: _Run, tid: str, G: _Ideal, ends: list):
        """The track along ``G`` between what its ends are joined to: (track, its line), the best of a few ways; None =
        there is none that comes near."""
        U = RT.USES[r.use]
        rule = N.rule_for(U, self.speed(r))
        names = [self._end_name(e) for e in ends]
        outs = [self._out_of(e) for e in ends]
        if not any(names):
            t = self._track(r, tid, G.P, G.R, G.T)
            return t, self.build.line_of(t)
        rev = G.turned()
        starts = self._meets(outs[0], G, U) if outs[0] else [self._rim(ends[0], G)] if names[0] else [(None, -1)]
        lasts = self._meets(outs[1], rev, U) if outs[1] else [self._rim(ends[1], rev)] if names[1] else [(None, -1)]
        n = len(G.P) - 1                                   # straights
        if r.given:                                        # its own corners, from the first one past the turnout on
            starts += [(None, k) for k in self._past(outs[0], G)] if outs[0] else []
            lasts += [(None, k) for k in self._past(outs[1], rev)] if outs[1] else []
        tries = []
        for q0, i in starts:
            for q1, k in lasts:
                P_, R, T = [], [], []
                i0 = max(i, 0)
                k1 = n - 1 - max(k, 0)
                if k1 < i0:
                    continue
                if q0 is not None:
                    P_.append(q0)
                elif not names[0]:
                    P_.append(G.P[0])
                if k1 == i0 and q0 is not None and q1 is not None:
                    d = np.subtract(q1, q0)
                    if float(d @ np.subtract(G.P[i0 + 1], G.P[i0])) <= 1.0:
                        continue
                for c in range(i0 + 1, k1 + 1):
                    P_.append(G.P[c])
                if q1 is not None:
                    P_.append(q1)
                elif not names[1]:
                    P_.append(G.P[-1])
                # a radius and transitions for every point but a free end
                first, last = (0 if names[0] else 1), (len(P_) if names[1] else len(P_) - 1)
                for x in P_[first:last]:
                    c = next((c for c in range(1, n) if x is G.P[c]), None)
                    if c is None:                          # it stands in for the corner it skips: with that one's bend
                        c = i0 if x is q0 and i0 else k1 + 1 if x is q1 and k1 + 1 < n else None
                        c = c if c is not None and math.dist(x, G.P[c]) < 25.0 else None
                    R.append(0.0 if c is None else G.R[c - 1])
                    T.append(None if c is None else G.T[c - 1])
                tries.append((P_, R, T))
        if names[0] and names[1] and outs[0] and outs[1]:
            tries.append(([], [], []))
            tries += _one_bend(outs[0], outs[1], G.R)
        q = _along(r.p, 8.0)
        if max(r.cut) > 0.0:                               # (without what was cut off on purpose)
            v = _metres(q)
            k = (v >= r.cut[0]) & (v <= v[-1] - r.cut[1])
            q = q[k] if k.any() else q
        there = self._on_hosts(r, q)
        tight = min([U.r_min, *(0.9 * v for v in G.R)])
        best = None
        more = []
        for P_, R, T in tries:
            if len(R) > 1:                                 # … and with the tight bends' radii kept where two want one straight
                a = outs[0][:2] if outs[0] else self.tables[ends[0][1]][0][:2] if names[0] else None
                b = outs[1][:2] if outs[1] else self.tables[ends[1][1]][0][:2] if names[1] else None
                R2, T2 = _shared(a, P_, R, T, b, U.r_min)
                if R2 != R:
                    more.append((P_, R2, T2))
        for P_, R, T in tries + more:
            t = self._track(r, tid, P_, R, T, names[0], names[1])
            try:
                got = self.build.line_of(t)
            except RailError:
                continue
            ln = got[0]
            off = float(np.minimum(_off(ln, q), there).max())
            bends = [b for b in ln.bends if abs(b.turn) > 1e-5]
            low = min((b.r for b in bends), default=1e9)
            more = max(ln.length - r.length - 15.0, 0.0)
            cost = off + (0.0 if P_ else 1.0) + 0.3 * more + 12.0 * max(0.0, 1.0 - low / tight) + 0.05 * len(bends)
            if best is None or cost < best[0] - 1e-9:
                best = (cost, off, low, t, got)
        # (joined at both ends and some metres beside the map is better than a track that stops short of its turnout)
        if best is None or best[1] > 10.0 + 0.02 * r.length or best[2] < 0.35 * tight:
            return None
        return best[3], best[4]

    @staticmethod
    def _past(out: tuple, G: _Ideal) -> list:
        """How many of a given line's corners a turnout has already gone round where its branch comes out (one or two answers)."""
        a, u = np.array(out[:2]), L.unit(out[2])
        m = float(G.line.locate(*out[:2])[0])
        k = 0
        for i in range(1, len(G.P) - 1):
            b = G.line.bends[i - 1] if len(G.line.bends) == len(G.R) else None
            if float(u @ (np.array(G.P[i]) - a)) > 0.3 and (b is None or b.b > m + 0.3):
                break
            k = i
        return [v for v in (k, k + 1) if 0 < v < len(G.P) - 1]

    def _rim(self, e, G: _Ideal) -> tuple:
        """The first point past a turntable: straight ahead on the run's own way."""
        c = np.array(self.tables[e[1]][0][:2], float)
        if self.tables[e[1]][0][3] == "traverser":
            return (tuple(map(float, G.line.at(min(4.0, 0.3 * G.line.length))[0])), 0)
        p = G.line.at(min(6.0, 0.4 * G.line.length))[0]
        del c
        return (tuple(map(float, p)), 0)

    @staticmethod
    def _meets(out: tuple, G: _Ideal, U) -> list:
        """Where the way out of a turnout meets the run's own line: [(place, which of its straights)], the likely first."""
        a, u = np.array(out[:2]), L.unit(out[2])
        found = []
        for i in range(min(len(G.P) - 1, 5)):
            c, d = np.array(G.P[i]), np.subtract(G.P[i + 1], G.P[i])
            long = math.sqrt(float(d @ d))
            if long < 1e-6:
                continue
            d = d / long
            den = float(u[0] * d[1] - u[1] * d[0])
            v = c - a
            if float(u @ d) <= 0.0:
                continue
            miss = abs(float(d[0] * v[1] - d[1] * v[0]))
            if abs(den) < 2e-6:                            # it runs on in the same direction
                if miss < 1e-4:
                    s = max(float((np.array(G.P[i + 1]) - a) @ u) * 0.5, 0.5)
                    found.append((0.0, a + s * u, i))
                continue
            s, x = float(v[0] * d[1] - v[1] * d[0]) / den, float(v[0] * u[1] - v[1] * u[0]) / den
            room = G.R[i] * abs(math.tan(0.5 * float(L.wrap(L.direction(*np.subtract(G.P[i + 2], G.P[i + 1])) -
                                L.direction(*d))))) if i + 2 < len(G.P) else 0.0
            if s < 0.2 or x > long - 0.3 * room - 0.2:
                continue
            need = U.r_min * math.tan(0.5 * abs(math.asin(max(min(den, 1.0), -1.0))))
            found.append((max(need - s, 0.0) + 0.1 * s + 4.0 * i, a + s * u, i))
        found.sort(key=lambda e: (e[0], e[2]))
        got = [(tuple(map(float, q)), i) for _k, q, i in found[:2]]
        # … and without a point of its own: the bend begins at once towards the next corner
        return got + [(None, 0)] if got else [(None, 0)]

    # ---- runs that wait for each other -----------------------------------------------------------------------------------
    def _cuts(self, r: _Run) -> dict:
        """The ends of a run that wait for another one: {end: how much of the run may be laid later}: up to the first
        turnout that lies on it."""
        ln = r.ideal.line
        out = {}
        for e in (0, 1):
            v = r.ends[e]
            if not (isinstance(v, tuple) and v[0] == "points"):
                continue
            j = self.joints[v[1]]
            if (j.host if j.host is not None else j.stem[0]) in self.laid:
                continue
            room = min(75.0, 0.45 * ln.length)
            for o in self.joints:
                if o.host != r.n or o is j or not o.branches:
                    continue
                m = float(ln.locate(o.at[0], o.at[1])[0])
                b, f = o.branches[0]
                g = _along(self.runs[b].p if f == 0 else self.runs[b].p[::-1], 5.0)
                m2 = float(ln.locate(*g[min(len(g) - 1, 8)])[0])
                if e == 1:
                    m, m2 = ln.length - m, ln.length - m2
                room = min(room, m - (8.0 if m2 >= m else 32.0))
            out[e] = room
        return out

    def _cut(self, r: _Run):
        """Laid between places on its own line; the pieces to the turnouts it waits for come afterwards."""
        a, b = 0.0, r.ideal.line.length
        rooms = self._cuts(r)
        waits = list(rooms)
        whole = r.ideal
        keep = list(r.ends)
        r.hosts = sorted(self.hosts(r))
        for e in waits:
            cut = max(rooms[e], min(20.0, 0.3 * whole.line.length))
            a, b = (a + cut, b) if e == 0 else (a, b - cut)
            r.ends[e] = "cut"
        r.ideal = whole.part(a, b)
        p = r.p
        r.p = r.ideal.line.at(np.linspace(0.0, r.ideal.line.length, max(3, int(r.ideal.line.length / 10))))[0]
        self._lay(r)
        r.p = p
        if self.laid.get(r.n) is None:
            return
        self.links = getattr(self, "links", [])
        for e in waits:
            part = whole.part(0.0, a) if e == 0 else whole.part(b, whole.line.length)
            part.end = keep[e]
            self.links.append((r, e, part))

    def _link(self, r: _Run, e: int, part: _Ideal):
        """The piece between a turnout and the track that was laid before it."""
        tid = self.laid[r.n]
        w = self.build.tracks[tid]
        j = self.joints[part.end[1]]
        if not j.pid:
            r.ends[e] = "loose"
            return
        i = self.build.net.free_id("t")
        k = replace_run(r, part)
        names = [self._end_name(part.end), f"{tid}.start"] if e == 0 else [f"{tid}.end", self._end_name(part.end)]
        outs = self._out_of(part.end)
        G = part if e == 0 else part.turned()
        x, y, h = w.line.turned().end if e == 0 else w.line.end        # where it must arrive, and the way on from there
        tries = [([], [], [])]
        for q, n in self._meets(outs, G, RT.USES[r.use]):
            P_ = ([q] if q is not None else []) + G.P[n + 1:-1]
            R, T = ([0.0] if q is not None else []) + G.R[n:], ([None] if q is not None else []) + G.T[n:]
            tries.append((P_, R, T))
        best = None
        ps = part.line.at(np.linspace(0.0, part.line.length, 12))[0]
        for P_, R, T in tries:
            if e == 1:
                P_, R, T = P_[::-1], R[::-1], [t[::-1] if t else t for t in T[::-1]]
            t = self._track(k, i, P_, R, T, *names)
            try:
                got = self.build.line_of(t)
            except RailError:
                continue
            low = min((b.r for b in got[0].bends if abs(b.turn) > 1e-5), default=1e9)
            cost = float(_off(got[0], ps).max()) + 12.0 * max(0.0, 1.0 - low / RT.USES[r.use].r_min)
            o = w.line.locate(*got[0].at(np.linspace(0.0, got[0].length, 60))[0].T)[1]
            if j.host == r.n and (o > 0.4).any() and (o < -0.4).any() and np.abs(o[np.abs(o) > 0.4]).min() < 3.0:
                near = np.abs(o) < 15.0
                if (o[near] > 0.4).any() and (o[near] < -0.4).any():
                    continue                               # it would cross the very track it comes back to
            if best is None or cost < best[0]:
                best = (cost, t, got)
        if best is None or best[0] > 25.0:
            r.ends[e] = "loose"
            self.free_ends += 1
            j.branches = [b for b in j.branches if b != (r.n, e)]
            if not j.branches:
                self.build.net = replace(self.build.net, points=tuple(p for p in self.build.net.points if p.id != j.pid))
                j.pid = ""
            return
        self.build.add(best[1], best[2])
        self.also.setdefault(r.n, []).append(i)


def replace_run(r: _Run, part: _Ideal) -> _Run:
    return replace(r, ideal=part, p=part.line.at(np.linspace(0.0, part.line.length, 12))[0], ends=["free", "free"])


def _given_cants(lay: _Layer, ways: list):
    """The cant of every bend of a track whose line is given: what the rails have in its middle (none said: none)."""
    build = lay.build
    for n, tid in sorted(lay.laid.items()):
        r = lay.runs[n]
        if not tid or not r.given:
            continue
        for i in [tid, *lay.also.get(n, [])]:
            w = build.tracks[i]
            if not w.track.points:
                continue
            got = [0.0] * len(w.track.points)
            for b in w.line.bends:
                if not 0 <= b.corner < len(got):
                    continue
                p, d, _k = w.line.at(0.5 * (b.a + b.into + max(b.b - b.out, b.a + b.into)))
                v = _given_at(r, ways, p, d, "cants")
                if v is not None:
                    got[b.corner] = round(-v if b.turn > 0 else v, 1)
            t = replace(w.track, cants=tuple(got))
            try:
                build.add(t, (w.line, w.lead))
            except RailError:
                pass


def _given_at(r: _Run, ways: list, p, d, what: str) -> float | None:
    """The height ("heights") or cant ("cants": + = the left rail is the higher one) that is given for a run at a place, seen in
    direction ``d``."""
    best = None
    for n, _i, _j in r.steps:
        g = ways[n].given
        if g is None or not len(getattr(g, what)[0]):
            continue
        m = g.metre(p)
        q = g.points()[0] if not hasattr(g, "_drawn") else g._drawn[0]
        s = g._drawn[1]
        at = np.array([np.interp(m, s, q[:, 0]), np.interp(m, s, q[:, 1])])
        far = float(((at - p) ** 2).sum())
        if far < GIVEN_ON ** 2 and (best is None or far < best[0]):
            k = min(max(int(np.searchsorted(s, m)), 1), len(s) - 1)
            v = float(np.interp(m, *getattr(g, what)))
            best = (far, -v if what == "cants" and float((q[k] - q[k - 1]) @ d) < 0.0 else v)
    return None if best is None else best[1]


def _run_speed(r: _Run) -> float:
    """km/h: the map's, else the use's usual one – less where the bends the map draws are made for less (a guess)."""
    U = RT.USES[r.use]
    if r.speed:
        return r.speed
    v = U.speed
    if U.cant and r.ideal is not None and r.ideal.R:
        low = min(r.ideal.R)
        while v > 30.0 and RT.CANT_BASE * v * v / low - RT.cant_for(low, v) > RT.CANT_SHORT:
            v -= 10.0
    return v


# --------------------------------------------------------------------------------------------------------------------
# 5. the whole railway
# --------------------------------------------------------------------------------------------------------------------

def _outside(w: _Way, inside, name) -> list:
    """The pieces of a line outside a turntable or traverser (``inside(points)`` -> how far inside, m, < 0 = outside)."""
    p = _along(w.p, 1.0)
    at = {tuple(q): k for q, k in zip(w.p.tolist(), w.keys)}
    d = inside(p)
    if not (d > 0).any():
        return [w]
    out, cur, ids = [], [], []
    n = 0
    for i in range(len(p)):
        if d[i] <= 0:
            if i and d[i - 1] > 0:
                f = d[i - 1] / (d[i - 1] - d[i])
                cur, ids = [p[i - 1] + f * (p[i] - p[i - 1])], [("table", name, w.th.id, n)]
                n += 1
            k = at.get(tuple(p[i].tolist()))
            if k is not None:
                cur.append(p[i])
                ids.append(k)
        elif i and d[i - 1] <= 0:
            f = d[i - 1] / (d[i - 1] - d[i])
            cur.append(p[i - 1] + f * (p[i] - p[i - 1]))
            ids.append(("table", name, w.th.id, n))
            n += 1
            out.append((cur, ids))
            cur, ids = [], []
    out.append((cur, ids))
    return [w.like(c, k) for c, k in out if len(c) > 1 and P.length(np.array(c)) > 6.0]


def _find_tables(out: Rails, ways: list, points: list) -> tuple:
    """(ways without what lies on a turntable or traverser, [((x, y, direction, row), half its width, keys)])."""
    tables = []
    for th, p in sorted(points, key=lambda e: _order(e[0].id)):
        if th.what not in ("turntable", "traverser"):
            continue
        rings = p if isinstance(p, list) else []
        q = np.vstack(rings) if rings else np.asarray(p, float)
        c = 0.5 * (q.min(0) + q.max(0)) if rings else q[0]
        if any((abs(c - np.array(t[0][:2])) < 8.0).all() for t in tables):
            continue
        wide = math.sqrt(float(((q - c) ** 2).sum(1).max())) if rings else 0.0
        near = [w for w in ways if w.family == "rail" and w.gauge >= 1000 and
                float(_far(c[None], w.p[:-1], w.p[1:])[0]) < max(wide, 3.0) + 4.0]
        if not near:
            continue
        name = len(tables)
        if th.what == "turntable":
            half = 10.0

            def inside(x, c=c, half=half):
                return half + 0.6 - np.sqrt(((x - c) ** 2).sum(1))
            d = 0.0
        else:
            t = np.zeros(2)
            for w in near:                                 # its tracks run one way
                v = np.diff(w.p, axis=0)
                k = int(_far(0.5 * (w.p[1:] + w.p[:-1]), c[None], c[None] + 1e-6).argmin())
                u = _unit(v[k])
                t += u if u @ t >= 0 else -u
            d = L.direction(*t)
            u = _unit(t)
            side = max(float(np.abs((q - c) @ np.array([-u[1], u[0]])).max()) if rings else 0.0, 15.0) + 1.0

            def inside(x, c=c, u=u, side=side):
                v = x - c
                return np.minimum(10.6 - np.abs(v @ u), side - np.abs(u[0] * v[:, 1] - u[1] * v[:, 0]))
        kept, keys = [], []
        for w in ways:
            for x in _outside(w, inside, name) if w in near or float(_far(c[None], w.p[:-1], w.p[1:])[0]) < 30.0 else [w]:
                kept.append(x)
                keys += [k for k in (x.keys[0], x.keys[-1]) if isinstance(k, tuple) and k[:2] == ("table", name)]
        ways = kept
        if keys:
            tables.append(((float(c[0]), float(c[1]), float(d), th.what), wide, keys))
            piece = f"d{len(tables)}"
            words = f"the map draws one of {2 * wide:.0f} m" if wide else "the map gives only its place"
            out.facts.append((piece, "size", "20 m", "guess", f"the {th.what} the app has; {words}", th.id))
    return ways, tables


def make(lines, points=(), rect=(-500.0, -500.0, 500.0, 500.0), lat: float | None = None, lon: float | None = None,
         country: str | None = None, port=None, roads=(), old=(), given=None) -> Rails:
    """The tracks of a map. ``lines`` = [(the map's thing, its points in metres)] of the kind "rail", ``points`` those of
    "rail_point" (areas: a list of outlines), ``old`` those of "rail_old", ``roads`` those of "road"; ``rect`` = the square
    (x0, y0, x1, y1). ``country`` None = by the place (``lat``, ``lon``) or by who runs the railway; ``port(x, y)`` ->
    whether that is harbour land. ``given`` = the lines and turnouts that are known exactly (``real_rails_given.Known``, by the
    things' numbers): taken as they are. Heights: ``real_rail_heights.lay``."""
    out = Rails(N.Net(""))
    from . import place_region
    local, gauge = place_region.rail_defaults(lat, lon, country)
    _country(out, lines, lat, lon, local if country is not None else None, local)
    out.net = N.Net(out.country)
    x0, y0, x1, y1 = rect
    for th, p in old:
        for q, _k in P.clip_line(np.asarray(p, float), rect):
            _leave(out, f"railway marked '{th.what}': no trains, not drawn", 1, P.length(q))
    marks = {}
    for th, p in points:
        if not isinstance(p, list) and len(p) == 1 and th.nodes:
            marks[th.nodes[0]] = (th.id, th.tags)
    clean = _Clean(out, lines, rect, port, roads, given, gauge)
    ways, tables = _find_tables(out, clean.ways, points)
    if not ways:
        out.worked = N.work(out.net)
        return out
    graph = _Graph(out, ways, marks, tables)
    runs = graph.runs
    for r in runs:                                         # a stump at the square's edge
        if r.length < SHORT and "edge" in r.ends:
            r.p = r.p[:1]
    lines_ = _Lines(runs, _run_speed, graph.ways)
    for r in lines_.twice:
        _leave(out, "tracks drawn twice in the map, side by side", 1, r.length)
    for r in runs:
        if r.ideal is None and r.twin is None:
            _leave(out, "pieces of track too short to lay" if r.length < 25.0 else "pieces of track that could not be laid", 1,
                   r.length)
    _without_the_lost(runs, graph.joints)
    slips = _slips(out, graph, runs)
    layer = _Layer(out, runs, graph.joints, tables, marks, out.country, slips, given)
    _room_for_turnouts(runs, graph.joints, layer.begins)
    layer.go()
    build = layer.build
    _stand_clear(layer)
    _crossings(out, layer, graph, slips)
    _ends(out, layer, graph, points, marks)
    if given is not None:
        _given_cants(layer, graph.ways)
        out.given = {i: (layer.runs[n], graph.ways) for n, tid in layer.laid.items() if tid and layer.runs[n].given
                     for i in [tid, *layer.also.get(n, [])]}
    out.net, out.high = build.net, layer.high
    _tell(out, layer, graph)
    _beside(out, layer, points, rect)
    _streets(out, layer, graph, roads, points)
    out.worked = build
    return out


def _without_the_lost(runs: list, joints: list):
    """What hung on a line that is not laid: on the one it was drawn beside, else nowhere."""
    for j in joints:
        moved = j.host is not None and runs[j.host].twin is not None
        if moved:
            j.host = runs[j.host].twin
        lost = runs[j.host if j.host is not None else j.stem[0]].ideal is None
        keep = []
        for b, e in j.branches:
            if runs[b].ideal is None:
                continue
            if lost or (moved and b == j.host):
                runs[b].ends[e] = "loose"
                continue
            keep.append((b, e))
        if len(keep) == 1 and j.kind == "three_way":
            j.kind = "simple"
            b, e = keep[0]
            runs[b].ends[e] = ("points", runs[b].ends[e][1], "")
        if len(keep) < 2 and j.kind == "wye":
            for b, e in keep:
                runs[b].ends[e] = "loose"
            keep = []
            runs[j.stem[0]].ends[j.stem[1]] = "free"
        j.branches = keep


def _country(out: Rails, lines, lat, lon, country, local=""):
    if country is not None:
        RT.need(RT.COUNTRIES, country, "country")
        out.country, out.country_from = country, "map"
        return
    said: dict = {}
    for th, _p in lines:
        who = f"{th.tags.get('operator', '')} {th.tags.get('owner', '')}".lower()
        for name, c in TB.RAIL_OWNERS:
            if re.search(rf"\b{name}\b", who):
                said[c] = said.get(c, 0) + 1
    c, sure = TB.country_of(lat, lon) if lat is not None and lon is not None else ("", False)
    if said:
        best = max(sorted(said), key=lambda k: said[k])
        if not sure or not c or best == c:
            c, sure = best, bool(c)                        # (a place without rows of its own: whose railway it is, a guess)
    elif local and not c:
        c, sure = local, False
    out.country, out.country_from = c, "map" if sure and c else "guess"
    if not c:
        out.notes.append("This country has no row of its own for its railway: plain tracks and turnouts are drawn (a guess).")
    elif not sure:
        out.notes.append(("The place lies near a border" if lat is not None and TB.country_of(lat, lon)[0] else
                          "Its railway belongs to one of another country") +
                         f": its tracks are drawn as in {RT.COUNTRIES[c].words} (a guess).")
    out.facts.append(("railway", "country", RT.COUNTRIES[c].words, out.country_from, "the place on the earth" if sure or not c else
                      "near a border", ""))


def _straight_at(G: _Ideal, m: float) -> int | None:
    """Which of the straights holds metre ``m`` (None: a bend does)."""
    if G.closed or abs(float(G.line.k(m))) > 1e-9:
        return None
    return sum(1 for b in G.line.bends if b.b <= m)


def _slips(out: Rails, graph: _Graph, runs: list) -> dict:
    """The slips of the map with the runs that cross there, one of them turned a little so that they cross at the angle
    of a real slip: {place: (kind, where from, run, run)}; what no slip fits becomes a plain crossing."""
    got = {}
    row = RT.POINTS["double slip 1:9"]
    for key, (kind, source) in sorted(graph.slips.items(), key=lambda e: str(e[0])):
        both = sorted({graph.of[a][0] for a in graph._arms(key)})
        if len(both) != 2:
            continue
        a, b = (runs[i] for i in both)
        if a.ideal is None or b.ideal is None:
            continue
        at = graph.ways[graph.at[key][0][0]].p[graph.at[key][0][1]]
        hit = [c for c in L.cross(a.ideal.line, b.ideal.line)
               if float(((a.ideal.line.at(c[0])[0] - at) ** 2).sum()) < 400.0]
        done = False
        if hit:
            ma, mb, turn = min(hit, key=lambda c: float(((a.ideal.line.at(c[0])[0] - at) ** 2).sum()))
            sharp = L.wrap(turn if abs(turn) <= 0.5 * math.pi else turn - math.pi)
            want = math.copysign(RP.angle(row), sharp)
            if abs(math.tan(abs(sharp)) * row.n - 1.0) < 0.012:
                done = True
            elif abs(math.tan(abs(sharp)) * row.n - 1.0) < 0.6:
                x = a.ideal.line.at(ma)[0]
                for r, m, by in ((b, mb, want - sharp), (a, ma, sharp - want)):
                    new = _turned(r.ideal, m, x, by)
                    if new is not None and float(_off(new.line, _along(r.p, 10.0)).max()) < 2.0 * WITHIN:
                        r.ideal, done = new, True
                        break
        if done:
            got[key] = (kind, source, a.n, b.n, at)
        else:
            out.notes.append(f"A slip at ({at[0]:.0f}, {at[1]:.0f}) crosses at an angle no slip is made for: drawn as a plain "
                             "crossing.")
    return got


def _turned(G: _Ideal, m: float, x, by: float) -> _Ideal | None:
    """The line with its straight at metre ``m`` turned by ``by`` round ``x``, the bends beside it moved along."""
    i = _straight_at(G, m)
    if i is None or i >= len(G.P) - 1:
        return None
    P_ = [np.array(p, float) for p in G.P]
    d = P_[i + 1] - P_[i]
    u = L.unit(L.direction(*d) + by)
    for c, o in ((i, i - 1), (i + 1, i + 2)):
        if 0 <= o < len(P_):
            v = P_[c] - P_[o]
            den = float(u[0] * v[1] - u[1] * v[0])
            if abs(den) < 1e-3 * math.sqrt(float(v @ v)):
                return None
            w = P_[o] - x
            P_[c] = x + u * (float(w[0] * v[1] - w[1] * v[0]) / den)
        else:
            P_[c] = x + u * float((P_[c] - x) @ u)
    try:
        got = _Ideal([tuple(map(float, p)) for p in P_], list(G.R), list(G.T))
    except RailError:
        return None
    return got if all(b.share > 0.98 for b in got.line.bends) else None


def _spans_at(r: _Run, w: N.Laid) -> list:
    """The bridges, tunnels … of a run as metres of a track laid for it."""
    out = []
    for a, b, what, layer, thing in r.spans:
        m = w.line.locate_near(r.p[a:b + 1, 0], r.p[a:b + 1, 1], 40.0)
        ok = np.isfinite(m[1])
        if not ok.any():
            continue
        s = np.sort(m[0][ok])
        if s[-1] - s[0] > 0.5:
            out.append((float(s[0]), float(s[-1]), what, layer, thing))
    return sorted(out)


def _layer_at(spans: list, m: float) -> int:
    for a, b, what, layer, _t in spans:
        if a - 0.5 <= m <= b + 0.5:
            return layer or {"bridge": 1, "tunnel": -1}.get(what, 0)
    return 0


def _stand_clear(lay: _Layer):
    """An end that hangs on nothing and has another track pass it too near (one laid after it) stops short of that one."""
    net, tracks = lay.build.net, lay.build.tracks
    for r in lay.runs:
        k = lay.laid.get(r.n)
        if not k or k not in tracks or r.closed or r.ideal is None:
            continue
        for end in (0, 1):
            w = tracks[k]
            if r.ends[end] != "loose" or (w.track.end if end else w.track.start):
                continue
            need = 0.95 * w.use.apart + 0.05
            s = np.arange(0.0, min(40.0, 0.4 * w.length), 1.0)
            m = w.length - s if end else s
            p = w.line.at(m)[0]
            cut = 0.0
            for i, o in tracks.items():
                if i == k or "/" in i:
                    continue
                b = o.line.box(need)
                if not ((p[:, 0] >= b[0]) & (p[:, 0] <= b[2]) & (p[:, 1] >= b[1]) & (p[:, 1] <= b[3])).any():
                    continue
                d = _off(o.line, p)
                joins = [q.m for q in net.points if q.on == k and q.m is not None and
                         q.id in (o.track.start.partition(":")[0], o.track.end.partition(":")[0])]
                last = len(s)                              # (up to where the two draw apart from their own turnout)
                if joins:
                    at = min(abs((w.length if end else 0.0) - q) for q in joins)
                    last = min(last, int(at))
                    while last > 0 and d[last - 1] < need:
                        last -= 1
                near = np.nonzero(d[:last] < need)[0]
                if len(near) and near[-1] + 1 < len(s):
                    cut = max(cut, float(s[near[-1]] + 1.0))
            if cut > 0.0:
                lay.shorten(k, end, w.length - cut if end else cut)


def _crossings(out: Rails, lay: _Layer, graph: _Graph, slips: dict):
    """Every place where two tracks cross at one height gets its crossing or slip."""
    for _ in range(12):                                    # (a track made shorter: the places are looked for again)
        if _placed_crossings(out, lay, graph.ways, slips):
            return
    _placed_crossings(out, lay, graph.ways, slips, True)


def _placed_crossings(out: Rails, lay: _Layer, ways: list, slips: dict, anyhow: bool = False) -> bool:
    build = lay.build
    before, told = {p.id for p in build.net.points}, len(out.facts)
    ids = [i for i in build.tracks if "/" not in i]
    of = {}
    for n, tid in lay.laid.items():
        for i in ([tid] if tid else []) + lay.also.get(n, []):
            of[i] = lay.runs[n]
    lay.of = of
    lay.spans = {i: _spans_at(of[i], build.tracks[i]) for i in ids}
    boxes = np.array([build.tracks[i].line.box() for i in ids]) if ids else np.zeros((0, 4))
    leads = {p.id: p for p in build.net.points}
    slip_left = dict(slips)
    n_open = 0
    lay.high = []                                          # (upper track, its metre, lower track, its metre)
    for x, y in P.close_pairs(boxes[:, :2], boxes[:, 2:], 200.0).tolist():
        i, j = ids[x], ids[y]
        a, b = build.tracks[i], build.tracks[j]
        for ma, mb, turn in L.cross(a.line, b.line):
            la, lb = _layer_at(lay.spans[i], ma), _layer_at(lay.spans[j], mb)
            if la == lb and of[i].given and of[j].given:   # measured heights tell of a bridge the map does not know
                za, zb = (_given_at(of[k], ways, *w.line.at(m)[:2], "heights") for k, w, m in ((i, a, ma), (j, b, mb)))
                if za is not None and zb is not None and abs(za - zb) > OVER:
                    la, lb = za, zb
            if la != lb:
                lay.high.append((i, ma, j, mb) if la > lb else (j, mb, i, ma))
                continue
            if _joined(a, ma, b, mb, leads) or _joined(b, mb, a, ma, leads):
                continue
            at = a.line.at(ma)[0]
            key = next((k for k, v in slip_left.items() if {of[i].n, of[j].n} == {v[2], v[3]} and
                        float(((v[4] - at) ** 2).sum()) < 400.0), None)
            sharp = L.wrap(turn if abs(turn) <= 0.5 * math.pi else turn - math.pi)
            n = 1.0 / max(math.tan(min(abs(sharp), 1.5)), 1e-6)
            row = "diamond"
            if key is not None and abs(n / 9.0 - 1.0) < 0.02:
                kind, source = slip_left.pop(key)[:2]
                row = f"{kind} slip 1:9"
            else:
                source = "map"
                near = min((r for r in RT.POINTS.values() if r.shape == "diamond" and r.n), key=lambda r: abs(r.n - n))
                if abs(n / near.n - 1.0) < 0.015:
                    row = near.id
            if n > 40.0:                                   # two lines that only slide over each other
                continue
            reach = _reach(RT.POINTS[row], n, a.gauge)
            if not anyhow:                                 # no room for it before a track ends: the lesser one stops short of it
                short = [(of[k].rank, build.tracks[k].length, k, end, m) for k, m in ((i, ma), (j, mb)) for end in (0, 1)
                         if (build.tracks[k].length - m if end else m) < reach and
                         not (build.tracks[k].track.end if end else build.tracks[k].track.start)]
                clear = 4.2 * n + 1.0
                done = False
                for _rank, _long, k, end, m in sorted(short):
                    if lay.shorten(k, end, m - clear if end else m + clear) or lay.take_out(k):
                        done = True
                        break
                if done:
                    build.net = replace(build.net, points=tuple(p for p in build.net.points if p.id in before))
                    del out.facts[told:]
                    return False
            pid = build.net.free_id("x")
            build.net = build.net.put(N.Points(pid, row, i, float(ma), 1, "left", j))
            if not (set(k for k in of[i].keys) & set(of[j].keys)):
                n_open += 1
            thing = lay.marks.get(key, ("", {}))[0] if key is not None else ""
            out.facts.append((pid, "kind", RT.POINTS[row].words, source,
                              "the map calls it so" if source == "map" and key is not None else
                              "a switch where four tracks meet" if key is not None else "two tracks cross there", thing))
    if n_open:
        out.notes.append(f"At {plural(n_open, 'place')} two tracks cross in the map without being joined: a crossing is drawn.")
    return True


def _reach(row, n: float, gauge: float) -> float:
    """How far a crossing goes along each of its tracks from its middle."""
    return 0.5 * RP.sizes(row, gauge)[1] if row.n else 0.5 * gauge * n + 2.0


def _joined(a: N.Laid, ma: float, b: N.Laid, mb: float, leads: dict) -> bool:
    """Whether two tracks touch at (``ma``, ``mb``) because ``a`` begins or ends at a turnout on ``b`` or goes on from it."""
    for m, e in ((0.0, a.track.start), (a.length, a.track.end)):
        if not e or abs(ma - m) > 75.0:
            continue
        if "." in e:
            if e.partition(".")[0] == b.id and abs(ma - m) < 5.0:
                return True
            continue
        p = leads.get(e.partition(":")[0])
        if p is None:
            continue
        if p.on == b.id and abs(ma - m) < max(a.lead[0 if m == 0.0 else 1], 5.0) + 2.0:
            return True
        for o, k in ((b.track.start, 0.0), (b.track.end, b.length)):        # both begin at the same thing
            if o.partition(":")[0] == p.id and abs(mb - k) < max(*b.lead, 5.0) + 2.0:
                return True
    return False


def _ends(out: Rails, lay: _Layer, graph: _Graph, points, marks):
    """Buffers at the tracks' ends, derailers."""
    build = lay.build
    marked = 0
    for r in lay.runs:
        tid = lay.laid.get(r.n)
        if not tid or r.closed:
            continue
        for e in (0, 1):
            if r.ends[e] != "free" or r.length < 8.0:
                continue
            thing, tags = marks.get(r.keys[-e], ("", {}))
            said = tags.get("railway") == "buffer_stop"
            if not said and r.family != "rail":
                continue
            t = build.net.track(tid)
            if (t.end if e else t.start):
                continue
            pid = build.net.free_id("b")
            build.net = build.net.put(N.Points(pid, "buffer", tid, None, 1 if e else -1))
            marked += 1
            out.facts.append((pid, "buffer", "a buffer stop", "map" if said else "guess",
                              "the map's point" if said else "the track ends there", thing))
    for th, p in points:
        if th.what != "derail" or isinstance(p, list):
            continue
        hit = _nearest(build, p[0], 6.0)
        if hit is None:
            continue
        pid = build.net.free_id("e")
        build.net = build.net.put(N.Points(pid, "derailer", hit[0], hit[1], 1, "left"))
        out.facts.append((pid, "derailer", "a derailer", "map", "its place; the side it throws to is a guess", th.id))


def _nearest(build, q, far: float):
    """(track, metre, m to its left) of the track nearest to a place."""
    best = None
    for i, w in build.tracks.items():
        if "/" in i:
            continue
        b = w.line.box(far)
        if not (b[0] <= q[0] <= b[2] and b[1] <= q[1] <= b[3]):
            continue
        m, o, past = w.line.locate(q[0], q[1])
        if float(past) <= 1.0 and abs(float(o)) <= far and (best is None or abs(float(o)) < abs(best[2]) - 1e-6):
            best = (i, float(m), float(o))
    return best


def _tell(out: Rails, lay: _Layer, graph: _Graph):
    """What came out: how far from the map, what is a guess."""
    build = lay.build
    far = []
    total, mine, short = [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], 0.0
    gone = []
    by = lay.given.by
    every = [w.line for i, w in build.tracks.items() if "/" not in i]
    for r in lay.runs:                                     # not laid at all: what no other track covers
        if r.given and r.twin is None and not lay.laid.get(r.n):
            q = _along(r.p, 5.0)
            short += float(np.gradient(_metres(q))[_really_off(every, q) > 1.0].sum()) if every else r.length
    types: dict = {}
    for n, tid in sorted(lay.laid.items()):
        if not tid:
            continue
        r = lay.runs[n]
        ids = [tid, *lay.also.get(n, [])]
        q = _along(r.p, 10.0)
        if r.given:                                        # (a piece of the map's own on its end is not measured)
            q = [_along(graph.ways[k].p[min(i, j):max(i, j) + 1], 10.0) for k, i, j in r.steps if graph.ways[k].given is not None]
            each = np.concatenate([np.gradient(_metres(v)) for v in q])        # the metres every place stands for
            q = np.vstack(q)
        d, h = _really_off([build.tracks[i].line for i in ids], q), lay._on_hosts(r, q)
        d = np.where(h < 55.0, np.minimum(d, h), d)
        if r.cut and max(r.cut) > 0.0 and not r.given:     # (an end that was cut back on purpose)
            v = _metres(q)
            keep = (v >= r.cut[0]) & (v <= v[-1] - r.cut[1])
            d = d[keep]
            d = d if len(d) else np.zeros(1)
        w = build.tracks[tid]
        most: dict = {}                                    # what most of its length says
        for k, i, j in r.steps:
            say = graph.ways[k].th.tags
            a, b = sorted((i, j))
            for what in (("power", _power(say)), ("gauge", graph.ways[k].gauge_from == "map")):
                most[what] = most.get(what, 0.0) + P.length(graph.ways[k].p[a:b + 1])
        power = max(((v, k[1]) for k, v in most.items() if k[0] == "power"), default=(0.0, ("", 0.0, 0.0)))[1]
        said = most.get(("gauge", True), 0.0) >= most.get(("gauge", False), 0.0) and bool(most)
        for i in ids:
            out.drawn[i] = Drawn(i, r.things, round(float(d.max()), 2), round(float(d.mean()), 2), r.family,
                                 lay.spans.get(i, []), r.street, power)
        lost = d > 6.0                                     # … and no other track there either
        if lost.any():
            lost[lost] = _really_off(every, q[lost] if len(d) == len(q) else q[keep][lost]) > 6.0
            step = r.length / max(len(q) - 1, 1)
            edge = np.flatnonzero(np.diff(np.concatenate([[False], lost, [False]]).astype(int)))
            gone += [step * (b - a) for a, b in zip(edge[::2], edge[1::2]) if step * (b - a) >= 20.0]
        if r.given:                                        # a stretch that is not there at all is said by its length
            there = d < 1.0
            if not there.all():                            # (… and that no other track covers)
                short += float(each[~there][_really_off(every, q[~there]) > 1.0].sum())
            d = d[there] if there.any() else np.zeros(1)
        sums = mine if r.given else total
        sums[0] += float(d.sum())
        sums[1] += len(d)
        sums[2] = max(sums[2], float(d.max()))
        if d.max() > OFF_SAID:
            far.append((round(float(d.max()), 1), w.track.name or tid))
        words = {"map": "the map's", "guess": "the map does not say what the track is for"}[r.use_from]
        thing = r.things[0] if r.things else ""
        out.facts.append((tid, "use", RT.USES[r.use].words, r.use_from, words + (" tags" if r.use_from == "map" else ""), thing))
        whose = f"{by}'s" if r.given else "the map's"
        slow = bool(r.slower) and r.speed_from == "map"
        out.facts.append((tid, "speed", f"{w.speed:g} km/h", "guess" if slow else r.speed_from,
                          f"the map says {r.slower[0]:g} km/h, its bends as drawn are made for less" if slow else
                          f"{whose} speed" if r.speed_from == "map" else "the usual one for such a track and its bends", thing))
        out.facts.append((tid, "gauge", f"{w.gauge * 1000.0:,.0f} mm", "map" if said else "guess",
                          f"{whose} gauge" if said else "the map gives none, or none there is a kind of track for: the usual or "
                          "nearest one", thing))
        if power[0]:
            out.facts.append((tid, "power", power_words(power), "map", f"{whose} tags" if not r.given else f"{whose} list", thing))
        if r.given:
            out.facts.append((tid, "line", f"{r.length:,.0f} m", "map", f"{by}'s own straights, bends, transitions and cant", thing))
        types.setdefault(w.type.words, []).append(tid)
    for words, ids in sorted(types.items()):
        out.facts.append(("railway", "kind of track", words, "guess", f"{plural(len(ids), 'track')}: rails and sleepers are not in "
                          "the map, the usual ones for this country and use are taken", ""))
    for j in graph.joints:
        if not j.pid:
            continue
        out.facts.append((j.pid, "kind", RT.POINTS[j.row].words, j.row_from, j.why, j.thing))
    if len(gone):
        _leave(out, "stretches of the map's track that no real line follows", len(gone), sum(gone))
    if mine[1]:
        n = len([1 for k, t in lay.laid.items() if t and lay.runs[k].given])
        out.notes.append(f"{plural(n, 'track')} {'lies' if n == 1 else 'lie'} where {by} has {'it' if n == 1 else 'them'}: "
                         f"{mine[0] / mine[1]:.2f} m off on average, {mine[2]:.2f} m at most.")
        out.facts.append(("railway", f"distance from {by}'s lines", f"{mine[0] / mine[1]:.3f} m", "map", f"{mine[2]:.2f} m at most",
                          ""))
    if short >= 5.0:
        out.notes.append(f"{short:,.0f} m of {by}'s tracks are not drawn: the turnout they come from lies outside the square, or no "
                         "turnout of the app fits there.")
    if total[1]:
        n = len([1 for k, t in lay.laid.items() if t and not lay.runs[k].given])
        out.notes.append(f"{plural(n, 'track')} of railway: on average {total[0] / total[1]:.1f} m from the map's line, "
                         f"{total[2]:.1f} m at most.")
        out.facts.append(("railway", "distance from the map", f"{total[0] / total[1]:.2f} m", "map",
                          f"{total[2]:.2f} m at most; the map itself is good to 0.5 – 2 m", ""))
    if far:
        far.sort(reverse=True)
        out.notes.append(f"{plural(len(far), 'track')} {'lies' if len(far) == 1 else 'lie'} more than {OFF_SAID:.0f} m from the "
                         f"map's line somewhere (most: '{far[0][1]}', {far[0][0]:.1f} m): real turnouts and bends do not fit "
                         "there as the map draws them.")
    if lay.free_ends:
        out.notes.append(f"{plural(lay.free_ends, 'track')} {'ends' if lay.free_ends == 1 else 'end'} beside the track it joins in "
                         "the map: no real turnout fits there.")
    loose = sum(1 for r in lay.runs for e in r.ends if e == "loose") - lay.free_ends
    if loose > 0:
        out.notes.append(f"At {plural(loose, 'place')} a track meets another one at too sharp an angle for a turnout: it ends "
                         "there.")
    guess = sum(j.row_from == "guess" for j in graph.joints if j.pid)
    if guess:
        out.notes.append(f"{plural(guess, 'turnout')} {'has' if guess == 1 else 'have'} no size in the map: the usual one is "
                         "drawn (a guess).")


def _area(r) -> float:
    q = r - r[0]
    return 0.5 * float((q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]).sum())


def _beside(out: Rails, lay: _Layer, points, rect):
    """Signals, platforms, milestones and stops with the track they belong to."""
    x0, y0, x1, y1 = rect
    for th, p in points:
        if th.what in ("switch", "railway_crossing", "buffer_stop", "derail", "turntable", "traverser", "level_crossing",
                       "crossing", "tram_level_crossing", "tram_crossing"):
            continue
        area = isinstance(p, list)
        rings = [np.asarray(r, float) for r in p if len(r) > 2] if area else []
        if area and not rings:
            continue
        rings.sort(key=lambda r: -abs(_area(r)))
        q = rings[0] if area else np.asarray(p, float)
        c = q.mean(0)
        if not (x0 <= c[0] <= x1 and y0 <= c[1] <= y1):
            continue
        hit = _nearest(lay.build, c, 30.0) or ("", 0.0, 0.0)
        out.beside.append(Beside(th.what, hit[0], round(hit[1], 2), tuple(map(tuple, q.tolist())), dict(th.tags), th.id, area,
                                 tuple(tuple(map(tuple, r.tolist())) for r in rings)))


def _streets(out: Rails, lay: _Layer, graph: _Graph, roads, points=()):
    """Where streets and paths cross the tracks at their height."""
    build = lay.build
    tracks = [(i, w, w.line.box()) for i, w in build.tracks.items() if "/" not in i]
    # (where a track is not the map's own line, its level crossings are still known by their place)
    spots = {th.nodes[0]: np.asarray(p, float)[0] for th, p in points if "crossing" in th.what and th.what != "railway_crossing"
             and th.nodes and not isinstance(p, list)} if lay.given.pieces else {}
    guess = 0
    for th, p in sorted(roads, key=lambda e: _order(e[0].id)):
        p = np.asarray(p, float)
        if len(p) < 2:
            continue
        above, below = is_bridge(th.tags), is_tunnel(th.tags)
        level = layer_of(th.tags) or (1 if above else -1 if below else 0)
        lo, hi = p.min(0), p.max(0)
        for i, w, box in tracks:
            if box[0] > hi[0] or box[2] < lo[0] or box[1] > hi[1] or box[3] < lo[1]:
                continue
            street = lay.of[i].family == "tram" and lay.of[i].street
            if street:
                continue
            C, S = w.line.chords()
            ii, jj, t, u = P.crossings(p[:-1], p[1:], C[:-1], C[1:])
            seen = []
            for a, b, f, g in zip(ii.tolist(), jj.tolist(), t.tolist(), u.tolist()):
                m = float(S[b] + g * (S[b + 1] - S[b]))
                if any(abs(m - v) < 1.0 for v in seen):
                    continue
                seen.append(m)
                at = p[a] + f * (p[a + 1] - p[a])
                own = _layer_at(lay.spans[i], m)
                if own != level or above or below:         # (the street's bridge over the track's: it is the street's)
                    out.passes.append(Pass(i, round(m, 3), (float(at[0]), float(at[1])), th.id, th.tags.get("name", ""),
                                           th.what in FOOT, own > level or own == level and below,
                                           below or th.tags.get("cutting") not in (None, "no") or level < 0))
                    continue
                d = _unit(p[a + 1] - p[a])
                _q, e, _k = w.line.at(m)
                turn = abs(_turn(e, d))
                turn = min(turn, 180.0 - turn)
                if turn < 12.0:                            # it runs along the track
                    continue
                r = lay.of[i]
                near = {k for k, q in zip(r.keys, r.p) if abs(q[0] - at[0]) < 25.0 and abs(q[1] - at[1]) < 25.0}
                common = near & set(th.nodes)
                common |= {k for k in th.nodes if k in spots and math.dist(spots[k], at) < 25.0}
                tags = next((lay.marks[k][1] for k in sorted(common, key=str) if k in lay.marks), {})
                if r.given:                                # its owner's own list of level crossings
                    mine = min(lay.given.crossings, key=lambda c: math.dist(c[:2], at), default=None)
                    if mine is not None and math.dist(mine[:2], at) < CROSSING_NEAR:
                        common, tags = common or {mine[3]}, {**tags, **mine[2]}
                if not common:
                    guess += 1
                out.level_crossings.append(LevelCrossing(
                    i, round(m, 3), (float(at[0]), float(at[1])), th.id, th.tags.get("name", ""),
                    th.what in FOOT, round(turn, 1),
                    dict(tags), "map" if common else "guess"))
    # a crossing nobody marked, right beside a place where the same street passes under or over the railway: the street is
    # still down (or up) there
    kept = []
    for c in out.level_crossings:
        near = [q for q in out.passes if q.road == c.road and math.dist(q.at, c.at) < 90.0] if c.source == "guess" else []
        if near:
            q = min(near, key=lambda q: math.dist(q.at, c.at))
            out.passes.append(replace(q, track=c.track, m=c.m, at=c.at))
            guess -= 1
        else:
            kept.append(c)
    out.level_crossings = kept
    if guess:
        out.notes.append(f"At {plural(guess, 'place')} a street crosses a track in the map without a common point: drawn as a level "
                         "crossing (a guess).")
