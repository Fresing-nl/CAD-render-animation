"""Task 0906a: what must hold for the tracks made from any map, whatever the map – one list of faults in words (empty =
fine). ``faults(result)`` takes ``real_rails.Rails`` (tracks alone, flat) or ``real_place.Place`` (with its ground); with
``m`` (the map as drawn: ``rail_maps.new()``) it also compares them with the map's own lines. By the independent tester."""

from __future__ import annotations

import dataclasses
import math
import re

import numpy as np
import rail_maps as RM

from fresing_render.core import rail_line as L
from fresing_render.core import rail_net as N
from fresing_render.core import rail_types as RT
from fresing_render.core import real_place as RP
from fresing_render.core import real_rail_heights as RH
from fresing_render.core import real_shapes as P
from fresing_render.core import real_tables as TB
from fresing_render.core import water as W
from fresing_render.core.real_roads import is_tunnel, layer_of

BROKEN = ("overlap", "close", "cross", "height", "end")     # problems of a net that does not hold together
NEAR = 3.05          # m: ``real_rails.OFF_SAID``: a track further than this from the map's line must be named
GONE = 40.0          # m of the map's line without a track that nobody may keep quiet about
HIGH_DAM = 25.0      # m: the highest dams and the deepest cuttings of real lines
SAID_GONE = ("track it joins", "too sharp an angle", "could not be laid", "too short", "drawn twice", "no room")


def tracks_of(r) -> dict:
    return {i: w for i, w in r.worked.tracks.items() if "/" not in i}


def not_numbers(v, where="", deep=0) -> list:
    """Every nan / inf anywhere in a result (fields, lists, texts)."""
    if isinstance(v, (float, np.floating)):
        return [] if math.isfinite(v) else [where]
    if isinstance(v, np.ndarray):
        return [] if v.dtype.kind not in "fc" or np.isfinite(v).all() else [where]
    if isinstance(v, str):
        return [f"{where}: '{v}'"] if re.search(r"(?<![\w-])-?(nan|inf)\b", v) else []
    if deep > 6:
        return []
    if isinstance(v, dict):
        return [x for k, a in v.items() for x in not_numbers(k, where, deep + 1) + not_numbers(a, f"{where}[{k}]", deep + 1)]
    if isinstance(v, (list, tuple, set)):
        return [x for k, a in enumerate(v) for x in not_numbers(a, f"{where}[{k}]", deep + 1)]
    if dataclasses.is_dataclass(v) and not isinstance(v, type):
        return [x for f in dataclasses.fields(v) if f.name not in ("worked", "terrain", "name", "tags")
                for x in not_numbers(getattr(v, f.name), f"{where}.{f.name}", deep + 1)]
    return []


def stretches(gone, step, least) -> float:
    """m of the stretches of at least ``least`` m where ``gone`` holds."""
    edge = np.flatnonzero(np.diff(np.concatenate([[False], gone, [False]]).astype(int)))
    return float(sum(step * (b - a) for a, b in zip(edge[::2], edge[1::2]) if step * (b - a) >= least))


def far_from(q, chains) -> np.ndarray:
    """m from each point to the nearest of some chains of straights (1e9: there are none)."""
    q = np.asarray(q, float)
    A = np.vstack([c[:-1] for c in chains]) if chains else np.zeros((0, 2))
    B = np.vstack([c[1:] for c in chains]) if chains else np.zeros((0, 2))
    out = np.full(len(q), 1e9)
    d = B - A
    n = np.maximum((d * d).sum(1), 1e-12)
    for k in range(0, len(q), 256):
        if len(A):
            v = q[k:k + 256, None] - A
            t = np.clip((v * d).sum(2) / n, 0.0, 1.0)
            out[k:k + 256] = np.sqrt((((v - t[..., None] * d) ** 2).sum(2)).min(1))
    return out


def along(p, step=5.0) -> np.ndarray:
    p = np.asarray(p, float)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    m = np.linspace(0.0, s[-1], max(2, math.ceil(s[-1] / step) + 1))
    return np.column_stack([np.interp(m, s, p[:, 0]), np.interp(m, s, p[:, 1])])


