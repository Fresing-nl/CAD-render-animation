"""Task 0624a: mezzanines and their stairs, EN ISO 14122-2/-3 (core/workshop_mezz.py) – pure Python, no Blender."""
import math

import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_mezz as MZ
from workshop_0624_cases import shop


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


def test_guard_rails_heights_and_gaps():
    """EN ISO 14122-3: a guard rail at least 1.1 m, a knee rail, at most 0.5 m clear between the rails and to the toe
    plate (≥ 0.1 m high); posts at most POST_STEP apart."""
    hr, kr, toe = MZ.RAIL
    assert hr >= 1.1 and toe >= 0.1
    top_low = hr - 0.02 - 0.045 / 2                       # the handrail's underside (its section, ``_rail_run``)
    knee_top, knee_low = kr + 0.035 / 2, kr - 0.035 / 2
    assert top_low - knee_top <= MZ.RAIL_GAP and knee_low - toe <= MZ.RAIL_GAP
    ws = shop()
    ws.mezzanines[0]["rails"] = "all"
    part = W.parts(ws)["mezzanine m1"]
    deck = ws.mezzanines[0]["deck"]
    rail_z = [p[2] for p, k in _vertex_kinds(part) if k == "handrail"]
    assert max(rail_z) == pytest.approx(deck + hr, abs=0.03)


def _vertex_kinds(part):
    out = []
    for pts, _uv, k, _m in part.faces():
        out += [(p, k) for p in pts]
    return out


def test_stair_head_room_and_the_deck_along_wall_picks():
    ws = shop()
    m = ws.mezzanines[0]
    T = W._Topo(ws)
    assert not [p for p in W.check(ws) if p.code in ("stair_head", "mezz_head")]
    room = MZ._ceiling_at(T, T.shape_of["shop"], m["x"], m["y"]) - m["deck"]
    assert room >= MZ.HEAD - 1e-6
    m["deck"] = room + m["deck"] - MZ.STAIR_HEAD + 0.15          # head room enough over the deck, not over a stair
    codes = {p.code for p in W.check(ws)}
    assert "stair_head" in codes or "mezz_head" in codes
    probs = [p for p in W.check(ws) if p.code == "stair_head"]
    for p in probs:                                       # never a sentence that says "2.30 m … 2.30 m"
        assert p.values["room"][0] < p.values["head"][0]


def test_a_mezzanine_under_a_cranes_sweep_is_said():
    """0623's crane over a mezzanine: its top (the guard rails) must stay CRANE_GAP under the hook at its highest."""
    from fresing_render.core import workshop_crane as C
    from fresing_render.core import workshop_runway as R
    ws = W.rectangle(30.0, 18.0, 9.0, "flat")
    ws.cranes.append(R.new_entry(ws, "r1"))
    ws.mezzanines.append(MZ.along_wall(ws, "r1", "back", 4.0, deck=3.2))
    assert not [p for p in W.check(ws) if p.code == "mezz_runway"]
    s = C.sizes(C.fitted(R.plan(ws)[0].crane))
    low = s.hook_high - s.hook_under
    ws.mezzanines[0]["deck"] = low - MZ.RAIL[0] - MZ.CRANE_GAP + 0.1        # its rails 0.1 m into the gap
    probs = [p for p in W.check(ws) if p.code == "mezz_runway"]
    assert len(probs) == 1 and probs[0].where == ("mezzanine", "m1")
    ws.mezzanines[0]["rails"] = "none"                                       # no rails: the deck is its top
    assert not [p for p in W.check(ws) if p.code == "mezz_runway"]
    ws.mezzanines[0]["rails"] = "free"
    ws.mezzanines[0]["x"] = -40.0                                            # outside the sweep (and the room)
    assert not [p for p in W.check(ws) if p.code == "mezz_runway"]


def test_ids_and_entries():
    ws = W.example()
    assert MZ.new_id(ws) == "m1"
    ws.mezzanines.append(MZ.along_wall(ws, "shop", mid=MZ.new_id(ws)))
    assert MZ.new_id(ws) == "m2" and MZ.entry(ws, "m1") is ws.mezzanines[0] and MZ.entry(ws, "m9") is None
    ws.mezzanines.append("junk")
    assert MZ.new_id(ws) == "m2"
