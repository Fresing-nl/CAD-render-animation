"""Task 0700: the workshop page keeps your work and the Client view's lock; small maker fixes (reviews 0666, 0664,
0665). Each test failed on main before the task (0.2.5xx, 15 Dec 2026). Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_maker_0700.py
"""

from __future__ import annotations

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _MW():
    from fresing_render.blender import maker_workshop
    return maker_workshop


def _scene():
    from fresing_render.blender import lock, workspaces
    if lock.ON[0]:
        lock.apply(bpy.context.scene, False)
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    _MW().forget()
    return bpy.context.scene


def _example():
    sc = _scene()
    _MW().new_from(sc, W.example())
    return sc


def _faces_with(ob, mat) -> int:
    me = ob.data
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    return sum(1 for i in mi if me.materials[i] == mat)


def _max_x(ob) -> float:
    v = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", v)
    return float(v[0::3].max())


# ------------------------------------------------------------------------------------- the Client view's lock (A 10)

@pytest.fixture
def locked_example():
    from fresing_render.blender import workspaces
    sc = _example()
    workspaces.switch(sc, "Client view")
    yield sc
    workspaces.switch(sc, "All functions")


def test_the_pages_fields_change_nothing_under_the_client_views_lock(locked_example):
    """0666 A 10 (owner's pick 1 ★): with the lock on, typing on the page changes neither the workshop nor its text."""
    sc = locked_example
    MW = _MW()
    mk = sc.fresing.maker
    text = mk.workshop
    mk.pick = "room hall"
    eaves = MW.get(sc).room("hall").eaves
    mk.room_eaves = eaves + 3.0
    mk.pick = "corner A"
    mk.corner_x = -5.0
    mk.detail = "SHELL"
    assert MW.get(sc).room("hall").eaves == eaves
    assert MW.get(sc).nodes["A"] == (0.0, 0.0)
    assert mk.detail == "FULL" and MW.detail(sc) == "full"
    assert mk.workshop == text


def test_a_change_by_code_under_the_lock_changes_nothing(locked_example):
    """The door choices and the cranes' fields call ``_change`` themselves: it refuses too."""
    sc = locked_example
    MW = _MW()
    text = MW.state(sc).workshop
    assert MW._change(sc, lambda ws: ws.room("hall").__setattr__("eaves", 12.0), room="hall") is None
    assert MW.state(sc).workshop == text


def test_the_lock_going_on_closes_the_makers_window(monkeypatch):
    """0666 A 10: the lock calls the maker window's hook (the window closes from a timer – real app:
    tools/ui_test_maker_0700.py)."""
    from fresing_render.blender import lock, maker_window
    called = []
    monkeypatch.setattr(maker_window, "lock_on", lambda scene=None: called.append(scene))
    sc = _scene()
    lock.apply(sc, True)
    try:
        assert called
    finally:
        lock.apply(sc, False)


# ----------------------------------------------------------------------------------- the user's own work (A 7 – A 9)

def test_a_material_put_on_a_wall_by_hand_stays_through_a_change_and_rebuild_all():
    """0666 A 7 (owner's pick 2 ★): a material the user put on a wall is still on its faces after an unrelated
    change (a corner moved), after Rebuild all and after Shell / Full."""
    MW = _MW()
    sc = _example()
    wall = MW.objects(sc)["wall wAB"]
    mine = bpy.data.materials.new("Users own paint")
    for i in range(len(wall.data.materials)):
        wall.data.materials[i] = mine
    n = len(wall.data.polygons)
    x, y = MW.get(sc).nodes["A"]
    MW.move_corner(sc, "A", x - 0.5, y)
    wall = MW.objects(sc)["wall wAB"]
    assert _faces_with(wall, mine) == len(wall.data.polygons) >= n - 2
    assert bpy.ops.fresing.ws_rebuild() == {"FINISHED"}
    wall = MW.objects(sc)["wall wAB"]
    assert _faces_with(wall, mine) == len(wall.data.polygons)
    MW.set_detail(sc, "SHELL")
    MW.set_detail(sc, "FULL")
    wall = MW.objects(sc)["wall wAB"]
    assert _faces_with(wall, mine) == len(wall.data.polygons)
    other = MW.objects(sc)["wall wBC"]
    assert _faces_with(other, mine) == 0                      # only the wall it was put on