def drawn_lines(r, step=2.0) -> list:
    """All tracks as chains of points (a turntable's bridge and a slip's inner bends too)."""
    return [w.line.at(np.linspace(0.0, w.length, max(2, math.ceil(w.length / step) + 1)))[0]
            for w in r.worked.tracks.values()]


def map_lines(m, rect) -> list:
    """[(thing, its points inside the square)] of the map's lines that trains run on and that the app says it draws."""
    out = []
    for th, p in RM.sorted_things(RM.read(m))["rail"]:
        if th.what in TB.RAIL_NOT or TB.RAIL_FAMILY[th.what][0] == "metro" and (is_tunnel(th.tags) or layer_of(th.tags) < 0):
            continue
        out += [(th, q) for q, _k in P.clip_line(np.asarray(p, float), rect) if P.length(q) > 0.0]
    return out


def said(r) -> str:
    return " ".join([*r.notes, *r.left_out])


# ------------------------------------------------------------------------------------------------------------ the checks

def net_faults(r, flat: bool) -> list:
    out = [f"no number: {v}" for v in not_numbers(r, "rails")[:4]]
    for i, w in r.worked.tracks.items():
        m = np.linspace(0.0, w.length, 40)
        a = w.at(m)
        if not all(np.isfinite(np.asarray(v, float)).all() for v in (a.mid, a.ahead, a.up, a.k, a.slope, a.cant)):
            out.append(f"track {i} holds no numbers in places")
    tiny = [i for i, w in tracks_of(r).items() if w.length < 1.0]      # (shorter than the track is wide: no track)
    if tiny:
        out.append(f"{len(tiny)} tracks are less than 1 m long: {', '.join(tiny[:4])}")
    text = N.to_text(r.net)
    back = N.from_text(text)
    if back != r.net:
        out.append("the net does not come back from its text as it was")
    w2 = N.work(back)
    if {i for i in w2.tracks if not flat or "/" not in i} != {i for i in r.worked.tracks if not flat or "/" not in i}:
        out.append(f"worked out again there are other tracks: {sorted(set(w2.tracks) ^ set(r.worked.tracks))}")
    else:
        for i, w in r.worked.tracks.items():
            if i not in w2.tracks:
                continue
            m = np.linspace(0.0, min(w.length, w2.tracks[i].length), 12)
            a, b = ((v.line.at(m)[0] if flat else np.asarray(v.at(m).mid, float)) for v in (w, w2.tracks[i]))
            d = float(np.abs(a - b).max())
            if abs(w.length - w2.tracks[i].length) > 1e-6 or d > 1e-6:
                out.append(f"track {i} lies elsewhere when the saved net is worked out again ({d:.3f} m)")
    high = [r.worked.tracks[a].line.at(ma)[0] for a, ma, _b, _mb in r.high if a in r.worked.tracks]
    for p in w2.problems:
        wrong = p.kind in BROKEN or p.kind == "turnout" and ("past the end" in p.words or "no room" in p.words
                                                             or "made for" in p.words)
        if flat and p.kind in ("cross", "close") and any(math.dist(q, (p.x, p.y)) < 60.0 for q in high):
            continue                                       # (without heights a track over a track lies in it)
        if wrong:
            out.append(f"{p.kind}: {p.words}")
    ids = {t.id for t in r.net.tracks}
    for t in r.net.tracks:
        if t.id not in r.drawn:
            out.append(f"track {t.id}: not said what it was made from")
    for i in r.drawn:
        if i not in ids:
            out.append(f"'{i}' is in the list of what was drawn, but not in the net")
    for name, of in (("level crossing", r.level_crossings), ("pass", r.passes)):
        for c in of:
            w = r.worked.tracks.get(c.track)
            if w is None or math.dist(w.line.at(c.m)[0], c.at) > 0.6:
                out.append(f"a {name} of {c.road} does not lie on its track {c.track}")
    used = {e.partition(":")[0] for t in r.net.tracks for e in (t.start, t.end)}
    for p in r.net.points:
        if RT.POINTS[p.row].shape in ("simple", "three_way", "wye") and p.id not in used:
            out.append(f"turnout {p.id}: no track leaves it")
    # two tracks that cross at one height have a crossing, a slip or a turnout there (asked of the lines themselves)
    has = {frozenset((p.on, p.other)) for p in r.net.points if p.other}
    has |= {frozenset((t.id, r.net.point(e.partition(":")[0]).on)) for t in r.net.tracks for e in (t.start, t.end)
            if e and "." not in e}
    has |= {frozenset((t.id, e.partition(".")[0])) for t in r.net.tracks for e in (t.start, t.end) if "." in e}
    tr = tracks_of(r)
    boxes = {i: w.line.box(0.0) for i, w in tr.items()}
    for i in tr:
        for j in tr:
            a, b = boxes[i], boxes[j]
            if i < j and frozenset((i, j)) not in has and a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]:
                ends = {e.partition(":")[0] for k in (i, j) for e in (tr[k].track.start, tr[k].track.end)}
                for ma, mb, _t in L.cross(tr[i].line, tr[j].line):
                    q = tr[i].line.at(ma)[0]
                    leads = [abs(x - y) for k, x in ((i, ma), (j, mb)) for y in (0.0, tr[k].length)]
                    if any(math.dist(h, q) < 1.0 for h in high) or (ends - {""} and min(leads) < 60.0):
                        continue
                    out.append(f"{i} and {j} cross at ({q[0]:.0f}, {q[1]:.0f}) with nothing there")
    return out


