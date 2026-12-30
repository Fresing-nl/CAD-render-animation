"""Task 0860h: generated yards, quays and fields in the scene (blender/maker_area.py, ops_maker_area.py) – ordinary Outdoor
pieces round the machine that stays where it is, what is the user's asked about and kept, each surface, quay and fence
changed, moved and taken away, a workshop put on the user's own terrain.

    ~/venv/bin/python -m pytest -q tests/test_maker_area.py
"""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (build, maker_area as MA, maker_car_park as CP, maker_coast as MC,  # noqa: E402
                                    maker_roads, maker_scatter as MS, maker_site, maker_terrain as MT, maker_workshop as MW,
                                    ops_maker_area as OA, ops_maker_generate as OG, surroundings as SU)
from fresing_render.core import area_gen as G  # noqa: E402
from fresing_render.core import area_pieces as A  # noqa: E402
from fresing_render.core import roads as R  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(step="test_crane_a"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    OA.forget()
    OG.forget()
    if step:
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step + ".step"), quality="draft") == {"FINISHED"}
    return bpy.context.scene


def places(scene):
    bpy.context.view_layer.update()
    return {r.name: np.array(r.matrix_world) for r in build.model_roots(scene)}


def pick(kind, size="S", **fixed):
    OA.FORM.update(kind=kind, size=size, fixed=dict(fixed), text=None)


def area(scene, kind, number=2, **fixed):
    pick(kind, **fixed)
    return OA.generate(scene, number)


def names(scene):
    return {s.id for s in MT.current(scene).stamps}


@pytest.mark.parametrize("kind", G.KINDS)
def test_the_machine_stays_and_everything_is_an_ordinary_piece(kind):
    sc = fresh()
    was = places(sc)
    line = area(sc, kind)
    now = places(sc)
    assert all(np.array_equal(was[k], now[k]) for k in was), "the machine did not move"
    t = MT.current(sc)
    lo, _hi = build.world_bounds([o for o in sc.objects if o.get(build.PROP_KIND) == "part" and o.type == "MESH"])
    r = MA.record(sc)
    assert abs(float(t.height(*r["at"][:2])) - float(lo[2])) < 0.03, "the ground is at its feet"
    assert "number 2" in line and MA.by_hand(sc) == [] and MA.would_lose(sc) == ("", "")
    assert len(maker_site.buildings(sc)) == len(r["buildings"]) >= 1
    assert {q.id for q in R.roads(t)} >= {G.ROAD} and maker_roads.ribbons(sc)
    assert MS.layers(sc)
    assert sc.fresing.floor == "NONE"
    if kind == "yard":
        assert {G.SLAB, G.FENCE} <= names(sc) and {G.SLAB, G.FENCE} <= set(MA.objects(sc)) and sc.fresing.background == "SKY"
        assert MA._things(sc) and all(ob.get("fr_prop") for ob in set(MA._things(sc)) - set(MA._driven_in(sc)))
    elif kind == "quay":
        assert {G.QUAY, G.SLAB} <= set(MA.objects(sc)) and sc.fresing.background == "SEA"
        q = t.stamp(G.QUAY)
        bpy.context.view_layer.update()
        assert abs(SU.waterline(sc) - q.level) < 2e-3, "the sea stands at the quay's water level"
        assert len(MC.beyond_object(sc).data.vertices) > 100, "the coast goes on beyond the ground"
    else:
        assert G.GRAVEL in names(sc) and sc.fresing.background == "SKY"
    for ob in MA.objects(sc).values():
        assert len(ob.data.polygons) and all(m is not None for m in ob.data.materials)


def test_again_back_and_the_same_number():
    sc = fresh()
    area(sc, "yard", 3)
    first = MA._marks(sc)
    props, layers = len(SU.props(sc)), len(MS.layers(sc))
    OA.again(sc)
    assert MA.record(sc)["number"] == 4 and MA._marks(sc) != first
    OA.back(sc)
    assert MA.record(sc)["number"] == 3 and MA._marks(sc) == first, "the same area as before"
    assert len(SU.props(sc)) == props, "nothing of the other one is left"
    assert len(MS.layers(sc)) == layers, "the plants of the last one went"
    assert OA.back_to(sc)["number"] == 2 and not OA.BACK


def test_from_a_quay_to_a_field_the_sea_goes_again():
    sc = fresh()
    was = sc.fresing.background
    area(sc, "quay", 1)
    assert sc.fresing.background == "SEA"
    area(sc, "field", 1)
    assert sc.fresing.background == "SKY" and MC.beyond_object(sc) is None
    area(sc, "quay", 2)
    MT.remove(sc, put_back=True)
    assert sc.fresing.background == was and not MA.pieces(sc)


