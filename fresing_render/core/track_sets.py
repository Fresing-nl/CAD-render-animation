"""The text of a machine on track sets (task 0868a) – no Blender here: what the Set-up window shows, what the joints are
made from, and what ``core/track_ride.py`` works with.

A **spec** is plain data (metres, radians, machine coordinates: x forward, y left, z up, z = 0 the lowest track):

``frame``   16 numbers, the machine's coordinates -> those of the object that carries it (``track_ride.body``)
``held``    the id of the frame part that was clicked; ``mode`` "PLANE" | "LEVEL" | "FIXED"; ``stroke`` metres each way at a pivot
``sets``    [{``name``, ``parts`` [ids], ``pivot`` [x, y, z], ``from`` "pin" | "middle" | "clicked", ``tilt``, ``side``,
             ``tracks`` [{``name``, ``key`` (a track of 4 Motion > Tracks and belts, or ""), ``parts``, ``y``, ``half``,
             ``shape`` [[x, z] …]}]}]
A set's ``tens`` (task 0922c; missing = none): its hydraulic track tensioner {``on``, ``stroke`` metres, ``push`` 0 soft … 1 firm,
``wheels`` / ``rods`` / ``barrels`` [ids]: the end wheel that slides (none: the one that does not drive), what slides with it,
what stays}.
"""
from __future__ import annotations

import copy
import math
from dataclasses import dataclass

import numpy as np

from . import track_ride as T
from . import units_text as ut
from .words import plural

FORMAT = 1
PLANE, LEVEL = "PLANE", "LEVEL"
FIXED = "FIXED"                 # task 0922a: no pivots, the tracks are fast in the frame (an excavator)
TILT, SIDE = math.radians(15.0), math.radians(5.0)
STROKE = {PLANE: 0.30, LEVEL: 0.50, FIXED: 0.30}
MOST_TILT, MOST_SIDE = math.radians(45.0), math.radians(30.0)
TENS_STROKE, TENS_PUSH, TENS_MOST = 0.10, 0.5, 1.0             # m, 0 … 1, m
TENS_PARTS = ("wheels", "rods", "barrels")
FAR = 0.35                      # a pivot further from the middle than this share of the set's length is said


@dataclass
class Note:
    text: str
    bad: bool = False
    set: int = -1


def empty() -> dict:
    return {"format": FORMAT, "sets": [], "mode": PLANE, "stroke": STROKE[PLANE], "held": ""}


# ---------------------------------------------------------------------------------------------------------------------
# shapes
# ---------------------------------------------------------------------------------------------------------------------

def underside(points, nose: bool = False) -> list:
    """The lower outline (x, z) of a track, from back to front: the lower convex hull of its points (m, 2). ``nose``: a
    plain block's sharp ends are rounded a little, so it goes up a step instead of standing against it."""
    p = np.asarray(points, float).reshape(-1, 2)
    p = p[np.isfinite(p).all(1)]
    if len(p) < 2 or np.ptp(p[:, 0]) < 1e-4:
        return []
    top = float(p[:, 1].max())
    p = p[np.lexsort((p[:, 1], p[:, 0]))]
    hull: list = []
    for q in p:
        while len(hull) > 1 and ((hull[-1][0] - hull[-2][0]) * (q[1] - hull[-2][1])
                                 - (hull[-1][1] - hull[-2][1]) * (q[0] - hull[-2][0])) <= 1e-12:
            hull.pop()
        if hull and q[0] - hull[-1][0] < 1e-9:
            continue
        hull.append((float(q[0]), float(q[1])))
    if nose and len(hull) >= 2:
        r = min(0.25 * (top - min(z for _x, z in hull)), 0.10 * (hull[-1][0] - hull[0][0]), 0.15)
        a, b = hull[0], hull[-1]
        low = min(z for _x, z in hull)
        if r > 1e-3 and a[1] < low + 0.1 * r and b[1] < low + 0.1 * r:
            arc = [(r * math.sin(t), r - r * math.cos(t)) for t in np.radians([90, 60, 30, 0])]
            hull = [(a[0] + r - u, a[1] + v) for u, v in arc] + hull[1:-1] + \
                   [(b[0] - r + u, b[1] + v) for u, v in arc[::-1]]
    return _even(hull)