def fact_faults(r, things: dict | None) -> list:
    out = []
    pieces = {t.id for t in r.net.tracks} | {p.id for p in r.net.points} | {"railway"}
    has = {}
    for piece, what, value, source, words, thing in r.facts:
        if source not in ("map", "guess") or not what or not value or not words:
            out.append(f"a number without a source: {(piece, what, value, source, words)}")
        if piece not in pieces:
            out.append(f"a fact about '{piece}', which is not there: {what}")
        if (piece, what) in has and has[piece, what] != value and piece != "railway" and what not in ("bridge", "tunnel"):
            out.append(f"{piece} has two facts '{what}'")
        has[piece, what] = value
        if things is None or source != "map" or piece not in r.drawn:
            continue
        tags = [things[t].tags for t in r.drawn[piece].things if t in things]
        w = r.worked.tracks[piece]
        if what == "gauge" and not any(re.search(r"\d{3,4}", t.get("gauge", "")) for t in tags):
            out.append(f"{piece}: the gauge {value} is said to be the map's, which gives none")
        if what == "gauge" and tags:
            real = [int(v) for t in tags for v in re.findall(r"\d+", t.get("gauge", ""))]
            if real and min(abs(v - 1000.0 * w.gauge) for v in real) > 12.0:
                out.append(f"{piece}: the gauge {value} is said to be the map's, which gives {sorted(set(real))}")
        if what == "speed" and not any(re.search(r"[1-9]", t.get(k, "")) for t in tags
                                       for k in ("maxspeed", "maxspeed:forward", "maxspeed:backward")):
            out.append(f"{piece}: the speed {value} is said to be the map's, which gives none")
        if what == "power" and not any(t.get("electrified") for t in tags):
            out.append(f"{piece}: the power {value} is said to be the map's, which gives none")
        if what == "use" and not any(t.get(k) for t in tags for k in ("usage", "service", "highspeed", "maxspeed")) \
                and r.drawn[piece].family == "rail":
            out.append(f"{piece}: its use ({value}) is said to be the map's, which gives none")
    return out


