"""Railway tracks drawn and changed with clicks (task 0904c; note ``tasks/0904/DRAW-API.md``). No Blender.

Every function takes a ``rail_net.Net`` (or a ``Worked`` where one is there) and gives a new ``Net``; none changes the one it got.
A refusal is a ``RailError`` with a plain sentence.

* ``hit`` – what a click lands on: a track's free end (the new track goes on from it) or a place along it (a turnout there);
* ``lay`` – a track through clicks, with the turnouts at its ends that fit, and others side by side;
* ``handles`` / ``move`` / ``insert`` / ``delete`` / ``radius_of`` / ``set_radius`` – a track's points and bends;
* ``split``, ``loose``, ``remove``, ``set_kind``, ``set_row``, ``set_height``, ``yard``, ``yard_to``;
* ``settle`` – after any of them: crossings where tracks cross, heights over the ground, names. **Always call it last.**

A track's points are its corners: the bend lies inside the corner. ``R[i]`` below = the radius at point ``i``, 0 = the app's."""

from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from . import rail_line as L
from . import rail_make as M
from . import rail_net as N
from . import rail_points as RP
from . import rail_types as RT
from . import rail_work_kinds as WK
from .rail_line import RailError

END_NEAR = 4.0              # m: a click this near a free end is meant for the end
LET_GO = 6.0                # m: a joined end pulled this far off its track lets go of it
SAME = 0.5                  # m: two clicks nearer than this are one
BRIDGE = 2.0                # m of height between two tracks: more is a bridge, not a crossing
SHIFT = 40.0                # m a turnout is moved along its track to where there is room
LINK = 12.0                 # m: two tracks this near and side by side: a click on each makes a crossover
CROSS_NEAR = 30.0           # m a crossing may have moved and still be the same one
YARD_LEAST = 20.0           # m of straight on a yard's shortest track, at least
BEND_LEAST = 5.0            # m, the smallest radius that can be typed
EASY = {"room", "bend", "turnout", "overlap", "s_bend"}         # what another turnout may do better
GROUP_CROSS = ("diamond", "single_slip", "double_slip")


@dataclass(frozen=True)
class Hit:
    """A place on a track. ``end``: "start" / "end" = its free end."""
    track: str
    m: float
    end: str = ""


@dataclass(frozen=True)
class Want:
    """What is drawn. ``type`` "" = the country's usual one. ``count`` tracks side by side, ``apart`` metres (0 = the use's).
    ``floor``: it lies on a floor or on the user's own model, not on the ground; ``heights`` then one per click."""
    use: str = "yard"
    type: str = ""
    count: int = 1
    apart: float = 0.0
    floor: bool = False
    heights: tuple = ()


class _Half:
    """A net with more in it than the one worked out: ``join`` reads the tracks and turnouts that were there."""

    def __init__(self, w, net, tid: str = ""):
        self.net, self.tracks, self.nodes = net, w.tracks, dict(w.nodes)
        if tid:                                            # (and those at the other end of the track being joined)
            try:
                self.nodes.update(N.work(only(net, (tid,))).nodes)
            except RailError:
                pass


def _w(net) -> N.Worked:
    return net if isinstance(net, (N.Worked, _Half)) else N.work(net)


def _node_of(end: str) -> str:
    """The turnout a track's end is joined to ("" none, or it goes on from another track)."""
    return "" if "." in end else end.partition(":")[0]


# --------------------------------------------------------------------------------------------------------------------
# what is there
# --------------------------------------------------------------------------------------------------------------------

def free_end(net: N.Net, tid: str, which: str) -> bool:
    """Whether nothing goes on from this end of the track yet."""
    t = net.track(tid)
    if t.closed or (not t.beside and getattr(t, which)):
        return False
    if t.beside and (len(t.beside) == 2 or t.beside[2 if which == "start" else 3] is None) and net.track(t.beside[0]).closed:
        return False
    name = f"{tid}.{which}"
    way = 1 if which == "end" else -1
    if any(p.on == tid and p.m is None and p.way == way and RT.POINTS[p.row].shape == "wye" for p in net.points):
        return False
    return all(name not in (o.start, o.end) for o in net.tracks)


def hit(net, x: float, y: float, reach: float = 1.5, skip=()) -> Hit | None:
    """The track under (x, y), no further than ``reach`` metres from its middle; an end of it that is free when it is near."""
    w = _w(net)
    best = None
    X, Y = np.array([float(x)]), np.array([float(y)])
    for i, t in w.tracks.items():
        if "/" in i or i in skip:
            continue
        a, b, c, d = t.line.box(reach + 0.1)
        if not (a <= x <= c and b <= y <= d):
            continue
        m, o, past = (float(v[0]) for v in t.line.locate(X, Y))
        off = math.hypot(o, past)
        if off > reach or (best is not None and off >= best[0]):
            continue
        end = ""
        if not t.closed:
            near = min(END_NEAR, 0.3 * t.length)
            which = "start" if m < 0.5 * t.length else "end"
            if min(m, t.length - m) <= near and free_end(w.net, i, which):
                end = which
        best = (off, Hit(i, (0.0 if end == "start" else t.length) if end else min(max(m, 0.0), t.length), end))
    return best[1] if best else None


def needs(net: N.Net, ids) -> set:
    """The tracks ``ids`` and every one they hang on (what they begin at, end at or lie beside)."""
    pts = {p.id: p for p in net.points}
    out, todo = set(), list(ids)
    while todo:
        i = todo.pop()
        if i in out:
            continue
        out.add(i)
        t = net.track(i)
        todo += [t.beside[0]] if t.beside else [e.partition(".")[0] if "." in e else pts[_node_of(e)].on
                                               for e in (t.start, t.end) if e and ("." in e or pts[_node_of(e)].on)]
    return out


def hang_on(net: N.Net, ids) -> set:
    """The tracks ``ids`` and every one that hangs on one of them: they move along."""
    out = set(ids)
    over = {t.id: needs(net, (t.id,)) for t in net.tracks}
    return out | {i for i, n in over.items() if n & out}


