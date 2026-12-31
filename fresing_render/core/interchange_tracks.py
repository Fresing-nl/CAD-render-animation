"""Railway tracks under an interchange's bridges (task 0629f, from the reading 1011d): its piers keep clear of the tracks that are there, and
the height that stays free is measured from the rails' real tops to the lowest concrete above them. No Blender, nothing saved.

* ``piers(t, iv)``: where its piers stand with the terrain's tracks (else None: as the layout has them).
* ``problems(t, iv)``: [(track, metre, x, y, m free, words)] – what a track and its bridges cannot both have, in plain words."""

from __future__ import annotations

import copy

import numpy as np

from . import interchange_rules as Q
from . import rail_ways as W
from . import road_decks as D

HIGH = 5.5                       # m: a track this far over a road is a bridge of its own
SPARE = 0.05


def _beds(t, iv) -> list:
    st = t.stamp("rails") if t is not None else None
    return W._beds(st, iv.layout().box) if st is not None else []


def _room(bed) -> float:
    return max(Q.TRACK_ROOM, bed.sec.half)


def piers(t, iv):
    """({strip: its piers}, {(strip, deck): its longest span}), or None without a track near."""
    beds = _beds(t, iv)
    if not beds:
        return None
    key = (W.near_key(t.stamp("rails"), iv.layout().box), iv.key())
    had = getattr(iv, "_piers", None)
    if had is None or had[0] != key:
        lay = iv.layout()

        def ok(P, z, r):
            """May a column of radius ``r`` stand at P under a road at ``z`` over the plane?"""
            out, top = np.ones(len(P), bool), iv.plane(P[:, 0], P[:, 1]) + z - 1.0
            for b in beds:
                m, o, past = b.track.line.locate(P[:, 0], P[:, 1], far=_room(b) + r + 1.0)
                on = np.isfinite(o)
                gap = np.hypot(np.maximum(np.abs(np.where(on, o, 1e3)) - _room(b), 0.0), np.where(on, past, 1e3))
                out &= ~(on & (gap < r) & (b.level(np.where(on, m, 0.0))[0] < top))
            return out
        iv._piers = had = key, lay.stand(ok)
    return had[1]


def with_piers(t, iv, strips) -> list:
    """The strips as they are drawn: with the piers that keep clear of the tracks."""
    got = piers(t, iv)
    if got is None:
        return strips
    out = []
    for s in strips:
        s = copy.copy(s)
        s.piers = got[0].get(s.name, s.piers)
        out.append(s)
    return out


def under(t, iv) -> list:
    """For every track under one of its bridges the place with the least room: [(bed, strip, metre, x, y, the rail's top there, the
    lowest concrete over it)]."""
    lay, out = iv.layout(), []
    strips = [s for s in with_piers(t, iv, lay.mains + lay.slips) if s.decks]
    for b in _beds(t, iv):
        n = max(2, int(b.track.length) + 1)
        m = np.linspace(0.0, b.track.length, n)
        x0, y0, x1, y1 = lay.box
        p = b.track.line.at(m)[0]
        m = m[(p[:, 0] > x0) & (p[:, 0] < x1) & (p[:, 1] > y0) & (p[:, 1] < y1)]
        if not len(m):
            continue
        p, d, _k = b.track.line.at(m)
        z = b.level(m)[0] + 0.5 * np.abs(b.track.cant(m)) * 0.001
        side = np.array([0.0, 0.5 * b.track.apart, -0.5 * b.track.apart, Q.TRAIN, -Q.TRAIN])
        X = (p[:, None] + side[None, :, None] * np.column_stack([-d[:, 1], d[:, 0]])[:, None]).reshape(-1, 2)
        k = np.repeat(np.arange(len(m)), len(side))
        for s in strips:
            low = np.full(len(X), np.inf)
            i, sc, o, a = s.locate(X[:, 0], X[:, 1], s.wide + D.BEAM + 1.0)
            on = s.on_deck(sc) & (a <= 0.0) & (np.abs(o) < s.edge(sc, o) + D.BEAM)
            i, sc = i[on], sc[on]
            if not len(i):
                continue
            road = iv.plane(X[i, 0], X[i, 1]) + s.of("h", sc)
            np.minimum.at(low, i, road - s.depth)
            for at, C, _foot, way in s.piers or ():          # (the beam on a pier's columns hangs under the deck)
                e = np.asarray(way, float)
                one = len(C) == 1
                A, B = C[0] - e * (1.9 if one else 0.8), C[-1] + e * (1.9 if one else 0.8)
                L = float((B - A) @ e)
                u = (X[i] - A) @ e
                v = np.abs((X[i] - A) @ np.array([-e[1], e[0]]))
                hit = (u > 0) & (u < L) & (v < (0.9 if one else 0.6))
                if hit.any():
                    top = float(min(iv.plane(*c) for c in C)) + float(s.of("h", at)) - s.depth
                    low[i[hit]] = np.minimum(low[i[hit]], top - 0.8)
            free = low - z[k]
            free[free < -s.depth - HIGH] = np.inf            # (a track on a bridge of its own over this road)
            j = int(np.argmin(free))
            if np.isfinite(free[j]):
                out.append((b, s, float(m[k[j]]), float(X[j, 0]), float(X[j, 1]), float(z[k[j]]), float(low[j])))
    return out


