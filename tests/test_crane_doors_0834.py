"""Task 0834a: an overhead crane and the doors of its hall – ``core/workshop_runway.py`` against ``core/workshop_doors.py``
(pure Python, no Blender). Findings A9 (a runway across a door), A13 (an open door in the crane's way) and A12 (Add crane
twice) of tasks/0829-review-of-the-week.md; then 500 random halls whose "fits" is held to the REAL shapes: the crane's
own pieces swept over its travel, the door's own leaves, curtain and panels at many positions. The boxes the app judges
by (``crane_room``, ``room_taken``) are never used by that check."""

from __future__ import annotations

import json
import math
import random
from dataclasses import replace

import numpy as np
import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_crane as C
from fresing_render.core import workshop_doors as D
from fresing_render.core import workshop_runway as R

BIG, SMALL = {"capacity_t": 10.0, "girders": 2}, {"capacity_t": 5.0, "girders": 1}


# ------------------------------------------------------------------------------------------------- the real shapes

def _cells(tri: np.ndarray, size: float = 0.2) -> np.ndarray:
    """(low, high) boxes of triangles (n, 3, 3) cut into pieces of about ``size``: (m, 2, 3)."""
    box = np.stack([tri.min(1), tri.max(1)], 1)
    flat = (box[:, 1] - box[:, 0]).min(1) < 1e-3                 # (its box is as flat as it is: no need to cut)
    out, tri = [box[flat]], tri[~flat]
    if not len(tri):
        return out[0]
    long = np.linalg.norm(tri - np.roll(tri, 1, axis=1), axis=2).max(axis=1)
    cuts = np.clip(np.ceil(long / size), 1, 40).astype(int)
    for n in np.unique(cuts):
        t = tri[cuts == n]
        a, ab, ac = t[:, 0], (t[:, 1] - t[:, 0]) / n, (t[:, 2] - t[:, 0]) / n
        i, j = np.array([(i, j) for i in range(n) for j in range(n - i)]).T
        p = a[:, None] + ab[:, None] * i[:, None] + ac[:, None] * j[:, None]
        q = np.stack([p, p + ab[:, None], p + ac[:, None], p + ab[:, None] + ac[:, None]], axis=2)
        inner = (i + j < n - 1)                                 # (the outermost cells are half a parallelogram)
        out.append(np.stack([q[:, inner].min(axis=2), q[:, inner].max(axis=2)], 2).reshape(-1, 2, 3))
        half = q[:, ~inner][:, :, :3]
        out.append(np.stack([half.min(axis=2), half.max(axis=2)], 2).reshape(-1, 2, 3))
    return np.concatenate(out)


def _fan(v: np.ndarray, sides: list) -> np.ndarray:
    """The triangles (n, 3, 3) of a ``W.Part``'s points ``v`` (its faces share none, ``sides`` corners each)."""
    out, at = [], 0
    for n in sides:
        out += [(at, at + k, at + k + 1) for k in range(1, n - 1)]
        at += n
    return v[np.array(out, int).reshape(-1, 3)]


def _tris(part: W.Part) -> np.ndarray:
    return _fan(np.asarray(part.V, float).reshape(-1, 3), part.N)