def only(net: N.Net, ids) -> N.Net:
    """The small net of the tracks ``ids`` and what they hang on: to try something quickly. Crossings are left out."""
    keep = needs(net, ids)
    tracks = tuple(t for t in net.tracks if t.id in keep)
    used = {_node_of(e) for t in tracks for e in (t.start, t.end)} - {""}
    return N.Net(net.country, tracks, tuple(p for p in net.points if p.id in used))


def label_free(net: N.Net, stem: str) -> str:
    used = {t.name for t in (*net.tracks, *net.points, *net.works)}
    n = 1
    while f"{stem} {n}" in used:
        n += 1
    return f"{stem} {n}"


STEMS = {"simple": "Turnout", "wye": "Turnout", "three_way": "Turnout", "diamond": "Crossing", "single_slip": "Crossing",
         "double_slip": "Crossing", "table": "Turntable", "traverser": "Traverser", "derailer": "Derailer", "buffer": "Buffer"}
WORK_STEMS = {"bridge": "Bridge", "tunnel": "Tunnel", "wall": "Walls", "bank": "Stairs and drains", "pit": "Pit", "stands": "Wheelset stands",
              "craneway": "Crane rails"}


def named(net: N.Net) -> N.Net:
    """Everything has a name the user can read: "Track 3", "Turnout 1", "Crossing 2"."""
    for t in net.tracks:
        if not t.name:
            net = net.put(replace(t, name=label_free(net, "Track")))
    for p in net.points:
        if not p.name:
            net = net.put(replace(p, name=label_free(net, STEMS.get(RT.POINTS[p.row].shape, "Turnout"))))
    for k in net.works:
        if not k.name:
            group = WK.KINDS[k.kind].group
            net = net.put(replace(k, name=label_free(net, WORK_STEMS.get(k.kind) or WORK_STEMS[group])))
    return net


# --------------------------------------------------------------------------------------------------------------------
# turnouts that fit
# --------------------------------------------------------------------------------------------------------------------

def _paved(net: N.Net, use: str, type_: str) -> bool:
    return use == "tram" and RT.TYPES[type_ or RT.COUNTRIES[net.country].type_of(use)].bed == "street"


def rows_for(country: str, use: str, paved: bool = False, n: float = 0.0) -> list:
    """The turnouts to try, the best first: those of the country that are no sharper than the one usual for this use, the nearest
    to the angle 1 : ``n`` first (0 = the usual one first)."""
    first = RT.POINTS[RT.usual_points(use, country)]
    if first.street != paved:
        first = RT.POINTS["tram 50" if paved else "1:4.5"]
    head = next((h for h in ("NL ", "UK ", "US ", "tram ") if first.id.startswith(h)), "")
    rows = [p for p in RT.POINTS.values() if p.shape == "simple" and p.r >= first.r - 1.0 and first.n <= p.n <= 2.2 * first.n and
            (p.id.startswith(head) if head else p.id[0].isdigit())]
    want = 1.0 / n if n else 1.0 / first.n
    return [p.id for p in sorted(rows, key=lambda p: (abs(1.0 / p.n - want), p.id != first.id, p.r))]


def _drawn(ln: L.Line, m: float, to) -> tuple:
    """How a branch leaves ``ln`` at metre ``m`` towards ``to``: (way, hand, 1 : n)."""
    p, d, _k = ln.at(m)
    v = np.asarray(to, float) - p
    along, beside = float(v @ d), float(d[0] * v[1] - d[1] * v[0])
    way = 1 if along >= 0 else -1
    return way, ("left" if beside * way > 0 else "right"), abs(along) / max(abs(beside), 1e-6)


def _place(w: N.Worked, on: str, m: float, way: int, row: RT.Points, but=()) -> float:
    """Where a turnout whose ways part at metre ``m`` begins: on the track, and beside the turnouts and crossings that lie there."""
    t = w.tracks[on]
    tan, long, _rest = RP.sizes(row, t.gauge)
    toe = m - way * tan
    if t.closed:
        return toe % t.length
    lo, hi = (0.0, t.length - long) if way > 0 else (long, t.length)
    if lo > hi:
        return min(max(toe, 0.0), t.length)
    toe = min(max(toe, lo), hi)
    busy = [(0.0, t.lead[0]), (t.length - t.lead[1], t.length)]
    for q in w.nodes.values():
        if q.id in but or not (q.track == on or q.other == on) or q.shape in ("buffer", "wye"):
            continue
        a, b = (q.m, q.m2) if q.track == on else (q.mid[1] - 0.5 * (q.m2 - q.m), q.mid[1] + 0.5 * (q.m2 - q.m))
        busy.append((min(a, b), max(a, b)))
    busy = [(a - 0.05, b + 0.05) for a, b in busy if b - a > 1e-6]

    def clear(x):
        a, b = (x, x + long) if way > 0 else (x - long, x)
        return lo <= x <= hi and all(b <= u or a >= v for u, v in busy)
    if clear(toe):
        return toe
    tries = [x for u, v in busy for x in ((u - long, v) if way > 0 else (u, v + long))]
    good = [x for x in tries if abs(x - toe) <= SHIFT and clear(x)]
    return min(good, key=lambda x: abs(x - toe)) if good else toe


def _fits(net: N.Net, ids) -> tuple:
    """How well the tracks ``ids`` lie: (how many problems another turnout may solve, the line's length)."""
    try:
        w = N.work(only(net, ids))
    except RailError:
        return 99, 0.0
    return sum(1 for p in w.problems if p.kind in EASY), sum(w.tracks[i].length for i in ids)


