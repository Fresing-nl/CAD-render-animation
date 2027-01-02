"""Railway tracks joined into a net (task 0904a; hand-over note ``tasks/0904/RAIL-API.md``). No Blender.

**The choices** – what a project keeps – are ``Net(country, tracks, points)``: ``Track``s (corners, radii, what the track
is for …) and ``Points`` that lie on them (turnouts, crossings, slips, buffers, turntables). One text each way:
``to_text`` / ``from_text``. Nothing worked out is ever saved.

**``work(net)``** gives ``Worked``: every track as a ``Laid`` (asked at any metre: place, direction, slope, lean, both
rail heads), every turnout's gear, the ways through (``route``, ``move``) and what does not fit, in words
(``problems``). A bend that is too tight, a slope too steep or a turnout without room is said, never refused; only
settings that mean nothing at all raise ``RailError``.

How a net hangs together: a turnout lies ON a track, which goes on through it; the branch is a track of its own whose
``start`` (or ``end``) names the turnout and whose metre 0 is the turnout's beginning. So every track is one line from
end to end, and a turnout moved along its track takes its branch along.

Metres, radians, world x y z; the height of a track is that of its LOWER rail's top; cant in mm, + = the left rail lies
higher; km/h.
"""

from __future__ import annotations

import heapq
import json
import math
from dataclasses import dataclass, field, fields, replace

import numpy as np

from . import rail_line as L
from . import rail_points as RP
from . import rail_types as RT
from . import rail_work_kinds as WK
from .rail_line import RailError

FORMAT = 1
JOINED = 1e-5               # m: two places nearer than this are one
APART_LEAST = 3.50          # m between two tracks' middles: nearer, two trains touch (without a bend's extra)
APART_HIGH = 5.5            # m of height between them that lets one pass under the other
APART_STEP = 4.0            # m between the places compared
TWIST = 4.0                 # mm of lean per metre of track: more is said (1 : 250)
OFF_HEIGHT = 0.005          # m: a crossing's two tracks may differ by this
ZONE_FAR = 30.0             # m past a turnout's end: the longest its shared sleepers are followed
LEVEL_STEP = 2.0            # m between the heights taken over from another track


# --------------------------------------------------------------------------------------------------------------------
# the choices
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Track:
    """One track. ``points``: its corners (x, y); a free end is its first / last one. ``radii`` / ``transitions`` /
    ``cants`` per corner between free ends (with ``start`` / ``end`` joined: per point on that side too): 0 / None /
    None = the app chooses. ``start`` / ``end``: "" free · a turnout's or turntable's id ("w1", "w3:right") · another
    track's end ("t2.end", "t2.start"). ``beside``: (track, metres to its left) or (track, metres, from, to): the
    parallel of another one, then ``points`` are not used. ``heights``: ((metre, z), …) of the lower rail."""
    id: str
    points: tuple = ()
    radii: tuple = ()
    transitions: tuple = ()
    cants: tuple = ()
    use: str = "yard"
    type: str = ""              # "" = the usual one of the net's country for this use (a guess)
    speed: float = 0.0          # km/h, 0 = the use's
    start: str = ""
    end: str = ""
    closed: bool = False
    beside: tuple = ()
    heights: tuple = ()
    follow: bool = False        # the heights were taken from the ground (``fit_heights``)
    name: str = ""
    floor: bool = False         # task 0904c: it lies on a floor or on the user's own model: the ground under it stays as it is
    style: str = ""             # equipment country, empty follows the network
    fleet: str = ""             # city stock override, empty follows the place


@dataclass(frozen=True)
class Points:
    """A turnout, crossing or other thing on a track. ``on``: the track; ``m``: the metre where it begins (a crossing: near
    which it crosses ``other``), None = at the track's end (``way`` 1) or start (-1); ``way``: 1 = a train that
    drives to higher metres meets the blades first. ``hand`` "left" / "right" as that train sees it. ``set``: how its
    drives stand. ``at`` (x, y, direction): a turntable's or traverser's middle."""
    id: str
    row: str = "1:9"
    on: str = ""
    m: float | None = None
    way: int = 1
    hand: str = "left"
    other: str = ""
    set: tuple = (0, 0)
    at: tuple = ()
    name: str = ""


@dataclass(frozen=True)
class Work:
    """Task 0904g: what a stretch of a track lies on, in or between: a bridge, a tunnel, walls … (``rail_work_kinds.KINDS``). ``a`` … ``b``: the
    metres of the track ``on`` (on a ring ``b`` may lie past its beginning). ``side``, ``look``, ``deck``, ``span``: the kind's choices, "" / 0 = its
    usual one. The tracks that run along beside it there belong to it too: ``rail_works`` finds them. Task 0904i: ``mouth``, ``mouth2`` how a tunnel
    begins and ends ("" = with its look, as its beginning), ``stuff`` how much stands there by itself ("few" | "" = usual | "many"), ``care`` "" = as
    its track, ``clean`` = no paint of others on it."""
    id: str
    kind: str = "concrete"
    on: str = ""
    a: float = 0.0
    b: float = 0.0
    side: str = "both"
    look: str = ""
    deck: str = ""
    span: float = 0.0
    name: str = ""
    mouth: str = ""
    mouth2: str = ""
    stuff: str = ""
    care: str = ""
    clean: bool = False


@dataclass(frozen=True)
class Net:
    country: str = "NL"
    tracks: tuple = ()
    points: tuple = ()
    works: tuple = ()

    def track(self, tid: str) -> Track:
        for t in self.tracks:
            if t.id == tid:
                return t
        raise RailError(f"There is no track '{tid}'")

    def point(self, pid: str) -> Points:
        for p in self.points:
            if p.id == pid:
                return p
        raise RailError(f"There is no turnout or crossing '{pid}'")

    def work(self, wid: str) -> Work:
        for k in self.works:
            if k.id == wid:
                return k
        raise RailError(f"There is no bridge or tunnel '{wid}'")

    def put(self, *things) -> "Net":
        """These tracks / points / works in the net: new ones at the end, one with the same id in its place."""
        tracks, points, works = list(self.tracks), list(self.points), list(self.works)
        for t in things:
            rows = tracks if isinstance(t, Track) else works if isinstance(t, Work) else points
            at = next((i for i, o in enumerate(rows) if o.id == t.id), None)
            if at is None:
                rows.append(t)
            else:
                rows[at] = t
        return replace(self, tracks=tuple(tracks), points=tuple(points), works=tuple(works))

    def free_id(self, stem: str) -> str:
        used = {t.id for t in (*self.tracks, *self.points, *self.works)}
        n = 1
        while f"{stem}{n}" in used:
            n += 1
        return f"{stem}{n}"

    def without(self, tid: str) -> "Net":
        """Without this track or turnout – and without what hangs on it: turnouts on it and tracks that begin or end at
        them keep their place as free ends only when they have points of their own."""
        gone, again = {tid}, True
        while again:
            again = False
            for p in self.points:
                if p.id not in gone and (p.on in gone or p.other in gone):
                    gone.add(p.id)
                    again = True
            for t in self.tracks:
                if t.id in gone:
                    continue
                ends = [e.split(":")[0].split(".")[0] for e in (t.start, t.end)]
                free = sum(1 for e in ends if not e or e in gone)
                if (t.beside and t.beside[0] in gone) or \
                        (any(e in gone for e in ends if e) and len(t.points) < max(free, 1)):
                    gone.add(t.id)
                    again = True
        tracks = tuple(replace(t, **{k: "" for k in ("start", "end")
                                     if getattr(t, k).split(":")[0].split(".")[0] in gone})
                       for t in self.tracks if t.id not in gone)
        return replace(self, tracks=tracks, points=tuple(p for p in self.points if p.id not in gone),
                       works=tuple(k for k in self.works if k.id not in gone and k.on not in gone))


def _plain(v):
    if isinstance(v, (list, tuple)):
        return [_plain(a) for a in v]
    return v.item() if isinstance(v, np.generic) else v


def _tuples(v):
    return tuple(_tuples(a) for a in v) if isinstance(v, list) else v


def to_text(net: Net) -> str:
    """The net's choices as one text; only what differs from the usual is written."""
    def row(t):
        return {f.name: _plain(getattr(t, f.name)) for f in fields(t)
                if f.name == "id" or getattr(t, f.name) != f.default}
    d = {"format": FORMAT, "country": net.country, "tracks": [row(t) for t in net.tracks], "points": [row(p) for p in net.points]}
    if net.works:
        d["works"] = [row(k) for k in net.works]
    return json.dumps(d, separators=(",", ":"), ensure_ascii=False)


def from_text(text: str) -> Net:
    damaged = "These tracks cannot be read: their text is damaged"
    try:
        d = json.loads(text)
        number = d["format"]
        lists = d["tracks"], d["points"], d.get("works", [])
    except (ValueError, KeyError, TypeError, RecursionError):
        raise RailError(damaged) from None
    if isinstance(number, bool) or not isinstance(number, int) or number < 1 or not all(isinstance(v, list) for v in lists):
        raise RailError(damaged)
    if number > FORMAT:
        raise RailError("These tracks were made with a newer version of the app")
    out = []
    for cls, rows in zip((Track, Points, Work), lists):
        try:
            out.append(tuple(cls(**{k: _tuples(v) for k, v in r.items()}) for r in rows))
        except (TypeError, AttributeError):
            raise RailError("These tracks have settings this version of the app does not know") from None
    net = Net(d.get("country", ""), *out)
    check(net)
    return net


def _num(v, what: str, least=None) -> float:
    if isinstance(v, (bool, np.bool_)) or not isinstance(v, (int, float, np.integer, np.floating)):
        raise RailError(f"{what} must be a number")
    try:
        f = float(v)
    except OverflowError:
        f = math.inf
    if not math.isfinite(f) or abs(f) > 1e8:
        raise RailError(f"{what} must be a number")
    if least is not None and f < least:
        raise RailError(f"{what} cannot be below {least:g}")
    return f