def _even(shape: list, most: int = 40) -> list:
    """At most ``most`` points: the ones that bend it least go."""
    pts = [tuple(p) for p in shape]
    while len(pts) > most:
        off = [abs((c[0] - a[0]) * (b[1] - a[1]) - (c[1] - a[1]) * (b[0] - a[0])) / max(c[0] - a[0], 1e-9)
               for a, b, c in zip(pts, pts[1:], pts[2:])]
        pts.pop(1 + int(np.argmin(off)))
    return [[round(x, 5), round(z, 5)] for x, z in pts]


def track(name: str, points, key: str = "", parts=(), block: bool = False) -> dict | None:
    """A track of a spec from its points (m, 3) in machine coordinates; None when it has no length."""
    p = np.asarray(points, float).reshape(-1, 3)
    shape = underside(p[:, [0, 2]], block) if len(p) else []
    if len(shape) < 2:
        return None
    lo, hi = float(p[:, 1].min()), float(p[:, 1].max())
    return {"name": name, "key": key, "parts": list(parts), "y": round((lo + hi) / 2, 5),
            "half": round(max((hi - lo) / 2, 0.005), 5), "shape": shape}


def box_of(s: dict) -> tuple:
    """(lowest, highest x; lowest, highest y) of a set's tracks where they lie on the ground."""
    xs, ys = [], []
    for t in s["tracks"]:
        low = min(z for _x, z in t["shape"])
        xs += [x for x, z in t["shape"] if z < low + 1e-3]
        ys += [t["y"] - t["half"], t["y"] + t["half"]]
    return min(xs), max(xs), min(ys), max(ys)


def middle(s: dict) -> tuple:
    a, b, c, d = box_of(s)
    return (a + b) / 2, (c + d) / 2


# ---------------------------------------------------------------------------------------------------------------------
# which tracks make a set
# ---------------------------------------------------------------------------------------------------------------------

def _gap(a, b) -> float:
    dx = max(a[0] - b[1], b[0] - a[1], 0.0)
    dy = max(a[2] - b[3], b[2] - a[3], 0.0)
    return math.hypot(dx, dy)


def by_place(boxes: list) -> list:
    """Groups of indices: tracks that lie near each other against the next ones. ``boxes`` = (x0, x1, y0, y1)."""
    n = len(boxes)
    if n < 3:
        return [[i] for i in range(n)]
    left, edges = set(range(1, n)), []
    seen = {0}
    while left:                                         # the shortest tree over all of them
        d, i, j = min((_gap(boxes[i], boxes[j]), i, j) for i in seen for j in left)
        edges.append((d, i, j))
        seen.add(j)
        left.discard(j)
    size = max(max(b[1] - b[0], b[3] - b[2]) for b in boxes)
    ds = sorted(d for d, _i, _j in edges)
    cut, best = None, 1.5
    for a, b in zip(ds, ds[1:]):
        ratio = (b + 0.02 * size) / (a + 0.02 * size)
        if ratio > best:
            cut, best = (a + b) / 2, ratio
    if cut is None:
        return [[i] for i in range(n)]
    group = list(range(n))
    for d, i, j in edges:
        if d <= cut:
            a, b = group[i], group[j]
            group = [a if g == b else g for g in group]
    return [[i for i in range(n) if group[i] == g] for g in dict.fromkeys(group)]


def group(ups: list, held: list, boxes: list) -> list:
    """[(sub-assembly or "", [track indices])]. ``ups``: per track the sub-assemblies above it, the nearest first, all
    below the machine; ``held`` those above the frame part. The highest one that does not hold the frame too is the set;
    tracks lying loose are put together by where they lie."""
    out: dict = {}
    loose = []
    for i, up in enumerate(ups):
        own = [u for u in up if u not in held]
        if own:
            out.setdefault(own[-1], []).append(i)
        else:
            loose.append(i)
    if len(out) == 1 and not loose:                     # one sub-assembly holds them all: look inside it
        only = next(iter(out))
        inner: dict = {}
        for i in out[only]:
            own = [u for u in ups[i] if u not in held]
            own = own[:own.index(only)]
            inner.setdefault(own[-1] if own else "", []).append(i)
        if len(inner) > 1 and "" not in inner:
            return list(inner.items())
        return [("", [out[only][k] for k in g]) for g in by_place([boxes[i] for i in out[only]])]
    return list(out.items()) + [("", [loose[k] for k in g]) for g in by_place([boxes[i] for i in loose])]


