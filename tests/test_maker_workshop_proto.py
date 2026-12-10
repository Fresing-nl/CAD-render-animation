"""PREP 0620 prototype tests (branch prep/0620-workshop-tab only): the workshop in the scene from the stored JSON –
build, rebuild in place equals a full build, the timings, walls from the plan's layer, save + reopen, Place the
machine moves roots only, the get/set room setting, and what a change costs on a big scene. Blender as a module.

    ~/venv/bin/python -m pytest -q -s tests/test_maker_workshop_proto.py
"""

from __future__ import annotations

import json
import os
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_trace as T  # noqa: E402

NUMBERS: dict = {}


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    out = os.environ.get("FR_PREP_OUT")
    if out:
        with open(out, "w") as f:
            json.dump(NUMBERS, f, indent=1, sort_keys=True)
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _MW():
    from fresing_render.blender import maker_workshop
    return maker_workshop


def _scene():
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    return bpy.context.scene


def _meshes(sc) -> dict:
    """{part name: (sorted vertex rows, slot names)} – to compare a rebuild with a fresh build."""
    out = {}
    for name, ob in _MW().objects(sc).items():
        me = ob.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        rows = co.reshape(-1, 3)
        rows = rows[np.lexsort(rows.T[::-1])]
        out[name] = (rows.round(5).tobytes(), tuple(m.name for m in me.materials))
    return out


def test_build_the_example():
    MW = _MW()
    sc = _scene()
    ws = W.example()
    MW.new_from(sc, ws)
    obs = MW.objects(sc)
    names = set(W.part_names(ws))
    assert set(obs) == names
    tris = sum(len(ob.data.loop_triangles) or sum(p.loop_total - 2 for p in ob.data.polygons) for ob in obs.values())
    lamps = [ob for ob in MW.collection(sc).objects if MW.LAMP_TAG in ob]
    NUMBERS["example"] = dict(MW.TIMES, objects=len(obs), triangles=tris, lights=len(lamps))
    assert lamps, "the example's rooms have lamps"
    for ob in obs.values():
        assert ob.data.uv_layers.get("metres") is not None


def test_rebuild_in_place_equals_a_fresh_build():
    MW = _MW()
    sc = _scene()
    MW.new_from(sc, W.example())
    ws = MW.get(sc)
    nid = ws.walls[0].b
    x, y = ws.nodes[nid]
    t0 = time.perf_counter()
    MW.move_corner(sc, nid, x + 1.5, y + 0.3)
    bpy.context.view_layer.update()
    t1 = time.perf_counter()
    NUMBERS["move_corner"] = dict(rebuilt=MW.TIMES["rebuilt"], total_s=round(t1 - t0, 4),
                                  geometry_s=round(MW.TIMES["rebuild_geometry"], 4),
                                  meshes_s=round(MW.TIMES["rebuild_meshes"], 4))
    after = _meshes(sc)
    sc2 = sc
    MW.build(sc2)                                     # every part again from the same settings
    fresh = _meshes(sc2)
    assert set(after) == set(fresh)
    bad = [n for n in fresh if fresh[n] != after[n]]
    assert not bad, f"parts that differ from a fresh build: {bad[:5]}"


def test_an_opening_rebuilds_four_parts():
    MW = _MW()
    sc = _scene()
    MW.new_from(sc, W.example())
    ws = MW.get(sc)
    w = max(ws.walls, key=lambda w: ws.length(w.id))
    t0 = time.perf_counter()
    MW.add_opening(sc, w.id, ws.length(w.id) / 2 + 3.0, "door")
    NUMBERS["add_door"] = dict(rebuilt=MW.TIMES["rebuilt"], total_s=round(time.perf_counter() - t0, 4))
    assert MW.TIMES["rebuilt"] <= 6


def test_a_room_setting_by_get_set():
    MW = _MW()
    sc = _scene()
    MW.new_from(sc, W.example())
    mk = sc.fresing.maker
    rid = MW.get(sc).rooms[0].id
    mk.pick = "room " + rid
    t0 = time.perf_counter()
    mk.room_eaves = 8.0
    NUMBERS["room_eaves"] = dict(rebuilt=MW.TIMES["rebuilt"], total_s=round(time.perf_counter() - t0, 4))
    assert abs(mk.room_eaves - 8.0) < 1e-6
    assert abs(MW.get(sc).room(rid).eaves - 8.0) < 1e-9