def join(net, tid: str, k: int, on: str, m: float, to=None, row: str = "") -> N.Net:
    """End ``k`` (0 start, 1 end) of track ``tid`` – whose points do not have that end any more – joined to track ``on`` at metre
    ``m`` by a turnout that fits. ``to``: where the track comes from, seen from there (else its nearest point)."""
    w = _w(net)
    net = w.net
    t = net.track(tid)
    if on in hang_on(net, (tid,)):
        raise RailError(f"{_name(net, on)} hangs on {_name(net, tid)}: it cannot carry its turnout too")
    where = "start" if k == 0 else "end"
    to = to if to is not None else t.points[0 if k == 0 else -1]
    lies = w.tracks[on]
    way, hand, n = _drawn(lies.line, m, to)
    paved = lies.type.bed == "street" and lies.use.id == "tram"
    pid = net.free_id("w")
    best = None
    for r in ([row] if row else rows_for(net.country, t.use, paved, n)[:4]):
        q = N.Points(pid, r, on, _place(w, on, m, way, RT.POINTS[r]), way, hand)
        new = net.put(q, replace(t, **{where: pid}))
        bad, _long = _fits(new, (tid,))
        if best is None or bad < best[0]:
            best = (bad, new)
        if not bad:
            break
    return best[1]


def _name(net: N.Net, i: str) -> str:
    return next((t.name for t in (*net.tracks, *net.points, *net.works) if t.id == i and t.name), i)


# --------------------------------------------------------------------------------------------------------------------
# a new track
# --------------------------------------------------------------------------------------------------------------------

def lay(net, clicks, want: Want, start: Hit | None = None, end: Hit | None = None, closed: bool = False) -> tuple:
    """A track through ``clicks`` ((x, y), …). ``start`` / ``end``: what the first / last click landed on. ``closed``: it ends where
    it begins. -> (net, ids of the tracks made, the drawn one first)."""
    w = _w(net)
    net = w.net
    pts = [tuple(map(float, c[:2])) for c in clicks]
    clean = [pts[0]] if pts else []
    for q in pts[1:]:
        if math.dist(q, clean[-1]) >= SAME:
            clean.append(q)
    if len(clean) < 2:
        raise RailError("A track needs two places")
    if start and end and len(clean) == 2 and not start.end and not end.end and start.track != end.track:
        got = _link(w, start, end, want)
        if got is not None:
            return got
    tid = net.free_id("t")
    if want.type:
        RT.need(RT.TYPES, want.type, "kind of track")
    type_ = "" if want.type == RT.COUNTRIES[net.country].type_of(want.use) else want.type
    inner = tuple(clean[1 if start else 0:len(clean) - (1 if end else 0)])
    t = N.Track(tid, inner, use=want.use, type=type_, floor=want.floor, follow=not want.floor, closed=bool(closed),
                start=f"{start.track}.{start.end}" if start and start.end else "",
                end=f"{end.track}.{end.end}" if end and end.end else "")
    if closed:
        if len(clean) < 3 or start or end:
            raise RailError("A track that closes needs three places of its own or more")
        net = net.put(t)
    else:
        # both ends' turnouts are chosen one after the other; while the first is, the other end is a plain point
        if start and not start.end:
            first = replace(t, points=t.points if t.points or end is None else (clean[-1],))
            net = join(_Half(w, net.put(first)), tid, 0, start.track, start.m, clean[1])
            net = net.put(replace(net.track(tid), points=t.points))
        else:
            net = net.put(t)
        if end and not end.end:
            net = join(_Half(w, net, tid), tid, 1, end.track, end.m, clean[-2])
    N.check(net)
    small = N.work(only(net, (tid,)))                      # (what cannot be laid at all is said here)
    if want.floor and want.heights:
        net = _floor_heights(net, small, tid, pts, want.heights)
    ids = [tid]
    if want.count > 1:
        net, more = _beside(net, small, tid, want)
        ids += more
    return net, tuple(ids)


def _link(w: N.Worked, a: Hit, b: Hit, want: Want):
    """Two clicks on two tracks that lie side by side: a crossover. None = they do not."""
    p, d, _k = w.tracks[a.track].line.at(a.m)
    q, e, _k = w.tracks[b.track].line.at(b.m)
    _s, o, past = (float(v) for v in w.tracks[b.track].line.locate(p[0], p[1]))
    if abs(o) > LINK or past > 0.01 or abs(float(d @ e)) < 0.995:
        return None
    v = q - p
    way = 1 if float(v @ d) >= 0 else -1
    paved = w.tracks[a.track].type.bed == "street" and w.tracks[a.track].use.id == "tram"
    use = w.tracks[a.track].use.id
    said = None
    for row in rows_for(w.net.country, use, paved):
        m = _place(w, a.track, a.m + way * RP.sizes(RT.POINTS[row], w.tracks[a.track].gauge)[0], way, RT.POINTS[row])
        try:
            net, _p, _q, t = M.crossover(w, a.track, b.track, m, way, row)
        except RailError as exc:
            said = said or exc
            continue
        floor = w.net.track(a.track).floor
        return net.put(replace(net.track(t), floor=floor, follow=not floor)), (t,)
    raise said


def _floor_heights(net: N.Net, w: N.Worked, tid: str, clicks, heights) -> N.Net:
    """The heights of the clicks on a floor or model as the track's heights: one when they are alike."""
    ln = w.tracks[tid].line
    h = [float(z) for z in heights][:len(clicks)]
    if max(h) - min(h) < 0.02:
        return net.put(replace(net.track(tid), heights=((0.0, h[0]),)))
    rows = {}
    for (x, y), z in zip(clicks, h):
        m = min(max(float(ln.locate(x, y)[0]), 0.0), ln.length)
        if all(abs(m - v) > 1.0 for v in rows):
            rows[m] = z
    return net.put(replace(net.track(tid), heights=tuple(sorted(rows.items()))))