def place_words(spots: list) -> list:
    """Names from where the sets are: "Front left", "Rear", "Middle right" … (``spots`` = (x, y))."""
    if not spots:
        return []

    def rows(v, near):
        order = sorted(range(len(v)), key=lambda i: v[i])
        out, k = [0] * len(v), 0
        for a, b in zip(order, order[1:]):
            k += v[b] - v[a] > near
            out[b] = k
        return out, k + 1
    span = max(np.ptp([p[0] for p in spots]), np.ptp([p[1] for p in spots]), 1e-6)
    rx, nx = rows([p[0] for p in spots], 0.12 * span)
    ry, ny = rows([p[1] for p in spots], 0.12 * span)
    along = {1: [""], 2: ["Rear", "Front"], 3: ["Rear", "Middle", "Front"]}.get(
        nx, [f"Row {nx - i}" for i in range(nx)])
    across = {1: [""], 2: ["right", "left"], 3: ["right", "middle", "left"]}.get(ny, [f"line {ny - i}" for i in range(ny)])
    out: list = []
    for a, b in zip(rx, ry):
        w = f"{along[a]} {across[b]}".strip() or "Set"
        w = w[0].upper() + w[1:]
        n, name = 2, w
        while name in out:
            name, n = f"{w} {n}", n + 1
        out.append(name)
    return out


def tens_of(s: dict) -> dict:
    """A set's tensioner with every field, also when it has none (``on`` False)."""
    return {"on": False, "stroke": TENS_STROKE, "push": TENS_PUSH, **{k: [] for k in TENS_PARTS}, **(s.get("tens") or {})}


def has_tens(s: dict) -> bool:
    t = s.get("tens") or {}
    return bool(t.get("on")) and float(t.get("stroke", TENS_STROKE)) > 0.0


def tidy(spec: dict) -> dict:
    """The sets front to back, left to right, with names from their places where none was typed."""
    ss = spec["sets"]
    mids = [middle(s) for s in ss]
    order = sorted(range(len(ss)), key=lambda i: (-round(mids[i][0], 1), -mids[i][1]))
    spec["sets"] = [ss[i] for i in order]
    names = place_words([middle(s) for s in spec["sets"]])
    for s, n in zip(spec["sets"], names):
        if not s.get("typed"):
            s["name"] = n
    taken: list = []
    for s in spec["sets"]:
        base, n = s["name"], 2
        while s["name"] in taken:
            s["name"], n = f"{base} {n}", n + 1
        taken.append(s["name"])
    return spec


def is_fast(spec: dict) -> bool:
    """Two tracks in all and no pin between them and the frame: both are fast in it."""
    ss = spec["sets"]
    return bool(ss) and sum(len(s["tracks"]) for s in ss) == 2 and all(s.get("from") == "middle" for s in ss)


def carry(new: dict, old: dict) -> dict:
    """A spec worked out anew keeps what was typed for the sets that have the same tracks."""
    was = {frozenset(s["parts"]): s for s in old.get("sets", [])}
    for k in ("mode", "stroke"):
        if k in old:
            new[k] = old[k]
    for s in new["sets"]:
        o = was.get(frozenset(s["parts"]))
        if o is not None:
            for k in ("name", "typed", "tilt", "side", "tens"):
                if k in o and (o.get("typed") or k not in ("name", "typed")):
                    s[k] = o[k]
            if o.get("from") == "clicked":
                s["pivot"], s["from"] = list(o["pivot"]), "clicked"
    return new


# ---------------------------------------------------------------------------------------------------------------------
# is it right
# ---------------------------------------------------------------------------------------------------------------------

def all_parts(spec: dict) -> set:
    return {k for s in spec.get("sets", []) for k in s.get("parts", [])}


def _num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _good_tens(t) -> bool:
    return t is None or (isinstance(t, dict) and _num(t.get("stroke", 0.0)) and _num(t.get("push", 0.0))
                         and all(isinstance(t.get(k, []), list) for k in TENS_PARTS))


