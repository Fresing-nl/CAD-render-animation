"""Drag over the ground (task 0797) in Blender without a window: what moves, what it stands on, what it keeps. The mouse
and the keys in a window: tools/ui_test_ground_drag.py; the sums themselves: tests/test_ground_place.py."""

import json
import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (build, ground_drag as D, lock, logic, maker_terrain, maker_workshop,  # noqa: E402
                                    ops_ground_drag, place, surroundings, workspaces)
from fresing_render.core import ground_place as G  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(step="test_crane_a"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    if step:
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step + ".step"), quality="draft") == {"FINISHED"}
        scene = bpy.context.scene
        workspaces.switch(scene, "All functions")
        return scene, build.model_roots(scene)[0]
    return scene, None


def slab(name, x0, y0, x1, y1, top, thick=0.2, slope=0.0):
    """A plate to stand on; ``slope``: rises that much per metre along x."""
    me = bpy.data.meshes.new(name)
    v = [(x, y, top + slope * (x - x0) - dz) for dz in (thick, 0.0) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    me.from_pydata(v, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    return ob


def select(*objs):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0] if objs else None


def lowest(scene, root) -> float:
    """The lowest point of every shown part, from its vertices (not from the app's own sums)."""
    z = []
    for o in logic.cached_tree(scene).descendants(root):
        if o.type == "MESH" and o.visible_get() and len(o.data.vertices):
            co = np.empty(3 * len(o.data.vertices), dtype=np.float32)
            o.data.vertices.foreach_get("co", co)
            m = np.array(o.matrix_world)
            z.append((co.reshape(-1, 3) @ m[2, :3] + m[2, 3]).min())
    return float(min(z))


def drag(scene, objs, x, y, turn=0.0, mode=None, offset=None, **kw):
    d = D.Drag(scene, objs, **kw)
    if mode:
        d.mode = mode
    if offset is not None:
        d.offset = offset
    d.put(x, y, turn, pointed=lambda: d.ground.ray((x, y, 100.0), (0.0, 0.0, -1.0)))      # seen from above
    d.release()
    return d


# ------------------------------------------------------------------------------------------------- what moves

def test_what_moves_and_the_locks_stay():
    scene, root = fresh()
    tree = logic.cached_tree(scene)
    part = next(o for o in tree.descendants(root) if o.type == "MESH")
    sub = build.logical_parent(part)
    select(part)
    objs, offered, _why = D.what_moves(bpy.context)
    assert objs == [root] and offered                              # a locked part offers its whole machine …
    objs, _o, why = D.what_moves(bpy.context, offer=False)
    assert not objs and "locked" in why                            # … but a press on it in the view does not take it
    select(root)
    assert D.what_moves(bpy.context, offer=False)[0] == [root]     # the whole machine goes, its locks on
    assert place.locked(root)
    logic.set_locked(sub, False, tree)
    select(sub)
    assert D.what_moves(bpy.context, offer=False) == ([sub], False, "") or sub == root
    logic.set_locked(sub, True, tree)
    prop = surroundings.add_prop(scene, "TOOL_TROLLEY")
    select(prop, root)
    assert set(o.name for o in D.what_moves(bpy.context)[0]) == {prop.name, root.name}
    select()
    assert D.what_moves(bpy.context)[0] == []


def test_the_client_view_refuses(monkeypatch):
    scene, root = fresh()
    select(root)
    monkeypatch.setitem(lock.ON, 0, True) if isinstance(lock.ON, dict) else monkeypatch.setattr(lock, "ON", [True])
    assert D.what_moves(bpy.context)[0] == []
    assert not bpy.ops.fresing.ground_stand.poll()


# --------------------------------------------------------------------------------------- where it stands

def test_a_crane_on_a_slab_its_locks_and_its_place_kept(tmp_path):
    scene, root = fresh()
    slab("Pad", 20, 20, 40, 40, 1.5)
    before = {o.name: (tuple(o.lock_location), tuple(o.lock_rotation)) for o in scene.objects}
    d = drag(scene, [root], 30, 30, 30.0)
    assert d.on == "'Pad'"
    assert abs(lowest(scene, root) - 1.5) < 2e-4
    assert d.stand.gap < 1e-3 and d.stand.sink < 1e-4
    assert {o.name: (tuple(o.lock_location), tuple(o.lock_rotation)) for o in scene.objects} == before
    m = root.matrix_world.copy()
    # Place's rules: a saved file, Build and "Back to where it was imported" know the place
    path = str(tmp_path / "p.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    root = build.model_roots(scene)[0]
    assert (root.matrix_world.translation - m.translation).length < 1e-6
    assert D.stored(root)["at"] and not D.changed(scene, root, look=True)


def test_a_model_update_and_build_keep_it():
    from fresing_render.blender import animation, lesson, reimport
    scene, root = fresh()
    lesson.run(scene, "crane")
    slab("Ramp", 10, -10, 40, 30, 0.5, slope=0.1)
    d = drag(scene, [root], 25, 10, 90.0, mode=G.FOLLOW)
    assert 4.0 < d.stand.leans < 7.0
    m = root.matrix_world.copy()
    data = D.stored(root)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    scene.frame_set(scene.frame_start)
    assert max(abs(a - b) for r, s in zip(root.matrix_world, m) for a, b in zip(r, s)) < 2e-5
    animation.clear_keys(scene)
    reimport.update_model(bpy.context, root, root["fr_cache"])
    root = build.model_roots(scene)[0]
    bpy.context.view_layer.update()
    assert max(abs(a - b) for r, s in zip(root.matrix_world, m) for a, b in zip(r, s)) < 2e-5
    assert D.stored(root) == data and data["mode"] == G.FOLLOW


def test_a_leaning_thing_stands_up_again_and_keeps_its_heading():
    scene, root = fresh()
    ramp = slab("Ramp", 0, -30, 40, 30, 0.0, slope=0.2)
    d = drag(scene, [root], 20, 0, 40.0, mode=G.FOLLOW)
    assert abs(d.stand.leans - math.degrees(math.atan(0.2))) < 0.3
    x = root.matrix_world.to_3x3() @ Vector((1, 0, 0))
    assert abs(math.degrees(math.atan2(x.y, x.x)) - 40.0) < 1.5
    d = drag(scene, [root], 20, 0, 0.0, mode=G.UPRIGHT)
    z = root.matrix_world.to_3x3() @ Vector((0, 0, 1))
    assert math.degrees(z.angle(Vector((0, 0, 1)))) < 0.01          # straight up, not leaning on top of the lean
    x = root.matrix_world.to_3x3() @ Vector((1, 0, 0))
    assert abs(math.degrees(math.atan2(x.y, x.x)) - 40.0) < 1.5
    assert d.stand.gap > 0.3 and "gap" in d.words()
    # the choice is the thing's own: the next drag starts with it
    assert D.Drag(scene, [root], real=False).mode == G.UPRIGHT
    assert ramp.name


def test_under_a_roof_it_stays_under_the_roof_and_page_up_takes_it_on_top():
    scene, root = fresh()
    slab("Floor", -10, -10, 60, 30, 0.0)
    slab("Roof", 20, -10, 60, 30, 8.0)
    d = D.Drag(scene, [root], real=False)
    d.put(40, 10)
    assert abs(d.level) < 1e-3
    assert d.other_level(True) and abs(d.level - 8.0) < 1e-3
    d.put(42, 10)
    assert abs(d.level - 8.0) < 1e-3                               # it stays up there
    assert d.other_level(False) and abs(d.level) < 1e-3
    assert not d.other_level(False)


def test_over_the_edge_it_takes_the_level_the_mouse_points_at():
    scene, root = fresh()
    slab("Quay", -10, -10, 15, 30, 5.0)
    slab("Ship", 20, -10, 60, 30, 1.0)
    d = drag(scene, [root], 2, 5)
    assert abs(d.level - 5.0) < 1e-3
    d = D.Drag(scene, [root], real=False)
    calls = []

    def pointed():
        calls.append(1)
        return d.ground.ray((40, 10, 50), (0, 0, -1))
    d.put(4, 6, pointed=pointed)
    assert not calls                                                # its own height is enough: no ray is cast
    d.put(40, 10, pointed=pointed)
    assert calls and abs(d.level - 1.0) < 1e-3


def test_height_above_and_the_ground_that_changed():
    scene, root = fresh()
    pad = slab("Pad", -20, -20, 40, 40, 0.0)
    drag(scene, [root], 5, 5, offset=0.2)
    assert abs(lowest(scene, root) - 0.2) < 2e-4
    assert not D.changed(scene, root, look=True)
    pad.location.z += 0.3
    bpy.context.view_layer.update()
    assert D.changed(scene, root, look=True)
    assert abs(lowest(scene, root) - 0.2) < 2e-4                    # nothing moves by itself
    select(root)
    assert bpy.ops.fresing.ground_stand() == {"FINISHED"}
    assert abs(lowest(scene, root) - 0.5) < 2e-4 and not D.changed(scene, root, look=True)
    scene.fresing.place.ground_height = 0.05                        # Place's field: it moves at once
    assert abs(lowest(scene, root) - 0.35) < 2e-4
    assert abs(scene.fresing.place.ground_height - 0.05) < 1e-6
    bpy.data.objects.remove(pad)
    bpy.context.view_layer.update()
    assert D.changed(scene, root, look=True)                        # what it stood on is gone


def test_the_mode_button_stands_it_again():
    scene, root = fresh()
    slab("Ramp", -20, -30, 60, 30, 0.0, slope=0.1)
    select(root)
    drag(scene, [root], 20, 0)
    assert D.stored(root).get("mode") is None                       # found by itself: not written down as a choice
    assert bpy.ops.fresing.ground_mode(mode=G.FOLLOW) == {"FINISHED"}
    assert D.stored(root)["mode"] == G.FOLLOW and D.stored(root)["lean"] > 5
    assert bpy.ops.fresing.ground_mode(mode=G.UPRIGHT) == {"FINISHED"}
    assert D.stored(root)["mode"] == G.UPRIGHT and "lean" not in D.stored(root)


# ------------------------------------------------------------------------ the real grounds, the real things

@pytest.mark.parametrize("what", ["crane", "mill", "prop"])
@pytest.mark.parametrize("where", ["terrain", "workshop", "QUAY", "DECK"])
def test_things_on_the_apps_grounds(what, where, tmp_path):
    """Nothing sinks in, nothing floats: measured with rays from the thing's own points, not with the app's sums."""
    scene, root = fresh("test_crane_a" if what == "crane" else "test_mill")
    if what == "prop":
        root = surroundings.add_prop(scene, "TOOL_TROLLEY")
    if where == "terrain":
        maker_terrain.set_up_test(scene)
    elif where == "workshop":
        maker_workshop.set_up_test(scene, str(tmp_path))
    else:
        scene.fresing.background = where
    bpy.context.view_layer.update()
    x, y = {"terrain": (24, 12), "workshop": (9, 5), "QUAY": (12, 6), "DECK": (4, 4)}[where]
    d = D.Drag(scene, [root], real=False)
    names = d.thing.names
    d.put(x, y, 20.0)
    d.release()
    assert d.on and "nothing" not in d.on, d.on
    fresh_ground = D.Ground(scene, names)
    assert d.stand.sink < 5e-4
    touch = d.stand.points
    z, _w = fresh_ground.under(touch[:, :2], float(touch[:, 2].max()) + 0.3)
    assert np.abs(z - touch[:, 2]).max() < 2e-3
    assert not D.changed(scene, root, look=True)


def test_wheels_and_tracks_are_told_from_the_rest():
    scene, root = fresh("test_mill")
    assert D.Thing(scene, [root]).found_mode == G.UPRIGHT
    trolley = surroundings.add_prop(scene, "TOOL_TROLLEY")
    pallet = surroundings.add_prop(scene, "PALLET")
    assert D.Thing(scene, [trolley]).found_mode == G.FOLLOW
    assert D.Thing(scene, [pallet]).found_mode == G.UPRIGHT


def test_a_part_that_hangs_on_it_goes_along_and_is_no_ground():
    scene, root = fresh()
    box = slab("Load", 0, 0, 1, 1, 0.0)
    box.parent = root
    box.matrix_parent_inverse = root.matrix_world.inverted()
    bpy.context.view_layer.update()
    d = D.Drag(scene, [root], real=False)
    assert "Load" in d.thing.names and all(o[0].name != "Load" for o in d.ground.objs)


def test_a_cable_to_something_that_stays_is_said():
    from fresing_render.blender import flex
    scene, root = fresh("test_flex_hoses_a")
    flex.set_up_test_hoses(scene)
    it = scene.fresing.flex[0]
    names = {it.a_part.name}
    rows = D.ties(scene, names)
    assert rows and "stays" in rows[0] and it.name in rows[0]
    assert D.ties(scene, D.members(scene, [root])) == []


def test_stored_data_is_small_and_plain():
    scene, root = fresh()
    slab("Ramp", -20, -30, 60, 30, 0.0, slope=0.1)
    drag(scene, [root], 20, 0, mode=G.FOLLOW)
    raw = root[D.KEY]
    assert len(raw) < 1500 and set(json.loads(raw)) <= {"mode", "off", "up", "lean", "at", "on", "m", "free", "hi", "void", "in"}
    root[D.KEY] = "{broken"
    assert D.stored(root) == {} and not D.changed(scene, root, look=True)


def test_the_operators_have_an_undo_step_and_the_keys_words():
    assert "UNDO" in ops_ground_drag.FRESING_OT_ground_drag.bl_options
    for w in ("R", "Ctrl", "Esc", "Page"):
        assert w in ops_ground_drag.HINT


def test_the_words_name_what_it_touches():
    """Half on a block, most of it over the floor: "On 'Block'", not the floor under the rest of it."""
    scene, _ = fresh(None)
    slab("Floor", -40, -40, 40, 40, 0.0)
    slab("Block", 4.4, -0.8, 6, 0.8, 0.5)
    t = slab("T", -2, -2, 2, 2, 0.4)
    t["fr_prop"] = "BOX"
    d = D.Drag(scene, [t])
    d.put(5.2, 0.0)
    assert d.words().startswith("On 'Block'"), d.words()
    d.release()
    assert d.words().startswith("On 'Block'"), d.words()


def test_the_workshops_own_doors_stay(monkeypatch):
    scene, root = fresh()
    root["fr_ws_doors"] = 1
    select(root)
    objs, _offered, why = D.what_moves(bpy.context)
    assert objs == [] and "workshop" in why


def test_prepared_ground_drag_uses_the_same_feet_and_forgets_after_a_move():
    scene, root = fresh()
    cold = D.Drag(scene, [root])
    cold.put(3., 7., .3)
    cold.put_back()
    bpy.context.view_layer.update()
    for _ in D.prepare(scene, root):
        pass
    ready = D.Drag(scene, [root])
    assert D.STATS["prepared"]
    ready.put(3., 7., .3)
    np.testing.assert_array_equal(ready.thing.under.pts, cold.thing.under.pts)
    np.testing.assert_array_equal(ready.stand.matrix, cold.stand.matrix)
    ready.put_back()
    for _ in D.prepare(scene, root):
        pass
    root.location.x += 8
    bpy.context.view_layer.update()
    changed = D.Drag(scene, [root])
    assert not D.STATS["prepared"]
    assert changed.x0 == pytest.approx(cold.x0 + 8, abs=1e-4)


def test_mesh_edit_during_and_after_idle_preparation(monkeypatch):
    scene, root = fresh()
    monkeypatch.setattr(D, "REAL_FILE", 1)
    ops_ground_drag.ask(root)
    ops_ground_drag._ASK["due"] = 0
    assert ops_ground_drag._look() is not None
    root.location.x += 1
    bpy.context.view_layer.update()
    assert ops_ground_drag._look() is None
    assert ops_ground_drag._ASK["gen"] is None
    for _ in D.prepare(scene, root):
        pass
    x, y, z = D._READY["thing"].now()
    ob = next(o for o in build.iter_parts(scene) if o.visible_get() and len(o.data.vertices))
    ob.data.vertices[0].co = ob.matrix_world.inverted() @ Vector((x, y, z - 3))
    ob.data.update()
    bpy.context.view_layer.update()
    dr = D.Drag(scene, [root])
    assert not D.STATS["prepared"]
    assert dr.thing.now()[2] == pytest.approx(z - 3, abs=1e-4)