def _beside(net: N.Net, w: N.Worked, tid: str, want: Want) -> tuple:
    """``want.count`` - 1 more tracks beside ``tid``: to the right of the way it was drawn, or – from a turnout – on its outer side. Where
    the drawn one still lies close to the track it leaves they begin later."""
    t = net.track(tid)
    apart = float(want.apart or RT.USES[want.use].apart)
    if not 0.5 <= apart <= 100.0:
        raise RailError("Tracks side by side lie 0.5 to 100 m apart")
    side = -1.0
    others = []
    for k, e in enumerate((t.start, t.end)):
        p = _node_of(e)
        if p:
            q = net.point(p)
            others.append(q.on)
            # (its hand as the train sees it that leaves there: at the track's end the train comes from the other side)
            s = 1.0 if q.hand == "left" else -1.0
            side = s if k == 0 else (-s if not _node_of(t.start) else side)
    ln = w.tracks[tid].line
    out = []
    for i in range(1, want.count):
        o = side * apart * i
        a, b = 0.0, ln.length
        if others:
            s = np.linspace(0.0, ln.length, max(3, int(ln.length / 2.0) + 1))
            p = ln.side(s, o)
            ok = np.ones(len(s), bool)
            for q in others:
                _m, d, past = w.tracks[q].line.locate(p[:, 0], p[:, 1])
                ok &= np.hypot(d, past) >= 0.95 * apart
            run = _longest(ok)
            if run is None:
                continue
            a, b = float(s[run[0]]), float(s[run[1]])
            if b - a < 5.0:
                continue
        i_ = net.free_id("t")
        whole = t.closed or (a == 0.0 and b == ln.length)
        net = net.put(N.Track(i_, use=t.use, type=t.type, beside=(tid, o) if whole else (tid, o, a, b), floor=t.floor))
        out.append(i_)
    return net, out


def _longest(ok) -> tuple | None:
    best, i = None, 0
    while i < len(ok):
        if ok[i]:
            j = i
            while j + 1 < len(ok) and ok[j + 1]:
                j += 1
            if best is None or j - i > best[1] - best[0]:
                best = (i, j)
            i = j
        i += 1
    return best


def yard(net, on: str, m: float, tracks: int, length: float, side: str, way: int = 1, both: bool = False, want: Want = Want()) -> tuple:
    """``rail_make.yard`` where there is room for its turnout near metre ``m`` -> (net, ids of the tracks)."""
    w = _w(net)
    paved = w.tracks[on].type.bed == "street" and w.tracks[on].use.id == "tram"
    said = None
    apart = float(want.apart or RT.USES[want.use].apart)
    for row in rows_for(w.net.country, want.use, paved):
        toe = _place(w, on, m, way, RT.POINTS[row])
        type_ = "" if want.type == RT.COUNTRIES[w.net.country].type_of(want.use) else want.type
        for wide in (apart, None):
            if wide is None:                               # nearer than this turnout can lay them: as near as it can
                s, _c = L.sc(RP.angle(RT.POINTS[row]))
                wide = math.ceil(100.0 * RP.sizes(RT.POINTS[row], w.tracks[on].gauge)[1] * s) / 100.0
                if wide <= apart:
                    break
            try:
                out, ids, _turnouts = M.yard(w, on, toe, int(tracks), float(length), side, way, wide, row, want.use, both, type=type_,
                                             follow=not w.net.track(on).floor, floor=w.net.track(on).floor)
                return out, ids
            except RailError as exc:
                said = said or exc
    raise said


def yard_to(net, on: str, m: float, tracks: int, reach: float, side: str, way: int = 1, both: bool = False, want: Want = Want()) -> tuple:
    """``yard`` whose far end lies ``reach`` metres along the track from ``m`` (or as near as its turnouts allow)."""
    w = _w(net)
    new, ids = yard(w, on, m, tracks, YARD_LEAST, side, way, both, want)
    small = N.work(only(new, ids))
    ln = w.tracks[on].line
    if both:                                               # (the turnout that brings them back)
        ends = [n.m for n in small.nodes.values() if n.track == on]
    else:
        ends = [float(ln.locate(*small.tracks[i].line.end[:2])[0]) for i in ids]
    got = max((e - m) * way for e in ends)
    more = float(reach) - got
    return (new, ids) if more < 1.0 else yard(w, on, m, tracks, YARD_LEAST + more, side, way, both, want)


# --------------------------------------------------------------------------------------------------------------------
# changing one
# --------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Handle:
    """Something of a track that can be taken hold of. ``what``: "point" (its corner or free end ``i``) or "join" (its end ``i``, 0 / 1,
    on another track). ``m``: about where on the track."""
    what: str
    i: int
    x: float
    y: float
    m: float


def handles(net, tid: str) -> list:
    w = _w(net)
    t, lies = w.net.track(tid), w.tracks[tid]
    out = []
    if t.beside:
        return out
    ln = lies.line
    for k, e in enumerate((t.start, t.end)):
        if _node_of(e) and RT.POINTS[w.net.point(_node_of(e)).row].shape == "simple":
            p = w.net.point(_node_of(e))
            on = w.tracks[p.on]
            q = on.line.at(on.line.on(p.m + p.way * RP.sizes(RT.POINTS[p.row], on.gauge)[0]))[0]
            out.append(Handle("join", k, float(q[0]), float(q[1]), 0.0 if k == 0 else lies.length))
    if t.points:
        P = np.array(t.points, float)
        m, _o, _p = ln.locate(P[:, 0], P[:, 1])
        m = np.minimum(np.maximum(m, 0.0), lies.length)
        out += [Handle("point", i, x, y, float(m[i])) for i, (x, y) in enumerate(t.points)]
    return out


def _corner(t: N.Track, i: int) -> int:
    """Which of the track's radii belongs to point ``i`` (-1 = none: a free end)."""
    n = len(t.points)
    if t.closed:
        return i
    if (i == 0 and not t.start) or (i == n - 1 and not t.end):
        return -1
    return i - (0 if t.start else 1)


def _full(t: N.Track) -> list:
    """[(point, radius, transition, cant), …], one per point."""
    def get(seq, c, usual):
        return seq[c] if 0 <= c < len(seq) else usual
    return [(p, get(t.radii, c, 0), get(t.transitions, c, None), get(t.cants, c, None))
            for p, c in ((p, _corner(t, i)) for i, p in enumerate(t.points))]