def problems(spec: dict) -> list:
    """What no set-up can be made from (a damaged or half text), in words."""
    out = []
    if not isinstance(spec, dict) or not isinstance(spec.get("sets"), list):
        return ["This machine's set-up cannot be read: start it again"]
    if spec.get("format", FORMAT) > FORMAT:
        return ["This set-up was made with a newer version of the app"]
    f = spec.get("frame")
    if f is not None and not (isinstance(f, list) and len(f) == 16 and all(_num(v) for v in f)):
        out.append("The machine's own axes cannot be read: press Find the sets again")
    for s in spec["sets"]:
        name = s.get("name", "A set") if isinstance(s, dict) else "A set"
        good = isinstance(s, dict) and isinstance(s.get("parts"), list) and isinstance(s.get("tracks"), list) \
            and isinstance(s.get("pivot"), list) and len(s["pivot"]) == 3 and all(_num(v) for v in s["pivot"]) \
            and _num(s.get("tilt", TILT)) and _num(s.get("side", SIDE)) and _good_tens(s.get("tens"))
        good = good and all(isinstance(t, dict) and _num(t.get("y")) and _num(t.get("half")) and t["half"] > 0
                            and isinstance(t.get("shape"), list) and len(t["shape"]) > 1
                            and all(isinstance(q, list) and len(q) == 2 and all(_num(v) for v in q) for q in t["shape"])
                            for t in s["tracks"])
        if not good:
            out.append(f"'{name}' cannot be read: press Find the sets again")
    return out


def check(spec: dict) -> list:
    """The Check page: ``Note`` in words; ``bad`` = it cannot be set up so."""
    out = []
    ss = spec["sets"]
    fast = spec.get("mode") == FIXED
    if len(ss) < (1 if fast else 2):
        out.append(Note("A machine stands on two sets or more: click the parts of a set and press Add clicked as a set", True))
    seen: dict = {}
    for i, s in enumerate(ss):
        if not s["tracks"]:
            out.append(Note(f"'{s['name']}' has no track", True, i))
            continue
        if not s["parts"]:
            out.append(Note(f"'{s['name']}' has no parts in the model any more", True, i))
        twice = sorted({seen[k] for k in s["parts"] if k in seen})
        if twice:
            out.append(Note(f"'{s['name']}' and '{twice[0]}' have the same parts: remove one of them", True, i))
        seen.update({k: s["name"] for k in s["parts"]})
        if spec.get("held") and spec["held"] in s["parts"]:
            out.append(Note(f"The frame part belongs to '{s['name']}' too: click another part of the frame", True, i))
        if fast:
            continue
        a, b, c, d = box_of(s)
        length, x, y = max(b - a, 1e-3), s["pivot"][0], s["pivot"][1]
        off = x - (a + b) / 2
        if abs(off) > FAR * length:
            out.append(Note(f"The pivot of '{s['name']}' is {ut.m(abs(off), 2)} {'before' if off > 0 else 'behind'} the middle "
                            f"of its tracks: its {'back' if off > 0 else 'front'} end comes up easily", False, i))
        if not c - 0.2 * (d - c) - 0.05 <= y <= d + 0.2 * (d - c) + 0.05:
            out.append(Note(f"The pivot of '{s['name']}' lies beside its tracks, not between them", False, i))
        if s["pivot"][2] < 0.0:
            out.append(Note(f"The pivot of '{s['name']}' lies under the ground", True, i))
        if s.get("tilt", TILT) <= 0.0 and s.get("side", SIDE) <= 0.0:
            out.append(Note(f"'{s['name']}' cannot tilt at all (0° both ways): it stays level with the frame", False, i))
        low = min(z for t in s["tracks"] for _x, z in t["shape"])
        if low > 0.02:
            out.append(Note(f"The tracks of '{s['name']}' are {ut.mm(low)} higher than the lowest ones as drawn: the set "
                            "comes down to the ground", False, i))
    if fast and not any(n.bad for n in out):
        low = [min(z for _x, z in t["shape"]) for s in ss for t in s["tracks"]]
        if max(low) > 0.02:
            out.append(Note(f"One track is {ut.mm(max(low))} higher than the lowest one as drawn: without pivots it stays so", False))
    return out


def machine(spec: dict) -> T.Machine:
    """What ``core.track_ride`` rides with."""
    sets, fast = [], spec.get("mode") == FIXED
    for s in spec["sets"]:
        tilt = 0.0 if fast else float(s.get("tilt", TILT))
        sets.append(T.Set(tuple(float(v) for v in s["pivot"]),
                          [T.Track(float(t["y"]), float(t["half"]), [tuple(q) for q in t["shape"]], t.get("name", ""))
                           for t in s["tracks"]], tilt, tilt, 0.0 if fast else float(s.get("side", SIDE)), s.get("name", "")))
    if fast:
        return T.Machine(sets, False, 0.0, True)
    level = spec.get("mode") == LEVEL
    return T.Machine(sets, level, max(float(spec.get("stroke", STROKE[LEVEL if level else PLANE])), 0.0))


