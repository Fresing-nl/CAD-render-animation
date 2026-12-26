"""Task 0624a: floor markings and walkways (core/workshop_marks.py, floor_wear.py) – pure Python, no Blender."""
from fresing_render.core import workshop as W
from fresing_render.core import workshop_marks as MK
from workshop_0624_cases import flat_convex as _flat_convex
from workshop_0624_cases import shop


def test_markings_lie_on_the_floor():
    ws = shop()
    part = W.parts(ws)["markings"]
    assert set(part.K) == {"marking"} and set(part.M) == {"marking_yellow", "marking_white"}
    assert all(abs(z - MK.Z) < 1e-9 for _x, _y, z in part.V)
    assert _flat_convex(part)
    assert W.changes(ws, marking="mk2") == {"markings"}
    assert "markings" not in W.changes(ws, room="hall")


def test_marking_problems():
    ws = shop()
    ws.markings.append({"id": "k9", "kind": "line", "points": [[1, 1]]})
    ws.markings.append({"id": "k8", "kind": "line", "points": [[-90, -90], [-80, -90]]})
    codes = {p.code for p in W.check(ws)}
    assert {"mark_points", "mark_floor"} <= codes


def test_hatch_stripes_wide_enough_to_read_far_away():
    """R6: stripes 0.1 m wide blurred into a solid patch 25 m away; a hatch's stripes are at least HATCH wide."""
    ws = W.rectangle(20.0, 20.0, 6.0)
    ws.markings = [{"id": "mk1", "kind": "hatch", "points": [[5, 5], [9, 5], [9, 8], [5, 8]], "line": 0.1}]
    part = W.parts(ws)["markings"]
    area = 4.0 * 3.0
    painted = sum(abs(W._area([p[:2] for p in pts])) for pts, _uv, _k, _m in part.faces())
    assert 0.4 * area < painted < 0.75 * area               # about half the zone painted, plus the outline
    assert MK.HATCH >= 0.2
    stripes = [pts for pts, _uv, _k, _m in part.faces() if len(pts) >= 3]
    assert len(stripes) < 40                                 # 0.1 m stripes would be ~2x as many


def test_ids_and_entries():
    ws = W.example()
    assert MK.new_id(ws) == "mk1"
    ws.markings.append({"id": "mk1", "kind": "line", "points": [[0, 0], [1, 0]]})
    assert MK.new_id(ws) == "mk2" and MK.entry(ws, "mk1") is ws.markings[0] and MK.entry(ws, "k1") is None


def test_a_walkway_is_a_people_lane_and_a_line_is_not():
    from fresing_render.core import floor_wear as FW
    ws = W.rectangle(30.0, 20.0, 6.0, doors=False)
    base = FW.wear_map(ws, seed=1)
    ws.markings = [{"id": "mk1", "kind": "line", "points": [[2, 10], [28, 10]]}]
    assert (FW.wear_map(ws, seed=1).px == base.px).all()
    ws.markings = [{"id": "mk1", "kind": "walkway", "points": [[2, 10], [28, 10]], "width": 1.2}]
    lane = FW.wear_map(ws, seed=1)
    gain = lane.px[..., 0] - base.px[..., 0]
    assert gain.max() > 0.2 and gain.min() > -1e-6
    cell = (lane.size[1]) / lane.px.shape[0]
    j_mid = int((10.0 - lane.y0) / cell)
    j_far = int((3.0 - lane.y0) / cell)
    assert gain[j_mid].mean() > 0.1 and gain[j_far].mean() < 0.02