def door_shapes(spec: dict, d: D.Door, steps: int = 7) -> list:
    """The moving door's triangles in its own frame, one array per position from shut to fully open."""
    m = D.model(spec, d)
    at = {e.key: np.array(e.at) for e in m.empties}
    out = []
    for f in np.linspace(0.0, 1.0, steps):
        got = []
        for p in m.pieces:
            t = _tris(p.part)
            j = next((j for j in m.joints if j.moves == p.key), None)
            if p.travel == "roll":
                c, lift = D.coil(spec), f * m.joints[0].limits[1]
                yz = np.array([D.curtain_point(z, y, lift, c) for y, z in t[..., 1:].reshape(-1, 2)])
                t = np.stack([t[..., 0], yz[:, 0].reshape(t.shape[:2]), yz[:, 1].reshape(t.shape[:2])], -1)
            elif p.travel == "panels":
                n = m.nodes
                lift, v = f * m.joints[0].limits[1], np.asarray(p.part.V, float).copy()
                for s0 in set(p.attrs["fr_s0"]):
                    (yb, zb), (dy, dz) = D.panel_place(s0, lift, n["pitch"], n["rise"], n["radius"])
                    k = np.array(p.attrs["fr_s0"]) == s0
                    y, z = v[k, 1], v[k, 2] - s0
                    v[k, 1], v[k, 2] = yb + z * dy + y * dz, zb + z * dz - y * dy
                t = _fan(v, p.part.N)
            elif j is not None:
                x = f * j.limits[1]
                if j.kind == "ROTATE":
                    s, c = math.sin(x * j.direction[2]), math.cos(x * j.direction[2])
                    t = t @ np.array([[c, s, 0.0], [-s, c, 0.0], [0.0, 0.0, 1.0]])
                else:
                    t = t + np.array(j.direction) * x
            got.append(t + at.get(p.on, np.zeros(3)))
        out.append(np.concatenate(got))
    return out


def _moved(m, tri: np.ndarray) -> np.ndarray:
    m = np.array(m, float)
    return tri @ m[:3, :3].T + m[:3, 3]


def doors_in(ws) -> list:
    """[(opening, its way through – a world box's corners –, the cells of every position and of the still frame)]."""
    out = []
    for o in ws.openings:
        if o.kind not in D.KINDS:
            continue
        spec, d = W.opening_spec(ws, o.id), D.door_of(o)
        m = D.frame(spec)
        t2, w2 = spec["thickness"] / 2, spec["width"] / 2 - 0.002
        way = _moved(m, np.array([[-w2, -t2 - 1.0, 0.02], [w2, t2 + 1.0, D.clear_height(spec) - 0.002]]))
        still = [_tris(p) for name, p in W.parts(ws, only={f"opening {o.id} frame"}).items()]
        out.append((o, np.array([way.min(0), way.max(0)]),
                    _cells(np.concatenate([_moved(m, t) for t in door_shapes(spec, d)] + still))))
    return out


_PARTS: dict = {}


def crane_shapes(p) -> list:
    """[(piece, stands still, its triangles' boxes in the crane's frame over its whole travel)] of a placed crane."""
    key = repr(p.crane)
    if key in _PARTS:
        return _PARTS[key]
    lim = C.sizes(p.crane).limits
    out = []
    for group, pieces in C.parts(p.crane).items():
        for q in pieces:
            v = q.mesh.v[q.mesh.t]
            if q.at is not None and group == "remote":
                v = v @ q.at[:3, :3].T + q.at[:3, 3]
            box = np.stack([v.min(1), v.max(1)], 1)
            if group not in ("runway", "remote"):
                box[:, 1, 0] += lim["bridge"][1]
            if group in ("trolley", "hook", "rope"):
                box[:, 0, 1] += lim["trolley"][0]
                box[:, 1, 1] += lim["trolley"][1]
            if group == "hook":
                box[:, 0, 2] -= lim["hoist"][1]
            out.append((q.name, group in ("runway", "remote"), box))
    if len(_PARTS) > 40:
        _PARTS.clear()
    _PARTS[key] = out
    return out


def _in_world(m, box: np.ndarray) -> np.ndarray:
    """Boxes (n, 2, 3) of a frame turned by a multiple of 90 degrees, in the world."""
    w = _moved(m, box)
    return np.stack([w.min(1), w.max(1)], 1)


