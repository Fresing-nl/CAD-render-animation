"""1031c. Check the names used by both planners against the real drawing callbacks."""

SECS = 14      # until a run has recorded it (task 1022)
import json

import bpy  # noqa: F401
import pytest

from fresing_render.core import garden_things as G, place_catalogue as C, place_land, place_street


@pytest.mark.parametrize("planner,folder", [(place_street, "street_things"), (place_land, "land_things")])
def test_every_wanted_kind_has_a_drawing_on_its_own_shelf(planner, folder):
    for kind in planner.RULES["wanted"]:
        ask = C.street(kind, "DE") if planner is place_street else C.land(kind, dict(crop="maize", stage="growing"))
        assert ask["thing"] in G.things(folder)
        assert G.info(ask).outline and len(G.draw(ask, "far")["T"])
    assert C.street("bench", "DE")["thing"] == "street_bench"
    assert C.land("bench", {})["thing"] == "wayside_bench"
    assert C.land("swing", {})["thing"] == "play_swing"


def test_region_speed_and_crop_choices_are_never_guessed_over_a_mapped_value():
    assert C.street("speed", "DE", "80")["limit"] == "80"
    assert C.street("speed", "DE", "60") is None
    assert C.street("stop_flag", "GB")["country"] == "GB"
    assert C.street("bin", "JP")["country"] == "JP"
    for crop in {c for row in place_land.RULES["crops"].values() for c in row} | {"grass", "shed"}:
        for phase, level in (("sown", "young"), ("growing", "high"), ("harvested", "stubble")):
            ask = C.land("crop", dict(crop=crop, stage=phase))
            if crop in ("barley", "oats", "rice", "soy", "shed"):
                assert ask is None
            else:
                assert ask["thing"] == crop and ask["stage"] == level


def test_the_planners_resolve_requests_without_moving_them_into_the_drawable_list():
    from test_place_land import plot
    from test_place_street import mapped
    pl, source = plot(landuse="farmland", crop="wheat")
    field = place_land.build(pl, source=source, month=6)
    crop, = [r for r in field["requests"] if r["kind"] == "crop"]
    assert crop["ask"]["thing"] == "wheat" and crop["ask"]["stage"] == "high"
    signs = mapped(lambda m: m.street([(-150, 0), (150, 0)], "residential", maxspeed="50"), country="DE")
    speed, = [r for r in signs["requests"] if r["kind"] == "speed"]
    assert speed["ask"]["country"] == "DE" and speed["ask"]["limit"] == "50"
    for plan in field, signs:
        assert json.loads(json.dumps(plan)) == plan
        assert not set(plan["wanted"]).intersection(p["kind"] for p in plan["pieces"])


def test_street_furniture_uses_the_right_model_and_keeps_the_planned_pose(monkeypatch):
    from test_place_street import straight
    from fresing_render.core import place_things as TH
    from fresing_render.blender import maker_things as MK

    pl = straight()
    rows = [dict(kind=k, id=str(i), road="", place=[i*12., 12., 0.], turn=.46, profile="JP")
            for i, k in enumerate(("bin", "cabinet", "skip"))]
    monkeypatch.setattr(place_street, "build", lambda *a, **kw: dict(pieces=rows))
    done = TH.street(pl, None, None, "USUAL")
    assert len(done.things) == 3 and not done.later
    for p, th, name in zip(rows, done.things, ("collection_bin", "electric_cabinet", "street_skip")):
        assert th.id == p["id"] and th.turn == p["turn"] and th.at[:2] == tuple(p["place"][:2])
        ask = C.street(p["kind"], "JP")
        assert ask["thing"] == name
        me = MK._mesh(th.shape)
        try:
            assert len(me.polygons) == len(G.draw(ask)["T"]) and not me.validate()
        finally:
            bpy.data.meshes.remove(me)


def test_planning_needs_no_blender():
    import subprocess
    import sys

    code = """
import sys
sys.modules['mathutils'] = None
from fresing_render.core import place_catalogue as c
assert c.street("bench", "NL")["thing"] == "street_bench"
assert c.land("swing", {})["thing"] == "play_swing"
"""
    subprocess.run([sys.executable, "-c", code], check=True)


def test_mapped_and_edited_bins_reserve_the_actual_regional_model():
    from test_place_street import mapped

    def draw(m):
        m.street([(-150, 0), (150, 0)], "residential", maxspeed="60")
        m.node((-40, 5), amenity="waste_basket")
        m.node((-38.7, 5), amenity="waste_basket")

    def bins(plan):
        return [p for p in plan["pieces"] if p["kind"] == "bin" and p["source"] == "sure"]

    assert len(bins(mapped(draw, country="NL"))) == 2
    jp = mapped(draw, country="JP")
    assert len(bins(jp)) == 1
    assert next(q for q in jp["requests"] if q["kind"] == "speed")["ask"] is None
    first, = bins(jp)
    assert len(bins(mapped(draw, country="JP", edits={first["id"]: first}))) == 1
