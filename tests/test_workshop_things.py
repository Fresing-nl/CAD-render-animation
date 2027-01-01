"""Task 0860d: the loose things of a workshop – their shapes and their rows' rules (``core/workshop_things.py``), and that
they ride with a building, a saved workshop and a merge. No Blender.

    ~/venv/bin/python -m pytest -q tests/test_workshop_things.py
"""

from __future__ import annotations

SECS = 8      # until a run has recorded it (task 1022)

import copy
import json
import math

import pytest

from fresing_render.core import surroundings as S
from fresing_render.core import workshop as W
from fresing_render.core import workshop_gen as G
from fresing_render.core import workshop_kinds as K
from fresing_render.core import workshop_presets as P
from fresing_render.core import workshop_site as WS
from fresing_render.core import workshop_things as T


def reach(shapes):
    """x0, x1, y0, y1, z0, z1. (A bar's or tube's thickness counts along its length too: up to its radius too much.)"""
    f = [S.footprint(s) for s in shapes]
    return [g(q[i] for q in f) for i, g in enumerate((min, max) * 3)]


def cost(shapes) -> int:
    """About how many triangles."""
    n = 0
    for s in shapes:
        if type(s) is S.Tube:
            n += 4 * max(3, s.seg) - 4
        elif type(s) is S.Sphere:
            n += 2 * s.seg * (max(4, s.seg // 2) - 1)
        elif type(s) is S.Loft:
            n += 2 * len(s.rings) * len(s.rings[0])
        else:
            n += 12
    return n


def test_every_kind_the_rules_place_has_a_shape_of_the_same_size():
    for kind, size in K.THINGS.items():
        assert T.KINDS[kind].size == tuple(size)[:3], kind


@pytest.mark.parametrize("kind", list(T.KINDS))
def test_each_look_stands_on_its_own_floor(kind):
    k = T.KINDS[kind]
    L, D, H = k.size
    for look in range(min(k.looks, 12)):
        for near in (True, False):
            for board in ((0, T.BOARD) if kind == "workbench" else (0,)):
                sh = T.shapes(kind, look + board, near=near, levels=3)
                x0, x1, y0, y1, z0, z1 = reach(sh)
                assert -L / 2 - 0.08 < x0 < -L * 0.3 and L * 0.3 < x1 < L / 2 + 0.08, (kind, look, near, x0, x1)
                assert -D / 2 - T.FRONT <= y0 and y1 < D / 2 + 0.10, (kind, look, near, y0, y1)
                assert -0.15 < z0 < 0.03 and z1 <= H + k.over + 0.35, (kind, look, near, z0, z1)
                assert {s.mat for s in sh} - set(T.MATS) <= {"wood"} | {s.mat for s in sh} and sh
                if kind != "racking":
                    assert cost(sh) < (9000 if near else 4500), (kind, look, near, cost(sh))


def test_the_same_look_is_the_same_shape_and_another_look_is_another():
    for kind in ("workbench", "cabinet", "bin", "pallet", "shelf", "steel_rack", "desk"):
        assert T.shapes(kind, 2) == T.shapes(kind, 2)
        assert T.shapes(kind, 0) != T.shapes(kind, 1), kind


def test_a_shorter_bench_and_a_lower_pallet_follow_their_row():
    for ln in (1.0, 1.4):
        x0, x1, *_ = reach(T.shapes("workbench", 0, ln, 0.75, 0.9))
        assert x1 - x0 < ln + 0.3
    tops = [reach(T.shapes("pallet", 3, 1.2, 0.8, h))[5] for h in (0.15, 0.6, 1.0, 1.4)]
    assert tops == sorted(tops) and tops[0] < 0.16 and tops[3] <= 1.45


def test_neighbours_differ():
    rows = [{"id": f"t{i}", "kind": "cabinet"} for i in range(1, 9)]
    looks = [T.look_of(q, 7) for q in rows]
    assert all(a != b for a, b in zip(looks, looks[1:]))
    turns = {round(T.slack({"id": f"t{i}", "kind": "pallet"}, 7)[0], 4) for i in range(9)}
    assert len(turns) == 9 and max(map(abs, turns)) <= 3.0
    assert T.slack({"id": "t1", "kind": "pallet", "hand": True}, 7) == (0.0, 0.0, 0.0)


def test_goods_fit_their_places_and_no_two_bays_are_alike():
    for i in range(T.LOADS):
        for near in (True, False):
            x0, x1, y0, y1, z0, z1 = reach(T.load_shapes(i, near))
            assert max(-x0, x1) < 0.72 and max(-y0, y1) < 0.46 and z1 < T.LEVEL - 0.14, i
    pts = T.rack_loads(28.0, 2.3, 4, 0.8, 5)
    assert 0.55 < len(pts) / (10 * 2 * 4 * 3) < 0.95
    assert len(T.rack_loads(28.0, 2.3, 4, 0.0, 5)) < len(pts) * 0.3 < len(pts) < len(T.rack_loads(28.0, 2.3, 4, 1.0, 5))
    bays = {}
    for x, y, z, _t, which in pts:
        bays.setdefault((int((x + 14) / 2.8), y > 0), []).append((round(z, 1), which))
    assert len({str(sorted(v)) for v in bays.values()}) == len(bays)
    assert all(a[4] != b[4] for a, b in zip(pts, pts[1:]))


def test_a_damaged_row_is_not_drawn_and_not_lost():
    ws = G.make("machine", "S", 3).ws
    good = len(T.rows(ws))
    bad = [None, 5, {"id": "x"}, {"id": "t900", "kind": "rocket"}, {**T.rows(ws)[0], "id": "t901", "x": float("nan")},
           {**T.rows(ws)[0], "id": "t902", "length": 0}, dict(T.rows(ws)[0])]
    ws.more[T.KEY] += bad
    assert len(T.rows(ws)) == good and len(ws.more[T.KEY]) == good + len(bad)
    for odd in (None, "x", {}, 3):
        ws.more[T.KEY] = odd
        assert T.rows(ws) == [] and T.problems(ws) == []


# ------------------------------------------------------------------------------------------------- with the building

def middle(rows):
    return [sum(q[k] for q in rows) / len(rows) for k in "xy"]


def test_they_ride_with_a_building_and_go_with_it():
    ws = G.make("small", "M", 4).ws
    was = copy.deepcopy(T.rows(ws))
    b = WS.buildings(ws)[0]
    mx, my = b.middle
    WS.move_building(ws, b, 5.0, -3.0, 90.0)
    for q, w in zip(T.rows(ws), was):
        assert (q["x"], q["y"]) == pytest.approx((mx - (w["y"] - my) + 5.0, my + (w["x"] - mx) - 3.0))
        assert (q["turn"] - w["turn"] - 90.0) % 360.0 == pytest.approx(0.0, abs=1e-6)
        assert set(q) == set(w)
    WS.remove_building(ws, WS.buildings(ws)[0])
    assert T.rows(ws) == []


def test_only_the_things_of_the_moved_building_move():
    ws, _ren = P.merge(G.make("small", "M", 4).ws, P.placed(G.make("small", "M", 5).ws, to=(100.0, 0.0)))
    assert len({q["id"] for q in T.rows(ws)}) == len(T.rows(ws)) == len(ws.more[T.KEY])
    far = [copy.deepcopy(q) for q in T.rows(ws) if q["x"] > 60]
    near = [copy.deepcopy(q) for q in T.rows(ws) if q["x"] < 60]
    assert far and near
    WS.move_building(ws, next(b for b in WS.buildings(ws) if b.middle[0] > 60), 0.0, 9.0)
    now = {q["id"]: q for q in T.rows(ws)}
    assert all(now[q["id"]] == q for q in near) and all(now[q["id"]]["y"] == pytest.approx(q["y"] + 9.0) for q in far)


def test_a_saved_workshop_has_them_at_its_new_place():
    ws = G.make("assembly", "S", 2).ws
    out = P.placed(ws, to=(10.0, 20.0), turn=30.0)
    back = W.from_data(json.loads(json.dumps(W.to_data(out))))
    assert back.more[T.KEY] == out.more[T.KEY] and len(T.rows(back)) == len(T.rows(ws))
    a, b = P.main_room_middle(ws), P.main_room_middle(out)
    for p, q in zip(T.rows(ws), T.rows(out)):
        assert math.dist((p["x"], p["y"]), a) == pytest.approx(math.dist((q["x"], q["y"]), b), abs=1e-6)


def test_made_again_the_users_things_stay_and_new_ones_give_way():
    ws = G.make("machine", "M", 4).ws
    mine = {**T.rows(ws)[0], "hand": True, "look": 1, "x": T.rows(ws)[0]["x"] + 0.5}
    fresh = G.again(ws, "things").ws
    out = T.carried(fresh.more[T.KEY], [mine])
    kept = [q for q in out if q.get("hand")]
    assert len(kept) == 1 and (kept[0]["x"], kept[0]["y"]) == (mine["x"], mine["y"])
    assert len({q["id"] for q in out}) == len(out)
    spot = T.outline(mine)
    assert not any(T.overlap(T.outline(q), spot) for q in out if not q.get("hand"))
    assert T.carried(fresh.more[T.KEY], []) == fresh.more[T.KEY]


def test_what_cannot_stand_there_is_said():
    ws = G.make("machine", "M", 4).ws
    assert T.problems(ws) == []
    q = {**T.rows(ws)[0], "hand": True, "in": True, "id": "t800"}
    pts = [ws.nodes[k] for k in ws.rooms[0].nodes]
    L, B = max(p[0] for p in pts), max(p[1] for p in pts)
    door = next(o for o in ws.openings if o.kind in ("roller", "sectional"))
    w = next(v for v in ws.walls if v.id == door.wall)
    (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
    s = door.at / math.hypot(bx - ax, by - ay)
    dx, dy = ax + (bx - ax) * s, ay + (by - ay) * s
    inward = (0.6 if dx < 1 else -0.6 if dx > L - 1 else 0.0, 0.6 if dy < 1 else -0.6 if dy > B - 1 else 0.0)
    for x, y, word in ((L / 2, B / 2, ""), (0.0, B * 0.4, "wall"), (-30.0, B / 2, "outside"), (dx + inward[0], dy + inward[1], "door")):
        ws.more[T.KEY] = [{**q, "x": x, "y": y}]
        said = [p.sentence() for p in T.problems(ws)]
        assert (len(said) == 1 and word in said[0]) if word else said == [], (x, y, said)
        assert not any(p.stops for p in T.problems(ws))


def test_no_problem_about_what_the_generator_put_there():
    """Its own things, taken for the user's, would not be named either: the rules of both agree."""
    for kind in K.ORDER:
        ws = G.make(kind, "M", 11).ws
        ws.more[T.KEY] = [{**q, "hand": True, "in": True} for q in T.rows(ws)]
        assert [p.sentence() for p in T.problems(ws)] == [], kind