def check(net: Net) -> None:
    """Refuses settings that mean nothing (a wrong kind of value, a name that is not there), in words."""
    RT.need(RT.COUNTRIES, net.country, "country")
    ids = [t.id for t in (*net.tracks, *net.points, *net.works)]
    for t in (*net.tracks, *net.points, *net.works):
        for f in fields(t):                                # every setting is of its kind: text, a list, yes or no
            v = getattr(t, f.name)
            kind = {"str": str, "tuple": tuple, "bool": bool}.get(f.type)
            if kind and f.name != "id" and not isinstance(v, kind):
                raise RailError(f"'{t.id}' has a setting '{f.name}' that means nothing")
    for i in ids:
        if not isinstance(i, str) or not i or any(c in i for c in ":./"):
            raise RailError("A track or turnout needs a name without : . or /")
    if len(set(ids)) != len(ids):
        raise RailError("Two tracks or turnouts have the same name")
    tracks, points = {t.id: t for t in net.tracks}, {p.id: p for p in net.points}
    for t in net.tracks:
        if t.style:
            RT.need(RT.COUNTRIES, t.style, "equipment country")
    for k in net.works:
        RT.need(WK.KINDS, k.kind, "bridge or tunnel")
        if k.on not in tracks:
            raise RailError(f"'{k.id}' lies on track '{k.on}', which is not there")
        if k.side not in WK.SIDES:
            raise RailError(f"'{k.id}' stands on the left, the right or both sides")
        for v, there, what in ((k.mouth, WK.MOUTHS, "tunnel mouth"), (k.mouth2, WK.MOUTHS, "tunnel mouth"), (k.stuff, WK.STUFF, "amount"), (k.care, WK.CARE, "care")):
            if v:
                RT.need(there, v, what)
        _num(k.span, f"A distance of '{k.id}'", 0.0)
        if not _num(k.a, f"The metre of '{k.id}'") < _num(k.b, f"The metre of '{k.id}'"):
            raise RailError(f"'{k.id}' ends before it begins")
    for p in net.points:
        row = RT.need(RT.POINTS, p.row, "turnout")
        if p.way not in (1, -1) or p.hand not in ("left", "right"):
            raise RailError(f"'{p.id}' needs a side (left or right) and a way it faces")
        if not isinstance(p.set, tuple) or len(p.set) != 2 or \
                not all(0 <= _num(v, f"How '{p.id}' stands") <= (1 if row.shape not in ("table", "traverser") else 1e4)
                        for v in p.set):
            raise RailError(f"How '{p.id}' stands is a number from 0 to 1 for each of its two drives")
        if row.shape in ("table", "traverser"):
            if len(p.at) != 3:
                raise RailError(f"'{p.id}' needs a place and a direction")
            [_num(v, f"The place of '{p.id}'") for v in p.at]
            continue
        if p.on not in tracks:
            raise RailError(f"'{p.id}' lies on track '{p.on}', which is not there")
        if p.m is not None:
            _num(p.m, f"The metre of '{p.id}'")
        elif row.shape in ("simple", "derailer", "expansion"):
            raise RailError(f"'{p.id}' needs the metre where it lies on its track")
        if row.shape in ("diamond", "single_slip", "double_slip", "gauntlet") and (p.other not in tracks or p.other == p.on):
            raise RailError(f"'{p.id}' needs a second track to cross")
        if row.shape == "wye" and p.m is not None:
            raise RailError(f"'{p.id}' has two bent ways: it lies at a track's end, not on one")
    for t in net.tracks:
        RT.need(RT.USES, t.use, "use")
        if t.type:
            RT.need(RT.TYPES, t.type, "kind of track")
        _num(t.speed, f"The speed of '{t.id}'", 0.0)
        for q in t.points:
            if not isinstance(q, tuple) or len(q) != 2:
                raise RailError(f"A point of '{t.id}' needs x and y")
            [_num(v, f"A point of '{t.id}'") for v in q]
        for q in t.heights:
            if not isinstance(q, tuple) or len(q) != 2:
                raise RailError(f"A height of '{t.id}' needs a metre and a height")
            [_num(v, f"A height of '{t.id}'") for v in q]
        at = sorted(q[0] for q in t.heights)
        for a, b in zip(at, at[1:]):
            if b - a < 1e-3:
                raise RailError(f"'{t.id}' has two heights at {a:g} m")
        for r in t.radii:
            _num(0.0 if r is None else r, f"A radius of '{t.id}'", 0.0)
        for a in t.transitions:
            for v in (a if isinstance(a, tuple) else (a,)):
                _num(0.0 if v is None else v, f"A transition of '{t.id}'", 0.0)
            if isinstance(a, tuple) and len(a) != 2:
                raise RailError(f"A transition of '{t.id}' is a length, or one before and one after the bend")
        for v in t.cants:
            _num(0.0 if v is None else v, f"The cant of '{t.id}'")
        if t.beside:
            if len(t.beside) not in (2, 4) or not isinstance(t.beside[0], str) or t.beside[0] not in tracks or t.beside[0] == t.id:
                raise RailError(f"'{t.id}' lies beside a track that is not there")
            [_num(v, f"The distance of '{t.id}'") for v in t.beside[1:]]
            if len(t.beside) == 4 and abs(t.beside[3] - t.beside[2]) < 1e-3:
                raise RailError(f"'{t.id}' lies beside no length of another track")
            if t.start or t.end or t.closed:
                raise RailError(f"'{t.id}' lies beside another track: it cannot begin or end at a turnout")
            continue
        if t.closed and (t.start or t.end):
            raise RailError(f"'{t.id}' closes on itself: it cannot begin or end at a turnout")
        for e in (t.start, t.end):
            if not e:
                continue
            if "." in e:
                tid, _dot, which = e.partition(".")
                if tid not in tracks or which not in ("start", "end") or tid == t.id:
                    raise RailError(f"'{t.id}' goes on from '{e}', which is not there")
                continue
            pid, _dot, side = e.partition(":")
            if pid not in points:
                raise RailError(f"'{t.id}' begins or ends at '{pid}', which is not there")
            shape = RT.POINTS[points[pid].row].shape
            if shape not in ("simple", "wye", "three_way", "table", "traverser"):
                raise RailError(f"No track can begin at '{pid}'")
            if side not in ("", "left", "right") or (shape in ("wye", "three_way") and not side):
                raise RailError(f"'{t.id}' needs to know which way of '{pid}' it is (left or right)")


# --------------------------------------------------------------------------------------------------------------------
# what comes out
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Problem:
    """Something that does not fit: said, never blocked. ``value`` / ``limit`` in the unit the words use."""
    kind: str               # bend | room | slope | rounding | turnout | overlap | close | under | cross | height | cant | s_bend | end
    track: str
    m: float
    x: float
    y: float
    value: float
    limit: float
    words: str


@dataclass(frozen=True)
class Exit:
    """Where a drive along a track can leave it (or passes a turnout from its rear). ``needs``: ((turnout, drive,
    position), …) to take it; ``to`` = (track, metre, way) or None = nothing to choose, but ``stay`` must hold.
    ``stay``: the same for going straight on, None = the track ends here. ``turn``: the vehicle stands still while
    a turntable or traverser moves."""
    m: float
    node: str
    needs: tuple
    to: tuple | None
    stay: tuple | None
    turn: bool = False


@dataclass(frozen=True)
class Place:
    """Somewhere on the net: a track, a metre, and which way one looks (+1 to higher metres)."""
    track: str
    m: float
    way: int = 1


class Laid:
    """A track as it lies."""

    def __init__(self, track: Track, line: L.Line, type_: RT.TrackType, use: RT.Use, speed: float):
        self.track, self.id, self.line, self.type, self.use, self.speed = track, track.id, line, type_, use, speed
        self.length = line.length
        self.gauge = type_.gauge
        self.rail = RT.RAILS[type_.rail]
        self.sleeper = RT.SLEEPERS[type_.sleeper]
        self.lead = [0.0, 0.0]                             # m of it that lie in the turnout at its start / end
        self.bends = list(line.bends)
        self.cant_at = (np.zeros(1), np.zeros(1))         # metres, mm (+ = left rail higher), straight between
        self.rise = (np.array([0.0, self.length]), np.zeros(2), np.zeros(2))   # metres, heights, slopes
        self.closed = line.closed

    @property
    def apart(self) -> float:
        """m between the middles of the two rail heads."""
        return self.gauge + self.rail.head

    def cant(self, m):
        m = np.asarray(m, float)
        if self.closed:                                    # (a ring's rows begin somewhere on it and go once round)
            m = self.cant_at[0][0] + np.mod(m - self.cant_at[0][0], self.length)
        return np.interp(m, *self.cant_at)

    def within(self, m, a: float, b: float):
        """Whether the metres ``m`` lie from ``a`` to ``b`` (on a ring: also over its beginning)."""
        m = np.asarray(m, float)
        return np.mod(m - a, self.length) <= b - a if self.closed else (m >= a) & (m <= b)

    def height(self, m):
        """(height of the lower rail's top, slope) at the metres ``m``; past the ends straight on."""
        m = np.asarray(m, float)
        s, z, g = self.rise
        if self.closed:
            m = s[0] + np.mod(m - s[0], self.length)
        c = np.clip(m, s[0], s[-1])
        i = np.clip(np.searchsorted(s, c, "right") - 1, 0, len(s) - 2)
        S, u = s[i + 1] - s[i], c - s[i]
        mid = 2.0 * (z[i + 1] - z[i]) / S - 0.5 * (g[i] + g[i + 1])        # the slope half way: two parabolas
        h = 0.5 * S
        a, b = (mid - g[i]) / h, (g[i + 1] - mid) / h
        w = np.maximum(u - h, 0.0)
        v = np.minimum(u, h)
        slope = g[i] + a * v + b * w
        out = z[i] + g[i] * v + 0.5 * a * v * v + mid * w + 0.5 * b * w * w
        return out + slope * (m - c), slope

    def at(self, m) -> "Where":
        m = np.asarray(m, float)
        p, t, k = self.line.at(m)
        z, slope = self.height(m)
        c = self.cant(m) * 0.001
        lift = c / self.apart                              # sine of the lean
        flat = np.sqrt(np.maximum(1.0 - lift * lift, 0.0))
        n = np.stack([-t[..., 1], t[..., 0]], -1)
        half = 0.5 * self.apart
        mid = np.concatenate([p, (z + 0.5 * np.abs(c))[..., None]], -1)
        across = np.concatenate([n * flat[..., None], lift[..., None]], -1)
        long = 1.0 / np.sqrt(1.0 + slope * slope)
        ahead = np.stack([t[..., 0] * long, t[..., 1] * long, slope * long], -1)
        up = np.cross(ahead, across)
        up = up / np.sqrt((up * up).sum(-1))[..., None]
        return Where(m, mid, ahead, across, up, k, slope, c * 1000.0, mid + half * across, mid - half * across)


@dataclass(frozen=True)
class Where:
    """A track at the metres ``m``: ``mid`` between the rail heads, on their tops; unit vectors ``ahead``, ``left`` (from
    the right rail to the left one) and ``up``; the bend ``k`` (1/m, + = left), the ``slope``, the ``cant`` (mm, + = left
    rail higher); the middle of the running surface of the ``left_rail`` and ``right_rail``."""
    m: np.ndarray
    mid: np.ndarray
    ahead: np.ndarray
    left: np.ndarray
    up: np.ndarray
    k: np.ndarray
    slope: np.ndarray
    cant: np.ndarray
    left_rail: np.ndarray
    right_rail: np.ndarray


@dataclass(frozen=True)
class Node:
    """A turnout or crossing as it lies: ``shape``, its beginning (``track``, ``m``) and end ``m2`` on its track; for a
    crossing ``m`` … ``m2`` round ``mid`` = (metre on ``track``, metre on ``other``, angle). ``speed`` km/h over the
    branch; ``time`` s to move. ``ways``: names of its ways; ``drives`` how many it has. ``clear``: per track that
    leaves it, the metre beyond which a train no longer stands in the other's way."""
    id: str
    row: RT.Points
    shape: str
    track: str
    m: float
    m2: float
    way: int
    other: str = ""
    mid: tuple = ()
    speed: float = 0.0
    time: float = 0.0
    drives: int = 1
    clear: dict = field(default_factory=dict)
    at: tuple = ()
    ports: tuple = ()          # a turntable's tracks: ((track, "start" | "end"), …), in the order of its positions


# --------------------------------------------------------------------------------------------------------------------
# working it out
# --------------------------------------------------------------------------------------------------------------------

NICE = (10000, 8000, 6000, 5000, 4000, 3500, 3000, 2500, 2000, 1800, 1500, 1200, 1000, 900, 800, 760, 700, 600, 500, 450,
        400, 350, 300, 275, 250, 225, 200, 190, 180, 160, 150, 140, 125, 120, 110, 100, 90, 80, 70, 60, 50, 45, 40, 35, 30,
        25, 22, 20, 18)


def rule_for(use: RT.Use, speed: float):
    """What a corner of a track of this use gets (``rail_line.from_corners``): the usual radius, or the largest round
    one that has room; its transitions from the cant and the speed."""
    kept = {}

    def ramp(r):
        if r not in kept:
            kept[r] = RT.ramp_for(speed, RT.cant_for(r, speed) if use.cant else 0.0, r if use.cant else 0.0)
        return kept[r]

    def calm(turn, r, a):                                  # nobody is pushed aside harder than is usual at this speed
        if not use.cant:
            return True
        a = min(L.tangents(turn, r, a, a)[2:])
        d = min(RT.cant_for(r, speed), 1000.0 * a / RT.RAMP_LEAST, 1000.0 * a / (RT.RAMP * speed))
        d = RT.CANT_STEP * math.floor(d / RT.CANT_STEP + 1e-6)
        return RT.CANT_BASE * speed ** 2 / r - d <= RT.CANT_SHORT

    def chosen(turn, room):
        want = max(use.r_usual, min(20.0 / max(abs(turn), 1e-6), 10000.0))     # (a kink of a degree: a wide bend)
        for share in (1.0, 0.75, 0.5):                     # (shorter transitions before none at all)
            for c in NICE:
                if c > want or c < use.r_min:
                    continue
                a = math.ceil(share * ramp(c))
                if L.tangents(turn, c, a, a)[0] <= room:
                    return c, float(a), float(a)
        sn, cs = L.sc(abs(turn))
        t = sn / (1.0 + cs) if abs(turn) < 3.0 else 1e9
        if room / max(t, 1e-9) >= use.r_min:               # no room for transitions: one arc as wide as fits
            return math.floor(room / t * 0.999), 0.0, 0.0
        a = ramp(use.r_min)
        return use.r_min, a, a

    def rule(turn, room, r):
        if r:
            return r, ramp(r), ramp(r)
        got = chosen(turn, room)
        if abs(turn) < 1e-9 or calm(turn, got[0], got[1]):
            return got
        for c in reversed(NICE):                           # a wider one, where there is room for it
            if c > got[0]:
                for share in (1.0, 0.5, 0.0):
                    a = float(math.ceil(share * ramp(c)))
                    if L.tangents(turn, c, a, a)[0] <= room and calm(turn, c, a):
                        return c, a, a
        return got
    return rule


class _Known(dict):
    """An id that is not there is said in words."""

    def __init__(self, what):
        super().__init__()
        self.what = what
        self.lost = {}                                     # id -> why it is not there

    def __missing__(self, key):
        raise RailError(self.lost.get(key) or f"There is no {self.what} '{key}'")


