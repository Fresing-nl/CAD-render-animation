"""Task 0701 (fix wave 14 Dec): the floor plan safe and fast, and the terrain's small fixes – each test failed on
``main`` before the task.

- a DXF whose blocks repeat in arrays inside arrays is refused in one sentence (0666 A3: 39.7 M lines in 25 s);
- the plan's X / Y / Turn / Scale / Fade are get / set fields (0666 A5) that a project saved before reads the same,
  and a typed X / Turn / Scale moves the walls drawn over the plan with it (0666 A6);
- Set the scale's snap and Draw walls' plan lines are kept per plan (0666 A4: the packed DXF read at every mouse
  move) – and never kept for another plan or page;
- Load plan…'s file browser opens on a folder, no file name filled in (0665 row 22);
- Remove terrain puts back the floor and the studio background Make took (0666 C11); Make names a light look it
  changed (0665 row 17);
- painted ground shows in the solid view: each face has a material in its slot's colour (0665 row 19);
- Make measures the model from the kept bounds, not a pass over every part (0669 G7).

    ~/venv/bin/python -m pytest -q tests/test_plan_terrain_0701.py
"""

from __future__ import annotations

import math
import os
import time

import numpy as np
import pytest

from fresing_render.core import dxf_read

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    MT().register()
    yield
    MT().unregister()
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def MT():
    from fresing_render.blender import maker_terrain
    return maker_terrain


def MP():
    from fresing_render.blender import maker_plan
    return maker_plan


def MW():
    from fresing_render.blender import maker_workshop
    return maker_workshop


def _scene():
    from fresing_render.blender import panel_cache, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MT().forget()
    MW().forget()
    panel_cache.drop()
    return bpy.context.scene


# ------------------------------------------------------------------------------------------------ the DXF cap

def _bomb(levels: int) -> str:
    """A circle in a block, a 30 x 30 array of it in a second block, a 30 x 30 array of that … (0666's proof)."""
    out = ["0", "SECTION", "2", "HEADER", "9", "$INSUNITS", "70", "4", "0", "ENDSEC", "0", "SECTION", "2", "BLOCKS",
           "0", "BLOCK", "2", "B0", "10", "0", "20", "0", "70", "0", "0", "CIRCLE", "8", "0", "10", "0", "20", "0",
           "40", "100", "0", "ENDBLK"]
    for k in range(1, levels + 1):
        out += ["0", "BLOCK", "2", f"B{k}", "10", "0", "20", "0", "70", "0", "0", "INSERT", "8", "0", "2", f"B{k - 1}",
                "10", "0", "20", "0", "70", "30", "71", "30", "44", "300", "45", "300", "0", "ENDBLK"]
    out += ["0", "ENDSEC", "0", "SECTION", "2", "ENTITIES", "0", "INSERT", "8", "A-WALL", "2", f"B{levels}", "10", "0",
            "20", "0", "0", "ENDSEC", "0", "EOF"]
    return "\n".join(out) + "\n"


def test_a_dxf_over_the_cap_is_refused_in_one_sentence():
    d = dxf_read.read_text(_bomb(1))                     # 900 circles: fine
    assert 0 < len(d.segments) <= dxf_read.MOST_LINES
    t0 = time.perf_counter()
    with pytest.raises(dxf_read.DxfError) as e:
        dxf_read.read_text(_bomb(2))                     # 810,000 circles: ~40 M lines
    took = time.perf_counter() - t0
    msg = str(e.value)
    assert "2,000,000 lines" in msg and "\n" not in msg and "Traceback" not in msg
    assert took < 10.0, took


def test_an_array_of_empty_blocks_is_refused_too():
    """Copies that draw nothing still cost: 10,000 x 10,000 x … of an empty block never ends without a cap."""
    out = ["0", "SECTION", "2", "BLOCKS", "0", "BLOCK", "2", "E0", "10", "0", "20", "0", "70", "0", "0", "ENDBLK"]
    for k in range(1, 4):
        out += ["0", "BLOCK", "2", f"E{k}", "10", "0", "20", "0", "70", "0", "0", "INSERT", "8", "0", "2", f"E{k - 1}",
                "10", "0", "20", "0", "70", "100", "71", "100", "44", "1", "45", "1", "0", "ENDBLK"]
    out += ["0", "ENDSEC", "0", "SECTION", "2", "ENTITIES", "0", "INSERT", "8", "0", "2", "E3", "10", "0", "20", "0",
            "0", "LINE", "8", "A", "10", "0", "20", "0", "11", "1000", "21", "0", "0", "ENDSEC", "0", "EOF"]
    t0 = time.perf_counter()
    with pytest.raises(dxf_read.DxfError):
        dxf_read.read_text("\n".join(out) + "\n")
    assert time.perf_counter() - t0 < 10.0