def _packed(t: N.Track, rows, **more) -> dict:
    """The settings of ``t`` with these rows as its points (``more``: other settings, among them its ends)."""
    t = replace(t, points=tuple(tuple(map(float, r[0])) for r in rows), **more)
    have = [r for i, r in enumerate(rows) if _corner(t, i) >= 0]
    out = {"points": t.points, **more}
    for k, name, usual in ((1, "radii", 0), (2, "transitions", None), (3, "cants", None)):
        v = tuple(r[k] for r in have)
        out[name] = v if any(x not in (usual, None) for x in v) else ()
    return out


def _edit(net, tid: str, **changes) -> N.Net:
    """``rail_make.edit``, and tracks beside a stretch of it keep their stretch."""
    w = _w(net)
    old = w.tracks[tid].line
    out = M.edit(w, tid, **changes)
    part = [t for t in out.tracks if t.beside and t.beside[0] == tid and len(t.beside) == 4]
    if part:
        new = N.work(only(out, (tid,))).tracks[tid].line
        ends = {}
        for t in part:
            row = []
            for m in t.beside[2:]:
                q = old.at(m)[0]
                k = 0.0 if m <= 1e-6 else new.length if m >= old.length - 1e-6 else float(new.locate(q[0], q[1])[0])
                row.append(min(max(k, 0.0), new.length))
            ends[t.id] = row
        for t in part:
            a, b = ends[t.id]
            if abs(b - a) < 1.0:
                raise RailError(f"{_name(out, t.id)} lies beside it and would have no length left")
            out = out.put(replace(t, beside=(*t.beside[:2], a, b)))
    return out


def _tidy(net: N.Net, was: N.Net) -> N.Net:
    """Without the turnouts that carried a branch in ``was`` and carry none now."""
    def used(n):
        return {_node_of(e) for t in n.tracks for e in (t.start, t.end)} - {""}
    gone = used(was) - used(net)
    return replace(net, points=tuple(p for p in net.points if p.id not in gone or RT.POINTS[p.row].shape in ("table", "traverser")))


def move(net, tid: str, h: Handle, xy, on: Hit | None = None) -> N.Net:
    """The handle at ``xy``. ``on``: the track that lies there. A free end put on another track joins it, on its own other end it closes the
    ring; a joined end slides along its track and lets go of it when it is pulled ``LET_GO`` off it."""
    w = _w(net)
    net = w.net
    t = net.track(tid)
    xy = tuple(map(float, xy[:2]))
    if t.beside:
        raise RailError(f"{_name(net, tid)} lies beside {_name(net, t.beside[0])}: drag that one, or cut it loose first")
    rows = _full(t)
    if h.what == "join":
        where = ("start", "end")[h.i]
        p = net.point(_node_of(getattr(t, where)))
        base = w.tracks[p.on]
        m, o, past = (float(v) for v in base.line.locate(*xy))
        if math.hypot(o, past) <= LET_GO:
            toe = _place(w, p.on, m, p.way, RT.POINTS[p.row], (p.id,))
            return net.put(replace(p, m=toe))
        rows.insert(0 if h.i == 0 else len(rows), (xy, 0, None, None))
        free = _edit(w, tid, **_packed(t, rows, **{where: ""}))
        net = _tidy(free, net)
        if on is not None and on.track not in hang_on(net, (tid,)):
            return _drop_on(net, tid, h.i, on)
        return net
    i = h.i
    n = len(rows)
    ends = [k for k, e in ((0, t.start), (1, t.end)) if not e and not t.closed and i == (0 if k == 0 else n - 1)]
    if ends and on is not None and on.track == tid and n >= 4 and on.end == ("end", "start")[ends[0]]:
        rows.pop(i)
        return _edit(w, tid, **_packed(t, rows, closed=True))
    rows[i] = (xy, *rows[i][1:])
    if not ends or on is None or on.track in hang_on(net, (tid,)):
        return _edit(w, tid, **_packed(t, rows))
    moved = _edit(w, tid, **_packed(t, rows))
    return _drop_on(moved, tid, ends[0], on)


def _drop_on(net: N.Net, tid: str, k: int, on: Hit) -> N.Net:
    """The free end ``k`` of ``tid`` (its first / last point) joined to what lies there."""
    t = net.track(tid)
    rows = _full(t)
    where = ("start", "end")[k]
    if on.end:
        rows.pop(0 if k == 0 else -1)
        return _edit(net, tid, **_packed(t, rows, **{where: f"{on.track}.{on.end}"}))
    rows.pop(0 if k == 0 else -1)
    w = _w(net)
    to = rows[0 if k == 0 else -1][0] if rows else w.tracks[tid].line.at(0.5 * w.tracks[tid].length)[0]
    pack = _packed(t, rows, **{where: "x"})                 # (its corners as with that end joined)
    pack[where] = ""
    half = net.put(replace(t, **pack))
    return join(_Half(w, half), tid, k, on.track, on.m, to)


def insert(net, tid: str, m: float, xy) -> tuple:
    """A new point at ``xy``, put in at metre ``m`` -> (net, its number)."""
    w = _w(net)
    t = w.net.track(tid)
    if t.beside:
        raise RailError(f"{_name(w.net, tid)} lies beside {_name(w.net, t.beside[0])}: it has no points of its own")
    at = [h.m for h in handles(w, tid) if h.what == "point"]
    i = 1 + sum(1 for v in at[1:] if v < m) if t.closed else sum(1 for v in at if v < m)      # (a ring begins behind its first corner)
    if not t.closed and at:
        i = min(max(i, 0 if t.start else 1), len(at) if t.end else len(at) - 1)
    rows = _full(t)
    rows.insert(i, (tuple(map(float, xy[:2])), 0, None, None))
    return _edit(w, tid, **_packed(t, rows)), i