def map_faults(r, m, rect) -> list:
    """The tracks against the map's own lines, both ways round."""
    out = []
    lines = map_lines(m, rect)
    lay = drawn_lines(r)
    words = said(r)
    noted = re.search("more than 3 m from the map's line|stands? for several", words) is not None
    lost = 0.0
    for th, q in lines:
        a = along(q)
        inside = ((a > np.array(rect[:2]) + 5.0) & (a < np.array(rect[2:]) - 5.0)).all(1)
        d = far_from(a, lay)
        gone = (d > NEAR + 1.0) & inside
        step = P.length(q) / max(len(a) - 1, 1)
        lost += stretches(gone, step, 20.0)
        if stretches(gone, step, 20.0) > GONE and not noted and not any(w in words for w in SAID_GONE):
            k = int(np.nonzero(gone)[0][0])
            out.append(f"{th.id}: {gone.sum() * step:.0f} m of it have no track (from ({a[k][0]:.0f}, {a[k][1]:.0f})), and "
                       "nothing says so")
    long = sum(P.length(q) for _t, q in lines)
    told = sum(v[1] for k, v in r.left_out.items() if "railway marked" not in k and "metro" not in k)
    ends = sum(int(v) for v in re.findall(r"(\d+)(?= tracks? ends? beside| places? a track meets)", words))
    if lost > max(told + 60.0 * ends + (250.0 if noted else 0.0), 0.0) + 100.0:
        out.append(f"{lost:.0f} m of the map's {long:.0f} m of track are not drawn; the words name {told:.0f} m and "
                   f"{ends} ends")
    # what is drawn lies on the map
    chains = [q for _t, q in lines]
    for i, w in tracks_of(r).items():
        s = np.linspace(0.0, w.length, max(2, math.ceil(w.length / 5.0) + 1))
        q = w.line.at(s)[0]
        d = np.where((q > rect[:2]).all(1) & (q < rect[2:]).all(1), far_from(q, chains), 0.0)
        if d.max() > NEAR + 0.5 and not noted:
            k = int(d.argmax())
            x, y = w.line.at(s[k])[0]
            out.append(f"track {i} lies {min(d.max(), 999):.1f} m from any line of the map at ({x:.0f}, {y:.0f}), and "
                       "nothing says so")
        x0, y0, x1, y1 = w.line.box(0.0)
        if x0 < rect[0] - 10.0 or y0 < rect[1] - 10.0 or x1 > rect[2] + 10.0 or y1 > rect[3] + 10.0:
            out.append(f"track {i} leaves the square ({x0:.0f}, {y0:.0f}, {x1:.0f}, {y1:.0f})")
    # tracks without trains are not drawn
    for th, p in RM.sorted_things(RM.read(m))["rail_old"]:
        for q, _k in P.clip_line(np.asarray(p, float), rect):
            a = along(q)
            alone = far_from(a, chains) > 10.0
            if alone.any() and (far_from(a[alone], lay) < 1.0).mean() > 0.3:
                out.append(f"{th.id} ('{th.what}') has no trains and is drawn")
    return out


