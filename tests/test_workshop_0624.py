"""Prep P0624 (prototype, branch prep/0624-mezzanine-roofs): saw-tooth roofs, roof steel, mezzanines + stairs,
floor markings – all pure Python (core/workshop.py, workshop_steel.py, workshop_mezz.py, workshop_marks.py)."""
import json
import math

import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_marks as MK
from fresing_render.core import workshop_mezz as MZ
from fresing_render.core import workshop_steel as ST


def saw(teeth=0, pitch=25.0, glazing=70.0, flip=False, steel="none"):
    ws = W.rectangle(32.0, 24.0, 7.0, "sawtooth", pitch)
    r = ws.rooms[0]
    r.teeth, r.glazing, r.saw_flip, r.steel = teeth, glazing, flip, steel
    return ws


def shop():
    ws = W.example()
    hall, shop_ = ws.room("hall"), ws.room("shop")
    hall.roof, hall.pitch, hall.steel = "sawtooth", 22.0, "trusses"
    shop_.steel = "rafters"
    ws.mezzanines.append(MZ.along_wall(ws, "shop", "back", 5.0))
    ws.markings += [{"id": "k1", "kind": "walkway", "points": [[2, 3], [20, 3], [20, 10]], "width": 1.2},
                    {"id": "k2", "kind": "hatch", "points": [[5, 6], [9, 6], [9, 9], [5, 9]], "line": 0.1},
                    {"id": "k3", "kind": "zone", "points": [[12, 12], [16, 12], [16, 15], [12, 15]]},
                    {"id": "k4", "kind": "line", "points": [[1, 20], [24, 20]], "look": "marking_white"}]
    return ws


def _flat_convex(part):
    for pts, _uv, _k, _m in part.faces():
        if len(pts) < 3:
            return False
        a, b, c = pts[0], pts[1], pts[2]
        n = (((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1])),
             ((b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2])),
             ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])))
        L = math.sqrt(sum(x * x for x in n)) or 1.0
        for p in pts[3:]:
            if abs(sum(n[i] * (p[i] - a[i]) for i in range(3)) / L) > 1e-6:
                return False
    return True


# -------------------------------------------------------------------------------------------- saw-tooth roofs

@pytest.mark.parametrize("teeth,flip", [(0, False), (3, False), (5, True), (1, False)])
def test_sawtooth_teeth_and_heights(teeth, flip):
    ws = saw(teeth, flip=flip)
    T = W._Topo(ws)
    fr = T.shapes[0].frame
    n = teeth or round((fr.vmax - fr.vmin) / W.TOOTH)
    assert fr.teeth == n
    assert len(fr.breaks) == 2 * n - 1                   # a peak per tooth, a valley between two
    h = fr.th_saw
    assert h == pytest.approx((fr.tw - fr.gw) * fr.tp) == pytest.approx(fr.gw * fr.tg)
    peaks = [fr.under(b) for b in fr.breaks]
    assert max(peaks) == pytest.approx(fr.base + h)
    assert min(fr.under(fr.vmin + i * fr.tw) for i in range(n + 1)) == pytest.approx(fr.base)
    assert not [p for p in W.check(ws) if p.stops]


def test_sawtooth_roof_lights_are_the_glazing_and_walls_follow():
    ws = saw(3)
    P = W.parts(ws)
    roof = P["roof r1"]
    assert "roof_light" in roof.K and _flat_convex(roof)
    fr = W._Topo(ws).shapes[0].frame
    # the gable walls (across the teeth) reach the peaks; the low eaves walls stay at the eaves
    tops = {n: P[n].bounds()[1][2] for n in P if n.startswith("wall ")}
    assert max(tops.values()) == pytest.approx(fr.base + fr.th_saw, abs=0.05)   # up to the roof's underside
    assert min(tops.values()) < ws.rooms[0].eaves + 0.5
    assert "trim r1" in P                                # valley gutters


