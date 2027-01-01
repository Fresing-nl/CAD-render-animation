"""Task 0820c: a change of one building among many, worked out on the buildings round it only (``core/workshop_far.py``),
against the long way – every part of the whole site, face for face, and every problem."""

SECS = 75      # until a run has recorded it (task 1022)

import copy
import random

import numpy as np
import pytest
import workshop_0820_cases as C

from fresing_render.core import workshop as W
from fresing_render.core import workshop_far as F
from fresing_render.core import workshop_site as S


def gather(halls, spots) -> W.Workshop:
    """The halls beside each other in one workshop, their names made different."""
    out = {"nodes": {}, "walls": [], "rooms": [], "openings": []}
    for i, (ws, (x, y)) in enumerate(zip(halls, spots)):
        d = W.to_data(ws)
        n = {k: f"b{i}{k}" for k in d["nodes"]}
        out["nodes"].update({n[k]: (p[0] + x, p[1] + y) for k, p in d["nodes"].items()})
        out["walls"] += [{**w, "id": f"b{i}{w['id']}", "a": n[w["a"]], "b": n[w["b"]]} for w in d["walls"]]
        out["rooms"] += [{**r, "id": f"b{i}{r['id']}", "nodes": [n[k] for k in r["nodes"]]} for r in d["rooms"]]
        out["openings"] += [{**o, "id": f"b{i}{o['id']}", "wall": f"b{i}{o['wall']}"} for o in d.get("openings", ())]
    return W.from_data({**W.to_data(W.Workshop(name="Site")), **out})