def delete(net, tid: str, h: Handle) -> N.Net:
    """The point away; a joined end lets go and ends just before its turnout."""
    w = _w(net)
    t = w.net.track(tid)
    rows = _full(t)
    if h.what == "join":
        ln, where = w.tracks[tid].line, ("start", "end")[h.i]
        m = w.tracks[tid].lead[h.i] + 1.0
        q = ln.at(m if h.i == 0 else ln.length - m)[0]
        rows.insert(0 if h.i == 0 else len(rows), (tuple(map(float, q)), 0, None, None))
        return _tidy(_edit(w, tid, **_packed(t, rows, **{where: ""})), w.net)
    free = (not t.start) + (not t.end)
    if len(rows) - 1 < (3 if t.closed else max(free, 0 if t.start and t.end else 1)):
        raise RailError(f"{_name(w.net, tid)} needs this point: remove the track instead")
    rows.pop(h.i)
    return _edit(w, tid, **_packed(t, rows))


def radius_of(net, tid: str, i: int) -> tuple:
    """(the radius of the bend at point ``i`` now, the one typed or 0), (0, 0) where there is none."""
    w = _w(net)
    t = w.net.track(tid)
    if t.beside or not 0 <= i < len(t.points):
        return 0.0, 0.0
    c = _corner(t, i)
    if c < 0:
        return 0.0, 0.0
    b = next((b for b in w.tracks[tid].bends if b.corner == c), None)
    return (b.r if b else 0.0), float(t.radii[c] or 0.0) if c < len(t.radii) else 0.0


def set_radius(net, tid: str, i: int, r: float) -> N.Net:
    """The bend at point ``i`` gets this radius; 0 = the app chooses."""
    w = _w(net)
    t = w.net.track(tid)
    if t.beside or not 0 <= i < len(t.points) or _corner(t, i) < 0:
        raise RailError("There is no bend at this point")
    if r and r < BEND_LEAST:
        raise RailError(f"A track's bend has a radius of {BEND_LEAST:g} m or more")
    rows = _full(t)
    p, _r, tr, c = rows[i]
    rows[i] = (p, float(r), tr, c)
    return _edit(w, tid, **_packed(t, rows))


def set_height(net, tid: str, m: float, z: float) -> N.Net:
    """The rails' tops at metre ``m`` at height ``z``; from there the track goes back to the heights it had as steeply as its use
    allows. It follows the ground no more."""
    w = _w(net)
    t = w.net.track(tid)
    if t.beside:
        raise RailError(f"{_name(w.net, tid)} lies beside {_name(w.net, t.beside[0])} and is as high as that one")
    m, z = min(max(float(m), 0.0), w.tracks[tid].length), float(z)
    out, to = w.net, z
    for _k in range(3):                                    # (a hill is rounded: its corner lies over its top)
        out = _with_height(w, tid, m, to)
        got = float(N.work(only(out, (tid,))).tracks[tid].height(m)[0])
        if abs(got - z) < 1e-3:
            break
        to += z - got
    return out


def _with_height(w: N.Worked, tid: str, m: float, z: float) -> N.Net:
    t, lies = w.net.track(tid), w.tracks[tid]
    dz = z - float(lies.height(m)[0])
    far = 1.25 * abs(dz) / lies.use.slope + 0.1

    def at(k: float, off: float) -> float:                 # what is left of the change ``off`` metres away
        return float(lies.height(k)[0]) + dz * max(1.0 - off / far, 0.0)
    if lies.closed:
        half = min(far, 0.5 * lies.length)
        rows = {float(a): float(h) for a, h in t.heights if min(abs(a - m), lies.length - abs(a - m)) > half}
        rows.update({e % lies.length: at(e % lies.length, half) for e in (m - half, m + half)})
    else:
        rows = {float(a): float(h) for a, h in t.heights if a < m - far or a > m + far}
        for e, end, joined in ((m - far, 0.0, t.start), (m + far, lies.length, t.end)):
            if 0.0 < e < lies.length:
                rows[float(e)] = at(e, far)
            elif not joined:                               # (a joined end has the height of what it is joined to)
                rows[end] = at(end, abs(end - m))
    rows[m] = z
    return w.net.put(replace(t, heights=tuple(sorted(rows.items())), follow=False))


def loose(net, tid: str) -> N.Net:
    """The track with corners of its own where it lies now: beside no other one, at no turnout, going on from none."""
    w = _w(net)
    net = w.net
    t = net.track(tid)
    if not t.beside and not t.start and not t.end:
        return net
    lies = w.tracks[tid]
    P, R, T = M._corners_of(lies.line)
    if lies.closed:
        new = replace(t, points=tuple(P), radii=tuple(R), transitions=tuple(T), beside=(), closed=True)
    else:
        a, b = lies.line.start, lies.line.end
        new = replace(t, points=(a[:2], *P, b[:2]), radii=tuple(R), transitions=tuple(T), beside=(), start="", end="")
    heights = t.heights
    if not heights and not t.follow:
        s = np.linspace(0.0, lies.length, max(2, int(lies.length / 25.0) + 2))
        heights = tuple((float(m), float(z)) for m, z in zip(s, lies.height(s)[0]))
        if np.ptp([z for _m, z in heights]) < 1e-6:
            heights = heights[:1]
    return _tidy(net.put(replace(new, cants=(), heights=heights)), net)


def _straight(ln: L.Line, m: float) -> float:
    """The nearest metre to ``m`` that lies in a straight (or ``m`` when there is none)."""
    best = None
    for i in range(len(ln.L)):
        if ln.k0[i] == ln.k1[i] == 0.0 and ln.L[i] > 0.02:
            a, b = float(ln.s[i]) + 0.01, float(ln.s[i + 1]) - 0.01
            q = min(max(m, a), b)
            if best is None or abs(q - m) < abs(best - m):
                best = q
    if best is None:
        raise RailError("This track is one long bend: it can only be cut where it runs straight")
    return best


def split(net, tid: str, m: float) -> tuple:
    """The track cut in two near metre ``m`` (in a straight): the same line, two tracks that can be of different kinds. A ring is cut
    open. -> (net, the new track's id, "" for a ring)."""
    w = _w(net)
    old = w.tracks[tid].line
    for held in (False, True):                             # (a bend beside the cut keeps its radius when it would get another one)
        out, new = _split(w, tid, m, held)
        now = N.work(only(out, (tid, new) if new else (tid,)))
        if all(_lies_on(now.tracks[i].line, old) for i in (tid, new) if i):
            break
    return out, new