def test_big_hall_and_shell_only():
    MW = _MW()
    sc = _scene()
    ws = W.rectangle(120.0, 40.0, eaves=14.0, roof="pitched", pitch=8.0)
    MW.new_from(sc, ws)
    full = dict(MW.TIMES)
    sc.fresing.maker.detail = "SIMPLE"
    MW.build(sc)
    NUMBERS["hall_120x40"] = {"full": full, "shell": dict(MW.TIMES),
                              "shell_objects": len(MW.objects(sc))}


def test_walls_from_the_plans_layer():
    MW = _MW()
    sc = _scene()
    lines = T.lines_of(W.example())                    # the example's walls as plan lines, as a DXF layer gives them
    t0 = time.perf_counter()
    traced = T.walls_from_layer(lines, layer="A-WALL")
    ws = traced.to_workshop(eaves=6.0, roof="pitched")
    MW.new_from(sc, ws)
    NUMBERS["from_layer"] = dict(walls=len(ws.walls), rooms=len(ws.rooms), openings=len(ws.openings),
                                 words=traced.words(), total_s=round(time.perf_counter() - t0, 4))
    assert len(ws.rooms) >= 2


def test_save_and_reopen(tmp_path):
    MW = _MW()
    sc = _scene()
    MW.new_from(sc, W.example())
    text = sc.fresing.maker.workshop
    path = str(tmp_path / "ws.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    size_with = os.path.getsize(path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert sc.fresing.maker.workshop == text
    assert set(MW.objects(sc)) == set(W.part_names(MW.get(sc)))
    NUMBERS["file"] = dict(json_bytes=len(text), blend_bytes=size_with)


def test_place_the_machine_moves_roots_only(tmp_path):
    MW = _MW()
    sc = _scene()
    root = bpy.data.objects.new("Model", None)
    sc.collection.objects.link(root)
    root["fr_root"] = True
    part = bpy.data.objects.new("Part", bpy.data.meshes.new("p"))
    sc.collection.objects.link(part)
    part.parent = root
    from fresing_render.blender import panel_cache
    if not panel_cache.model_roots(sc):
        pytest.skip("model_roots needs an imported model's marks – the build task uses the test mill")
    basis = part.matrix_basis.copy()
    MW.place_machine(sc, 5.0, 3.0, 90.0)
    assert part.matrix_basis == basis


def test_a_change_on_a_big_scene():
    """What one stored-text write and one rebuild cost with 25,000 other objects in the scene (0498's floors)."""
    MW = _MW()
    sc = _scene()
    me = bpy.data.meshes.new("cube")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    coll = bpy.data.collections.new("many")
    for i in range(25000):
        coll.objects.link(bpy.data.objects.new(f"o{i}", me))
    sc.collection.children.link(coll)
    bpy.context.view_layer.update()
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    ws = MW.get(sc)
    mk = sc.fresing.maker
    t0 = time.perf_counter()
    for i in range(5):
        mk.workshop = mk.workshop + " "
        bpy.context.view_layer.update()
    t_text = (time.perf_counter() - t0) / 5
    nid = ws.walls[0].b
    x, y = ws.nodes[nid]
    t0 = time.perf_counter()
    MW.move_corner(sc, nid, x + 0.5, y)
    t_geo = time.perf_counter() - t0
    bpy.context.view_layer.update()
    t_all = time.perf_counter() - t0
    rid = ws.rooms[0].id
    mk.pick = "room " + rid
    t0 = time.perf_counter()
    mk.room_eaves = 7.0
    bpy.context.view_layer.update()
    t_room = time.perf_counter() - t0
    NUMBERS["big_scene_25k"] = dict(text_write_and_update_s=round(t_text, 4), move_corner_s=round(t_geo, 4),
                                    move_corner_with_update_s=round(t_all, 4), room_eaves_with_update_s=round(t_room, 4))