def _touch(a: np.ndarray, b: np.ndarray, whole=None, tol: float = 0.002) -> bool:
    """Whether a box of ``a`` and one of ``b`` (n, 2, 3) share more than ``tol``. ``whole``: the box round all ``b``."""
    lo, hi = whole or (b[:, 0].min(0), b[:, 1].max(0))
    lo, hi = lo + tol, hi - tol
    if np.any(a[:, 0].min(0) >= hi) or np.any(a[:, 1].max(0) <= lo):
        return False
    a = a[np.all((a[:, 0] < hi) & (a[:, 1] > lo), axis=1)]
    if not len(a):
        return False
    b = b[np.all((b[:, 0] < a[:, 1].max(0) - tol) & (b[:, 1] > a[:, 0].min(0) + tol), axis=1)]
    for k in range(0, len(a), 400):                              # (one direction after the other: most fall out at once)
        q = a[k:k + 400]
        ok = (q[:, None, 0, 0] < b[None, :, 1, 0] - tol) & (q[:, None, 1, 0] > b[None, :, 0, 0] + tol)
        i, j = np.nonzero(ok)
        for x in (1, 2):
            on = (q[i, 0, x] < b[j, 1, x] - tol) & (q[i, 1, x] > b[j, 0, x] + tol)
            i, j = i[on], j[on]
        if len(i):
            return True
    return False


def _carrying(ws, p) -> list:
    """The columns (x, y) that carry the runway of ``p``: of the row nearest outside each rail."""
    got = []
    (a, b), (c, d) = p.rails
    for (s, e), other in (((a, b), c), ((c, d), a)):
        n = np.array([-(e[1] - s[1]), e[0] - s[0]]) / math.hypot(e[0] - s[0], e[1] - s[1])
        n = -n if (np.array(other[:2]) - s[:2]) @ n > 0 else n
        out = [((np.array((x, y)) - s[:2]) @ n, x, y) for x, y, _top in W.column_points(ws, p.room)]
        out = [q for q in out if q[0] > 0.0]
        got += [(x, y) for k, x, y in out if k < min(q[0] for q in out) + 0.1]
    return got


def _column_boxes(ws, rid: str) -> np.ndarray:
    t = np.concatenate([_tris(q) for q in W.parts(ws, only={f"columns {rid}"}).values()])
    return np.stack([t.min(1), t.max(1)], 1)


def in_the_doors(ws, placed: list) -> list:
    """Every (crane part, door) that share a place, open, shut or between; the crane anywhere on its travel."""
    doors = doors_in(ws)
    hits = []
    shapes = []
    for p in placed:
        shapes += [(name, still, _in_world(p.matrix, box)) for name, still, box in crane_shapes(p)]
        if p.carried == "columns":
            h = max(W._section(ws.room(p.room).column_section, ws.room(p.room).eaves)[:2]) / 2
            boxes = _column_boxes(ws, p.room)
            for x, y in _carrying(ws, p):
                near = np.hypot(*(boxes.mean(1)[:, :2] - (x, y)).T) < h
                shapes.append(("column", True, boxes[near]))
    lo = np.min([b[:, 0].min(0) for _n, _s, b in shapes], axis=0)
    hi = np.max([b[:, 1].max(0) for _n, _s, b in shapes], axis=0)
    for o, way, cells in doors:
        cells = cells[np.all((cells[:, 0] < hi) & (cells[:, 1] > lo), axis=1)]
        near = (cells[:, 0].min(0), cells[:, 1].max(0)) if len(cells) else None
        for name, still, box in shapes:
            if (still and _touch(box, way[None])) or (near and _touch(box, cells, near)):
                hits.append((name, o.kind, o.id))
    return hits


# -------------------------------------------------------------------------------------------- the halls of the tests

def _hall(w=30.0, d=18.0, eaves=7.0, **room):
    ws = W.rectangle(w, d, eaves=eaves, doors=False)
    for k, v in room.items():
        setattr(ws.rooms[0], k, v)
    return ws


def _crane(ws, **choices):
    ws.cranes.append(R.new_entry(ws, "r1", **choices))
    p = R.plan(ws)[-1]
    R.lamps_clear(ws, p)
    return R.plan(ws)[-1]


def _codes(p) -> set:
    return {x.code for x in p.problems}


def _by_size(ws, along=""):
    """What Add crane takes (``ops_maker_cranes.by_size``; that one is held to this in test_maker_cranes_page.py)."""
    trial = W.from_data(W.to_data(ws))
    trial.cranes.append(dict(R.new_entry(trial, "r1", **SMALL), **({"along": along} if along else {})))
    return SMALL if R.plan(trial)[-1].crane.span <= 12.0 else BIG