def height_faults(pl, natural=None) -> list:
    """Slopes, clear heights, and the ground under the tracks."""
    r, t, out = pl.rails, pl.terrain, []
    x0, y0, x1, y1 = t.rect
    words = said(r) + " ".join(pl.notes + pl.warnings)
    steep = {}
    for p in r.worked.problems:
        if p.kind == "slope":
            steep.setdefault(p.track, []).append(p)
    crosses = np.array([c.at for c in r.level_crossings] or [(1e9, 1e9)])
    for i, w in tracks_of(r).items():
        s = np.arange(0.0, w.length, 4.0)
        z, g = w.height(s)
        most = float(np.abs(g).max())
        if most > w.use.slope * 1.02 + 1e-4 and i not in steep:
            out.append(f"track {i} ({w.use.words}) climbs {1000 * most:.1f} per mille ({1000 * w.use.slope:g} at most), and "
                       "nothing says so")
        if most > (0.48 if w.track.use == "rack" else 0.15):     # (a rack railway may: the steepest ones climb 480)
            out.append(f"track {i} climbs {1000 * most:.0f} per mille: no railway does")
        if len(z) > 1 and np.abs(np.diff(z)).max() > 4.0 * max(most, w.use.slope) + 0.3:
            out.append(f"track {i} has a step of {np.abs(np.diff(z)).max():.1f} m in its height")
        if natural is not None:
            q = np.asarray(w.at(s).mid, float)
            on = np.ones(len(s), bool)
            for j, a, b in r.open:
                on &= (j != i) | (s < a) | (s > b)
            q = q[on & (q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] > y0) & (q[:, 1] < y1)]
            d = np.abs(q[:, 2] + pl.zero - natural(q[:, 0], q[:, 1])) if len(q) else np.zeros(1)
            if d.max() > HIGH_DAM and not re.search(r"\bdams?\b|\bcuttings?\b", words):
                out.append(f"track {i} lies {d.max():.0f} m over or under the valley it was given, and nothing says so")
        if w.track.use == "tram" or w.type.bed == "street":
            continue
        for j, a, b in r.open:
            if j == i:
                s = s[(s < a - 8.0) | (s > b + 8.0)]
        q = np.asarray(w.at(s).mid, float).reshape(-1, 3)
        k = (q[:, 0] > x0 + 4) & (q[:, 0] < x1 - 4) & (q[:, 1] > y0 + 4) & (q[:, 1] < y1 - 4)
        if len(q):                                         # (a street has its own surface, under a track over it its own)
            k &= np.hypot(q[:, None, 0] - crosses[None, :, 0], q[:, None, 1] - crosses[None, :, 1]).min(1) > 16.0
            for h in [r.worked.tracks[u].line.at(m)[0] for a_, ma, b_, mb in r.high for u, m in ((a_, ma), (b_, mb))]:
                k &= np.hypot(*(q[:, :2] - h).T) > 40.0
            for c in r.passes:
                k &= np.hypot(*(q[:, :2] - np.array(c.at)).T) > 20.0
        s, q = s[k], q[k]
        if len(q):
            gap = q[:, 2] - np.array([t.height(x, y) for x, y in q[:, :2]])
            if gap.max() > 1.8:
                m = int(gap.argmax())
                out.append(f"track {i} floats {gap.max():.1f} m over the ground at ({q[m][0]:.0f}, {q[m][1]:.0f})")
            if gap.min() < 0.05:
                m = int(gap.argmin())
                out.append(f"track {i} lies {-gap.min():.2f} m under the ground at ({q[m][0]:.0f}, {q[m][1]:.0f})")
    lakes = [b for b in W.sync(t).bodies if getattr(b, "level", None) is not None]
    rivers = [v for v in t.stamps if v.KIND == "river"]
    dug = {i for i, d in r.drawn.items() if any(v[2] == "tunnel" for v in d.spans)}
    for i, w in tracks_of(r).items():                      # no rail lies under water
        q = np.asarray(w.at(np.arange(0.0, w.length, 4.0)).mid, float)
        q = q[(q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] > y0) & (q[:, 1] < y1)]
        if i in dug or not len(q):
            continue
        for b in lakes:
            j, k = (np.rint((q[:, a] - t.origin[a]) / t.step).astype(int) for a in (1, 0))
            ok = (j < b.wet.shape[0]) & (k < b.wet.shape[1])
            ok[ok] = b.wet[j[ok], k[ok]]
            if ok.any() and q[ok, 2].min() < b.level + 0.1:
                out.append(f"track {i} lies {b.level - q[ok, 2].min():.1f} m under the water of {b.id}")
        for v in rivers:
            ok = np.abs(v.flow(q[:, 0], q[:, 1])[1]) <= 0.45 * v.width
            deep = (v.surface(q[ok, 0], q[ok, 1]) - q[ok, 2]).max() if ok.any() else -1.0
            if deep > -0.1:
                out.append(f"track {i} lies {deep:.1f} m under the water of {v.id}")
    z = lambda i, m: float(RH._z(r, i, np.array([m]))[0])                                           # noqa: E731
    low = re.search(r"At (\d+) places? a track passes over another one lower", words)
    n = 0
    for a, ma, b, mb in r.high:
        if z(a, ma) - z(b, mb) < TB.RAIL_CLEAR["rail"] - 0.6:
            n += 1
            if low is None:
                out.append(f"track {a} passes {z(a, ma) - z(b, mb):.1f} m over {b}, and nothing says so")
    if low and n > int(low[1]):
        out.append(f"{n} tracks pass too low over others, {low[1]} are named")
    for c in r.level_crossings:                            # a street meets the rails' top
        if not c.foot and x0 < c.at[0] < x1 and y0 < c.at[1] < y1 and (c.road, c.at) in {p[:2] for p in r.pins}:
            d = t.height(*c.at) - z(c.track, c.m)
            if abs(d) > 0.4 and "level crossing" not in " ".join(pl.warnings):
                out.append(f"'{c.name or c.road}' crosses track {c.track} at its height, but lies {d:+.1f} m off its rails")
    decks = [b for b in pl.bridges if not b.rail]
    for q in r.passes:
        top, here = z(q.track, q.m), t.height(*q.at) if x0 < q.at[0] < x1 and y0 < q.at[1] < y1 else None
        if here is None:
            continue
        need = TB.RAIL_CLEAR["path" if q.foot else "road"]
        if q.over and not q.low and top - here < need - 0.4 and not _named_low(q, words):
            out.append(f"track {q.track} passes {top - here:.1f} m over the ground of '{q.name or q.road}' ({need:g} m "
                       "needed), and nothing says so")
        if not q.over:
            over = [b for b in decks if far_from([q.at], [np.array(b.points, float)])[0] < 1.0]
            for b in over:
                if min(b.levels) - top < TB.BRIDGE_CLEAR["rail"] - 0.3:
                    out.append(f"'{b.name or b.id}' passes {min(b.levels) - top:.1f} m over track {q.track}")
    return out