def test_sawtooth_glazing_faces_flip():
    a, b = W._Topo(saw(3)).shapes[0].frame, W._Topo(saw(3, flip=True)).shapes[0].frame
    v = a.vmin + 0.3 * a.tw
    assert a.under(v) != pytest.approx(b.under(v))
    assert a.under(v) == pytest.approx(b.under(a.vmin + a.vmax - v))     # mirror images across the room


def test_sawtooth_out_of_range_is_said():
    ws = saw(pitch=50.0)
    assert any(p.code == "roof_angle" for p in W.check(ws))
    W.parts(ws)                                          # still builds (with the angle clamped)


# -------------------------------------------------------------------------------------------- roof steel

@pytest.mark.parametrize("roof", ["flat", "pitched", "mono", "sawtooth"])
@pytest.mark.parametrize("steel", ["rafters", "trusses"])
def test_steel_under_every_roof(roof, steel):
    ws = W.rectangle(30.0, 20.0, 8.0, roof, 20.0 if roof == "sawtooth" else 8.0)
    ws.rooms[0].steel = steel
    P = W.parts(ws)
    part = P["steel r1"]
    assert part.tris() > 100 and set(part.K) == {"steel"}
    T = W._Topo(ws)
    sh = T.shapes[0]
    # nothing of the steel pokes through the roof: every point lies under the roof's underside there
    fr = sh.frame
    for x, y, z in part.V[::7]:
        assert z <= fr.under(x * fr.vx + y * fr.vy) + 1e-6
    assert "steel r1" not in W.parts(ws, "simple")       # the shell has no steel


def test_ceiling_and_lamps_hang_under_trusses():
    ws = W.rectangle(30.0, 20.0, 8.0, "flat")
    ws.rooms[0].lamps = "highbay"
    before = W.lamp_points(ws, "r1")
    ws.rooms[0].steel = "trusses"
    c = ST.ceiling(ws, "r1", 15.0, 10.0)
    assert c == pytest.approx(8.0 - ST.truss_depth(20.0 - 0.3, "flat"), abs=0.3)
    after = W.lamp_points(ws, "r1")
    assert all(p[2] <= c - 0.3 + 1e-6 for p in after) and before[0][2] > after[0][2]


def test_steel_changes_with_its_room_only():
    ws = shop()
    assert {"steel shop"} <= W.changes(ws, room="shop")
    assert "steel hall" not in W.changes(ws, opening="o14")


def test_trusses_too_low_is_said():
    ws = W.rectangle(20.0, 16.0, 3.0, "flat")
    ws.rooms[0].steel = "trusses"
    assert any(p.code == "steel_low" for p in W.check(ws))


# -------------------------------------------------------------------------------------------- mezzanines

def test_stair_rules():
    for deck in (2.4, 3.0, 3.2, 3.9, 4.0, 4.5, 6.0, 9.5):
        s = MZ.stair_steps(deck, 1.0)
        assert s["rise"] <= MZ.RISE_MAX + 1e-9 and 0.21 <= s["going"] <= 0.31
        assert 0.60 <= 2 * s["rise"] + s["going"] <= 0.66
        assert 30.0 <= s["angle"] <= 45.0
        landings = [t for t in s["treads"] if t[1] - t[0] > s["going"] + 1e-9]
        # EN ISO 14122-3 (as quoted): one flight up to 4 m, above that flights of at most 3 m with landings between
        assert len(landings) == (0 if deck <= 4.0 else math.ceil(deck / MZ.FLIGHT - 1e-9) - 1)
        assert all(t[1] - t[0] >= max(0.8, 1.0) - 1e-9 for t in landings)
        # one flight up to 4 m; with landings no flight rises more than 3 m
        zs = [deck] + [t[2] for t in landings] + [0.0]
        assert all(a - b <= (MZ.FLIGHT if landings else MZ.ONE_FLIGHT) + 1e-9 for a, b in zip(zs[:-1], zs[1:]))


