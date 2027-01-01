"""Task 0860h: generated yards, quays and fields in the scene (blender/maker_area.py, ops_maker_area.py) – ordinary Outdoor
pieces round the machine that stays where it is, what is the user's asked about and kept, each surface, quay and fence
changed, moved and taken away, a workshop put on the user's own terrain.

    ~/venv/bin/python -m pytest -q tests/test_maker_area.py
"""

SECS = 130      # until a run has recorded it (task 1022)

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (build, maker_area as MA, maker_car_park as CP, maker_coast as MC,  # noqa: E402
                                    maker_roads, maker_scatter as MS, maker_site, maker_terrain as MT,
                                    ops_maker_area as OA, ops_maker_generate as OG, surroundings as SU)
from fresing_render.core import area_gen as G  # noqa: E402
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