# ------------------------------------------------------------------------------------ the boxes hold the real shapes

def test_a_cranes_room_holds_its_shapes_over_the_whole_travel():
    rng = random.Random(834)
    cranes = [C.Crane(span=sp, length=24.0, rail_z=7.0, capacity_t=q, girders=g, control=ctl, supports=sup,
                      brackets=(0.4, 8.0, 23.6), bracket_out=0.5)
              for sp, q, g in ((6.0, 1, 1), (12.0, 5, 1), (18.0, 12.5, 1), (10.0, 5, 2), (18.0, 10, 2), (28.0, 32, 2),
                               (34.0, 50, 2)) for ctl, sup in (("PENDANT", "BRACKETS"), ("RADIO", "COLUMNS"))]
    for _ in range(12):
        cranes.append(C.Crane(span=rng.uniform(5, 34), length=rng.uniform(12, 50), rail_z=rng.uniform(4.5, 11),
                              capacity_t=rng.choice((1, 2, 3.2, 5, 8, 10, 16, 20, 32, 50)), girders=rng.choice((1, 2)),
                              control=rng.choice(("PENDANT", "RADIO")), walkway=rng.random() < 0.5,
                              pendant_at=rng.uniform(-1, 1), supports="BRACKETS", brackets=(3.0, 9.0),
                              bracket_out=rng.uniform(0.3, 1.2)))
    moving = ("bridge", "trolley", "hook", "pendant")
    for c in cranes:
        c = C.fitted(c)
        lim = C.sizes(c).limits
        room = R.crane_room(c)
        for group, pieces in C.parts(c).items():
            if c.supports == "COLUMNS" and group == "runway":
                pieces = [q for q in pieces if q.name != "Runway columns"]
            boxes = np.array([[lo, hi] for what, lo, hi in room if (what in moving) == (group not in ("runway", "remote"))])
            for q in pieces:
                v = q.mesh.v if q.at is None else q.mesh.v @ q.at[:3, :3].T + q.at[:3, 3]
                sweep = [(0.0, 0.0, 0.0)]
                if group not in ("runway", "remote"):
                    ys = lim["trolley"] if group in ("trolley", "hook", "rope") else (0.0,)
                    zs = (0.0, -lim["hoist"][1]) if group == "hook" else (0.0,)
                    sweep = [(x, y, z) for x in lim["bridge"] for y in ys for z in zs]
                for off in sweep:
                    w = v + off
                    ok = np.any(np.all((w[:, None] >= boxes[None, :, 0] - 1e-6) &
                                       (w[:, None] <= boxes[None, :, 1] + 1e-6), axis=2), axis=1)
                    assert ok.all(), (group, q.name, off, w[~ok][:3], c)


def _spec(kind, wd, ht, t=0.25, wall=9.0):
    return {"kind": kind, "width": wd, "height": ht, "sill": 0.0, "thickness": t, "wall_height": wall, "level": 0.0,
            "centre": (0.0, 0.0), "along": (1.0, 0.0), "inner": (0.0, 1.0), "open": 0.0}


DOORS = [("door", 1.0, 2.1), ("double", 1.8, 2.2), ("gate", 4.0, 4.0), ("gate", 6.0, 5.0), ("roller", 3.0, 3.0),
         ("roller", 5.0, 5.5), ("sectional", 3.0, 3.0), ("sectional", 5.0, 5.0)]


@pytest.mark.parametrize("kind,wd,ht", DOORS)
def test_a_doors_room_holds_its_shapes_at_every_position(kind, wd, ht):
    for hand in ("left", "right"):
        for style in (("swing", "sliding") if kind == "gate" else ("swing",)):
            for swing in ((30.0, 90.0, 135.0, 175.0) if kind in ("door", "double", "gate") else (90.0,)):
                spec, d = _spec(kind, wd, ht), D.Door(kind, hand, style, swing)
                boxes = np.array([[k.lo, k.hi] for k in D.room_taken(spec, d) if k.what != "way"])
                for t in door_shapes(spec, d, steps=13):
                    v = t.reshape(-1, 3)
                    ok = np.any(np.all((v[:, None] >= boxes[None, :, 0] - 1e-6) &
                                       (v[:, None] <= boxes[None, :, 1] + 1e-6), axis=2), axis=1)
                    assert ok.all(), (kind, d, v[~ok][:4], boxes)