def _lies_on(a: L.Line, b: L.Line) -> bool:
    p = a.at(np.linspace(0.0, a.length, max(3, int(a.length / 5.0) + 1)))[0]
    _m, o, past = b.locate(p[:, 0], p[:, 1])
    return float(np.hypot(o, past).max()) < 0.01


def _split(net, tid: str, m: float, held: bool) -> tuple:
    w = _w(net)
    net = w.net
    if net.track(tid).beside:
        w = N.work(loose(w, tid))
        net = w.net
    for o in [o for o in net.tracks if o.beside and o.beside[0] == tid]:
        net = loose(w, o.id) if net is w.net else loose(N.work(net), o.id)
    if net is not w.net:
        w = N.work(net)
    t, lies = net.track(tid), w.tracks[tid]
    ln = lies.line
    try:
        m = _straight(ln, float(m))
    except RailError:
        if not lies.closed:
            raise
        m, whole = min(max(float(m), 0.0), lies.length), True
    else:
        whole = False
    if not lies.closed and not 1.0 <= m <= lies.length - 1.0:
        raise RailError(f"{_name(net, tid)} is too short to be cut there")
    here = [q for q in w.nodes.values() if (q.track == tid or q.other == tid) and q.shape != "buffer"]
    for q in here:
        a, b = (q.m, q.m2) if q.track == tid else (q.mid[1] - 0.5 * (q.m2 - q.m), q.mid[1] + 0.5 * (q.m2 - q.m))
        if min(a, b) - 0.01 < m < max(a, b) + 0.01:
            raise RailError(f"{_name(net, q.id)} lies there: cut the track beside it")
    if m < lies.lead[0] or m > lies.length - lies.lead[1]:
        raise RailError(f"{_name(net, tid)} is still in its turnout there: cut it further on")
    p = tuple(map(float, ln.at(m)[0]))
    rows, cut = _full(t), (p, 0, None, None)
    at = {}
    for b in lies.bends:
        if b.corner >= 0:
            at[b.corner] = 0.5 * (b.a + b.b)
    where = [at.get(_corner(t, i), h.m) for i, h in enumerate(h for h in handles(w, tid) if h.what == "point")]
    if held:
        got = {b.corner: b for b in lies.bends}
        rows = [(r[0], got[c].r, (got[c].into, got[c].out), r[3]) if (c := _corner(t, i)) in got else r for i, r in enumerate(rows)]
    if lies.closed:                                        # (a ring begins behind its first corner)
        rows, where = [list(v) for v in zip(*sorted(zip(rows, where), key=lambda q: q[1]))]
    first = [r for r, s in zip(rows, where) if s < m]
    rest = [r for r, s in zip(rows, where) if s >= m]
    z = [(a, h) for a, h in t.heights]
    here_z = float(lies.height(m)[0])
    if lies.closed:
        if whole:                                          # (all of it bends: its own corners, each with the radius it has)
            P, R, T = M._corners_of(ln.part(m, m + lies.length))
            rest, first = [(q, r, tr, None) for q, r, tr in zip(P, R, T)], []
        new = replace(t, **_packed(t, [cut, *rest, *first, cut], closed=False), heights=tuple(sorted(((a - m) % lies.length, h) for a, h in z)))
        out = net.put(new)
        return out.put(*(replace(q, m=(q.m - m) % lies.length) for q in out.points if q.on == tid and q.m is not None)), ""
    nid = net.free_id("t")
    a = replace(t, **_packed(t, [*first, cut], end=""))
    b = replace(t, id=nid, name="", **_packed(t, rest, start=f"{tid}.end"))
    if len(z) > 1:
        a = replace(a, heights=tuple((s, h) for s, h in z if s < m - 0.01) + ((m, here_z),))
        b = replace(b, heights=tuple((s - m, h) for s, h in z if s > m + 0.01))
    if not b.points and not b.end:
        raise RailError(f"{_name(net, tid)} is too short to be cut there")
    tracks = []
    for o in net.tracks:                                   # what went on from its end goes on from the new one's
        tracks.append(replace(o, **{k: f"{nid}.end" for k in ("start", "end") if getattr(o, k) == f"{tid}.end"}))
    out = replace(net, tracks=tuple(tracks)).put(a, b)
    moved = []
    for q in out.points:
        if q.on == tid and (q.m is None and q.way > 0 or q.m is not None and q.m > m):
            moved.append(replace(q, on=nid, m=None if q.m is None else q.m - m))
        elif q.other == tid and w.nodes[q.id].mid and w.nodes[q.id].mid[1] > m:
            moved.append(replace(q, other=nid))
    return out.put(*moved), nid


def remove(net, tid: str) -> N.Net:
    """Without this track, its turnouts on others and its crossings. What hung on it stays where it lies."""
    w = _w(net)
    net = w.net
    mine = {p.id for p in net.points if p.on == tid}
    out = net
    for o in net.tracks:
        if o.id != tid and (o.beside and o.beside[0] == tid or any(
                e and (e.partition(".")[0] == tid if "." in e else _node_of(e) in mine) for e in (o.start, o.end))):
            new = loose(w, o.id).track(o.id)
            out = out.put(new)
    return _tidy(out.without(tid), net)


def remove_point(net, pid: str) -> N.Net:
    """A turnout or crossing away: the branch stays where it lies and ends there."""
    w = _w(net)
    net = w.net
    out = net
    for o in net.tracks:
        for k, e in enumerate((o.start, o.end)):
            if _node_of(e) == pid:
                out = delete(w, o.id, Handle("join", k, 0.0, 0.0, 0.0))
    return replace(out, points=tuple(p for p in out.points if p.id != pid))


