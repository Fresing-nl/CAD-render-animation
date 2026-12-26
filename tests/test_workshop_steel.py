"""Task 0624a: roof steel – rafters, trusses, purlins – and the ceiling it leaves (core/workshop_steel.py)."""

import pytest

from fresing_render.core import workshop as W
from fresing_render.core import workshop_steel as ST
from workshop_0624_cases import saw, shop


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


@pytest.mark.parametrize("roof,width,want", [("pitched", 20.0, "rafters"), ("mono", 12.0, "rafters"),
                                             ("sawtooth", 30.0, "rafters"), ("flat", 20.0, "trusses"),
                                             ("flat", 15.0, "none"), ("flat", 10.0, "none")])
def test_the_steel_a_new_room_starts_with(roof, width, want):
    """Q2: rafters under sloped roofs, trusses under flat roofs wider than 15 m (a new workshop only)."""
    ws = W.rectangle(30.0, width, 7.0, roof, 20.0 if roof == "sawtooth" else 8.0)
    assert ST.default_steel(ws, "r1") == want
    assert ws.rooms[0].steel == "none"                    # a workshop that exists keeps its look


def test_lowest_reads_the_trusses_and_the_sawtooth_valleys():
    flat = W.rectangle(30.0, 20.0, 8.0, "flat")
    T = W._Topo(flat)
    fr = T.shapes[0].frame
    bare = ST.lowest(flat, "r1", fr.vmin + 2.0, fr.vmax - 2.0)
    flat.rooms[0].steel = "trusses"
    held = ST.lowest(flat, "r1", fr.vmin + 2.0, fr.vmax - 2.0)
    assert bare == pytest.approx(8.0 - 0.3, abs=0.35) and held < bare - 1.0   # under the trusses' bottom chords
    ws = saw(3)
    fr = W._Topo(ws).shapes[0].frame
    valley = min(fr.under(b) for b in fr.breaks)
    whole = ST.lowest(ws, "r1", fr.vmin + 0.5, fr.vmax - 0.5)
    assert whole <= valley + 1e-6                          # a saw-tooth's valleys are inside the band
    one = ST.lowest(ws, "r1", fr.breaks[0] - 0.2, fr.breaks[0] + 0.2)          # round one peak only
    assert one > whole + 0.5


def test_a_cranes_rail_fits_under_the_roof_steel():
    """0623's runway: "as high as fits" now stays under trusses (the lowest thing over the bridge's sweep)."""
    from fresing_render.core import workshop_runway as R
    ws = W.rectangle(30.0, 18.0, 9.0, "flat")
    ws.cranes.append(R.new_entry(ws, "r1"))
    bare = R.plan(ws)[0].rail_fit
    ws.rooms[0].steel = "trusses"
    held = R.plan(ws)[0].rail_fit
    assert held < bare - 0.5
