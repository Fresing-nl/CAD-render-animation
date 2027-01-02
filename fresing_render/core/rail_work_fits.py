"""The bridge or the tunnel's mouth that fits a place (task 0904i): worked out from what the track crosses, how high and how long. No Blender.

``bridge(w, tid, a, b, things, ground)`` -> ``Fit(kind, settings, why)``. Which kinds stand where, and how often one is seen beside the other, are the shares of the reading
(``tasks/1024/g/REF.md``: estimates, marked so there). The same place gives the same answer; a kind that cannot carry the span is never proposed. An opening
bridge is not proposed either: whether ships pass is the user's to say."""

from __future__ import annotations

from typing import NamedTuple

import numpy as np

from . import rail_net as N
from . import rail_work_kinds as WK
from . import rail_works as RW

FITS = "fits"
LOW = 1.55                  # m between the rails' tops and the air a road needs, below which only a low floor passes
LONG = 34.0                 # m of water from which one long opening goes over it
DEEP = 13.0                 # m of valley from which it is a high bridge
OVERSEAS = ("US",)
SHARE = {
    "low street": (("half_through", 65), ("beams", 25), ("truss", 10)),
    "wide water": (("warren", 30), ("truss", 20), ("bow", 10), ("steel_arch", 15), ("concrete_arch", 15), ("stayed", 10)),
    "deep valley": (("viaduct", 40), ("concrete_arch", 25), ("concrete", 25), ("trestle", 10)),
    "new": (("beams", 55), ("concrete", 30), ("girder", 10), ("half_through", 5)),
    "old": (("brick_arch", 35), ("stone_arch", 30), ("girder", 25), ("half_through", 10)),
    "old overseas": (("girder", 60), ("trestle", 25), ("truss", 15)),
}
MOUTHS = {
    "fast": (("hood", 65), ("wings", 25), ("cover", 10)),
    "town": (("cover", 55), ("ramp", 35), ("brick", 10)),
    "old": (("stone", 45), ("brick", 30), ("wings", 15), ("rock", 10)),
    "new": (("wings", 65), ("cover", 20), ("rock", 15)),
}


class Fit(NamedTuple):
    kind: str
    settings: dict
    why: str


def pick(rows, seed) -> list:
    """The names of ``rows`` ((name, share), …) in a drawn order: the first is taken unless it cannot stand there."""
    r = np.random.default_rng(seed)
    left, out = list(rows), []
    while left:
        p = np.array([v for _n, v in left], float)
        out.append(left.pop(int(r.choice(len(left), p=p / p.sum())))[0])
    return out


def _seed(w, tid, m) -> list:
    p = w.tracks[tid].line.at(np.array([np.mod(m, w.tracks[tid].length)]))[0][0]
    return [904, int(round(float(p[0]) / 5.0)) & 0xFFFF, int(round(float(p[1]) / 5.0)) & 0xFFFF]


def _old(w, tid, seed) -> bool:
    """Whether the line has old works: as the others of the net, else by the line's use and a draw."""
    for k in w.net.works:
        if k.kind in WK.BRIDGES:
            y = WK.KINDS[k.kind].years
            if y[1] < 1960:
                return True
            if y[0] >= 1930:
                return False
    if w.tracks[tid].use.id in ("high_speed", "metro", "tram", "port"):
        return False
    return np.random.default_rng([*seed, 1]).random() < 0.45


def bridge(w: N.Worked, tid: str, a: float, b: float, things_of, ground=None, step: float = 0.5) -> Fit:
    """The kind for the stretch ``a`` … ``b`` of a track. ``things_of(site)`` -> what lies under it (``rail_works.Under``)."""
    s = RW.Site(w, N.Work("?", "concrete", tid, a, b), step)
    things = list(things_of(s))
    rows = RW.crossed(s, things)
    seed = _seed(w, tid, 0.5 * (a + b))
    from .rail_country import ROWS
    country = w.tracks[tid].track.style or w.net.country
    overseas = country in OVERSEAS
    P = s.at(s.u)[0]
    deep = float((P[:, 2] - np.asarray(ground(P[:, 0], P[:, 1]), float)).max()) if ground is not None else 0.0
    dry = [r for r in rows if r[3] in ("road", "track")]
    wet = max((r[1] - r[0] for r in rows if r[3] == "water"), default=0.0)
    room = min((float(s.height(0.5 * (r[0] + r[1]))) - r[2] - r[4] for r in dry), default=9.0)
    if dry and room < LOW:
        group, why = "low street", f"little height over the {dry[0][3]}"
    elif not dry and 0.0 < wet < 3.5 and deep < 6.0:
        c = 0.5 * sum(next((r[0], r[1]) for r in rows if r[3] == "water"))
        half = 0.5 * min(max(wet + 1.2, 2.6), 6.0)
        return Fit("culvert", {"a": a + c - half, "b": a + c + half}, "a brook under the dam")
    elif wet >= LONG:
        group, why = "wide water", f"{wet:.0f} m of water in one go"
    elif deep >= DEEP and b - a >= 70.0:
        group, why = "deep valley", f"a valley {deep:.0f} m deep"
    else:
        old = _old(w, tid, seed)
        group = ("old overseas" if overseas else "old") if old else "new"
        what = f"a {dry[0][3]} below" if dry else "water below" if wet else "a dip below" if deep > 1.5 else "flat ground"
        why = "an old line" if old else what
    choices = pick(SHARE[group], seed)
    if country in ROWS and group in ("old", "old overseas", "new") and 45 <= b-a <= 110 and w.tracks[tid].use.id != "high_speed":
        choices.insert(0, ROWS[country].bridge)
    for kind in (*choices, "beams", "concrete"):
        if kind == "trestle" and not overseas:
            continue
        k = WK.KINDS[kind]
        if b - a < k.least or kind == "concrete_arch" and deep < 0.16 * (b - a):          # (an arch needs a valley under it)
            continue
        for more in _spans(k, wet if group == "wide water" else 0.0, b - a):
            t = RW.Site(w, N.Work("?", kind, tid, a, b, **more), step)
            if not RW.cannot(t, RW.crossed(t, things)):
                return Fit(kind, more, why)
    return Fit("concrete", {}, why)


def _spans(k, wet: float, long: float) -> list:
    """The distances between piers to try: the usual one, or one that clears the water; wider ones for arches."""
    lo, hi = k.span_range
    if not hi:
        return [{}]
    if wet:
        want = long if long <= hi else wet + 6.0
        return [{"span": round(float(min(max(want, lo), hi)), 1)}, {}]
    if hasattr(WK.BRIDGE[k.id], "soffit"):
        return [{}, *({"span": float(v)} for v in (k.span + 2.0, k.span + 5.0, hi) if lo <= v <= hi)]
    return [{}]


def mouth(w: N.Worked, tid: str, m: float) -> tuple:
    """(what a tunnel begins with, the look of its walls) for a line like this one."""
    seed = _seed(w, tid, m)
    use = w.tracks[tid].use.id
    group = "fast" if use == "high_speed" else "town" if use in ("metro", "tram") else "old" if _old(w, tid, seed) else "new"
    got = pick(MOUTHS[group], seed)[0]
    return got, {"stone": "stone", "brick": "brick"}.get(got, "concrete")