def test_a_doors_room_holds_its_frame_guides_tracks_and_hood():
    for kind, wd, ht in DOORS:
        for hood in (False, True):
            ws = _hall(eaves=9.0)
            o = ws.add_opening("wAB", 15.0, kind, width=wd, height=ht)
            o.more["hood"] = "box" if hood else "open"
            spec = W.opening_spec(ws, o.id)
            inv = np.linalg.inv(np.array(D.frame(spec), float))
            boxes = np.array([[k.lo, k.hi] for k in D.room_taken(spec, D.door_of(o))])
            t = np.concatenate([_tris(p) for p in W.parts(ws, only={f"opening {o.id} frame"}).values()])
            v = _moved(inv, t).reshape(-1, 3)
            v = v[(v[:, 1] > spec["thickness"] / 2 + 0.05)]            # (the frame in the wall is the wall's place)
            ok = np.any(np.all((v[:, None] >= boxes[None, :, 0] - 1e-3) & (v[:, None] <= boxes[None, :, 1] + 1e-3),
                               axis=2), axis=1)
            assert ok.all(), (kind, wd, hood, v[~ok][:4], boxes)


# --------------------------------------------------------------------------------------- A9: a runway across a door

def _simple(w, d, eaves, n=2, raise_eaves=True):
    """The Simple page's hall with its Overhead crane tick (the page's own steps, no scene)."""
    bpy = pytest.importorskip("bpy")                              # noqa: F841 - the page's module needs Blender
    from fresing_render.blender import maker_simple, ui_maker_mezz
    ws = W.rectangle(w, d, eaves=eaves, doors=False)
    maker_simple.door_row(ws, n)
    ui_maker_mezz.new_steel(ws)
    p, how = R.fit_new(ws, "r1", _by_size, raise_eaves)
    return ws, p, how


HALLS = [(30, 20, 6, 2), (30, 20, 7, 2), (30, 20, 8, 2), (24, 12, 6, 2), (40, 20, 9, 3), (60, 40, 8, 4), (20, 30, 6, 2),
         (14, 10, 6, 1)]


@pytest.mark.parametrize("w,d,eaves,n", HALLS)
def test_the_simple_pages_hall_has_its_runway_clear_of_its_doors(w, d, eaves, n):
    """A9: the default 30 x 20 x 6 m hall had its runway 1.4 m low across both roller doors and said nothing."""
    ws, p, how = _simple(float(w), float(d), float(eaves), n)
    assert p.made and not R.door_problems(p), (how, [x.sentence() for x in p.problems])
    assert in_the_doors(ws, [p]) == []
    assert len([o for o in ws.openings if o.kind == "roller"]) == n


def test_the_default_hall_takes_the_other_walls_and_the_order_is_walls_height_doors():
    ws, p, how = _simple(30.0, 20.0, 6.0)
    assert how == "cross" and ws.rooms[0].eaves == 6.0 and ws.cranes[0]["along"] == "cross"
    (a, b), _other = p.rails
    assert abs(b[1] - a[1]) > 15.0 and abs(b[0] - a[0]) < 1e-6     # along the short side
    ws, p, how = _simple(60.0, 40.0, 8.0, 4)                       # no crane is 60 m wide: not the other walls
    assert how != "cross" and not R.door_problems(p)


def test_a_typed_eaves_height_is_never_changed():
    for w, d, eaves, n in HALLS:
        ws, p, how = _simple(float(w), float(d), float(eaves), n, raise_eaves=False)
        assert ws.rooms[0].eaves == eaves and how != "eaves"


