"""Task 0624a: saw-tooth roofs (core/workshop.py, workshop_looks.py) – pure Python, no Blender."""

import pytest

from fresing_render.core import workshop as W
from workshop_0624_cases import flat_convex as _flat_convex
from workshop_0624_cases import saw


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


def test_sawtooth_glazing_is_clear_glass_and_other_roof_lights_stay():
    """Q1: the glazing of a saw-tooth roof is clear glass; a pitched roof's roof lights keep 0621's look."""
    from fresing_render.core import workshop_looks as WL
    ws = saw(3)
    ctx = WL.Context(ws)
    glass = ctx.face("roof r1", "roof_light", "")
    assert glass.look.id == WL.SAW_GLASS
    assert WL.resolve("roof_light", "", eaves=7.0, roof="pitched").look.id != WL.SAW_GLASS


def test_a_room_made_sawtooth_names_its_roof_walls_and_steel():
    ws = W.rectangle(32.0, 24.0, 7.0, "pitched", 10.0)
    ws.rooms[0].steel = "rafters"
    ws.rooms[0].roof, ws.rooms[0].pitch = "sawtooth", 25.0
    names = W.changes(ws, room="r1")
    assert {"roof r1", "trim r1", "steel r1"} <= names
    assert {n for n in names if n.startswith("wall ")} == {n for n in W.part_names(ws) if n.startswith("wall ")}
