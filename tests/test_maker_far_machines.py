"""0820c – Buildings that open up for a machine or a door."""

SECS = 57      # until a run has recorded it (task 1022)

import math

import bpy
import numpy as np

from fresing_render.core import workshop as W
from fresing_render.core import workshop_doors as D
from fresing_render.core import workshop_far as F
from test_maker_far import HALLS, faces_of, fresh, mods, site
from test_maker_far import _registered  # noqa: F401 – autouse fixture

SPLIT_FROM = "test_maker_far"


def test_a_machine_that_comes_in_sets_its_building_apart(monkeypatch):
    MF, MW, _LF = mods()
    from fresing_render.blender import maker_doors as MD
    from fresing_render.blender import maker_site as MS
    sc = site()
    name = MF.joined(sc)["b1r1"]
    x, y = MS.building(sc, next(b.id for b in MS.buildings(sc) if "b1r1" in b.rooms)).middle
    monkeypatch.setattr(MS, "_machine_points", lambda scene: [(None, (x, y))])
    monkeypatch.setattr(MF, "_stood_on", lambda scene: [])
    assert MF.follow(sc) == 1
    assert name not in MW.objects(sc) and "wall b1wAB" in MW.objects(sc)
    assert len(MF.joined(sc)) == HALLS - 1
    assert {d[MD.DOOR_TAG] for d in MD.doors(sc)} == {o.id for o in MW.get(sc).openings
                                                      if o.id.startswith("b1o") and D.opens(o)}
    assert MF.follow(sc) == 0
    monkeypatch.setattr(MS, "_machine_points", lambda scene: [])
    MW.set_room(sc, "b1r1", eaves=5.5)                       # it stays apart until everything is made again
    assert "wall b1wAB" in MW.objects(sc)
    MW.build(sc)
    assert MF.joined(sc)["b1r1"] == name and not MD.doors(sc)


def test_open_the_doors_hangs_the_picked_buildings_doors():
    MF, MW, _LF = mods()
    from fresing_render.blender import maker_doors as MD
    sc = site()
    MW.state(sc)["pick"] = "opening b2o1"
    assert bpy.ops.fresing.maker_open_doors() == {"FINISHED"}
    assert MD.doors(sc) and all(d[MD.DOOR_TAG].startswith("b2") for d in MD.doors(sc))
    MW.build(sc)                                             # a lead motion moves them: they stay hung
    assert all(d[MD.DOOR_TAG].startswith("b2") for d in MD.doors(sc)) and MD.doors(sc)


def test_a_wall_of_a_far_building_is_hit_through_its_roof():
    from mathutils import Vector
    MF, MW, _LF = mods()
    sc = site()
    ob = MW.objects(sc)[MF.joined(sc)["b1r1"]]
    ws = MW.get(sc)
    (ax, ay), (bx, by) = (ws.nodes[k] for k in (ws.wall("b1wBC").a, ws.wall("b1wBC").b))
    cx, cy = (np.array([ws.nodes[k] for k in ws.rooms[0].nodes]).mean(axis=0))
    to = Vector(((ax + bx) / 2, (ay + by) / 2, ws.rooms[0].level + 2.0))
    start = to + (Vector((cx, cy, to.z)) - to).normalized() * 6.0 + Vector((0.0, 0.0, 30.0))
    ok, _p, _n, face = ob.ray_cast(start, (to - start).normalized())
    assert ok and not MF.part_at(ob.data, face).startswith("wall ")                   # (the roof is in front)
    got = MF.ray_to_wall(ob, start, to - start)
    assert got is not None

    def off(w):
        (ax, ay), (bx, by) = ws.nodes[w.a], ws.nodes[w.b]
        L = math.hypot(bx - ax, by - ay)
        return abs((got[0].x - ax) * (by - ay) - (got[0].y - ay) * (bx - ax)) / L
    assert min(off(w) for w in ws.walls if w.id.startswith("b1w")) < 0.4


def test_the_weather_reaches_a_far_building():
    MF, MW, _LF = mods()
    from fresing_render.blender import maker_looks, ui_maker_looks
    sc = site()
    maker_looks.set_weather(sc, "old")
    assert "FR" or ui_maker_looks
    for ob in MW.objects(sc).values():
        used = {p.material_index for p in ob.data.polygons}
        assert {ob.data.materials[i].get("fr_ws_age") for i in used} == {"old"}



def test_one_building_changed_while_a_machine_came_into_another(monkeypatch):
    MF, MW, _LF = mods()
    from fresing_render.blender import maker_site as MS
    sc = site()
    x, y = next(b for b in MS.buildings(sc) if "b2r1" in b.rooms).middle
    monkeypatch.setattr(MS, "_machine_points", lambda scene: [(None, (x, y))])
    MW.set_room(sc, "b1r1", eaves=5.5)                       # nobody told the workshop about the machine
    assert "wall b2wAB" in MW.objects(sc) and "b2r1" not in MF.joined(sc) and "b1r1" in MF.joined(sc)
    a = sorted((round(f[1]), round(f[2]), f[0]) for f in faces_of(sc))
    ws = W.from_data(W.to_data(MW.get(sc)))
    sc = fresh()
    MW.new_from(sc, ws)
    assert a == sorted((round(f[1]), round(f[2]), f[0]) for f in faces_of(sc))


def test_from_eight_buildings_to_seven_and_back():
    MF, MW, _LF = mods()
    from fresing_render.blender import maker_site as MS
    sc = site(F.MANY)
    assert len(set(MF.joined(sc).values())) == F.MANY
    b = next(b for b in MS.buildings(sc) if "b8r1" in b.rooms)
    def edit(ws):
        for w in [w for w in ws.walls if w.id in b.walls]:
            ws.openings = [o for o in ws.openings if o.wall != w.id]
            ws.walls.remove(w)
        ws.rooms = [r for r in ws.rooms if r.id not in b.rooms]
        used = {k for w in ws.walls for k in (w.a, w.b)}
        ws.nodes = {k: p for k, p in ws.nodes.items() if k in used}
    MW._change(sc, edit)
    assert not MF.joined(sc) and "wall b1wAB" in MW.objects(sc) and not [n for n in MW.objects(sc) if n.startswith("building")]
    n = len(MW.objects(sc))
    MS.add(sc, "store", 300.0, 0.0, 0.0)
    assert len(set(MF.joined(sc).values())) == 1 and len(MW.objects(sc)) == n + 1