def gauge(spec: dict) -> float:
    """Metres between the outermost tracks' middles: what a tracked machine turns by."""
    ys = [t["y"] for s in spec["sets"] for t in s["tracks"]]
    return max(max(ys) - min(ys), 0.3) if ys else 1.0


def footprint(spec: dict) -> tuple:
    """Half the length and half the width of all tracks together (they lie round the machine's origin)."""
    b = np.array([box_of(s) for s in spec["sets"]])
    return float(np.ptp(b[:, :2])) / 2, float(np.ptp(b[:, 2:])) / 2


# ---------------------------------------------------------------------------------------------------------------------
# what is said after a Build
# ---------------------------------------------------------------------------------------------------------------------

def _when(f0: int, f1: int, first: int, fps: float) -> str:
    a, b = first + f0, first + f1
    return f"at frame {a} ({f0 / fps:.1f} s)" if a == b else f"from frame {a} to {b} ({f0 / fps:.1f} – {f1 / fps:.1f} s)"


def words(spec: dict, ride: T.Ride, first: int = 1, fps: float = 25.0) -> list:
    """What came to its end, one line per set and kind: the first stretch, how many more and the last frame."""
    seen: dict = {}
    for what, i, f0, f1, most in ride.ends:
        if what == "hangs" and spec.get("mode") == FIXED:           # (what a machine without pivots does on a stone)
            continue
        seen.setdefault((i, what), []).append((f0, f1, most))
    out = []
    level = spec.get("mode") == LEVEL
    for (i, what), rows in sorted(seen.items()):
        s, at = spec["sets"][i], _when(rows[0][0], rows[0][1], first, fps)
        if len(rows) > 1:
            at += f" and {plural(len(rows) - 1, 'more time')}, the last until frame {first + rows[-1][1]}"
        most = max(r[2] for r in rows)
        if what == "tilt":
            out.append(f"'{s['name']}' is at the end of its tilt ({ut.angle(math.degrees(s.get('tilt', TILT)))}) {at}")
        elif what == "side":
            out.append(f"'{s['name']}' is at the end of its side tilt ({ut.angle(math.degrees(s.get('side', SIDE)))}) {at}")
        elif what == "air":
            out.append(f"'{s['name']}' hangs in the air {at}" + (f": the ground is up to {ut.mm(most)} below it" if most < 2.0
                                                                 else ": there is no ground under it in reach"))
        elif what == "hangs":
            out.append(f"A track of '{s['name']}' hangs up to {ut.mm(most)} over the ground {at}: the set cannot tilt so far")
        else:
            out.append(f"'{s['name']}' is at the end of its {'stroke' if level else 'play at the pivot'} ({ut.mm(most)}) {at}")
    return out


def left_over(spec: dict, ride: T.Ride) -> str:
    """"Front left 12 mm, …": how far each set moves at its pivot, because the pivots do not lie in one plane."""
    most = np.abs(ride.slide).max(0)
    if spec.get("mode") == FIXED:
        return "No pivots: the machine lies as its two tracks lie"
    if not len(most):
        return ""
    if most.max() < 0.0005:
        return "Every pivot stays where it is on the frame"
    return ("Cylinder strokes: " if spec.get("mode") == LEVEL else "The sets move at their pivots: ") + \
        ", ".join(f"{s['name']} {ut.mm(m)}" for s, m in zip(spec["sets"], most))


def mapped(spec: dict, to) -> dict:
    """A copy with every part id through ``to`` (None = gone: it leaves its list)."""
    out = copy.deepcopy(spec)
    for s in out.get("sets", []):
        for lst in [s["parts"], *(t["parts"] for t in s["tracks"]), *((s.get("tens") or {}).get(k, []) for k in TENS_PARTS)]:
            lst[:] = [n for n in (to(k) for k in lst) if n]
    if out.get("held"):
        out["held"] = to(out["held"]) or ""
    return out


def count_words(spec: dict) -> str:
    n = sum(len(s["tracks"]) for s in spec["sets"])
    return f"{plural(len(spec['sets']), 'set')} with {plural(n, 'track')}" if spec["sets"] else "no sets yet"