def test_load_plan_refuses_it_and_keeps_the_plan_that_was_there(tmp_path):
    sc = _scene()
    MP().set_up_test(sc, str(tmp_path), "DXF")
    before = len(MP().floor_lines(sc))
    bomb = tmp_path / "bomb.dxf"
    bomb.write_text(_bomb(2))
    with pytest.raises(dxf_read.DxfError):
        MP().load(sc, str(bomb))
    assert MP().has_plan(sc) and len(MP().floor_lines(sc)) == before


# ------------------------------------------------------------------------------------------------ the plan's fields

def test_the_plan_fields_are_get_set_and_read_an_older_project_the_same():
    import inspect
    import re
    from fresing_render.blender import props
    src = inspect.getsource(props.FRPlan)
    for name in ("unit_m", "turn", "x", "y", "fade"):
        m = re.search(rf"\n    {name}: FloatProperty\((.*?)\)\n    \w", src, re.S)
        assert m, name
        assert "update=" not in m.group(1) and "get=" in m.group(1) and "set=" in m.group(1), name
    sc = _scene()
    p = MP().state(sc)
    assert (p.unit_m, p.turn, p.x, p.y) == (1.0, 0.0, 0.0, 0.0) and abs(p.fade - 0.85) < 1e-6
    p["x"], p["fade"] = 3.5, 0.4                          # what a project saved before 0701 holds
    assert p.x == 3.5 and abs(p.fade - 0.4) < 1e-6
    p.unit_m = -1.0
    assert p.unit_m > 0


def _walls(sc, tmp_path):
    MP().set_up_test(sc, str(tmp_path), "DXF")
    MW().from_layer(sc, "A-WALL")
    ws = MW().get(sc)
    p = MP().state(sc)
    return max(ws.nodes, key=lambda n: math.dist(ws.nodes[n], (p.x, p.y)))      # the corner furthest from the turn


def _corner(sc, k):
    return MW().get(sc).nodes[k]


def test_typed_x_y_turn_and_scale_move_the_walls_with_the_plan(tmp_path):
    sc = _scene()
    k = _walls(sc, tmp_path)
    p = MP().state(sc)
    a0 = _corner(sc, k)
    l0 = MP().floor_lines(sc)[0]
    p.x = p.x + 5.0
    l1 = MP().floor_lines(sc)[0]
    a1 = _corner(sc, k)
    assert abs((l1[1] - l0[1]) - 5.0) < 1e-6
    assert abs((a1[0] - a0[0]) - 5.0) < 1e-4 and abs(a1[1] - a0[1]) < 1e-4
    p.y = p.y - 2.0
    a2 = _corner(sc, k)
    assert abs((a2[1] - a1[1]) + 2.0) < 1e-4
    # turned: the corner keeps its place on the plan (its native point stays the same)
    native = MP().placement(sc).from_floor(*a2)
    p.turn = p.turn + 0.3
    a3 = _corner(sc, k)
    assert math.dist(a3, a2) > 0.1
    back = MP().placement(sc).from_floor(*a3)
    assert math.dist(native, back) < 1e-3
    p.unit_m = p.unit_m * 1.1
    a4 = _corner(sc, k)
    assert math.dist(MP().placement(sc).from_floor(*a4), native) < 1e-3


def test_fade_changes_the_plan_without_moving_anything(tmp_path):
    sc = _scene()
    k = _walls(sc, tmp_path)
    a0 = _corner(sc, k)
    p = MP().state(sc)
    p.fade = 0.3
    assert abs(MP().plan_object(sc).color[3] - 0.3) < 1e-6
    assert _corner(sc, k) == a0


# ------------------------------------------------------------------------------------------------ snap lines kept

def test_set_the_scale_snap_reads_the_packed_dxf_once(tmp_path, monkeypatch):
    sc = _scene()
    MP().set_up_test(sc, str(tmp_path), "DXF")
    MP().snap(sc, (1.0, 2.0), 0.3)
    MP().floor_lines(sc)
    calls = []
    real = MP()._signature
    monkeypatch.setattr(MP(), "_signature", lambda text: calls.append(1) or real(text))
    for k in range(5):
        MP().snap(sc, (1.0 + k, 2.0), 0.3)
    MP().floor_lines(sc)
    assert calls == []