def test_mezzanine_builds_against_its_wall():
    ws = shop()
    assert not [p for p in W.check(ws) if p.stops], [p.sentence() for p in W.check(ws)]
    P = W.parts(ws)
    part = P["mezzanine m1"]
    kinds = set(part.K)
    assert {"deck", "deck_under", "steel", "tread", "handrail"} <= kinds
    assert part.bounds()[0][2] >= -1e-6                 # nothing under the floor
    T = W._Topo(ws)
    pl = MZ._Placed(T, MZ.Mezz(ws.mezzanines[0]))
    assert pl.against["back"] and not pl.against["front"]
    simple = W.parts(ws, "simple")["mezzanine m1"]
    assert "handrail" not in simple.K and simple.tris() < part.tris()


@pytest.mark.parametrize("run", ["out", "left", "right"])
def test_stairs_three_ways(run):
    ws = shop()
    ws.mezzanines[0]["stairs"][0]["run"] = run
    ws.mezzanines[0]["stairs"][0]["at"] = 0.0
    P = W.parts(ws)
    assert P["mezzanine m1"].tris() > 300
    assert not [p for p in W.check(ws) if p.code == "stair_wall"]


def test_mezzanine_problems():
    ws = shop()
    m = ws.mezzanines[0]
    m["deck"] = 4.5                                      # 6 m flat room with rafters: no head room over the deck
    assert any(p.code == "mezz_head" for p in W.check(ws))
    m["deck"], m["x"] = 3.2, m["x"] - 3.0                # pushed into the wall it stands against
    assert any(p.code == "mezz_wall" for p in W.check(ws))
    m["x"], m["deck"] = -50.0, 3.2
    assert any(p.code == "mezz_room" for p in W.check(ws))
    m["x"], m["stairs"] = 33.0, []
    assert any(p.code == "no_stair" and not p.stops for p in W.check(ws))
    m["deck"] = "high"
    assert any(p.code == "number" for p in W.check(ws))
    W.parts(ws)


def test_mezzanine_changes():
    ws = shop()
    assert W.changes(ws, mezzanine="m1") == {"mezzanine m1"}
    assert "mezzanine m1" in W.changes(ws, room="shop")
    assert "mezzanine m1" not in W.changes(ws, opening="o1")


# -------------------------------------------------------------------------------------------- markings

def test_markings_lie_on_the_floor():
    ws = shop()
    part = W.parts(ws)["markings"]
    assert set(part.K) == {"marking"} and set(part.M) == {"marking_yellow", "marking_white"}
    assert all(abs(z - MK.Z) < 1e-9 for _x, _y, z in part.V)
    assert _flat_convex(part)
    assert W.changes(ws, marking="k2") == {"markings"}
    assert "markings" not in W.changes(ws, room="hall")


def test_marking_problems():
    ws = shop()
    ws.markings.append({"id": "k9", "kind": "line", "points": [[1, 1]]})
    ws.markings.append({"id": "k8", "kind": "line", "points": [[-90, -90], [-80, -90]]})
    codes = {p.code for p in W.check(ws)}
    assert {"mark_points", "mark_floor"} <= codes


def test_the_new_kinds_are_all_made():
    ws = shop()
    used = {k for p in W.parts(ws).values() for k in p.K}
    assert {"steel", "deck", "deck_under", "handrail", "tread", "marking"} <= used


def test_round_trip_and_older_dicts():
    ws = shop()
    d = json.loads(json.dumps(W.to_data(ws)))
    assert W.to_data(W.from_data(d)) == d
    for r in d["rooms"]:                                 # a dict saved before 0624: no new keys = as before
        for k in ("teeth", "glazing", "saw_flip", "steel"):
            r.pop(k)
    old = W.from_data(d)
    assert all(r.steel == "none" for r in old.rooms)


def test_speed(capsys):
    import time
    ws = shop()
    t = time.perf_counter()
    P = W.parts(ws)
    full = time.perf_counter() - t
    t = time.perf_counter()
    W.parts(ws, only=W.changes(ws, mezzanine="m1"))
    one = time.perf_counter() - t
    with capsys.disabled():
        print(f"\n0624 shop: {len(P)} parts, {sum(p.tris() for p in P.values())} triangles, full {full:.3f} s, "
              f"one mezzanine {one:.3f} s")
    assert full < 2.0 and one < 0.5
