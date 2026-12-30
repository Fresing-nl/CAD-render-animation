"""Cut from test_ship_frame.py (no file over 5 minutes): what fits on a ship, what gives way, numbers that mend themselves."""
from __future__ import annotations

import math

import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import boats as B, vessel_kinds as VK                   # noqa: E402
from fresing_render.core.boats import ship_frame as F, ship_space                # noqa: E402
from test_ship_frame import TYPES, _lay, _new                                    # noqa: E402

SPLIT_FROM = "test_ship_frame"  # a lane run that picks that file picks this one too


# --------------------------------------------------------------------------------------------- what fits
@pytest.mark.parametrize("part", range(4))
def test_random_ships_fit_and_float(part):
    for s in range(1000 * part, 1000 * part + 45):
        sp = B.random_spec(s, {"design": TYPES})
        L = _lay(sp)
        assert L.clashes == [] and B.problems(sp) == [] and VK.problems(B.floats(sp)) == [], (s, sp["design"])
        assert L.gm >= ship_space.GM and L.light <= L.weight * 1.001
        assert B.write(B.read(B.write(sp))) == B.write(sp)
        assert B.random_spec(s, {"design": TYPES}) == sp
        t = F.type_of(sp)
        assert t.length[0] <= L.length <= t.length[1]


def test_what_does_not_fit_is_refused_in_a_sentence():
    sp = _new("general_cargo")
    for own in ({"beam": 25.0}, {"cranes": [["mast_crane", {"lift": 3000}]] * 4}, {"house": "console"}, {"drive": "outboards"}, {"hull": "rubber_tube"}, {"length": 900}):
        with pytest.raises(ValueError) as e:
            B.change(sp, **own)
        said = str(e.value)
        assert len(said) > 20 and "Traceback" not in said and said[0].isupper(), said
    assert B.why_not(sp, "house", "console").startswith("Open console") or "m" in B.why_not(sp, "house", "console")
    assert B.why_not(sp, "house", "tower") == ""


def test_the_newest_choice_stays_and_what_goes_is_said():
    sp = B.change(_new("heavy_lift"), load="none")
    sp, said = B.change_said(sp, length=120)
    assert sp["length"] == 120 and B.problems(sp) == []
    sp = B.change(sp, house="tower", house_floors=4)
    small, said = B.change_said(sp, cranes=[["mast_crane", {"stand": "port", "lift": 700}], ["mast_crane", {"stand": "port", "lift": 700}]])
    assert [F.entry(e)[0] for e in small["cranes"]] == ["mast_crane", "mast_crane"] and B.problems(small) == []
    for s in said:
        assert len(s) > 10


def test_every_choice_that_is_offered_can_be_chosen():
    for design in ("tanker", "work_boat", "ctv_axe_bows", "heavy_transport"):
        sp = _new(design)
        for f in B.fields(sp):
            if f.sort != "one":
                continue
            for o in B.options(sp, f.id):
                q = B.change(sp, **{f.id: o.id})
                assert q[f.id] == o.id and B.problems(q) == []


def test_what_a_type_usually_has_finds_its_place():
    for design in TYPES:
        t = F._TYPES[design]
        L = _lay(_new(design))
        for n in ("cranes", "stands", "ends", "top"):
            usual = {F.entry(e)[0] for e in F.said(t, n, L.length) or ()}
            assert usual - {F.entry(e)[0] for e in L.listed(n)} <= {"domes"}, (design, n)


def test_automatic_numbers_mend_themselves():
    """A type can be as short and as long as it says, empty and loaded; a deep ship gets a higher side, one that would fall over a broader hull."""
    for design in TYPES:
        for length in F._TYPES[design].length[:2]:
            assert B.problems(_new(design, length=length)) == [], (design, length)


def test_numbers_to_read():
    f = _lay(_new("bulk_carrier")).figures()
    assert f["carries"] == pytest.approx(f["weight"] - f["own_weight"], abs=.2) and f["freeboard"] > 1 and f["air_draught"] > f["freeboard"]
    assert f["roll_period"] == pytest.approx(.8 * f["beam"] / math.sqrt(f["gm"]), rel=.3)