def test_a_runway_across_a_door_is_said_with_the_free_height():
    ws = _hall(30.0, 20.0, 6.0)
    ws.add_opening("wAB", 7.5, "roller", width=4.0, height=4.4)
    p = _crane(ws, **BIG)
    assert p.made                                                   # the picture is never refused
    said = [x for x in p.problems if x.code == "crane_door"]
    assert said and "stays free" in said[0].sentence() and not said[0].stops
    free = said[0].values["free"][0]
    boxes = np.concatenate([_in_world(p.matrix, b) for name, still, b in crane_shapes(p) if still and "each" not in name])
    over = boxes[(boxes[:, 1, 0] > 5.5) & (boxes[:, 0, 0] < 9.5) & (boxes[:, 0, 1] < 1.5) & (boxes[:, 0, 2] > 0.5)]
    assert free <= over[:, 0, 2].min() + 1e-3 and free > over[:, 0, 2].min() - 0.12
    assert in_the_doors(ws, [p])
    assert any(x.code == "crane_door" for x in W.check(ws))        # and so the page does not say "Fits."


def test_brackets_step_aside_for_a_door_and_a_window():
    ws = _hall(36.0, 12.0, 8.0, columns="none")
    base = R.plan(W.from_data({**W.to_data(ws), "cranes": [R.new_entry(ws, "r1", **SMALL)]}))[0]
    at = sorted(base.crane.brackets)[2]
    for kind, sill, ht in (("window", 4.0, 1.5), ("roller", 0.0, 4.6)):
        w2 = W.from_data(W.to_data(ws))
        w2.add_opening("wAB", at, kind, width=1.6, height=ht).sill = sill
        p = _crane(w2, **SMALL)
        assert p.made and not {"crane_bracket", "crane_door"} & _codes(p), [x.sentence() for x in p.problems]
        assert in_the_doors(w2, [p]) == []
        assert min(abs(x - at) for x in p.crane.brackets) > 0.7


def test_an_older_entry_plans_as_it_did():
    """No "along" in it: the runway runs along the hall; only what is said has grown."""
    ws = _hall()
    e = R.new_entry(ws, "r1", **BIG)
    assert "along" not in e
    ws.cranes.append(e)
    (a, b), _ = R.plan(ws)[0].rails
    assert abs(b[0] - a[0]) > 25.0
    e["along"] = "sideways"                                         # broken: along the hall, never a crash
    assert R.plan(ws)[0].made


# ------------------------------------------------------------------------------- A13: an open door in the crane's way

def test_an_open_sectional_door_under_the_roof_is_seen():
    """The finding's six halls: wherever the real door and the real crane meet, the problem list says it."""
    seen = 0
    for eaves, dh, own in ((7.0, 4.2, BIG), (6.0, 4.2, BIG), (6.0, 4.0, SMALL), (7.0, 5.0, BIG), (8.0, 5.0, BIG),
                           (8.0, 6.0, BIG)):
        ws = _hall(30.0, 18.0, eaves)
        ws.add_opening("wBC", 9.0, "sectional", width=5.0, height=dh)
        p = _crane(ws, **own)
        if not p.made:
            continue
        hits = in_the_doors(ws, [p])
        assert bool(hits) <= ("crane_door_open" in _codes(p)), (eaves, dh, hits)
        if hits:
            seen += 1
            assert any("when the door opens" in x.sentence() for x in W.check(ws))
    assert seen >= 3


def test_a_gate_that_swings_into_the_bridge_is_seen_and_one_that_swings_away_is_not():
    ws = _hall(24.0, 12.0, 6.0, columns="none")
    o = ws.add_opening("wBC", 6.0, "gate", width=5.0, height=4.6)
    o.more["style"] = "swing"
    p = _crane(ws, **SMALL)
    hits = in_the_doors(ws, [p])
    assert {n for n, *_ in hits} & {"Girders", "End carriages"} and "crane_door_open" in _codes(p)
    o.height = 2.6                                                  # under the bridge: only the hook comes so low
    p = R.plan(ws)[0]
    hits = {n for n, *_ in in_the_doors(ws, [p])}
    assert hits <= {"Hook block", "Pendant"} and bool(hits) <= ("crane_door_open" in _codes(p))
    o.more["style"] = "sliding"                                     # beside the wall: nothing meets it
    p = R.plan(ws)[0]
    assert in_the_doors(ws, [p]) == [] and "crane_door_open" not in _codes(p)