class Worked:
    """A net worked out (``work``). ``tracks``: id -> ``Laid`` (a slip's own ways and a turntable's places are tracks too:
    "x1/1", "d1/0"); ``nodes``: id -> ``Node``; ``problems``."""

    def __init__(self, net: Net):
        check(net)
        self.net = net
        self.tracks: dict[str, Laid] = _Known("track")
        self.nodes: dict[str, Node] = _Known("turnout")
        self.exits: dict = {}
        self._said: list = []
        self._gear: dict = {}
        self._refs: dict = {}                              # track -> [(a, b, other track)]: heights taken over
        self._plan()
        self._crossings()
        self._tables()
        self._zones()
        self._heights()
        self._ways()
        self._check()

    # ---- the lines ---------------------------------------------------------------------------------------------------
    def _say(self, kind, track, m, value, limit, words):
        w = self.tracks[track]
        m = float(w.line.on(float(m)))
        p, _t, _k = w.line.at(m)
        self._said.append(Problem(kind, track, m, float(p[0]), float(p[1]), float(value), float(limit), words))

    @property
    def problems(self) -> list:
        return list(self._said)

    def name(self, i: str) -> str:
        for t in (*self.net.tracks, *self.net.points, *self.net.works):
            if t.id == i:
                return t.name or t.id
        return i

    def _needs(self, t: Track) -> set:
        """The tracks whose line must be there before this one's."""
        out = set()
        if t.beside:
            return {t.beside[0]}
        for e in (t.start, t.end):
            if "." in e:
                out.add(e.partition(".")[0])
            elif e:
                p = self.net.point(e.partition(":")[0])
                if p.on:
                    out.add(p.on)
        return out

    def _plan(self):
        todo = {t.id: t for t in self.net.tracks}
        needs = {i: self._needs(t) for i, t in todo.items()}
        while todo:
            ready = [i for i in todo if needs[i] <= self.tracks.keys()]
            if not ready:
                ring = ", ".join(f"'{i}'" for i in list(todo)[:4])
                raise RailError(f"These tracks each wait for the other: {ring}. One of them must lie by itself")
            for i in ready:
                t = todo.pop(i)
                use = RT.USES[t.use]
                kind = RT.TYPES[t.type or RT.COUNTRIES[self.net.country].type_of(t.use)]
                speed = t.speed or use.speed
                try:
                    line, lead = self._line(t, use, speed)
                except RailError as e:
                    raise RailError(f"'{t.name or t.id}': {e}") from None
                w = self.tracks[i] = Laid(t, line, kind, use, speed)
                w.lead = lead

    def _toe(self, p: Points):
        """(track it lies on, metre where it begins, way) – the ends of a track for a wye."""
        w = self.tracks[p.on]
        m = float(p.m) if p.m is not None else (w.length if p.way > 0 else 0.0)
        return w, (m % w.length if w.closed else m), p.way

    def _branch(self, p: Points, side: str) -> L.Line:
        """The way through turnout ``p`` that a branch takes, from where the turnout begins."""
        w, m, way = self._toe(p)
        row = RT.POINTS[p.row]
        hand = 1 if (side or p.hand) == "left" else -1
        half = 0.5 if row.shape == "wye" else 1.0
        late = row.shift if row.shape == "three_way" and side == "right" else 0.0
        _t, long, _rest = RP.sizes(row, w.gauge)
        add = ([(late, 0.0, 0.0)] if late else []) + RP.branch_pieces(row, hand, half, w.gauge)
        if row.shape == "wye":
            x, y, h = w.line.end if way > 0 else w.line.turned().end
            return L.Line(x, y, h, add)
        along = w.line.part(m, m + way * (long + late + 10.0))
        return along.bent(add)

    def _end(self, e: str, other: tuple):
        """What a track's end is joined to: (line inside it or None, (x, y, direction it leaves in) or None, id of a
        turntable or "")."""
        if not e:
            return None, None, ""
        if "." in e:
            tid, _dot, which = e.partition(".")
            ln = self.tracks[tid].line
            x, y, h = ln.end if which == "end" else ln.turned().end
            return None, (x, y, h), ""
        pid, _dot, side = e.partition(":")
        p = self.net.point(pid)
        row = RT.POINTS[p.row]
        if row.shape == "table":
            c, q = np.array(p.at[:2], float), np.array(other, float)
            v = q - c
            far = math.sqrt(float(v @ v))
            if far <= 0.5 * row.long + 0.1:
                raise RailError("its point beside the turntable lies on the turntable")
            r = 0.5 * row.long / far
            return None, (c[0] + r * v[0], c[1] + r * v[1], L.direction(*v)), pid
        if row.shape == "traverser":
            d = L.unit(p.at[2])
            v = np.array(other, float) - np.array(p.at[:2], float)
            o, ahead = d[0] * v[1] - d[1] * v[0], 1.0 if v @ d >= 0 else -1.0
            r = ahead * 0.5 * row.long
            return None, (p.at[0] + r * d[0] - o * d[1], p.at[1] + r * d[1] + o * d[0],
                          p.at[2] + (0.0 if ahead > 0 else math.pi)), pid
        ln = self._branch(p, side)
        return ln, ln.end, ""

    def _line(self, t: Track, use: RT.Use, speed: float):
        if t.beside:
            base = self.tracks[t.beside[0]].line
            if len(t.beside) == 2 and base.closed:         # the whole of a ring: a ring too
                return base.beside(float(t.beside[1])), [0.0, 0.0]
            a, b = (t.beside[2], t.beside[3]) if len(t.beside) == 4 else (0.0, base.length)
            return base.part(float(a), float(b)).beside(float(t.beside[1])), [0.0, 0.0]
        rule = rule_for(use, speed)
        if t.closed:
            return L.from_corners(t.points, t.radii, t.transitions, rule, True), [0.0, 0.0]
        P = list(t.points)
        free = (not t.start) + (not t.end)
        if len(P) < free or (len(P) < 1 and not (t.start or t.end)):
            raise RailError("a track needs two points, or a turnout to begin at")
        need = [e for e in (t.start, t.end) if e and "." not in e and RT.POINTS[self.net.point(
            e.partition(":")[0]).row].shape in ("table", "traverser")]
        if need and not P:
            raise RailError("a track at a turntable needs a point")
        la, a, _ta = self._end(t.start, P[0] if P else None)
        lb, b, _tb = self._end(t.end, P[-1] if P else None)
        end = (b[0], b[1], b[2] + math.pi) if b else None
        radii, trans = list(t.radii), list(t.transitions)
        own = {}                                           # corner of the line -> which of the track's radii is its
        if a is None and end is None:
            mid = L.from_corners(P, radii, trans, rule)
            own = {i + 1: i for i in range(len(P) - 2)}
        elif a is None:                                    # drawn from its joined end, then turned round
            n = len(P) - 1
            mid = L.lead(b, P[::-1], ([0] * (n - len(radii)) + radii[::-1]) if radii else (),
                         ([None] * (n - len(trans)) + [v[::-1] if isinstance(v, tuple) else v for v in trans[::-1]])
                         if trans else None, rule)
            own = {mid.put_in + 1 + i: n - 1 - i for i in range(n)}
            bends = [L.Bend(mid.length - v.b, mid.length - v.a, v.r, v.out, v.into, -v.turn, v.corner, v.want, v.share)
                     for v in reversed(mid.bends)]
            mid = mid.turned()
            mid.bends = tuple(bends)
        elif not P and end is None:
            mid = None
        elif not P:
            v = (b[0] - a[0], b[1] - a[1])
            u = L.unit(a[2])
            over = -(v[0] * u[0] + v[1] * u[1])            # two turnouts' straight ends may lie over each other
            if la and lb and JOINED < over and abs(v[0] * u[1] - v[1] * u[0]) < 1e-3 and \
                    abs(L.wrap(end[2] - a[2])) < 1e-5 and \
                    0.5 * over < min(q.L[-1] if q.k0[-1] == q.k1[-1] == 0.0 else 0.0 for q in (la, lb)):
                la, lb = (q.part(0.0, q.length - 0.5 * over) for q in (la, lb))
                a, b, v = la.end, lb.end, (0.0, 0.0)
            mid = None if v[0] * v[0] + v[1] * v[1] < JOINED ** 2 else L.connect(a, end, rule)
        else:
            mid = L.lead(a, P, radii, trans, rule, end)
            own = {mid.put_in + 1 + i: i for i in range(len(P) - (end is None))}
        parts = [ln for ln in (la, mid, lb.turned() if lb else None) if ln is not None]
        if not parts:
            raise RailError("a track needs a length")
        d = la.length if la else 0.0
        out = L.chain(parts)
        out.bends = tuple(replace(v, a=v.a + d, b=v.b + d, corner=own.get(v.corner, -1)) for v in (mid.bends if mid else ()))
        return out, [d, lb.length if lb else 0.0]

    # ---- crossings, slips, turntables ----------------------------------------------------------------------------------
    def _crossings(self):
        for p in self.net.points:
            row = RT.POINTS[p.row]
            if row.shape in ("simple", "three_way", "wye"):
                w, m, way = self._toe(p)
                _t, long, _r = RP.sizes(row, w.gauge)
                m2 = m if row.shape == "wye" else m + way * (long + (row.shift if row.shape == "three_way" else 0.0))
                self.nodes[p.id] = Node(p.id, row, row.shape, p.on, m, m2, way,
                                        speed=RP.branch_speed(row.r * (2.0 if row.shape == "wye" else 1.0)),
                                        time=row.time, drives=2 if row.shape == "three_way" else 1)
            elif row.shape in ("derailer", "buffer"):
                w, m, way = self._toe(p)
                self.nodes[p.id] = Node(p.id, row, row.shape, p.on, m, m, way, time=row.time,
                                        drives=int(row.shape == "derailer"))
            elif row.shape == "expansion":
                w, m, way = self._toe(p)
                self.nodes[p.id] = Node(p.id, row, row.shape, p.on, m, m + way * row.long, way, drives=0)
            elif row.shape == "gauntlet":
                self._gauntlet(p, row)
            elif row.shape in ("diamond", "single_slip", "double_slip"):
                self._crossing(p, row)

    def _gauntlet(self, p: Points, row):
        """Two tracks that lie in each other for a stretch: from where their sleepers touch to where they part again."""
        a, b = self.tracks[p.on], self.tracks[p.other]
        s = np.linspace(0.0, b.length, max(int(b.length / 0.25), 8) + 1)
        q = b.line.at(s)[0]
        m, o, past = (np.asarray(v) for v in a.line.locate(q[:, 0], q[:, 1]))
        near = (np.abs(o) < max(a.sleeper.long, b.sleeper.long, 2.6) + 0.1) & (past < 0.01)
        e = np.flatnonzero(np.diff(np.concatenate([[0], near.astype(int), [0]])))
        runs = [(i, j - 1) for i, j in zip(e[::2], e[1::2]) if j - i > 2 and np.abs(o[i:j]).min() < 0.8 * a.gauge and (o[i:j].min() > 0) == (o[i:j].max() > 0)]
        if not runs:
            self.nodes.lost[p.id] = f"'{self.name(p.id)}' has no place: its two tracks do not lie in each other there"
            self._say("cross", p.on, p.m or 0.0, 0.0, 0.0, f"'{self.name(p.on)}' and '{self.name(p.other)}' do not lie in each other "
                      f"where '{self.name(p.id)}' should lie")
            return
        i, j = min(runs, key=lambda r: abs(0.5 * float(m[r[0]] + m[r[1]]) - p.m) if p.m is not None else 0.0)
        ma, mb = 0.5 * float(m[i] + m[j]), 0.5 * float(s[i] + s[j])
        half = 0.5 * max(abs(float(m[j] - m[i])), float(s[j] - s[i]))
        half = min(half, ma, a.length - ma, mb, b.length - mb) if not (a.closed or b.closed) else half
        turn = float(L.wrap(b.line.heading(mb) - a.line.heading(ma)))
        self.nodes[p.id] = Node(p.id, row, row.shape, p.on, ma - half, ma + half, 1, p.other, (ma, mb, turn), drives=0)

    def _crossing(self, p: Points, row):
        a, b = self.tracks[p.on], self.tracks[p.other]
        all_ = L.cross(a.line, b.line)
        taken = [n.mid for n in self.nodes.values() if n.mid and {n.track, n.other} == {p.on, p.other}]
        free = [c for c in all_ if not any(abs(c[0] - q[0]) < 0.5 or abs(c[0] - q[1]) < 0.5 for q in taken)]
        if not free:
            self.nodes.lost[p.id] = f"'{self.name(p.id)}' has no place: its two tracks do not cross there"
            self._say("cross", p.on, p.m or 0.0, 0.0, 0.0, f"'{self.name(p.on)}' and '{self.name(p.other)}' do not cross "
                      f"where '{self.name(p.id)}' should lie")
            return
        def off(c):
            d = abs(c[0] - p.m) if p.m is not None else 0.0
            return min(d % a.length, -d % a.length) if a.closed else d
        ma, mb, turn = min(free, key=off)
        same = 1 if abs(turn) <= 0.5 * math.pi else -1       # b runs the same way as a
        sharp = L.wrap(turn if same > 0 else turn - math.pi)
        s, c = L.sc(0.5 * abs(sharp))
        half = 0.5 * row.long
        if not half:
            half = 0.5 * a.gauge * max(c / max(s, 0.02), 1.0) + 2.0
        drives = 0
        if row.shape != "diamond":
            drives = 2
            t = row.r * s / c                             # where the slip leaves: the usual radius at this angle
            if t > half - 0.5 or t < 1.0:
                t = min(max(t, 1.0), max(half - 0.5, 1.0))
            sides = ("1", "2") if row.shape == "double_slip" else ("1",) if (p.hand == "left") == (sharp > 0) else ("2",)
            for side in sides:
                (u, mu, du), (v, mv, dv) = ((a, ma, 1), (b, mb, same)) if side == "1" else ((b, mb, same), (a, ma, 1))
                ends = (mu - du * t, mv + dv * t)
                if not ((u.closed or 0 <= ends[0] <= u.length) and (v.closed or 0 <= ends[1] <= v.length)) or \
                        abs(sharp) < 1e-3:
                    self._say("turnout", p.on, ma, 0.0, 0.0, f"'{self.name(p.id)}' has no room for its slip")
                    continue
                ends = tuple(e % x.length if x.closed else e for e, x in zip(ends, (u, v)))
                q, h = u.line.at(ends[0])[0], float(u.line.heading(ends[0])) + (0.0 if du > 0 else math.pi)
                e, g = v.line.at(ends[1])[0], float(v.line.heading(ends[1])) + (0.0 if dv > 0 else math.pi)
                try:
                    line = L.connect((q[0], q[1], h), (e[0], e[1], g), lambda _t, room, _r: (row.r, 0.0, 0.0))
                except RailError:
                    continue
                i = f"{p.id}/{side}"
                tr = replace(a.track, id=i, points=(), radii=(), transitions=(), cants=(), start="", end="", closed=False,
                             beside=(), heights=(), name=f"{self.name(p.id)}, slip")
                w = self.tracks[i] = Laid(tr, line, a.type, a.use, a.speed)
                w.slip = (u.id, ends[0], du, v.id, ends[1], dv, t)
                w.lead = [0.0, 0.0]
        self.nodes[p.id] = Node(p.id, row, row.shape, p.on, ma - half, ma + half, 1, p.other, (ma, mb, turn),
                                RP.branch_speed(row.r) if drives else 0.0, row.time, drives)

    def _tables(self):
        for p in self.net.points:
            row = RT.POINTS[p.row]
            if row.shape not in ("table", "traverser"):
                continue
            ports = [(t.id, k) for t in self.net.tracks for k in ("start", "end") if getattr(t, k) == p.id]
            for i, (tid, k) in enumerate(ports):
                w = self.tracks[tid]
                x, y, h = w.line.end if k == "end" else w.line.turned().end
                q = f"{p.id}/{i}"
                tr = Track(q, use=w.track.use, type=w.type.id, name=self.name(p.id))
                d = self.tracks[q] = Laid(tr, L.Line(x, y, h, [(row.long, 0.0, 0.0)]), w.type, w.use, 5.0)
                d.lead = [0.0, 0.0]
            self.nodes[p.id] = Node(p.id, row, row.shape, "", 0.0, 0.0, 1, time=row.time, at=tuple(map(float, p.at)),
                                    ports=tuple(ports))

    def heights_by(self, fit) -> dict:
        """The heights ``fit`` gives its tracks one after the other, each when those it lies on have theirs (``_lie``):
        id -> heights. The net worked out here is used up by it."""
        was = {i: w.track for i, w in self.tracks.items()}
        self._heights(fit)
        return {i: w.track.heights for i, w in self.tracks.items() if w.track is not was[i]}

    # ---- heights and cant --------------------------------------------------------------------------------------------
    def _together(self, w: Laid, m0: float, way: int, base: Laid, far: float, least: float) -> float:
        """How far from metre ``m0`` along ``way`` the track ``w`` lies within ``least`` metres of ``base``."""
        s = np.arange(0.0, far + 0.5, 0.5)
        q = w.line.at(m0 + way * s)[0]
        _m, o, past = base.line.locate(q[:, 0], q[:, 1])
        out = np.nonzero((np.abs(o) >= least) | (past > 0))[0]
        return float(s[out[0]]) if len(out) else far

    def _zones(self):
        """Where a track lies on another one's sleepers it has that one's height and lean."""
        Z = {i: [] for i in self.tracks}
        for t in self.net.tracks:
            w = self.tracks[t.id]
            for k, e in enumerate((t.start, t.end)):
                if not e or "." in e or not w.lead[k]:
                    continue
                p = self.net.point(e.partition(":")[0])
                least = max(w.sleeper.long, 2.4) + 0.1
                far = min(w.lead[k] + ZONE_FAR, w.length)
                m0, way = (0.0, 1) if k == 0 else (w.length, -1)
                if RT.POINTS[p.row].shape == "wye":
                    Z[t.id].append((0.0, w.lead[k], p.on, k) if k == 0 else (w.length - w.lead[k], w.length, p.on, k))
                    self.nodes[p.id].clear[t.id] = w.lead[k] if k == 0 else w.length - w.lead[k]
                    continue
                base = self.tracks[p.on]
                u = self._together(w, m0, way, base, far, least)
                Z[t.id].append((0.0, u, p.on, 0) if k == 0 else (w.length - u, w.length, p.on, 1))
                c = self._together(w, m0, way, base, min(w.lead[k] + 60.0, w.length), APART_LEAST)
                self.nodes[p.id].clear[t.id] = m0 + way * c
        for n in self.nodes.values():
            if not n.mid:
                continue
            b, ma, mb = self.tracks[n.other], n.mid[0], n.mid[1]
            u = [self._together(b, mb, d, self.tracks[n.track], min(ZONE_FAR, 0.4 * b.length if b.closed else
                 (b.length - mb if d > 0 else mb)), 2.6) for d in (1, -1)]
            Z[n.other].append((mb - max(u[1], 0.0), mb + max(u[0], 0.0), n.track, 2))
        for i, w in self.tracks.items():
            if hasattr(w, "slip"):
                Z[i].append((0.0, w.length, w.slip[0], 0))
            elif "/" in i:
                node = self.nodes[i.split("/")[0]]
                tid, k = node.ports[int(i.split("/")[1])]
                Z[i].append((0.0, w.length, tid, 3 if k == "end" else 4))
        for i, z in Z.items():                               # two that overlap: each has its half, with a gap to change
            long = self.tracks[i].length if self.tracks[i].closed else 0.0     # (a ring's: from the first one once round)
            if long:
                z[:] = [(a % long, a % long + b - a, *r) for a, b, *r in z]
            z.sort()
            for j in range(len(z) - (not long or len(z) < 2)):
                q = (j + 1) % len(z)
                add = long if q <= j else 0.0
                (a0, b0, *r0), (a1, b1, *r1) = z[j], z[q]
                a1, b1 = a1 + add, b1 + add
                if a1 < b0 + 1.0:
                    m = 0.5 * (max(a1, a0) + min(b0, max(b1, a1)))
                    z[j] = (a0, max(m - 0.5, a0), *r0)
                    z[q] = (min(m + 0.5, b1) - add, b1 - add, *r1)
            self._refs[i] = [v for v in z if v[1] - v[0] > 1e-6]

    def _heights(self, fit=None):
        todo, done = dict(self.tracks), set()
        needs = {}
        for i, w in todo.items():
            needs[i] = {v[2] for v in self._refs.get(i, ())}
            if w.track.beside:
                needs[i].add(w.track.beside[0])
            for e in (w.track.start, w.track.end):
                if "." in e:
                    needs[i].add(e.partition(".")[0])
        while todo:
            ready = [i for i in todo if needs[i] <= done]
            if not ready:                                  # they wait for each other: the first goes by itself
                ready = [next(iter(todo))]
            for i in ready:
                w = todo.pop(i)
                self._lie(w, done, fit)
                done.add(i)

    def _plane(self, base: Laid, w: Laid, s, kind: int):
        """The height of the lower rail (m), its slope and the cant (mm) of ``w`` at its metres ``s`` as it lies on the
        sleepers of ``base``."""
        s = np.asarray(s, float)
        p, t, _k = w.line.at(s)
        if kind in (3, 4):                                 # a turntable: level with the track that runs onto it
            z, _g = base.height(base.length if kind == 3 else 0.0)
            return np.full(s.shape, float(z)), np.zeros(s.shape), np.zeros(s.shape)
        m, o, past = base.line.locate(p[:, 0], p[:, 1])
        past = np.where(m <= 0.0, -past, past)
        z, g = base.height(m + past)
        c = base.cant(m) * 0.001
        _p, tb, _k = base.line.at(m)
        fall = c / base.apart
        mid = z + 0.5 * np.abs(c) + o * fall
        along, beside = t[:, 0] * tb[:, 0] + t[:, 1] * tb[:, 1], tb[:, 0] * t[:, 1] - tb[:, 1] * t[:, 0]
        slope = g * along + fall * beside
        own = (fall * along - g * beside) * w.apart        # how the plane leans across this track
        return mid - 0.5 * np.abs(own), slope, own * 1000.0

    def _own_cant(self, w: Laid) -> tuple:
        """The cant of the track's own bends: (metres, mm), straight between them; a ring's from one round before it to one
        after."""
        t, use, B = w.track, w.use, []                     # per bend: where its ramps begin and end, its cant
        for b in w.bends:
            hand = t.cants[b.corner] if 0 <= b.corner < len(t.cants) else None
            if hand is not None:
                d = float(hand)
                need = max(RT.ramp_for(0.0, abs(d)), 1.0)
                ramp = (max(b.into, need), max(b.out, need))
            elif use.cant:
                d = RT.cant_for(b.r, w.speed)
                for u in (b.into, b.out):
                    d = min(d, 1000.0 * u / RT.RAMP_LEAST, 1000.0 * u / (RT.RAMP * w.speed))
                d = RT.CANT_STEP * math.floor(d / RT.CANT_STEP + 1e-6)
                ramp = (b.into, b.out)
            else:
                continue
            if abs(d) < 1e-9:
                continue
            a, c = b.a + b.into, max(b.b - b.out, b.a + b.into)
            B.append((a - ramp[0], a, c, c + ramp[1], -d if b.turn > 0 else d))
        if w.closed:
            B = [(*(m + q * w.length for m in p[:4]), p[4]) for q in (-1, 0, 1) for p in B]
        if not B:
            return np.array([-w.length, 2.0 * w.length]), np.zeros(2)
        B = np.array(B)
        m = B[:, :4].ravel()
        if (np.diff(m) >= 0.0).all():
            return m, (B[:, 4:5] * np.array([[0.0, 1.0, 1.0, 0.0]])).ravel()
        # ramps that run into the next bend's: of bends to one side the higher one counts, the two sides are added
        up = np.array([0.0, 1.0, 1.0, 0.0])
        more = []
        for i in range(len(B)):
            for k in range(i + 1, len(B)):
                if B[k, 0] >= B[i, 3]:
                    break
                if B[i, 4] * B[k, 4] > 0:
                    x = np.unique(np.concatenate([B[i, :4], B[k, :4]]))
                    e = np.interp(x, B[i, :4], up * B[i, 4]) - np.interp(x, B[k, :4], up * B[k, 4])
                    for q in np.nonzero(e[:-1] * e[1:] < 0)[0]:
                        more.append(x[q] + (x[q + 1] - x[q]) * e[q] / (e[q] - e[q + 1]))
        m = np.unique(np.concatenate([m, more]))
        hi, lo = np.zeros(len(m)), np.zeros(len(m))
        for p in B:
            v = np.interp(m, p[:4], up * p[4])
            hi, lo = np.maximum(hi, v), np.minimum(lo, v)
        return m, hi + lo

    def _lie_beside(self, w: Laid):
        """As high and as much on its side as the track it follows, also when it runs the other way."""
        t = w.track
        base, o = self.tracks[t.beside[0]], float(t.beside[1])
        a, b = (t.beside[2], t.beside[3]) if len(t.beside) == 4 else (0.0, base.length)
        d = 1.0 if b >= a else -1.0
        own, there = w.line.base or (np.array([0.0, w.length]), np.array([0.0, w.length]))
        knots = np.concatenate([base.rise[0], base.cant_at[0]])
        if base.closed:
            knots = np.concatenate([knots + q * base.length for q in (-1, 0, 1)])
        knots = d * (knots - a)
        knots = np.interp(knots[(knots > 0.0) & (knots < there[-1])], there, own)
        s = np.unique(np.concatenate([np.linspace(0.0, w.length, max(2, math.ceil(w.length / 10.0) + 1)),
                                      np.clip(w.line.s, 0.0, w.length), knots]))
        s = s[np.concatenate([[True], np.diff(s) > 1e-6])]
        s[-1] = w.length
        m = a + d * np.interp(s, own, there)
        z, g = base.height(m)
        k = base.line.k(m)
        w.rise = (s, z, d * g / np.maximum(1.0 - d * k * o, 0.05))
        w.cant_at = (s, d * base.cant(m))

    def _lie(self, w: Laid, done: set, fit=None):
        """The track's heights and its lean along it. ``fit(w, stretches)`` may give it other heights first: the stretches
        are those that lie on no other track's sleepers, (from, to, (height, slope) it must begin with, … end with)."""
        t, long = w.track, w.length
        if t.beside:
            self._lie_beside(w)
            if t.heights:
                w.rise = self._round(w) if w.closed else self._rise(w, 0.0, long, None, None)
            return
        own = self._own_cant(w)
        zones = [v for v in self._refs.get(w.id, ()) if v[2] in done]
        pins = {}                                          # an end that goes on from another track's: height, slope, cant
        for k, e in enumerate((t.start, t.end)):
            tid, dot, which = e.partition(".")
            if dot and tid in done:
                b = self.tracks[tid]
                m = b.length if which == "end" else 0.0
                z, g = b.height(m)
                d = 1.0 if (which == "end") == (k == 0) else -1.0
                pins[k] = (float(z), d * float(g), d * float(b.cant(m)))
        begin = zones[0][0] if w.closed and zones else 0.0
        S, free, CM = [], [], []
        a, at = begin, pins[0][:2] if 0 in pins else None
        for z0, z1, ref, kind in zones:
            n = max(2, math.ceil((z1 - z0) / LEVEL_STEP) + 1)
            s = np.linspace(z0, z1, n)
            h, g, c = self._plane(self.tracks[ref], w, s, kind)
            if z0 - a > 1e-6:
                free.append((a, z0, at, (float(h[0]), float(g[0]))))
                S.append(None)
            S.append((s, h, g))
            CM.append((s, c))
            a, at = z1, (float(h[-1]), float(g[-1]))
        if begin + long - a > 1e-6:
            last = (float(S[0][1][0]), float(S[0][2][0])) if w.closed and S else pins[1][:2] if 1 in pins else None
            free.append((a, begin + long, at, last))
            S.append(None)
        if fit is not None:
            new = fit(w, free)
            if new is not None:
                new = sorted((m % long if w.closed else m, z) for m, z in new)
                w.track = replace(t, heights=tuple(new), follow=True)
        if w.closed and not zones:
            w.rise = self._round(w)
        else:
            todo = iter(free)
            parts = [self._rise(w, *next(todo)) if v is None else v for v in S]
            s = np.concatenate([p[0] for p in parts])
            keep = np.concatenate([[True], np.diff(s) > 1e-9])
            w.rise = tuple(np.concatenate([p[j] for p in parts])[keep] for j in range(3))
        # cant: the zones' own, and from them back to the track's within a ramp
        for k, m in ((0, 0.0), (1, long)):
            if k in pins:
                CM.append((np.array([m]), np.array([pins[k][2]])))
        CM.sort(key=lambda c: c[0][0])
        if w.closed:
            CM = [(m + q * long, c) for q in (-1, 0, 1) for m, c in CM]
        if CM:
            own = self._leant(w, own, CM)
        if w.closed:                                       # once round, from where its heights begin
            q = w.rise[0][0]
            k = (own[0] > q) & (own[0] < q + long)
            z = float(np.interp(q, *own))
            own = np.concatenate([[q], own[0][k], [q + long]]), np.concatenate([[z], own[1][k], [z]])
        w.cant_at = own

    def _leant(self, w: Laid, own: tuple, CM: list) -> tuple:
        """The track's own cant with the stretches ``CM`` (metres, mm) taken over from others put in."""
        lo, hi = (-w.length, 2.0 * w.length) if w.closed else (0.0, w.length)
        inside = [(c[0][0], c[0][-1]) for c in CM]
        rows, reach, far = [], [], []
        for m, c in CM:
            rows += zip(m.tolist(), c.tolist())
            ends = []
            for edge, val, d in ((m[0], c[0], -1), (m[-1], c[-1], 1)):
                x = float(edge + d * max(RT.ramp_for(w.speed, abs(val - float(np.interp(edge, *own)))), 0.5))
                ends.append(x)
                if lo <= x <= hi:
                    far.append((x, len(reach)))
            reach.append(ends)
        for x, i in far:                                   # (where two ramps meet it goes straight from one to the other)
            if not any(j != i and u - 1e-9 <= x <= v + 1e-9 for j, (u, v) in enumerate(reach)):
                rows.append((x, float(np.interp(x, *own))))
        rows += [(m, v) for m, v in zip(own[0].tolist(), own[1].tolist())
                 if not any(u - 1e-9 <= m <= x + 1e-9 for u, x in reach)]
        rows.sort()
        return np.array([q[0] for q in rows]), np.array([q[1] for q in rows])

    def _round(self, w: Laid) -> tuple:
        """The heights of a ring that lies on no other track's sleepers: from the middle of a slope once round."""
        long = w.length
        V = sorted((float(m) % long, float(z)) for m, z in w.track.heights)
        if len(V) < 2:
            z = V[0][1] if V else 0.0
            return np.array([0.0, long]), np.array([z, z]), np.zeros(2)
        (m0, z0), (m1, z1) = (V[-1][0] - long, V[-1][1]), V[0]
        pin = (0.5 * (z0 + z1), (z1 - z0) / max(m1 - m0, 1e-6))
        a = 0.5 * (m0 + m1)
        return self._rise(w, a, a + long, pin, pin)

    def _rise(self, w: Laid, a: float, b: float, first, last) -> tuple:
        """The heights from metre ``a`` to ``b``: straight slopes between the track's own heights, every change rounded;
        ``first`` / ``last``: (height, slope) it must have there."""
        rows = w.track.heights
        if w.closed:
            rows = [(m % w.length + q * w.length, z) for m, z in rows for q in (-1, 0, 1)]
        V = sorted((float(m), float(z)) for m, z in rows if a + 1e-3 < m < b - 1e-3 or
                   (first is None and m <= a + 1e-3) or (last is None and m >= b - 1e-3))
        if not V:
            if first is None and last is None:
                return np.array([a, b]), np.zeros(2), np.zeros(2)
            if first is None or last is None:              # level again as soon as the rounding allows
                z, g = first or last
                g = g if first else -g
                S = min(b - a, max(abs(g) * w.use.r_height, 1.0))
                s, h, k = [0.0, S], [z, z + 0.5 * g * S], [g, 0.0]
                if b - a - S > 1e-6:
                    s.append(b - a)
                    h.append(h[-1])
                    k.append(0.0)
                s, h, k = np.array(s), np.array(h), np.array(k)
                return (a + s, h, k) if first else ((b - s)[::-1], h[::-1], -k[::-1])
            return np.array([a, b]), np.array([first[0], last[0]]), np.array([first[1], last[1]])

        def at_end(m):                                     # the height of a free end: on the user's slopes, level past them
            return float(np.interp(m, [v[0] for v in V], [v[1] for v in V]))
        A, B = (a, first[0] if first else at_end(a)), (b, last[0] if last else at_end(b))
        V = [A, *(v for v in V if a + 1e-3 < v[0] < b - 1e-3), B]

        def lead(p, slope, q, share):
            """Where the given slope at ``p`` turns into the one to ``q``, so that the change can be rounded."""
            span, T = abs(q[0] - p[0]), 0.0
            d = 1.0 if q[0] > p[0] else -1.0
            for _ in range(6):
                g = d * (q[1] - p[1] - d * slope * T) / (span - T)
                T = min(0.5 * abs(g - slope) * w.use.r_height, share * span)
            return [(p[0] + d * T, p[1] + d * slope * T)] if T > 1e-3 else []
        if first:
            V[1:1] = lead(V[0], first[1], V[1], 0.5 if len(V) > 2 or not last else 0.3)
        if last:
            V[-1:-1] = lead(V[-1], last[1], V[-2], 0.5 if len(V) > 3 or not first else 0.4)
        m = np.array([v[0] for v in V])
        z = np.array([v[1] for v in V])
        g = np.diff(z) / np.diff(m)
        S, H, G = [a], [z[0]], [first[1] if first else g[0]]
        for i in range(1, len(m) - 1):
            d = g[i] - g[i - 1]
            T = 0.5 * abs(d) * w.use.r_height
            room = min((m[i] - m[i - 1]) * (1.0 if i == 1 else 0.5),
                       (m[i + 1] - m[i]) * (1.0 if i == len(m) - 2 else 0.5))
            if T > room * (1.0 + 1e-6):
                if abs(d) > 1e-4:
                    r = 2.0 * room / abs(d)
                    self._say("rounding", w.id, m[i], r, w.use.r_height, f"'{self.name(w.id)}' at {w.line.on(m[i]):.0f} m: the "
                              f"change of slope is rounded with a radius of {r:.0f} m ({w.use.r_height:.0f} m is usual)")
                T = room
            if T > 1e-3:
                for s, k in ((-T, g[i - 1]), (T, g[i])):
                    if m[i] + s > S[-1] + 1e-6:
                        S.append(m[i] + s)
                        H.append(z[i] + s * k)
                        G.append(k)
            elif m[i] > S[-1] + 1e-6:
                S.append(m[i])
                H.append(z[i])
                G.append(0.5 * (g[i] + g[i - 1]))
        if b > S[-1] + 1e-6:
            S.append(b)
            H.append(z[-1])
            G.append(last[1] if last else g[-1])
        else:                                              # (rounded right up to the end)
            S[-1], H[-1], G[-1] = b, z[-1], last[1] if last else g[-1]
        return np.array(S), np.array(H), np.array(G)

    # ---- the ways through --------------------------------------------------------------------------------------------
    def _ways(self):
        X = {(i, d): [] for i in self.tracks for d in (1, -1)}

        def add(track, way, m, node, needs, to, stay, turn=False):
            X[(track, way)].append(Exit(float(m), node, needs, to, stay, turn))

        branch = {}
        for t in self.net.tracks:
            for k, e in enumerate((t.start, t.end)):
                w = self.tracks[t.id]
                here, out = (0.0, -1) if k == 0 else (w.length, 1)
                if "." in e:
                    tid, _dot, which = e.partition(".")
                    o = self.tracks[tid]
                    there, into = (o.length, -1) if which == "end" else (0.0, 1)
                    add(t.id, out, here, "", (), (tid, there, into), None)
                    add(tid, -into, there, "", (), (t.id, here, -out), None)
                elif e:
                    pid, _dot, side = e.partition(":")
                    branch.setdefault(pid, []).append((side, t.id, here, -out))
            w = self.tracks[t.id]
            if w.closed:
                add(t.id, 1, w.length, "", (), (t.id, 0.0, 1), None)
                add(t.id, -1, 0.0, "", (), (t.id, w.length, -1), None)
        for n in self.nodes.values():
            i = n.id
            if n.shape in ("simple", "three_way"):
                for side, tid, here, into in branch.get(i, ()) or [("", "", 0, 0)]:
                    late = side == "right" and n.shape == "three_way"
                    drive, m = (1, n.m + n.way * n.row.shift) if late else (0, n.m)
                    m = m % self.tracks[n.track].length if self.tracks[n.track].closed else m
                    stay = ((i, drive, 0),)
                    if not tid:
                        for d in (1, -1):
                            add(n.track, d, m, i, (), None, stay)
                        continue
                    # (a branch's metre 0 is the turnout's own beginning, also for the late one of a three-way)
                    if late:
                        add(n.track, n.way, m, i, ((i, 1, 1),), (tid, here + into * n.row.shift, into), stay)
                        add(tid, -into, here + into * n.row.shift, i, ((i, 1, 1),), (n.track, m, -n.way), None)
                    else:
                        add(n.track, n.way, m, i, ((i, 0, 1),), (tid, here, into), stay)
                        add(tid, -into, here, i, ((i, 0, 1),), (n.track, m, -n.way), None)
                    add(n.track, -n.way, m, i, (), None, stay)
            elif n.shape == "wye":
                for side, tid, here, into in branch.get(i, ()):
                    pos = ((i, 0, 0 if side == "left" else 1),)
                    add(n.track, n.way, n.m, i, pos, (tid, here, into), None)
                    add(tid, -into, here, i, pos, (n.track, n.m, -n.way), None)
            elif n.shape == "derailer":
                for d in (1, -1):
                    add(n.track, d, n.m, i, (), None, ((i, 0, 0),))
            elif n.shape in ("single_slip", "double_slip"):
                far = None
                for side in ("1", "2"):
                    w = self.tracks.get(f"{i}/{side}")
                    if w is None:
                        continue
                    u, mu, du, v, mv, dv, far = w.slip
                    add(u, du, mu, i, ((i, 0, 1),), (w.id, 0.0, 1), ((i, 0, 0),))
                    add(w.id, -1, 0.0, i, ((i, 0, 1),), (u, mu, -du), None)
                    add(u, -du, mu, i, (), None, ((i, 0, 0),))
                    add(v, -dv, mv, i, ((i, 1, 1),), (w.id, w.length, -1), ((i, 1, 0),))
                    add(w.id, 1, w.length, i, ((i, 1, 1),), (v, mv, dv), None)
                    add(v, dv, mv, i, (), None, ((i, 1, 0),))
            elif n.shape in ("table", "traverser"):
                half = 0.5 * n.row.long
                for j, (tid, k) in enumerate(n.ports):
                    q, w = f"{i}/{j}", self.tracks[tid]
                    here, out = (0.0, -1) if k == "start" else (w.length, 1)
                    add(tid, out, here, i, ((i, 0, j),), (q, 0.0, 1), None)
                    add(q, -1, 0.0, i, ((i, 0, j),), (tid, here, -out), None)
                    for j2, (tid2, k2) in enumerate(n.ports):
                        if j2 == j:
                            continue
                        q2, w2 = self.tracks[f"{i}/{j2}"], self.tracks[tid2]
                        here2, out2 = (0.0, -1) if k2 == "start" else (w2.length, 1)
                        a, b = self.tracks[q].line, q2.line
                        end = a.at(a.length)[0] - b.at(0.0)[0]
                        if end @ end < 0.02 ** 2:              # straight across
                            add(q, 1, w_long(n), i, ((i, 0, j),), (tid2, here2, -out2), None)
                            continue
                        opposite = abs(L.wrap(a.h[0] - b.h[0])) > 0.5 * math.pi
                        if n.shape == "table" or opposite:
                            add(q, 1, half, i, ((i, 0, j2),), (q2.id, half, -1), ((i, 0, j),), True)
                        else:
                            add(q, -1, half, i, ((i, 0, j2),), (q2.id, half, -1), ((i, 0, j),), True)
        for (tid, d), rows in X.items():
            rows.sort(key=lambda e: (d * e.m, e.stay is None))
        self.exits = X

    def stands(self) -> dict:
        """(turnout, drive) -> its position, as the net's choices say."""
        return {(p.id, d): p.set[d] for p in self.net.points for d in (0, 1)}

    def move(self, place: Place, metres: float, stand: dict | None = None):
        """From ``place`` ``metres`` on (below 0: backwards, still looking the same way), through turnouts as they
        ``stand``. -> (place, metres it could not go because the track ended, turnouts that stood wrong for it)."""
        if metres < 0:
            p, left, wrong = self.move(replace(place, way=-place.way), -metres, stand)
            return replace(p, way=-p.way), -left if left else 0.0, wrong
        legs, left, wrong = self._run(place, metres, stand)
        tid, _a, b, d = legs[-1]
        return Place(tid, b, d), left, wrong

    def _run(self, place: Place, metres: float, stand=None):
        stand = self.stands() if stand is None else stand
        tid, m, d = place.track, float(place.m), place.way
        w = self.tracks.get(tid)
        if w is None or d not in (1, -1):
            raise RailError(f"There is no track '{tid}'")
        m = float(w.line.on(m))
        legs, wrong, left, came = [], [], float(metres), None
        for _ in range(100000):
            stop, go = None, None
            for e in self.exits[(tid, d)]:
                if d * (e.m - m) < -1e-9 or came is not None and e.node == came[0] and abs(e.m - came[1]) < 1e-9 \
                        and (e.to is None or e.stay is not None):
                    continue
                if d * (e.m - m) > left + 1e-12:
                    break
                ok = all(_stands(stand, n) for n in e.needs)
                if e.to is not None and ok and not (e.turn and _same(e.to, tid)):
                    stop, go = e.m, e
                    break
                if e.stay is None:
                    if e.to is not None and not any(all(_stands(stand, n) for n in o.needs) for o in self.exits[(tid, d)]
                                                    if abs(o.m - e.m) < 1e-9 and o is not e):
                        if e.node and self.nodes[e.node].shape in ("table", "traverser", "wye") and \
                                self.nodes[e.node].track == tid or e.node and \
                                self.nodes[e.node].shape in ("table", "traverser"):
                            stop = e.m                    # nothing lies there now
                            break
                        wrong.append(e.node)              # from its rear: the wheels push the blades over
                        stop, go = e.m, e
                        break
                elif e.to is None and not all(_stands(stand, n) for n in e.stay):
                    wrong.append(e.node)
            end = stop if stop is not None else min(max(m + d * left, 0.0), w.length)
            legs.append((tid, m, end, d))
            left -= abs(end - m)
            if go is None:
                return legs, (left if left > 1e-9 else 0.0), wrong
            came = (go.node, go.to[1])
            tid, m, d = go.to
            w = self.tracks[tid]
        raise RailError("This way never ends")

    def route(self, a: Place, b, turn_back: float | None = None, avoid=()) -> "Route | None":
        """The shortest way from ``a`` to ``b`` (a ``Place``; its ``way`` 0 = either) with each turnout's position; None =
        there is none. ``turn_back``: metres to go beyond a turnout before the train may change direction there; None =
        it never does. ``avoid``: ids of tracks not to use."""
        for p in (a, b):
            if p.track not in self.tracks:
                raise RailError(f"There is no track '{p.track}'")
            if not math.isfinite(p.m):
                raise RailError(f"A place on '{p.track}' needs a metre")
        end = self.tracks[b.track]
        if end.closed:
            b = replace(b, m=float(end.line.on(b.m)))
        elif not -1e-6 <= b.m <= end.length + 1e-6:        # past the track's end
            return None
        else:
            b = replace(b, m=float(end.line.on(b.m)))
        heap = [(0.0, 0, a.track, float(self.tracks[a.track].line.on(a.m)), a.way, None, ())]
        n, seen = 1, set()
        best = None
        while heap:
            cost, _n, tid, m, d, came, trail = heapq.heappop(heap)
            if best is not None and cost >= best[0]:
                break
            key = (tid, round(m, 6), d, came)
            if key in seen:
                continue
            seen.add(key)
            needs = []                                     # what must stand on the way along this track
            over = None                                    # where this track ends for a train (more ways may begin there)
            w = self.tracks[tid]
            goal = d * (b.m - m) if tid == b.track and b.way in (0, d) else -1.0
            table = self.nodes.get(tid.split("/")[0]) if "/" in tid else None
            if turn_back is not None and table is not None and table.shape == "traverser" and d > 0:
                half = 0.5 * table.row.long                # on a traverser it leaves on the side it came from
                if m < half - 1e-9:
                    heapq.heappush(heap, (cost + half - m + 50.0, n, tid, half, -1, None,
                                          (*trail, (tid, m, half, d, (), (), False))))
                    n += 1
            for e in self.exits[(tid, d)]:
                if d * (e.m - m) < -1e-9 or came is not None and e.node == came[0] and abs(e.m - came[1]) < 1e-9 \
                        and (e.to is None or e.stay is not None):
                    continue
                if over is not None and abs(e.m - over) > 1e-9:
                    break
                run = abs(e.m - m)
                if 0.0 <= goal <= run:
                    break
                leg = (tid, m, e.m, d, tuple(needs))
                if e.to is not None and e.to[0].split("/")[0] not in avoid and e.to[0] not in avoid:
                    heapq.heappush(heap, (cost + run + (5.0 if e.turn else 0.0), n, *e.to, (e.node, e.to[1]),
                                          (*trail, (*leg, e.needs, e.turn))))
                    n += 1
                if turn_back is not None and e.node and (e.to is None or e.stay is None) and \
                        self.nodes[e.node].shape not in ("table", "traverser", "derailer"):
                    # past a turnout from its rear: go on until clear of it, then back
                    t2, m2, d2 = (tid, e.m, d) if e.to is None else e.to
                    stand = {(q, i): v for q, i, v in (*(e.stay or ()), *e.needs)}
                    legs, left, _w = self._run(Place(t2, m2, d2), turn_back, {**{k: 0 for k in self.stands()}, **stand})
                    if not left and not any(v[0] in avoid for v in legs):
                        path = (*trail, (*leg, e.needs, False)) if e.to is not None else trail
                        out = [(v[0], v[1], v[2], v[3], self._straight(v), (), False) for v in legs]
                        if e.to is None:
                            out[0] = (tid, m, out[0][2], d, self._straight((tid, m, out[0][2], d)), (), False)
                        # back the way it came, as far as the turnout: until then a part of the train still stands beyond it
                        back = [(v[0], v[2], v[1], -v[3], self._straight((v[0], v[2], v[1], -v[3])), (), False) for v in reversed(legs)]
                        heapq.heappush(heap, (cost + run + 2.0 * turn_back + 50.0, n, t2, m2, -d2, None, (*path, *out, *back)))
                        n += 1
                if e.stay is None:
                    over = e.m
                    continue
                needs += [(abs(e.m - m), *v) for v in e.stay]
            if goal >= 0.0:
                ahead = [e for e in self.exits[(tid, d)] if e.stay is None and d * (e.m - m) >= 0]
                if (not ahead or d * (ahead[0].m - m) >= goal - 1e-9) and (best is None or cost + goal < best[0]):
                    best = (cost + goal, (*trail, (tid, m, float(b.m), d, tuple(v for v in needs if v[0] <= goal), (), False)))
        return Route(self, best[1]) if best else None

    def _straight(self, leg) -> tuple:
        tid, a, b, d = leg
        return tuple((abs(e.m - a), *v) for e in self.exits[(tid, d)] if d * (e.m - a) > 1e-9 and d * (b - e.m) >= 0
                     and e.stay for v in e.stay)

    # ---- the gear ----------------------------------------------------------------------------------------------------
    def gear(self, pid: str) -> RP.Gear:
        """What lies in a turnout or crossing (``rail_points.Gear``): blades, frogs, check rails, long sleepers."""
        if pid not in self._gear:
            n = self.nodes[pid]
            if n.shape in ("simple", "three_way", "wye"):
                self._gear[pid] = self._leaving(n)
            elif n.mid:
                self._gear[pid] = self._cross_gear(n)
            elif n.shape == "expansion":
                w = self.tracks[n.track]
                self._gear[pid] = RP.joint(n.row, (n.track, n.m, n.way, w.line.part(n.m, n.m2)), w.sleeper.long, w.type.spacing)
            else:
                self._gear[pid] = RP.Gear({})
        return self._gear[pid]

    def _leaving(self, n: Node) -> RP.Gear:
        w, p = self.tracks[n.track], self.net.point(n.id)
        ways = {}
        joined = {}
        for t in self.net.tracks:
            for k, e in enumerate((t.start, t.end)):
                if e.partition(":")[0] == n.id and "." not in e:
                    joined[e.partition(":")[2] or p.hand] = (t.id, k)
        sides = {"simple": (p.hand,), "three_way": ("left", "right"), "wye": ("left", "right")}[n.shape]
        long = abs(n.m2 - n.m)
        if n.shape != "wye":
            ways["main"] = (n.track, n.m, n.way, w.line.part(n.m, n.m2))
        for side in sides:
            late = n.row.shift if n.shape == "three_way" and side == "right" else 0.0
            if side in joined:
                tid, k = joined[side]
                b = self.tracks[tid]
                m0, d = (late, 1) if k == 0 else (b.length - late, -1)
                far = min(max(b.lead[k] - late, long - late), b.length - late)
                ways[side] = (tid, m0, d, b.line.part(m0, m0 + d * far), late)
            else:
                ln = self._branch(p, side)
                ways[side] = ("", late, 1, ln.part(late, ln.length) if late else ln, late)
        long = w.sleeper.long
        far = RP.sizes(n.row, w.gauge)[0] + (long + 0.3) * 1.15 * n.row.n + 3.0
        on = []
        for name, (tid, m0, d, ln, *_late) in ways.items():
            if tid and long > 0:
                ln = self.tracks[tid].line.part(m0, self._free_to(n, tid, m0, d, ln.length, far))
            on.append(ln)
        return RP.leaving(n.row, ways, w.gauge, long, w.type.spacing, on)

    def _free_to(self, n: Node, tid: str, m0: float, d: int, least: float, most: float) -> float:
        """The metre of track ``tid`` as far as turnout ``n``, whose way begins at ``m0`` there, may lay its sleepers: to
        the next turnout's beginning, halfway to one that comes the other way."""
        t, end = self.tracks[tid], m0 + d * least
        far = min(most, (t.length - m0) if d > 0 else m0)
        row = self.net.track(tid)
        if row.start and row.end and tid != n.track and "." not in row.start + row.end:
            far = min(far, 0.5 * t.length)
        for q in self.nodes.values():
            if q.id == n.id or q.shape not in ("simple", "three_way", "diamond", "single_slip", "double_slip", "gauntlet"):
                continue
            if q.track == tid:
                near, back = sorted((d * (q.m - m0), d * (q.m2 - m0)))
                other_way = q.mid or q.way != d
            elif q.other == tid and q.mid:
                near, other_way = d * (q.mid[1] - m0) - 0.5 * abs(q.m2 - q.m), True
            else:
                continue
            if near >= least - 0.5:
                far = min(far, 0.5 * (least + near) if other_way and not q.mid else near)
        return end if far <= least else m0 + d * far

    def own_sleepers(self, tid: str) -> np.ndarray:
        """The metres of track ``tid`` where its own sleepers lie: every ``type.spacing``, but where the long ones of its
        turnouts and crossings lie (``gear(id).sleepers``)."""
        t = self.tracks[tid]
        if t.sleeper.long <= 0 or "/" in tid:
            return np.zeros(0)
        taken = []
        for i, n in self.nodes.items():
            g = self.gear(i)
            if not g.sleepers or all(v[0] != tid for v in g.ways.values()):
                continue
            q = np.array([(s.x, s.y, s.long) for s in g.sleepers])
            m, o, past = t.line.locate(q[:, 0], q[:, 1])
            m = m[(np.abs(o) < 0.5 * q[:, 2]) & (past < 0.3)]
            if len(m):
                m = np.sort(m)                             # (a ring's own beginning may lie in the middle of them)
                cut = np.nonzero(np.diff(m) > 5.0)[0] + 1
                taken += [(float(v[0]), float(v[-1])) for v in np.split(m, cut)]
        gap, at, out = t.type.spacing, 0.0, []
        for a, b in [*sorted(taken), (t.length + 0.5 * gap, 0.0)]:
            a -= 0.5 * gap
            k = int((a - at) / gap + 0.5)
            if k > 0:
                out.append(at + (np.arange(k) + 0.5) * (a - at) / k)
            at = max(at, b + 0.5 * gap)
        return np.concatenate(out) if out else np.zeros(0)

    def _cross_gear(self, n: Node) -> RP.Gear:
        a, b = self.tracks[n.track], self.tracks[n.other]
        ma, mb, turn = n.mid
        same = 1 if abs(turn) <= 0.5 * math.pi else -1
        half = 0.5 * (n.m2 - n.m)
        ways = {"a": (n.track, n.m, 1, a.line.part(ma - half, ma + half)),
                "b": (n.other, mb - same * half, same, b.line.part(mb - same * half, mb + same * half))}
        for side in ("1", "2"):
            w = self.tracks.get(f"{n.id}/{side}")
            if w is not None:
                ways[side] = (w.id, 0.0, 1, w.line, half - w.slip[6], half - w.slip[6])
        on = None
        if a.sleeper.long > 0.0 and n.shape != "gauntlet":     # its sleepers go on until the two tracks have room for their own
            s, _c = L.sc(abs(turn if same > 0 else L.wrap(turn - math.pi)))
            far = (a.sleeper.long + 0.3) / max(s, 0.02) + 1.0
            on = []
            for tid, m0, d in ((n.track, ma, 1), (n.other, mb, same)):
                on.append([max(self._beside(n, tid, m0, e * d, half, far), half) for e in (-1, 1)])
            back, ahead = (min(on[0][k], on[1][k]) for k in (0, 1))
            on = [a.line.part(ma - back, ma + ahead), b.line.part(mb - same * back, mb + same * ahead)], back, ahead
        return RP.crossing(n.row, ways, a.gauge, a.sleeper.long, a.type.spacing, on)

    def _beside(self, n: Node, tid: str, m0: float, d: int, least: float, most: float) -> float:
        """How far from ``m0`` along ``d`` a crossing may lay its sleepers on track ``tid``: to the next turnout, or its end."""
        t = self.tracks[tid]
        far = most if t.closed else min(most, t.length - m0 if d > 0 else m0)
        for q in self.nodes.values():
            for on, u, v in ((q.track, q.m, q.m2), (q.other, *(q.mid[1] + e * 0.5 * abs(q.m2 - q.m) for e in (-1, 1))) if q.mid else ("", 0, 0)):
                if q.id != n.id and on == tid and q.row is not None and q.shape not in ("buffer", "derailer"):
                    near, end = sorted((d * (u - m0), d * (v - m0)))
                    if end > 0.0:
                        far = min(far, max(near, least))
        return far

    # ---- what does not fit -------------------------------------------------------------------------------------------
    def _check(self):
        nodes = {}
        for n in self.nodes.values():
            for tid, m, m2 in ([(n.track, n.m, n.m2)] if n.track else []) + (
                    [(n.other, n.mid[1] - 0.5 * (n.m2 - n.m), n.mid[1] + 0.5 * (n.m2 - n.m))] if n.mid else []):
                nodes.setdefault(tid, []).append((min(m, m2), max(m, m2), n))
        for w in list(self.tracks.values()):
            if "/" in w.id:
                continue
            self._check_track(w, nodes.get(w.id, []))
        self._check_close()
        for n in self.nodes.values():
            if len(n.ports) > 1:                           # a turntable's tracks must all lie as high
                z = [float(self.tracks[t].height(self.tracks[t].length if k == "end" else 0.0)[0]) for t, k in n.ports]
                hi, lo = int(np.argmax(z)), int(np.argmin(z))
                if z[hi] - z[lo] > OFF_HEIGHT:
                    t, k = n.ports[hi]
                    self._say("height", t, self.tracks[t].length if k == "end" else 0.0, 1000 * (z[hi] - z[lo]),
                              1000 * OFF_HEIGHT, f"'{self.name(n.id)}': '{self.name(t)}' lies {1000 * (z[hi] - z[lo]):.0f} mm "
                              f"higher than '{self.name(n.ports[lo][0])}'")
            if n.mid:
                z = [float(self.tracks[t].at(m).mid[2]) for t, m in ((n.track, n.mid[0]), (n.other, n.mid[1]))]
                if abs(z[0] - z[1]) > OFF_HEIGHT:
                    self._say("height", n.track, n.mid[0], 1000 * abs(z[0] - z[1]), 1000 * OFF_HEIGHT,
                              f"'{self.name(n.id)}': the two tracks cross {1000 * abs(z[0] - z[1]):.0f} mm apart in height")
                if n.row.n:
                    s, c = L.sc(L.wrap(n.mid[2]))
                    is_ = abs(c / s) if abs(s) > 1e-9 else 1e9
                    if abs(is_ - n.row.n) > 0.02 * n.row.n:
                        self._say("turnout", n.track, n.mid[0], is_, n.row.n, f"'{self.name(n.id)}': the tracks cross at "
                                  f"1 : {is_:.1f}, this crossing is made for 1 : {n.row.n:g}")
        self._said.sort(key=lambda p: (p.track, p.m, p.kind))

    def _check_track(self, w: Laid, here: list):
        t, use, name = w.track, w.use, self.name(w.id)
        # bends: the track's own (what lies in a turnout has the turnout's radius)
        ln = w.line
        least = {}
        k = np.maximum(np.abs(ln.k0), np.abs(ln.k1))
        mids = 0.5 * (ln.s[:-1] + ln.s[1:])
        own = (mids > w.lead[0]) & (mids < w.length - w.lead[1])
        after = set()                                      # the bend right after a turnout may be as tight as that is
        for q, e in enumerate((t.start, t.end)):
            if w.lead[q] and w.bends and w.bends[-q].r >= self.nodes[e.partition(":")[0]].row.r * (1 - 1e-6):
                after.add(w.bends[-q])
        arc = ln.k0 == ln.k1
        side = np.sign(ln.k0 + ln.k1)                      # (a parallel has no bends of its own: what turns one way)
        run = np.cumsum(np.concatenate([[0], side[1:] != side[:-1]]))
        for i in np.nonzero(own & (k > 1.0 / use.r_min * (1 + 1e-6)))[0]:
            key = min(int(np.searchsorted([b.b for b in w.bends], mids[i])), len(w.bends) - 1) if w.bends else int(run[i])
            if w.bends and w.bends[key] in after:
                continue
            here_ = (k[i] * (1 + 1e-9 * arc[i]), mids[i] if arc[i] else float(ln.s[i + (abs(ln.k1[i]) > abs(ln.k0[i]))]))
            if key not in least or here_[0] > least[key][0]:         # (of the arc and its transitions: the arc)
                least[key] = here_
        for kk, m in least.values():
            self._say("bend", w.id, m, 1.0 / kk, use.r_min, f"'{name}' at {m:.0f} m: a bend of {1.0 / kk:.0f} m radius is too "
                      f"tight for this use ({use.words.lower()}: {use.r_min:.0f} m or more)")
        for b in w.bends:
            if b.want and b.share < 0.995:
                self._say("room", w.id, 0.5 * (b.a + b.b), b.r, b.want, f"'{name}' at {0.5 * (b.a + b.b):.0f} m: there is room "
                          f"for a radius of {b.r:.0f} m, not for {b.want:.0f} m")
        if use.straight > 0:                               # an S without a straight between, when both are tight
            for p, q in zip(w.bends, w.bends[1:] + (w.bends[:1] if w.closed else [])):
                gap = (q.a - p.b) % w.length if w.closed else q.a - p.b
                if p.turn * q.turn < 0 and gap < use.straight - 1e-6 and p.out + q.into < 1.0 and \
                        1.0 / p.r + 1.0 / q.r > 1.0 / 110.0:
                    self._say("s_bend", w.id, p.b, gap, use.straight, f"'{name}' at {p.b:.0f} m: two tight bends the other way "
                              f"round with {gap:.1f} m of straight between them ({use.straight:.0f} m or more)")
        # slopes: the steepest place of every stretch that is too steep
        s, _z, g = w.rise
        mid = 2.0 * np.diff(_z) / np.diff(s) - 0.5 * (g[:-1] + g[1:])
        at = np.concatenate([s, 0.5 * (s[:-1] + s[1:])])
        val = np.concatenate([g, mid])
        o = np.argsort(at, kind="stable")
        at, val = at[o], np.abs(val[o])
        bad = val > use.slope * (1 + 1e-6) + 1e-9
        for a, b, _ref, _k in self._refs.get(w.id, ()):    # (on another track's sleepers it is that one's slope)
            bad &= ~((at >= a - 1e-6) & (at <= b + 1e-6))
        i = 0
        while i < len(at):
            if bad[i]:
                j = i
                while j + 1 < len(at) and bad[j + 1]:
                    j += 1
                m = i + int(val[i:j + 1].argmax())
                if w.closed:
                    at[m] = w.line.on(at[m])
                if val[m] > 0.15:
                    d = float(np.ptp(w.height(np.linspace(at[m] - 1.0, at[m] + 1.0, 9))[0]))
                    self._say("height", w.id, at[m], 1000 * d, 1000 * OFF_HEIGHT, f"'{name}' at {at[m]:.0f} m: what it joins lies "
                              f"{100 * d:.0f} cm apart in height there")
                    i = j + 1
                    continue
                self._say("slope", w.id, at[m], 1000 * val[m], 1000 * use.slope, f"'{name}' at {at[m]:.0f} m: a slope of "
                          f"{1000 * val[m]:.1f} per mille is too steep ({use.words.lower()}: {1000 * use.slope:g} at most)")
                i = j
            i += 1
        # cant: too much, or a bend that pushes too hard at the line's speed
        cm, cv = w.cant_at
        rate = np.abs(np.diff(cv)) / np.maximum(np.diff(cm), 1e-3)
        i = 0
        while i < len(rate):                               # a lean that changes too quickly
            if rate[i] <= TWIST:
                i += 1
                continue
            j = i
            while j + 1 < len(rate) and rate[j + 1] > TWIST:
                j += 1
            m, by, long = float(w.line.on(0.5 * (cm[i] + cm[j + 1]))), float(np.ptp(cv[i:j + 2])), float(cm[j + 1] - cm[i])
            if by > 2.0:
                self._say("cant", w.id, m, by, TWIST * long, f"'{name}' at {m:.0f} m: its lean changes by {by:.0f} mm within "
                          f"{long:.1f} m, it would be twisted")
            i = j + 1
        for b in w.bends:
            m = 0.5 * (b.a + b.b)
            c = abs(float(w.cant(m)))
            if c > RT.CANT_MAX + 1e-6:
                self._say("cant", w.id, m, c, RT.CANT_MAX, f"'{name}' at {m:.0f} m: a cant of {c:.0f} mm ({RT.CANT_MAX} at most)")
            lack = RT.CANT_BASE * w.speed ** 2 / b.r - c
            if use.cant and lack > RT.CANT_SHORT + 1.0 and b not in after:
                v = 5.0 * math.floor(math.sqrt((RT.CANT_SHORT + c) * b.r / RT.CANT_BASE) / 5.0)
                self._say("cant", w.id, m, w.speed, v, f"'{name}' at {m:.0f} m: a bend of {b.r:.0f} m is made for {v:.0f} km/h, "
                          f"the track for {w.speed:.0f}")
        # turnouts on it: room, and a lean that changes under them
        if w.closed:
            here = [(a % w.length, a % w.length + b - a, n) for a, b, n in here]
        here = sorted(here, key=lambda v: (v[0], v[1]))
        for a, b, n in here:
            if w.closed:
                continue
            if a < -1e-6 or b > w.length + 1e-6:
                over = max(-a, b - w.length)
                self._say("turnout", w.id, min(max(a, 0), w.length), over, 0.0, f"'{self.name(n.id)}' reaches {over:.1f} m past "
                          f"the end of '{name}'")
        again = [(a + w.length, b + w.length, n) for a, b, n in here[:1]] if w.closed and len(here) > 1 else []
        for (a, b, n), (a2, b2, n2) in zip(here, here[1:] + again):
            if a2 < b - 1e-6 and b - a > 0 and b2 - a2 > 0:
                self._say("overlap", w.id, a2, b - a2, 0.0, f"'{self.name(n.id)}' and '{self.name(n2.id)}' overlap by "
                          f"{b - a2:.1f} m on '{name}'")
        for k, e in enumerate((t.start, t.end)):
            if w.lead[k]:
                a, b = (0.0, w.lead[k]) if k == 0 else (w.length - w.lead[k], w.length)
                for a2, b2, n in here:
                    over = min(b, b2) - max(a, a2)
                    if n.mid and not a < 0.5 * (a2 + b2) < b:   # (a scissors crossover: the crossing lies between the frogs)
                        continue
                    if over > 1e-6 and n.id != e.partition(":")[0] and b2 > a2:
                        self._say("overlap", w.id, max(a, a2), over, 0.0, f"'{self.name(n.id)}' lies {over:.1f} m inside "
                                  f"'{self.name(e.partition(':')[0])}' on '{name}'")
        for a, b, n in here:
            if n.track == w.id and n.shape in ("simple", "three_way"):
                c = w.cant(np.linspace(a, b, 9))
                if c.max() - c.min() > 2.0:
                    self._say("cant", w.id, a, c.max() - c.min(), 0.0, f"'{self.name(n.id)}' lies where the lean of '{name}' "
                              f"changes (by {c.max() - c.min():.0f} mm): it would be twisted")

    def _check_close(self):
        """Two tracks nearer than two trains need, and tracks that cross with no crossing."""
        ids = [i for i in self.tracks if "/" not in i]
        if len(ids) < 2:
            return
        S, P, Z, W = [], [], [], []
        for j, i in enumerate(ids):
            w = self.tracks[i]
            s = np.linspace(0.0, w.length, max(2, math.ceil(w.length / APART_STEP) + 1))
            S.append(s)
            P.append(w.line.at(s)[0])
            Z.append(w.height(s)[0])
            W.append(np.full(len(s), j))
        s, p, z, own = np.concatenate(S), np.concatenate(P), np.concatenate(Z), np.concatenate(W)
        near = APART_LEAST + 0.5 * APART_STEP
        cell = np.floor(p / (2 * near)).astype(np.int64)
        base = cell - cell.min(0)
        wide = int(base[:, 1].max()) + 3
        key = (base[:, 0] + 1) * wide + base[:, 1] + 1
        order = np.argsort(key, kind="stable")
        sk = key[order]
        pairs = set()
        for dx in (-1, 0, 1):
            lo = np.searchsorted(sk, key + dx * wide - 1, "left")
            hi = np.searchsorted(sk, key + dx * wide + 1, "right")
            n = hi - lo
            if not n.sum():
                continue
            a = np.repeat(np.arange(len(p)), n)
            b = order[np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n) + np.repeat(lo, n)]
            k = own[a] < own[b]
            a, b = a[k], b[k]
            d = p[a] - p[b]
            k = d[:, 0] ** 2 + d[:, 1] ** 2 < (near + APART_STEP) ** 2
            pairs |= set(zip(own[a[k]].tolist(), own[b[k]].tolist()))
        self.close_pairs = len(pairs)
        for i, j in sorted(pairs):
            self._check_pair(self.tracks[ids[i]], self.tracks[ids[j]])

    def _joint(self, a: Laid, b: Laid) -> list:
        """Where it and ``b`` belong together: [(metre on ``a``, metres of a turnout or crossing there)]."""
        out = []
        for n in self.nodes.values():
            if n.mid and {n.track, n.other} == {a.id, b.id}:
                out.append((n.mid[0] if n.track == a.id else n.mid[1], 0.5 * abs(n.m2 - n.m)))
        for u, v in ((a, b), (b, a)):
            for k, e in enumerate((u.track.start, u.track.end)):
                m = 0.0 if k == 0 else u.length
                pid = e.partition(":")[0]
                if "." in e:
                    if e.partition(".")[0] == v.id:
                        out.append((m if u is a else (v.length if e.endswith(".end") else 0.0), 0.0))
                elif e and pid in self.nodes:
                    n = self.nodes[pid]
                    if n.track == v.id:
                        out.append((m if u is a else n.m, u.lead[k]))
                    elif u is a:                           # both begin at the same wye, three-way turnout or turntable
                        out += [(m, u.lead[k]) for x in (b.track.start, b.track.end) if x.partition(":")[0] == pid]
        return out

    def _parting(self, a: Laid, s, d, joints, least: float):
        """Which of the metres ``s`` of ``a`` lie where the two tracks (``d`` apart) come together or part at a joint: from
        it on as far as they draw apart."""
        out, n, step = np.zeros(len(s), bool), len(s), s[1] - s[0]
        for m, lead in joints:
            for way in (1, -1):
                i = int(math.floor(m / step)) if way > 0 else int(math.ceil(m / step))
                far = 0.0
                for _ in range(n):
                    if a.closed:
                        i %= n
                    elif not 0 <= i < n:
                        break
                    if far > lead + 2.0 * step and d[i] < far_d + 1e-3:
                        break
                    out[i] = True
                    if d[i] >= least:
                        break
                    far_d, far, i = d[i], far + step, i + way
        return out

    def _check_pair(self, a: Laid, b: Laid):
        s = np.linspace(0.0, a.length, max(2, math.ceil(a.length / 2.0) + 1))
        p = a.line.at(s)[0]
        x0, y0, x1, y1 = b.line.box(APART_LEAST)
        k = (p[:, 0] >= x0) & (p[:, 0] <= x1) & (p[:, 1] >= y0) & (p[:, 1] <= y1)
        if not k.any():
            return
        m = np.zeros(len(s))
        o, past = np.full(len(s), 1e9), np.zeros(len(s))
        m[k], o[k], past[k] = b.line.locate_near(p[k, 0], p[k, 1], APART_LEAST + 1.0)
        d = np.sqrt(o * o + past * past)
        dz = np.zeros(len(s))
        dz[k] = np.abs(a.height(s[k])[0] - b.height(m[k])[0])
        least = min(APART_LEAST, 0.95 * max(a.use.apart, b.use.apart))
        joint = self._joint(a, b)
        bad = (d < least - 1e-3) & (dz < APART_HIGH) & ~self._parting(a, s, d, joint, least)
        shared = np.zeros(len(s), bool)                    # there it lies on a third track's sleepers: that one is asked
        for at, w in ((s, a), (m, b)):
            for z0, z1, _r, _k in self._refs.get(w.id, ()):
                shared |= k & w.within(at, z0 - 1.0, z1 + 1.0)
        i = 0
        while i < len(s):
            if not bad[i]:
                i += 1
                continue
            j = i
            while j + 1 < len(s) and bad[j + 1]:
                j += 1
            own = i + np.nonzero(~shared[i:j + 1])[0]
            if len(own):
                q = int(own[d[own].argmin()])
                x = max(s[i] - 3, 0)
                hits = [x + c[0] for c in L.cross(a.line.part(x, min(s[j] + 3, a.length)), b.line)]
                hits = [c for c in hits if not any(abs(c - g) < 4.0 for g, _l in joint)]
                u, v = self.name(a.id), self.name(b.id)
                if hits and dz[q] < 0.5:
                    self._say("cross", a.id, hits[0], 0.0, 0.0, f"'{u}' and '{v}' cross at {hits[0]:.0f} m without a crossing")
                elif dz[q] >= 0.5:
                    self._say("under", a.id, s[q], dz[q], APART_HIGH, f"'{u}' and '{v}' pass at {s[q]:.0f} m with {dz[q]:.1f} m of "
                              f"height between them: a train needs {APART_HIGH:g} m")
                else:
                    self._say("close", a.id, s[q], d[q], least, f"'{u}' and '{v}' lie {d[q]:.2f} m apart at {s[q]:.0f} m: two "
                              f"trains need {least:.2f} m")
            i = j + 1