def test_what_was_changed_by_hand_is_asked_about():
    sc = fresh()
    area(sc, "yard", 2)
    MA.change(sc, G.FENCE, style="palisade")
    assert MA.by_hand(sc) == [MA._WORDS["pieces"]]
    MA._things(sc)[0].location.x += 0.5
    title, text = MA.would_lose(sc)
    assert title and "fence" in text and "things" in text
    area(sc, "yard", 2)
    assert MA.by_hand(sc) == []


def test_a_terrain_and_a_workshop_of_the_users_own():
    sc = fresh()
    MT.make(sc, 120.0, 120.0, 1.0)
    sc.fresing.maker.tab = "OUTDOOR"
    OG.FORM.update(kind="small", size="S")
    OG.generate(sc, "3")
    mine = maker_site.buildings(sc)[0]
    title, text = MA.would_lose(sc)
    assert title == "Replace what is there?" and "ground" in text and mine.name in text
    assert mine.name not in MA.would_lose(sc, keep_workshop=True)[1]
    assert OA.keeps(sc)
    pick("yard")
    OA.generate(sc, 5)
    kept = maker_site.building(sc, mine.id)
    assert kept is not None and np.allclose(kept.middle, mine.middle) and len(maker_site.buildings(sc)) >= 2
    assert mine.id not in MA.record(sc)["buildings"]
    OA.again(sc)
    assert maker_site.building(sc, mine.id) is not None, "Again takes only its own"
    assert len(maker_site.buildings(sc)) == 1 + len(MA.record(sc)["buildings"])
    OA.FORM["keep"] = False
    assert mine.name in OA.would_lose(sc)[1]
    OA.generate(sc, 5)
    assert maker_site.building(sc, mine.id) is None or mine.id in MA.record(sc)["buildings"]


def test_a_refused_one_changes_nothing():
    sc = fresh()
    area(sc, "field", 2)
    was = MA._marks(sc)
    OA.FORM["text"] = "not a number"
    with pytest.raises(OA.ERRORS):
        OA.generate(sc)
    assert MA._marks(sc) == was
    assert bpy.ops.fresing.area_kind(kind="yard") == {"FINISHED"} and OA.FORM["kind"] == "yard"


def test_a_piece_drawn_changed_moved_and_taken_away():
    sc = fresh(None)
    MT.make(sc, 120.0, 120.0, 1.0)
    base = MT.current(sc).h.copy()
    mk = sc.fresing.maker
    pid = OA.draw_piece(sc, "SURFACE", [(-10, 20), (12, 20), (12, 38), (-10, 38)])
    assert mk.area_pick == pid and mk.area_surface == "CONCRETE" and pid in MA.objects(sc)
    mk.area_surface = "ASPHALT"
    assert MT.current(sc).stamp(pid).surface == "asphalt" and "asphalt" in MA.objects(sc)[pid].data.materials[0].name
    mk.area_edge = "KERB"
    mk.area_z = 0.4
    assert abs(float(MT.current(sc).height(1.0, 29.0)) - 0.4) < 0.05
    MA.move(sc, pid, 5.0, 0.0, 30.0)
    mk.area_edge = "NONE"
    mk.area_surface = "GRAVEL"
    assert pid not in MA.objects(sc), "gravel is the ground itself"
    fid = OA.draw_piece(sc, "FENCE", [(-30, -30), (30, -30), (30, 10)])
    assert "gone" not in OA.gate_at(sc, 0.0, -29.0) and len(MT.current(sc).stamp(fid).gates) == 1
    assert "gone" in OA.gate_at(sc, 0.5, -30.0) and not MT.current(sc).stamp(fid).gates
    mk.area_style = "PALISADE"
    q = OA.draw_piece(sc, "QUAY", [(-50, -40), (50, -40)], water=(0, -55))
    assert MT.current(sc).height(0.0, -50.0) < -3.0
    mk.area_wall = "SHEET"
    assert len(OA.rows(sc)) == 3 and all(OA.name_of(sc, s) for s in OA.rows(sc))
    for pid in (pid, fid, q):
        mk.area_pick = pid
        assert bpy.ops.fresing.area_remove() == {"FINISHED"}
    assert np.array_equal(MT.current(sc).h, base) and not MA.objects(sc), "the ground is as it was"