# ------------------------------------------------------------------------------------------------ A12: Add crane twice

def _add(ws, own):
    """What Add crane does with the room (``ops_maker_cranes.add_by_size``)."""
    was = json.dumps(W.to_data(ws))
    how, where = R.place_for(ws, "r1", own)
    assert json.dumps(W.to_data(ws)) == was                         # trying it changes nothing
    if how == "second":
        next(e for e in ws.cranes if e["id"] == where)["cranes"].append(dict(own))
    elif how in ("new", "bay"):
        ws.cranes.append(dict(R.new_entry(ws, "r1", **own), **({"bay": where} if how == "bay" else {})))
    return how, where


def _span_of(p, axis=0):
    b = np.concatenate([_in_world(p.matrix, C_box) for C_box in
                        [np.stack([q.mesh.v[q.mesh.t].min(1), q.mesh.v[q.mesh.t].max(1)], 1)
                         for g in ("bridge", "trolley") for q in C.parts(p.crane)[g]]])
    return b[:, 0, axis].min(), b[:, 1, axis].max()


def test_add_crane_twice_puts_the_second_on_the_same_runway():
    ws = _hall()
    assert _add(ws, BIG)[0] == "new" and _add(ws, BIG)[0] == "second"
    a, b = R.plan(ws)
    assert a.made and b.made and a.runway == b.runway and len(ws.cranes) == 1
    (a0, a1), (b0, b1) = _span_of(a), _span_of(b)
    assert a1 < b0 or b1 < a0
    how, why = _add(ws, BIG)                                        # a third: refused in a sentence
    assert how == "no" and "two cranes" in why.sentence()


def test_a_hall_too_short_for_a_second_crane_refuses_it():
    """The finding's halls, where the second bridge stood inside the first: apart by the real shapes, or refused."""
    refused = 0
    for w, d, q, g in ((10, 7, 5, 1), (8, 7, 5, 1), (7.5, 7, 5, 1), (7, 6.8, 5, 1), (12, 9, 20, 2), (10, 9, 20, 2),
                       (9, 8.9, 20, 2), (12, 11, 50, 2), (11, 10.5, 50, 2)):
        ws = _hall(float(w), float(d), 7.0)
        own = {"capacity_t": float(q), "girders": g}
        _add(ws, own)
        how, why = _add(ws, own)
        if how == "no":
            refused += 1
            assert len(why.sentence()) > 30 and len(ws.cranes) == 1
            continue
        a, b = R.plan(ws)
        axis = 0 if abs(a.rails[0][1][0] - a.rails[0][0][0]) > 1.0 else 1
        (a0, a1), (b0, b1) = _span_of(a, axis), _span_of(b, axis)
        assert a1 < b0 or b1 < a0, (w, d, q)
    assert refused >= 1


def test_two_runways_in_one_place_are_said():
    ws = _hall()
    for _ in range(2):                                              # an older project made by pressing twice
        ws.cranes.append(R.new_entry(ws, "r1", **BIG))
    a, b = R.plan(ws)
    assert a.made and b.made and "crane_twice" in _codes(b) and "crane_twice" not in _codes(a)
    assert any("Second crane" in x.sentence() for x in W.check(ws))


# ------------------------------------------------------------------------------------------------- 500 random halls

def _l_shape(w, d, eaves):
    ws = W.Workshop(name="L hall")
    cx, cy = round(w * 0.6, 2), round(d * 0.6, 2)
    pts = ((0.0, 0.0), (w, 0.0), (w, cy), (cx, cy), (cx, d), (0.0, d))
    for k, p in zip("ABCDEF", pts):
        ws.nodes[k] = p
    for a, b in ("AB", "BC", "CD", "DE", "EF", "FA"):
        ws.walls.append(W.Wall(f"w{a}{b}", a, b, 0.3))
    ws.rooms.append(W.Room("r1", tuple("ABCDEF"), "Hall", eaves, "flat", 6.0))
    W.furnish(ws, "r1")
    return ws