def test_a_material_on_a_few_faces_in_edit_mode_and_the_workshops_own_look_back():
    """Faces painted in Edit Mode: a surface mostly painted keeps the paint; a few faces do not spread it. Putting
    the workshop's own material back ends it."""
    MW = _MW()
    sc = _example()
    wall = MW.objects(sc)["wall wAB"]
    me = wall.data
    mine = bpy.data.materials.new("Users own paint")
    me.materials.append(mine)
    k = len(me.materials) - 1
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    first = mi[0]
    one = mi.copy()
    one[0] = k                                                 # one face of many
    me.polygons.foreach_set("material_index", one)
    MW.move_corner(sc, "A", -0.5, 0.0)
    wall = MW.objects(sc)["wall wAB"]
    assert _faces_with(wall, mine) == 0
    me = wall.data
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    me.polygons.foreach_set("material_index", np.full_like(mi, list(me.materials).index(mine)))
    MW.move_corner(sc, "A", -1.0, 0.0)
    wall = MW.objects(sc)["wall wAB"]
    assert _faces_with(wall, mine) == len(wall.data.polygons)
    own = wall.data.materials[int(first)] if int(first) < len(wall.data.materials) else None
    assert own is not None and MW.ours(own)
    me = wall.data
    me.polygons.foreach_set("material_index", np.full(len(me.polygons), int(first), np.int32))
    MW.move_corner(sc, "A", -1.5, 0.0)
    wall = MW.objects(sc)["wall wAB"]
    assert _faces_with(wall, mine) == 0                        # the workshop's look again: the paint is not kept


def test_rebuild_all_puts_a_part_moved_by_hand_back():
    """0666 A 8: the tooltip says Rebuild all repairs hand changes – a wall moved and turned by hand goes back."""
    from mathutils import Matrix
    MW = _MW()
    sc = _example()
    wall = MW.objects(sc)["wall wBC"]
    wall.location.x += 3.0
    wall.rotation_euler.z = 0.3
    assert bpy.ops.fresing.ws_rebuild() == {"FINISHED"}
    wall = MW.objects(sc)["wall wBC"]
    assert wall.matrix_basis == Matrix.Identity(4) and wall.parent is None


def test_a_shift_d_copy_of_a_part_leaves_the_workshop_and_the_part_follows():
    """0666 A 9: a Shift+D copy carried the part's tag, so one of the two never followed a change (not even Rebuild
    all). Now the part (named for it) follows, the copy is the user's own object outside the workshop."""
    MW = _MW()
    sc = _example()
    src = MW.objects(sc)["wall wCD"]
    dup = src.copy()                                           # what Shift+D makes: the same tag, a mesh copy
    dup.data = src.data.copy()
    MW.collection(sc).objects.link(dup)
    assert MW.objects(sc)["wall wCD"] == src
    x0 = _max_x(dup)
    x, y = MW.get(sc).nodes["C"]
    MW.move_corner(sc, "C", x + 1.0, y)
    assert MW.TAG not in dup and dup.name in sc.collection.objects and dup.name not in MW.collection(sc).objects
    assert abs(_max_x(MW.objects(sc)["wall wCD"]) - (x0 + 1.0)) < 0.02
    assert abs(_max_x(dup) - x0) < 1e-4                        # the copy stays as it is
    bpy.ops.fresing.ws_remove()
    assert dup.name in bpy.data.objects                        # Remove the workshop leaves the user's copy


def test_an_alt_d_copy_gets_a_mesh_of_its_own():
    MW = _MW()
    sc = _example()
    src = MW.objects(sc)["wall wCD"]
    dup = src.copy()                                           # Alt+D: the same mesh
    MW.collection(sc).objects.link(dup)
    x0 = _max_x(dup)
    x, y = MW.get(sc).nodes["C"]
    MW.move_corner(sc, "C", x + 1.0, y)
    assert dup.data != src.data and abs(_max_x(dup) - x0) < 1e-4


# ---------------------------------------------------------------------------------------- Esc after a drag (A 12)

def test_esc_after_a_drag_that_made_and_removed_parts_pushes_an_undo_step(monkeypatch):
    """0666 A 12: a live drag across a place where parts go (the columns of a room that turns inside out) removed
    and made objects after the last undo step; putting the walls back pushes one step, so memory is that step."""
    from fresing_render.blender import ops_maker_workshop as O
    MW = _MW()
    sc = _scene()
    MW.new_from(sc, W.rectangle(30.0, 15.0, eaves=6.0, doors=False))
    pushed = []
    monkeypatch.setattr(O, "_push", lambda message: pushed.append(message))
    text = MW.state(sc).workshop
    drag = O._Drag(sc, "C")
    assert drag.live
    drag.move((-5.0, 15.0), 0.05, snap=False)
    assert "columns r1" not in MW.objects(sc)
    drag.cancel()
    assert MW.state(sc).workshop == text and "columns r1" in MW.objects(sc)
    assert pushed == ["Corner put back"]
    pushed.clear()
    drag = O._Drag(sc, "C")                                    # a small drag that only reshapes: no step
    drag.move((30.5, 15.0), 0.05, snap=False)
    drag.cancel()
    assert pushed == []


# ------------------------------------------------------------------------------------------- 0664 row 14: the form