def _named_low(q, words) -> bool:
    return bool(re.search(r"passes? (under|over)[^.]*(lower|too low|not fit|no room)", words))


def faults(result, m=None, side: float = 1000.0, natural=None) -> list:
    """All faults of ``Rails`` or a ``Place``, in words. ``natural(x, y)`` = the heights the place was given."""
    pl = result if isinstance(result, RP.Place) else None
    r = pl.rails if pl else result
    if r is None:
        return ["the place has no tracks at all: " + "; ".join(pl.warnings)]
    out = net_faults(r, pl is None)
    things = None
    rect = tuple(pl.terrain.rect) if pl else RP.rect_of(side, side)
    if m is not None:
        things = {th.id: th for th, _p in RM.sorted_things(RM.read(m))["rail"]}
        out += map_faults(r, m, rect)
    out += fact_faults(r, things)
    if pl:
        if not (np.isfinite(pl.terrain.h).all() and np.isfinite(pl.terrain.shares).all()):
            out.append("the ground holds no numbers in places")
        told = [pl.facts, pl.notes, pl.warnings, pl.bridges, pl.left_out]
        out += [f"no number: {v}" for v in not_numbers(told, "place")[:3]]
        out += height_faults(pl, natural)
    return out


def differences(one, two, near: float = 1.0) -> list:
    """How the tracks of two results (the same map in another order, or its ways turned round) differ, in words: by more
    than ``near`` m along more than 5 m (another fit of the same points may lie some cm away)."""
    out = []
    a, b = drawn_lines(one), drawn_lines(two)
    for x, y, words in ((a, b, "the second"), (b, a, "the first")):
        if not x:
            continue
        q = np.vstack(x)
        d = far_from(q, y)
        if 2.0 * float((d > near).sum()) > 5.0:
            k = int(d.argmax())
            out.append(f"a track at ({q[k][0]:.0f}, {q[k][1]:.0f}) lies {min(d.max(), 999.0):.1f} m from any of {words}, "
                       f"{2.0 * float((d > near).sum()):.0f} m in all")
    kinds = [sorted(RT.POINTS[p.row].shape for p in r.net.points) for r in (one, two)]
    if kinds[0] != kinds[1]:
        out.append(f"other turnouts and crossings: {kinds[0]} / {kinds[1]}")
    return out