def _ends(t, iv, beds) -> list:
    """The tracks that run through the wall or the bank at the end of one of its bridges: [(bed, strip, metre, x, y)]."""
    out = []
    lay = iv.layout()
    for s in lay.mains + lay.slips:
        for a, b, *on in s.decks:
            for at, way, there in ((a, -1.0, on[0]), (b, 1.0, on[1])):
                if not there:
                    continue
                o = np.linspace(-float(s.of("right", at)), float(s.of("left", at)), 9)
                P = np.vstack([s.place(np.full(9, at + way * v), o) for v in (-0.9, 0.3, 1.4)])
                under_ = iv.plane(P[:, 0], P[:, 1]) + float(s.of("h", at)) - s.depth
                for bed in beds:
                    m, q, past = bed.track.line.locate(P[:, 0], P[:, 1], far=Q.TRAIN + 1.0)
                    hit = np.isfinite(q) & (np.abs(q) < Q.TRAIN) & (past <= 0.0)
                    hit &= bed.level(np.where(hit, m, 0.0))[0] < under_
                    if hit.any():
                        i = int(np.argmax(hit))
                        out.append((bed, s, float(m[i]), float(P[i, 0]), float(P[i, 1])))
    return out


def problems(t, iv) -> list:
    """[(track's id, metre, x, y, m free, m needed, words)], the worst place of every track under every bridge."""
    beds = _beds(t, iv)
    if not beds:
        return []
    net, out = t.stamp("rails").worked(), []
    need = Q.clear(iv.country, "rail")
    worst: dict = {}
    for b, s, m, x, y, z, low in under(t, iv):
        if low - z < worst.get(b.id, (np.inf,))[0]:
            worst[b.id] = low - z, s, m, x, y
    for i, (free, s, m, x, y) in worst.items():
        if free >= need - SPARE:
            continue
        what = f"'{net.name(i)}' under the bridge of '{s.name}' of '{iv.id}'"
        if free < 0.5:
            words = f"There is no room for {what}: its rails lie as high as the bridge – lower the track there, or move one of them away"
        else:
            words = (f"Only {free:.1f} m is free from the rails of {what} to the concrete: {need:.1f} m is needed for a train's overhead line – "
                     + ("lower the track there, or make Bridge height larger" if iv.below == "rail" else
                        "set Room for to A railway below, or lower the track there"))
        out.append((i, m, x, y, free, need, words))
    for b, s, m, x, y in _ends(t, iv, beds):
        out.append((b.id, m, x, y, 0.0, Q.TRAIN, f"'{net.name(b.id)}' runs into the end of the bridge of '{s.name}' of '{iv.id}' – move the "
                    "track, or the interchange"))
    lay, got = iv.layout(), piers(t, iv)
    for (name, a), long in got[1].items():
        s = next(q for q in lay.mains + lay.slips if q.name == name)
        most = max(Q.span_of(s.depth), 32.0)
        if long <= max(most, lay.spans.get((name, a), 0.0)) + 1.0:
            continue
        d = next(d for d in s.decks if round(d[0]) == a)
        q = np.array([d[0], *(p[0] for p in got[0][name] if d[0] < p[0] < d[1]), d[1]])
        k = int(np.argmax(np.diff(q)))
        P = s.place(np.linspace(q[k], q[k + 1], 41), 0.0)
        near = min(beds, key=lambda b: float(np.nanmin(np.abs(b.track.line.locate(P[:, 0], P[:, 1])[1]))))
        m, _o, _p = near.track.line.locate(P[20:21, 0], P[20:21, 1])
        out.append((near.id, float(m[0]), float(P[20, 0]), float(P[20, 1]), long, most,
                    f"No pier finds room between the tracks: the bridge of '{name}' of '{iv.id}' would have to reach {long:.0f} m over "
                    f"'{net.name(near.id)}', {most:.0f} m is the most for its depth – move the track, or the interchange"))
    return out