def test_the_kept_lines_follow_the_plan_its_layers_and_a_new_plan(tmp_path):
    from fresing_render.core import dxf
    sc = _scene()
    MP().set_up_test(sc, str(tmp_path), "DXF")
    n_all = len(MP().native_lines(sc))
    p = MP().state(sc)
    p.layers[0].use = not p.layers[0].use              # a layer ticked off: the lines without it
    assert len(MP().native_lines(sc)) != n_all
    w = dxf.Writer({"ONE": (7,)})
    w.line((0, 0), (1000, 0), layer="ONE")
    path = w.write(os.path.join(str(tmp_path), "one line.dxf"))
    MP().load(sc, path)                                   # a new plan (its text gets the same name again)
    assert len(MP().native_lines(sc)) == 1 and len(MP().floor_lines(sc)) == 1
    lay, x0, y0, x1, y1 = MP().floor_lines(sc)[0]
    assert lay == "ONE" and abs(math.hypot(x1 - x0, y1 - y0) - 1.0) < 1e-6
    # a plan the kept lines do not know (an undo brings another one back: its own mark)
    p.text[MP().LINES_ID] = "another"
    assert len(MP().native_lines(sc)) == 1


def test_floor_lines_are_the_plan_lines_on_the_floor(tmp_path):
    sc = _scene()
    MP().set_up_test(sc, str(tmp_path), "DXF")
    place = MP().placement(sc)
    d = MP().drawing(sc)
    want = []
    for lay, x0, y0, x1, y1 in d.only(MP()._ticked(MP().state(sc))):
        a, b = place.to_floor(x0, y0), place.to_floor(x1, y1)
        want.append((lay, a[0], a[1], b[0], b[1]))
    got = MP().floor_lines(sc)
    assert len(got) == len(want)
    assert all(g[0] == w[0] and max(abs(u - v) for u, v in zip(g[1:], w[1:])) < 1e-9 for g, w in zip(got, want))


def test_load_plan_opens_on_a_folder_with_no_file_name(tmp_path):
    from fresing_render.blender import ops_maker_plan
    sc = _scene()
    start = ops_maker_plan.start_path(sc)
    assert start and start.endswith(os.sep) and os.path.isdir(start)
    MP().set_up_test(sc, str(tmp_path), "DXF")
    start = ops_maker_plan.start_path(sc)
    assert os.path.normpath(start) == os.path.normpath(str(tmp_path)) and start.endswith(os.sep)


# ------------------------------------------------------------------------------------------------ the terrain

def _model(sc, at=(0.0, 0.0, 0.0), size=(4.0, 2.0, 3.0), name="Machine"):
    from fresing_render.blender import build, panel_cache
    root = bpy.data.objects.new(name, None)
    root[build.PROP_ROOT] = True
    root[build.PROP_NAME] = name
    root.location = at
    sc.collection.objects.link(root)
    me = bpy.data.meshes.new(name + " body")
    sx, sy, sz = size
    v = [(x, y, z) for z in (0.0, sz) for y in (-sy / 2, sy / 2) for x in (-sx / 2, sx / 2)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f)
    part = bpy.data.objects.new(name + " body", me)
    part[build.PROP_KIND] = "part"
    part[build.PROP_NAME] = name + " body"
    part.parent = root
    sc.collection.objects.link(part)
    bpy.context.view_layer.update()
    panel_cache.drop()
    return root, part


def test_remove_terrain_puts_the_floor_and_the_studio_background_back():
    sc = _scene()
    _model(sc)
    s = sc.fresing
    assert bpy.ops.fresing.light_look(look="DARK") == {"FINISHED"}
    assert (s.floor, s.background) == ("SHADOW", "COLOR")
    MT().make(sc, 64.0, 64.0, 1.0)
    said = MT().take_the_floor(sc)
    assert (s.floor, s.background) == ("NONE", "SKY")
    assert "Dark studio" in said                          # 0665 row 17: the light look's change is named
    MT().make(sc, 96.0, 96.0, 1.0)                        # made again: what was taken is still known
    MT().take_the_floor(sc)
    assert MT().remove(sc)
    assert (s.floor, s.background) == ("SHADOW", "COLOR")
    assert "back" in MT().SAID["remove"]
    from fresing_render.core import studio
    assert studio.look_matches("DARK", s)