def random_hall(rng):
    """One made-up hall with doors of any kind and one or two cranes."""
    eaves = round(rng.uniform(5.0, 11.0), 2)
    if rng.random() < 0.3:
        ws = _l_shape(round(rng.uniform(18, 45), 2), round(rng.uniform(16, 36), 2), eaves)
    else:
        w, d = (30.0, 20.0) if rng.random() < 0.4 else (round(rng.uniform(10, 60), 2), round(rng.uniform(8, 30), 2))
        ws = W.rectangle(w, d, eaves=eaves, roof=rng.choice(("flat", "pitched", "mono")), pitch=rng.uniform(3, 12),
                         doors=False)
    ws.rooms[0].columns = rng.choice(("none", "walls", "walls", ws.rooms[0].columns))
    taken: dict = {}
    for _ in range(rng.randint(1, 5)):
        kind = rng.choice(list(D.KINDS) + ["window"])
        wall = rng.choice(ws.walls)
        length = ws.length(wall.id)
        most = {"door": 1.2, "double": 2.4, "gate": 6.0, "window": 3.0}.get(kind, 5.5)
        width = round(rng.uniform(0.8 if kind in ("door", "window") else 1.6, most), 2)
        height = round(min(eaves - rng.uniform(0.6, 2.5), rng.uniform(2.0, 5.5) if width > 1.5 else 2.1), 2)
        if length < width + 1.5 or height < 1.8:
            continue
        at = round(rng.uniform(width / 2 + 0.5, length - width / 2 - 0.5), 2)
        if any(abs(at - x) < (width + w) / 2 + 0.3 for x, w in taken.get(wall.id, ())):
            continue
        taken.setdefault(wall.id, []).append((at, width))
        o = ws.add_opening(wall.id, at, kind, width=width, height=height)
        if kind == "window":
            o.sill, o.height = 1.0, min(height, 2.0)
        o.more.update(hand=rng.choice(("left", "right")), style=rng.choice(("swing", "sliding")),
                      swing=rng.choice((60.0, 90.0, 120.0, 170.0)), hood=rng.choice(D.HOODS))
        if kind != "window" and rng.random() < 0.15:
            o.flip = True
    own = {"capacity_t": rng.choice((2.0, 5.0, 10.0, 20.0)), "girders": rng.choice((1, 2)),
           "control": rng.choice(("PENDANT", "RADIO"))}
    e = R.new_entry(ws, "r1", **own)
    if rng.random() < 0.4:
        e["along"] = "cross"
    if rng.random() < 0.2:
        e["cranes"].append(dict(own, name="Crane 2"))
    ws.cranes.append(e)
    for p in R.plan(ws):
        R.lamps_clear(ws, p)
    return ws


@pytest.mark.parametrize("part", range(5))
def test_500_random_halls_that_fit_have_no_crane_in_a_door(part):
    """Whenever nothing is said about the doors, the real shapes – crane anywhere on its travel, doors open, shut and
    between – never share a place; and what is said is mostly true (the boxes are not far too big)."""
    clear = said = true = 0
    for i in range(100):
        ws = random_hall(random.Random(83400 + 100 * part + i))
        placed = [p for p in R.plan(ws) if p.made]
        if not placed:
            continue
        hits = in_the_doors(ws, placed)
        if any(R.door_problems(p) or "crane_stand" in _codes(p) for p in placed):
            said += 1
            true += bool(hits)
        else:
            clear += 1
            assert not hits, (part, i, hits[:5], [x.sentence() for x in W.check(ws)])
    print(f"part {part}: {clear} clear, {said} with a door in the way, {true} of them by the real shapes")
    assert clear >= 20 and said >= 20 and true >= 0.8 * said