def set_kind(net, tid: str, use: str, type_: str) -> N.Net:
    """Another use and kind; the tracks beside it that were alike come along."""
    w = _w(net)
    net = w.net
    t = net.track(tid)
    RT.need(RT.USES, use, "use")
    if type_:
        RT.need(RT.TYPES, type_, "kind of track")
    type_ = "" if type_ == RT.COUNTRIES[net.country].type_of(use) else type_
    out = _edit(w, tid, use=use, type=type_)
    return out.put(*(replace(o, use=use, type=type_) for o in out.tracks if o.beside and o.beside[0] == tid and (o.use, o.type) == (t.use, t.type)))


def set_row(net, pid: str, row: str) -> N.Net:
    """Another turnout or crossing in its place: the ways part where they parted."""
    w = _w(net)
    p = w.net.point(pid)
    old, new = RT.POINTS[p.row], RT.need(RT.POINTS, row, "turnout")
    if (old.shape in GROUP_CROSS) != (new.shape in GROUP_CROSS) or (old.shape not in GROUP_CROSS and old.shape != new.shape):
        raise RailError(f"{_name(w.net, pid)} cannot become a {new.words.lower()}")
    if old.shape != "simple":
        return w.net.put(replace(p, row=row))
    g = w.tracks[p.on].gauge
    m = p.m + p.way * RP.sizes(old, g)[0]
    return w.net.put(replace(p, row=row, m=_place(w, p.on, m, p.way, new, (pid,))))


# --------------------------------------------------------------------------------------------------------------------
# after a change
# --------------------------------------------------------------------------------------------------------------------

def _shared(w: N.Worked, a: str, ma: float, b: str, mb: float) -> bool:
    """Whether two tracks meet there only because one leaves the other."""
    ends = []
    for u, mu, v, mv in ((a, ma, b, mb), (b, mb, a, ma)):
        t = w.net.track(u) if "/" not in u else None
        if t is None or t.beside:
            continue
        for k, e in enumerate((t.start, t.end)):
            if not e or (mu if k == 0 else w.tracks[u].length - mu) > w.tracks[u].lead[k] + 1.0:
                continue
            if "." in e:
                if e.partition(".")[0] == v:
                    return True
                continue
            if w.nodes[_node_of(e)].track == v:
                return True
            ends.append((_node_of(e), u))
    return len({n for n, _u in ends}) < len(ends)


def crossings(net, changed) -> N.Net:
    """A crossing wherever two tracks cross at one height (``changed``: only those of these tracks are looked at): new ones put in, moved ones
    moved, those that cross no more taken away. A crossing keeps its kind."""
    w = _w(net)
    net = w.net
    ids = [i for i in w.tracks if "/" not in i]
    changed = set(changed) & set(ids)
    if not changed:
        return net
    boxes = {i: w.tracks[i].line.box() for i in ids}
    hits = {}
    for i in ids:
        if i not in changed:
            continue
        for j in ids:
            if j == i or (j in changed and j < i) or not M._boxes_meet(boxes[i], boxes[j]):
                continue
            for ma, mb, turn in L.cross(w.tracks[i].line, w.tracks[j].line):
                if abs(float(w.tracks[i].height(ma)[0]) - float(w.tracks[j].height(mb)[0])) >= BRIDGE or \
                        abs(math.sin(turn)) < 0.02 or _shared(w, i, ma, j, mb):
                    continue
                hits.setdefault(frozenset((i, j)), []).append({i: ma, j: mb, "turn": turn})
    keep = []
    for p in net.points:
        if RT.POINTS[p.row].shape not in GROUP_CROSS or not {p.on, p.other} & changed:
            keep.append(p)
            continue
        mine = hits.get(frozenset((p.on, p.other)), [])
        near = min(mine, key=lambda h: abs(h[p.on] - (p.m or 0.0)), default=None)
        if near is not None and (abs(near[p.on] - (p.m or 0.0)) <= CROSS_NEAR or len(mine) == 1):
            mine.remove(near)
            keep.append(replace(p, m=near[p.on]))
    out = replace(net, points=tuple(keep))
    for pair, rows in hits.items():
        i, j = sorted(pair, key=ids.index)
        for h in rows:
            n = abs(math.cos(h["turn"]) / math.sin(h["turn"]))
            row = next((r for r in ("diamond 1:9", "diamond 1:4.5") if abs(n - RT.POINTS[r].n) <= 0.02 * RT.POINTS[r].n), "diamond")
            out = out.put(N.Points(out.free_id("x"), row, i, h[i], other=j))
    return out


def follow(net, changed, ground) -> N.Net:
    """The tracks ``changed`` that follow the ground, and those that hang on them, laid over it again (``ground(x, y)`` -> heights)."""
    raw = net.net if not isinstance(net, N.Net) else net
    ids = hang_on(raw, changed)
    held = {i for i in ids if not raw.track(i).follow}
    if held:                                               # (what crosses a track with heights of its own goes along)
        ids |= hang_on(raw, {b for p in raw.points if p.other for a, b in ((p.on, p.other), (p.other, p.on)) if a in held})
    ids = [i for i in ids if raw.track(i).follow and not raw.track(i).beside]
    return M.fit_heights(raw, ground, tuple(ids)) if ids else raw


def settle(net: N.Net, changed, ground, cross: bool = True) -> N.Net:
    """The net after a change of the tracks ``changed``: heights, crossings, names."""
    have = {t.id for t in net.tracks}
    changed = {i for i in hang_on(net, [i for i in changed if i in have])}
    if changed:
        net = follow(net, changed, ground)
        if cross:
            new = crossings(net, changed)
            if new != net:
                net = follow(new, changed, ground) if len(new.points) != len(net.points) else new
    return named(net)


def problems(w: N.Worked, i: str) -> list:
    """What does not fit about a track, a turnout or a crossing: ``rail_net.Problem``s."""
    p = next((p for p in w.net.points if p.id == i), None)
    if p is None:
        return [q for q in w.problems if q.track == i]
    name = f"'{w.name(i)}'"
    return [q for q in w.problems if name in q.words]