def test_saved_and_opened_again(tmp_path):
    sc = fresh()
    area(sc, "quay", 3)
    marks, tris = MA._marks(sc), {k: len(o.data.polygons) for k, o in MA.objects(sc).items()}
    path = str(tmp_path / "area.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert MA.record(sc)["number"] == 3 and MA._marks(sc) == marks and MA.by_hand(sc) == []
    assert {k: len(o.data.polygons) for k, o in MA.objects(sc).items()} == tris
    assert len(MC.beyond_object(sc).data.vertices) > 100
    assert OA.number_now(sc) == "3" and (OA._fill(sc) or OA.FORM["kind"] == "quay")
    OA.again(sc)
    assert MA.record(sc)["number"] == 4


def test_a_workshop_put_on_the_users_terrain():
    sc = fresh(None)
    MT.make(sc, 200.0, 200.0, 1.0)
    maker_roads.add(sc, "road", [(-98, -92), (0, -88), (98, -92)], rid="mine")
    sc.fresing.maker.tab = "OUTDOOR"
    OG.FORM.update(kind="machine", size="S")
    OG.generate(sc, "2")
    line = MA.workshop_down(sc)
    b = maker_site.buildings(sc)[0]
    t = MT.current(sc)
    assert "nearest road" in line and f"way {b.id}" in {q.id for q in R.roads(t)} and t.stamp(f"pad {b.id}") is not None
    n = len(t.stamps)
    assert bpy.ops.fresing.area_workshop() == {"FINISHED"} and len(MT.current(sc).stamps) == n, "again: laid anew, not twice"
    way = next(q for q in R.roads(MT.current(sc)) if q.id == f"way {b.id}")
    x, y = way.points[0][0] * 0.7 + way.points[1][0] * 0.3, way.points[0][1] * 0.7 + way.points[1][1] * 0.3
    CP.add(sc, x=x, y=y, turn=0.3, length=16.0, width=12.0, surface="gravel", lamps=False)
    off = MA._in_the_way(sc)
    assert len(off) == 1 and abs(sum(p[0] for p in off[0]) / len(off[0]) - x) < 0.1 and abs(sum(p[1] for p in off[0]) / len(off[0]) - y) < 0.1
    assert bpy.ops.fresing.area_workshop() == {"FINISHED"}
    way = next(q for q in R.roads(MT.current(sc)) if q.id == f"way {b.id}")
    assert min(math.dist(q[:2], (x, y)) for q in way.points) > 8.0, "round the car park"


def test_a_gravel_car_park_and_a_light_mast():
    sc = fresh(None)
    pid = CP.add(sc, surface="gravel", fill=0.5, lamps=False)
    ob = CP.objects(sc, pid)[(pid, "park")]
    used = {ob.data.materials[p.material_index].name for p in ob.data.polygons}
    assert "FR car park kerb" in used and not {n for n in used if "asphalt" in n or "concrete" in n}, "the ground itself is the car park"
    mast = SU.add_prop(sc, "LAMP_MAST")
    assert 11.5 < mast.dimensions.z < 12.5


# ---- the pages

def _draw(sc, more=True):
    from fresing_render.blender import ui_maker_outdoor as UO
    from test_blender import FakeLayout
    errors = []
    lay = FakeLayout(errors)
    sc.fresing.maker.tab, sc.fresing.maker.mode = "OUTDOOR", "MORE" if more else "SIMPLE"
    UO.draw(lay, bpy.context)
    assert errors == []
    return lay


def test_the_pages_draw_in_every_state():
    from fresing_render.blender import ui_maker_area as UA
    sc = fresh()
    for on in (False, True):
        OA.OPEN["on"] = on
        _draw(sc)
        _draw(sc, False)
    area(sc, "yard", 2)
    for st in OA.rows(sc):
        sc.fresing.maker.area_pick = st.id
        _draw(sc)
        _draw(sc, False)
    OA.OPEN["on"] = False
    mk = sc.fresing.maker
    for w in G.WISHES:
        assert getattr(mk, "area_w_" + w.key) == "ANY"
    mk.area_w_store = "NO"
    mk.area_w_containers = "N3"
    assert OA.fixed() == {"store": False, "containers": 3} and "2 wishes" in OA.held_words()
    mk.area_w_containers = "ANY"
    mk.area_w_store = "ANY"
    assert OA.fixed() == {}
    assert mk.area_busy == 50
    mk.area_busy = 80
    assert OA.fixed() == {"busy": 80} and OA.held_words() == "all as they come", "the slider is no wish"
    assert all(__import__("os").path.isfile(UA.picture_file(k)) for k in G.KINDS)