def test_the_simple_form_shows_the_workshop_after_the_project_is_opened_again(tmp_path):
    """0664 row 14: after a reopen the form showed Depth 20 (its default) under "Made a workshop of 30 m by 15 m"."""
    from fresing_render.blender import maker_simple as MS
    MW = _MW()
    sc = _scene()
    f = MS.form()
    f.width, f.depth, f.eaves, f.doors = 30.0, 15.0, 7.0, 1
    assert bpy.ops.fresing.ws_make() == {"FINISHED"}
    assert MS.SAID["line"].startswith("Made a workshop")
    path = str(tmp_path / "ws.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    f.width, f.depth, f.eaves, f.doors = 30.0, 20.0, 6.0, 2    # what a fresh form shows
    bpy.ops.wm.open_mainfile(filepath=path)
    f = MS.form()
    assert (f.width, f.depth, f.eaves, f.doors) == pytest.approx((30.0, 15.0, 7.0, 1))
    assert MW.has_workshop(bpy.context.scene)


def test_the_simple_pages_line_belongs_to_the_workshop_it_was_said_for():
    from fresing_render.blender import maker_simple as MS
    MW = _MW()
    sc = _scene()
    assert bpy.ops.fresing.ws_make() == {"FINISHED"}
    assert MS.SAID["text"] == MW.state(sc).workshop
    MW.move_corner(sc, "A", -1.0, 0.0)
    MS._after_load()
    assert MS.SAID["line"] == ""


def test_rectangle_of():
    from fresing_render.blender import maker_simple as MS
    ws = W.rectangle(25.0, 12.0, eaves=8.0, roof="flat", doors=False)
    MS.door_row(ws, 3)
    got = MS.rectangle_of(ws)
    assert got["width"] == 25.0 and got["depth"] == 12.0 and got["eaves"] == 8.0 and got["roof"] == "flat"
    assert got["doors"] == 3
    assert MS.rectangle_of(W.example()) is None                # two rooms: not the Simple page's


# --------------------------------------------------------------------------------- 0664 row 23: place a part only

def test_place_the_machine_places_the_selected_sub_assembly_only():
    """0664 row 23: Place the machine moved the whole model (27 parts), not the skid the user wanted."""
    import os
    from fresing_render.blender import panel_cache
    MW = _MW()
    sc = _scene()
    crane = os.path.join(os.path.dirname(__file__), "data", "test_crane_a.step")
    assert bpy.ops.fresing.import_step(filepath=crane, quality="draft") == {"FINISHED"}
    panel_cache.drop()
    roots = MW.machine_roots(sc)
    assert roots
    objs, words = MW.place_targets(sc, selected=[])
    assert objs == roots and "whole model" in words
    root = roots[0]
    kids = [o for o in root.children_recursive if o.children]
    sub = kids[0] if kids else root.children[0]
    part = next(iter(sub.children), None)
    picked = [sub] + ([part] if part is not None else [])
    objs, words = MW.place_targets(sc, selected=picked)
    assert objs == [sub] and sub.name in words                # the top of the selection only
    objs, _w = MW.place_targets(sc, selected=[root, sub])
    assert objs == roots                                       # the root picked: the whole model
    MW.new_from(sc, W.rectangle(20.0, 10.0, doors=False))
    wall = MW.objects(sc)["wall wAB"]
    objs, _w = MW.place_targets(sc, selected=[wall])
    assert objs == roots                                       # a workshop part is never placed


# -------------------------------------------------------------------------- 0665 row 18: Doors from layer's kind

def test_doors_from_layer_take_the_picked_kind_or_say_why_not(tmp_path):
    """0665 row 18: with Kind Sectional the 5 m door of the layer came as a roller door."""
    from fresing_render.blender import maker_plan
    MW = _MW()
    sc = _scene()
    maker_plan.set_up_test(sc, str(tmp_path), "DXF", in_picture=False)
    MW.from_layer(sc, "A-WALL", eaves=7.0, roof="pitched")
    sc.fresing.maker.opening_kind = "SECTIONAL"
    said = MW.doors_from_layer(sc, "A-DOOR")
    assert said.startswith("1 door found")
    assert [o.kind for o in MW.get(sc).openings] == ["sectional"]


def test_doors_from_layer_kind_rules():
    from fresing_render.core import workshop_draw as D
    MW = _MW()
    found = D.Doors(found=[("w1", 3.0, 5.0, "roller"), ("w1", 9.0, 1.0, "door"), ("w1", 14.0, 9.0, "roller")])
    note = MW.picked_kind(found, "sectional")
    assert [r[3] for r in found.found] == ["sectional", "door", "roller"]
    assert note.startswith("2 doors not sectional doors by their width")
    found = D.Doors(found=[("w1", 3.0, 5.0, "roller")])
    assert MW.picked_kind(found, "door") == "" and found.found[0][3] == "roller"   # the width decides, as before
    assert "Window was not used" in MW.picked_kind(found, "window") and found.found[0][3] == "roller"


# ----------------------------------------------------------------------------------- 0665 row 12: Close and Esc

def test_the_maker_window_has_close_and_esc():
    from fresing_render.blender import maker_window
    assert hasattr(bpy.types, "FRESING_OT_maker_close") and hasattr(bpy.types, "FRESING_OT_maker_esc")
    km = bpy.context.window_manager.keyconfigs.addon.keymaps.get("Frames")
    if km is not None:                                         # (no key configuration in a background Blender)
        assert any(k.idname == "fresing.maker_esc" and k.type == "ESC" for k in km.keymap_items)
    assert not bpy.ops.fresing.maker_close.poll()              # no window: nothing to close
    assert maker_window.window() is None