def site(rng, n=12, step=60.0) -> W.Workshop:
    halls = []
    for _ in range(n):
        h = C.random_hall(rng)
        h = h[0] if isinstance(h, tuple) else h
        for w in rng.sample(h.walls, min(3, len(h.walls))):
            if not w.bulge:
                o = h.add_opening(w.id, h.length(w.id) / 2, rng.choice(("door", "roller", "window", "sectional")))
                if o.kind == "sectional":
                    o.more = {"dock": rng.choice(("ramp", "yard")), "canopy": "flat"}
        halls.append(h)
    ws = gather(halls, [(step * (i % 4), step * (i // 4)) for i in range(n)])
    for b in S.buildings(ws):
        S.set_level(ws, b, rng.choice((0.0, 0.0, 0.5, -1.25)))
    return ws


def same(a, b) -> bool:
    x, y = a.arrays(), b.arrays()
    return a.name == b.name and a.group == b.group and set(x) == set(y) and all(
        np.array_equal(x[k], y[k]) if isinstance(x[k], np.ndarray) else x[k] == y[k] for k in x)


_LONG: list = [None, None, None]     # the last workshop worked out the long way: (it, its parts, its problems)


def long_way(ws, detail) -> tuple:
    if _LONG[0] is not ws or detail not in _LONG[1]:
        if _LONG[0] is not ws:
            _LONG[:] = [ws, {}, W.check(ws)]
        _LONG[1][detail] = W.parts(ws, detail)
    return _LONG[1][detail], _LONG[2]


def after(old, new, detail="full", levels=(), extra=(), **which):
    """(the parts as the short way leaves them, its problems, the change)."""
    ch = F.change(F.Site(old), F.Site(new), detail, extra=extra, levels=levels, **which)
    assert ch is not None, which
    state, problems = long_way(old, detail)
    state = dict(state)
    for n in ch.gone:
        del state[n]
    state.update(W.parts(ch.after, detail, only=ch.names | ch.new))
    if ch.shared:
        state.update(W.parts(new, detail, only=ch.shared))
    return state, ch.problems(problems), ch


def key(p):
    return (p.code, p.text, tuple(p.where), repr(sorted(p.values.items())), p.stops)


def agree(old, new, detail="full", **which):
    state, said, ch = after(old, new, detail, **which)
    was = long_way(old, detail)[0]
    want, problems = long_way(new, detail)
    assert set(state) == set(want), (which, set(state) ^ set(want))
    other = [n for n in want if not same(state[n], want[n])]
    if other:                                         # (buildings that stand in each other: ``changes`` itself names too few)
        named = W.changes(new, detail=detail, was=W.topology(old), **which)
        assert [n for n in other if n in named or n not in was] == [], which
    assert sorted(map(key, said)) == sorted(map(key, problems)), which
    return ch


def edits(rng, ws):
    """One change of every kind: (what it says, a function of a copy that gives the keywords)."""
    r, w, o = rng.choice(ws.rooms), rng.choice(ws.walls), rng.choice(ws.openings)
    k = rng.choice(list(ws.nodes))
    b = rng.choice(S.buildings(ws))

    def eaves(c):
        c.room(r.id).eaves = round(rng.uniform(4.0, 9.0), 2)
        return {"room": r.id}

    def roof(c):
        c.room(r.id).roof, c.room(r.id).steel = rng.choice(("flat", "pitched", "mono", "open")), rng.choice(("none", "rafters"))
        c.room(r.id).lamps = rng.choice(("none", "highbay"))
        return {"room": r.id}

    def wall(c):
        c.wall(w.id).thickness = rng.choice((0.2, 0.4))
        c.wall(w.id).bulge = rng.choice((0.0, 0.0, 0.2))
        return {"wall": w.id}

    def corner(c):
        x, y = c.nodes[k]
        c.move_node(k, x + rng.uniform(-3, 3), y + rng.uniform(-3, 3))
        return {"node": k}

    def door(c):
        c.opening(o.id).width = round(rng.uniform(0.8, 3.0), 2)
        return {"opening": o.id}

    def new_door(c):
        q = c.add_opening(w.id, c.length(w.id) / 2, rng.choice(("door", "roller", "window")))
        return {"opening": q.id}

    def no_door(c):
        c.openings.remove(c.opening(o.id))
        return {"wall": o.wall}

    def split(c):
        try:
            n = c.split_wall(w.id, c.length(w.id) * 0.4)
        except W.WorkshopError:
            return {"wall": w.id}
        return {"node": n}

    def no_wall(c):
        c.remove_wall(w.id)
        return {}

    def move(c):
        S.move_building(c, next(x for x in S.buildings(c) if x.id == b.id), rng.uniform(-9, 9), rng.uniform(-9, 9),
                        rng.choice((0.0, 0.0, 30.0)))
        return {"level": b.rooms[0]}

    def level(c):
        S.set_level(c, next(x for x in S.buildings(c) if x.id == b.id), rng.choice((0.0, 2.0)))
        return {"level": b.rooms[0]}

    def gone(c):
        S.remove_building(c, next(x for x in S.buildings(c) if x.id == b.id))
        return {}

    def store(c):
        rooms = S.add_building(c, "store", (rng.uniform(-60, 240), rng.uniform(-60, 200)), rng.uniform(0, 90), 0.0, "New")
        return {"level": S.building_of(c, rooms[0]).rooms[0]}
    return [eaves, roof, wall, corner, door, new_door, no_door, split, no_wall, move, level, gone, store]


@pytest.mark.parametrize("seed", range(6))
def test_a_change_is_the_long_way_s(seed):
    """Every kind of change, on sites of random halls, some so close that they stand in each other."""
    rng = random.Random(seed)
    ws = site(rng, 11, (60.0, 45.0, 34.0)[seed % 3])
    detail = "simple" if seed == 3 else "full"
    for i in range(13):
        edit = edits(rng, ws)[(i + seed) % 13]
        new = copy.deepcopy(ws)
        kw = edit(new)
        if not (F.Site(ws).many and F.Site(new).many):      # (enough of them were taken away: it is built as a small site)
            assert F.change(F.Site(ws), F.Site(new), detail, **kw) is None and len(S.buildings(ws)) < F.MANY + 2
            break
        ch = agree(ws, new, detail, **kw)
        assert len(ch.after.rooms) <= len(new.rooms)
        ws = new