def w_long(n: Node) -> float:
    return n.row.long


def _stands(stand: dict, need) -> bool:
    node, drive, pos = need
    return abs(stand.get((node, drive), 0) - pos) < 0.5


def _same(to, tid) -> bool:
    return to[0] == tid


class Route:
    """A way through the net. ``legs``: (track, from metre, to metre, way); ``length``; ``sets``: [(metre of the way,
    turnout, drive, position)] – what must stand when a train gets there; ``turns``: the metres where it changes
    direction; ``stops``: [(metre, turntable, from position, to position)]."""

    def __init__(self, worked: Worked, trail):
        self.worked = worked
        legs, sets, stops, s = [], [], [], 0.0
        for tid, a, b, d, needs, out, turn in trail:
            sets += [(s + n[0], *n[1:]) for n in needs]
            s += abs(b - a)
            legs.append((tid, float(a), float(b), d))
            sets += [(s, *n) for n in out]
            if turn:
                stops.append((s, out[0][0], int(tid.split("/")[1]), out[0][2]))
        # stretches of one track that follow each other are one
        one = []
        for g in legs:
            if one and one[-1][0] == g[0] and one[-1][3] == g[3] and abs(one[-1][2] - g[1]) < 1e-9:
                one[-1] = (g[0], one[-1][1], g[2], g[3])
            elif abs(g[2] - g[1]) > 1e-12 or not one:
                one.append(g)
        self.legs = one
        self.starts = np.concatenate([[0.0], np.cumsum([abs(g[2] - g[1]) for g in one])])
        self.length = float(self.starts[-1])
        self.sets = sorted(set(sets))
        self.stops = stops
        self.turns = [float(self.starts[i + 1]) for i in range(len(one) - 1)
                      if one[i][0] == one[i + 1][0] and one[i][3] != one[i + 1][3] and abs(one[i][2] - one[i + 1][1]) < 1e-9]
        self._more = {}

    def stand(self) -> dict:
        """(turnout, drive) -> position, for the whole way (one that changes under way: as it stands first)."""
        out = {}
        for _s, n, d, v in self.sets:
            out.setdefault((n, d), v)
        return out

    def _beyond(self, metres: float, end: int):
        """The legs a train stands on before the way begins (``end`` 0) or after it ends (1)."""
        have = self._more.get(end)
        if have is None or have[1] < metres:
            tid, a, b, d = self.legs[-1 if end else 0]
            p = Place(tid, b, d) if end else Place(tid, a, -d)
            stand = {(n, d): v for _s, n, d, v in self.sets} if end else self.stand()
            legs, left, _w = self.worked._run(p, metres, {**self.worked.stands(), **stand})
            have = self._more[end] = (legs, metres, left)
        return have[0]

    def places(self, s):
        """[(track, metres, way, which of ``s``)] for the metres ``s`` of the way; below 0 or past its length: where a
        train stands before it starts and after it stops, through the turnouts as they stand."""
        s = np.atleast_1d(np.asarray(s, float))
        out = []
        i = np.clip(np.searchsorted(self.starts, s, "right") - 1, 0, len(self.legs) - 1)
        inside = (s >= 0.0) & (s <= self.length)
        for j in np.unique(i[inside]):
            k = np.nonzero(inside & (i == j))[0]
            tid, a, _b, d = self.legs[j]
            out.append((tid, a + d * (s[k] - self.starts[j]), d, k))
        for end, k in ((0, np.nonzero(s < 0.0)[0]), (1, np.nonzero(s > self.length)[0])):
            if not len(k):
                continue
            u = -s[k] if end == 0 else s[k] - self.length
            legs = self._beyond(float(u.max()), end)
            at = np.concatenate([[0.0], np.cumsum([abs(g[2] - g[1]) for g in legs])])
            j = np.clip(np.searchsorted(at, u, "right") - 1, 0, len(legs) - 1)
            for q in np.unique(j):
                e = np.nonzero(j == q)[0]
                tid, a, _b, d = legs[q]
                out.append((tid, a + d * (u[e] - at[q]), d if end else -d, k[e]))
        return out

    def at(self, s) -> Where:
        """``Laid.at`` along the way: everything as seen by a train that drives it."""
        s = np.atleast_1d(np.asarray(s, float))
        rows = None
        for tid, m, d, k in self.places(s):
            w = self.worked.tracks[tid].at(m)
            if d < 0:
                w = Where(w.m, w.mid, -w.ahead, -w.left, w.up, -w.k, -w.slope, -w.cant, w.right_rail, w.left_rail)
            if rows is None:
                rows = [np.zeros((len(s), *getattr(w, f.name).shape[1:])) for f in fields(Where)]
            for r, f in zip(rows, fields(Where)):
                r[k] = getattr(w, f.name)
        return Where(*rows)


def work(net: Net) -> Worked:
    return Worked(net)
