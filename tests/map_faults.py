"""Task 0863a: what must hold for every place made from a map, whatever the map – one list of faults in words (empty =
fine). Used by the six invented places and by the nasty files."""

from __future__ import annotations

import numpy as np

from fresing_render.core import real_shapes as P
from fresing_render.core import roads as R
from fresing_render.core import scatter as S
from fresing_render.core import terrain as T
from fresing_render.core import water as W
from fresing_render.core import workshop as WS
from fresing_render.core import workshop_site as WSS


def roads_of(pl) -> list:
    return R.roads(pl.terrain)


def crossing_pairs(roads) -> list:
    """[(road, road, place)] where two centre lines cross although neither joins the other there."""
    out = []
    boxes = [r.bounds() for r in roads]
    for i, a in enumerate(roads):
        for j in range(i + 1, len(roads)):
            b, x, y = roads[j], boxes[i], boxes[j]
            if x[2] < y[0] or y[2] < x[0] or x[3] < y[1] or y[3] < x[1]:
                continue
            p, q = a.line().xy, b.line().xy
            ii, _jj, t, _u = P.crossings(p[:-1], p[1:], q[:-1], q[1:])
            for k in range(len(ii)):
                at = p[ii[k]] + t[k] * (p[ii[k] + 1] - p[ii[k]])
                ends = [min(float(np.abs(np.array(r.points[e]) - at).max()) for e in (0, -1)) for r in (a, b)]
                near = max(ends) < 0.1                     # one carries on in the other: they share an end
                for m in set(filter(None, a.joins)) & set(filter(None, b.joins)):
                    main = next(r for r in roads if r.id == m)
                    _s, o, _a, _n = main.locate(at[:1], at[1:], far=1e9)
                    near |= abs(float(o[0])) < main.outer + 0.5      # two side roads side by side in one mouth
                for r, main in ((a, b), (b, a)):
                    for e in (0, 1):
                        if r.joins[e] == main.id and np.abs(np.array(r.points[-e]) - at).max() < main.width + 2:
                            near = True
                if not near:
                    out.append((a.id, b.id, tuple(at.round(1).tolist())))
    return out


def faults(pl, store: bool = True) -> list:
    out = []
    t = pl.terrain
    if not (np.isfinite(t.h).all() and np.isfinite(t.shares).all()):
        return ["the ground holds no numbers in places"]
    if abs(float(t.shares.sum(0).max()) - 1) > 1e-3 or abs(float(t.shares.sum(0).min()) - 1) > 1e-3:
        out.append("the paint does not add up to one")
    ids = [s.id for s in t.stamps]
    if len(ids) != len(set(ids)):
        out.append("two stamps with one name")
    x0, y0, x1, y1 = t.rect
    roads = roads_of(pl)
    by = {r.id: r for r in roads}
    for r in roads:
        q = r.line().xy
        if q[:, 0].min() < x0 - 1e-6 or q[:, 0].max() > x1 + 1e-6 or q[:, 1].min() < y0 - 1e-6 or q[:, 1].max() > y1 + 1e-6:
            out.append(f"road {r.id} leaves the ground")
        for e in (0, 1):
            if r.joins[e]:
                m = by.get(r.joins[e])
                if m is None:
                    out.append(f"road {r.id} joins '{r.joins[e]}', which is not there")
                    continue
                p = r.points[0] if e == 0 else r.points[-1]
                _s, o, a, _n = m.locate(np.array([p[0]]), np.array([p[1]]), far=1e9)
                if abs(abs(float(o[0])) - m.half) > 0.3 or a[0] > 1e-6:
                    out.append(f"road {r.id} does not end at the edge of {m.id}")
        if not pl.facts_of(r.id):
            out.append(f"road {r.id}: not said where its width comes from")
    out += [f"streets {a} and {b} cross at {c} and are not joined" for a, b, c in crossing_pairs(roads)]
    for b in W.sync(t).bodies:
        want = pl.water_areas.get(b.id)
        if want is None:
            continue
        got = float(b.wet.sum()) * t.step ** 2
        if not 0.6 * want - 40 <= got <= 1.4 * want + 40:
            out.append(f"water {b.id}: {got:.0f} m² wet, the map has {want:.0f} m²")
    ws = pl.workshop
    if len(ws.rooms) < 400:
        out += [f"buildings: {p.text}" for p in WS.check(ws) if p.stops][:5]
        have = {s.id: s.to_data() for s in t.stamps if s.KIND == "building"}
        want = {k: s.to_data() for k, s in WSS.site_stamps(ws, t.step).items()}
        if have != want:
            out.append(f"the building pads are not the Workshop tab's own ({len(have)} and {len(want)})")
    rooms = [np.array([ws.nodes[n] for n in r.nodes]) for r in ws.rooms]
    if len(rooms) > 1:
        ob = [r.name.split(" – ")[0] for r in ws.rooms]
        lo, hi = np.array([r.min(0) for r in rooms]), np.array([r.max(0) for r in rooms])
        for i, j in P.close_pairs(lo, hi, 30.0).tolist():
            if not set(ws.rooms[i].nodes) & set(ws.rooms[j].nodes) and not P.apart(rooms[i], rooms[j]):
                out.append(f"buildings {ob[i]} and {ob[j]} stand in each other")
    for f in pl.facts:
        if f.source not in ("map", "lanes", "floors", "guess", "heights") or not f.words:
            out.append(f"a number without a source: {f}")
    if store:
        d = pl.to_data()
        t2 = T.from_store(d["terrain"])
        W.sync(t2)
        if not np.array_equal(t2.h, t.h) or [s.to_data() for s in t2.stamps] != [s.to_data() for s in t.stamps]:
            out.append("the terrain does not come back from its text as it was")
        if WS.to_data(WS.from_data(d["workshop"])) != d["workshop"]:
            out.append("the buildings do not come back from their text as they were")
        sc = S.Scatter.from_data(d["scatter"])
        sc.update(t2, None)
        if {ly.id: sc.count(ly.id) for ly in sc.layers} != {ly.id: pl.scatter.count(ly.id) for ly in pl.scatter.layers}:
            out.append("the plants do not come back as they were")
    return out