def test_remove_keeps_a_background_picked_since():
    sc = _scene()
    _model(sc)
    s = sc.fresing
    MT().make(sc, 64.0, 64.0, 1.0)
    MT().take_the_floor(sc)
    s.background = "TRANSPARENT"                          # (a background picked after Make: the user's)
    picked = s.background
    MT().remove(sc)
    assert s.background == picked and s.floor == "SHADOW"


def test_the_remove_button_says_what_came_back():
    sc = _scene()
    _model(sc)
    MT().make(sc, 64.0, 64.0, 1.0)
    MT().take_the_floor(sc)
    assert bpy.ops.fresing.terrain_remove() == {"FINISHED"}
    assert sc.fresing.floor == "SHADOW"


def test_painted_ground_shows_in_the_solid_view():
    sc = _scene()
    _model(sc)
    t = MT().make(sc, 64.0, 64.0, 0.5)
    t.paint_dab(4, 10.0, 10.0, 6.0, amount=1.0)          # concrete
    MT().update(sc)
    tile = next(ob for ob in MT().tiles(sc) if tuple(ob[MT().TAG]) == (0, 0))
    me = tile.data
    assert len(me.materials) == MT().MATS             # mixed 0-7, one ground alone 8-15 (task 0800)
    idx = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", idx)
    assert (idx == 4 + T.SLOTS).any() and (idx == T.SLOTS).any() and (idx < T.SLOTS).any()
    concrete = me.materials[4]
    assert tuple(concrete.diffuse_color)[:3] != tuple(me.materials[0].diffuse_color)[:3]
    from fresing_render.blender import ground_looks
    from fresing_render.core import ground_looks as G
    sl = t.slots[4]
    want = G.swatch(ground_looks.app_look(sl.look, sl.kind))
    assert max(abs(a - b) for a, b in zip(concrete.diffuse_color[:3], want)) < 1e-6
    # the copy renders the same: the same nodes as the terrain's material
    names = sorted(n.bl_idname for n in me.materials[0].node_tree.nodes)
    assert sorted(n.bl_idname for n in concrete.node_tree.nodes) == names
    assert ground_looks.slot_groups(concrete) == ground_looks.slot_groups(me.materials[0])
    # a slot's look changed: every copy is made again with it
    MT().set_kind(sc, 3, "snow")
    assert ground_looks.slot_groups(me.materials[4]) == ground_looks.slot_groups(me.materials[0])
    # Remove takes every copy with it
    names = {m.name for m in me.materials}
    MT().remove(sc)
    assert all(bpy.data.materials.get(n) is None for n in names)


def test_make_measures_the_model_from_the_kept_bounds():
    from fresing_render.blender import logic
    sc = _scene()
    root, part = _model(sc, at=(3.0, -2.0, 0.0), size=(6.0, 4.0, 2.0))
    logic.update_bounds(sc)
    fast = MT()._measure(sc)
    assert MT().TIMES["measure_walk"] is False
    walk = MT()._measure_walk(sc, [root])
    assert set(fast) == set(walk) == {root.name}
    assert np.allclose(fast[root.name], walk[root.name], atol=1e-5)
    # a model moved since the floor was measured: measured afresh
    root.location.x += 5.0
    bpy.context.view_layer.update()
    MT()._measure(sc)
    assert MT().TIMES["measure_walk"] is True


def test_a_terrain_made_before_gets_no_new_material_on_a_read_only_on_a_change():
    """A read (a load, an undo) makes no datablock (CLAUDE.md 8, task 0682); the next change gives the slots."""
    sc = _scene()
    _model(sc)
    MT().make(sc, 64.0, 64.0, 1.0)
    tiles = MT().tiles(sc)
    copies = {m for m in tiles[0].data.materials[1:]}
    for ob in tiles:
        while len(ob.data.materials) > 1:
            ob.data.materials.pop()
    bpy.data.batch_remove(list(copies))
    MT().forget()
    n = len(bpy.data.materials)
    assert MT().current(sc) is not None
    assert len(bpy.data.materials) == n and all(len(ob.data.materials) == 1 for ob in MT().tiles(sc))
    assert MT().set_kind(sc, 2, "snow")
    assert all(len(ob.data.materials) == MT().MATS for ob in MT().tiles(sc))
