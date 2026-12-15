"""Task 0620a: the workshop in the scene (blender/maker_workshop.py) – built from the ONE stored JSON text, rebuilt in
place (the same meshes as a fresh build after every kind of change), the material slots kept on a geometry change, the
lamps as one instancer, the hooks for 0621 / 0622 / 0623, the picked item's get / set fields, Shell / Full, undo two
steps back, save + reopen + a copy of the project, a newer format refused in words, walls and doors from the plan's
layers, Place the machine (roots only), and what a change costs with 25,000 other objects in the scene.
Blender as a Python module.

    ~/venv/bin/python -m pytest -q -s tests/test_maker_workshop.py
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
from fresing_render.core import workshop_draw as D  # noqa: E402
from fresing_render.core import workshop_trace as T  # noqa: E402

NUMBERS: dict = {}


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    out = os.environ.get("FR_WORKSHOP_NUMBERS")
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
    _MW().forget()
    return bpy.context.scene


def _example(sc=None):
    sc = sc or _scene()
    _MW().new_from(sc, W.example())
    return sc


def _meshes(sc) -> dict:
    """{part name: (sorted vertex rows, slot names, face materials)} – to compare a rebuild with a fresh build."""
    out = {}
    for name, ob in _MW().objects(sc).items():
        me = ob.data
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        rows = co.reshape(-1, 3)
        rows = rows[np.lexsort(rows.T[::-1])]
        mi = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", mi)
        mats = sorted(me.materials[i].name for i in mi)
        out[name] = (rows.round(5).tobytes(), tuple(m.name for m in me.materials), tuple(mats))
    return out


def _lamps(sc) -> bytes:
    ob = _MW().lamp_object(sc)
    if ob is None:
        return b""
    co = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", co)
    return np.sort(co.reshape(-1, 3), axis=0).round(5).tobytes()


def _same_as_fresh(sc, what: str):
    """The workshop as it stands = a fresh build of its stored settings, part for part, vertex for vertex."""
    MW = _MW()
    after, lamps = _meshes(sc), _lamps(sc)
    assert set(after) == set(W.part_names(MW.get(sc), detail=MW.detail(sc))) - MW._leaf_names(MW._claims(MW.get(sc))), what
    MW.build(sc)
    fresh = _meshes(sc)
    assert set(after) == set(fresh), what
    bad = [n for n in fresh if fresh[n] != after[n]]
    assert not bad, f"{what}: parts that differ from a fresh build: {bad[:5]}"
    assert lamps == _lamps(sc), f"{what}: the lamps differ from a fresh build"


# ------------------------------------------------------------------------------------------------------------- build

def test_build_the_example():
    MW = _MW()
    sc = _example()
    ws = MW.get(sc)
    obs = MW.objects(sc)
    assert set(obs) == set(W.part_names(ws)) - MW._leaf_names(MW._claims(ws))   # 0622a: doors that open hang in
    for ob in obs.values():
        assert ob.data.uv_layers.get("metres") is not None
        assert len(ob.data.materials) >= len(W.KIND_IDS)              # a slot for every kind from the start
        assert ob.users_collection[0] is MW.collection(sc)
    lamps = MW.lamp_object(sc)
    assert lamps is not None and len(lamps.data.vertices) == MW.TIMES["lamps"] > 0
    assert lamps.modifiers[0].node_group.nodes["light"].inputs[0].default_value.name == MW.LAMP_LIGHT
    tris = sum(sum(p.loop_total - 2 for p in ob.data.polygons) for ob in obs.values())
    NUMBERS["example"] = dict(MW.TIMES, objects=len(obs), triangles=tris)
    assert sc.fresing.maker.detail == "FULL"
    assert json.loads(sc.fresing.maker.workshop) == W.to_data(ws)


def test_the_lamps_light_the_hall_in_cycles():
    """The lamps are lights: a camera in the hall looking at the floor sees it lit (Cycles, a few samples)."""
    from mathutils import Euler
    MW = _MW()
    sc = _example()
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 4
    sc.cycles.device = "CPU"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 48, 36, 100
    sc.world = bpy.data.worlds.new("dark")
    sc.world.color = (0.0, 0.0, 0.0)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.location = (13.0, 11.0, 4.0)
    cam.rotation_euler = Euler((0.0, 0.0, 0.0))
    sc.camera = cam

    def mean():
        path = os.path.join(bpy.app.tempdir or "/tmp", "fr_ws_lamps.png")
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        px = np.empty(len(img.pixels), np.float32)
        img.pixels.foreach_get(px)
        bpy.data.images.remove(img)
        return float(px.reshape(-1, 4)[:, :3].mean())
    lit = mean()
    sc.fresing.maker.detail = "SHELL"                                  # no lamps in the shell
    dark = mean()
    NUMBERS["lamps_cycles"] = dict(lit=round(lit, 3), dark=round(dark, 3))
    assert lit > 3 * dark + 0.02, (lit, dark)


# ----------------------------------------------------------------------------- rebuild in place = a fresh build

def test_a_corner_move_rebuilds_in_place():
    MW = _MW()
    sc = _example()
    t0 = time.perf_counter()
    MW.move_corner(sc, "B", 27.5, 0.3)
    NUMBERS["move_corner"] = dict(rebuilt=MW.TIMES["rebuilt"], total_s=round(time.perf_counter() - t0, 4))
    assert 0 < MW.TIMES["rebuilt"] < len(MW.objects(sc))                 # in place: not every part
    assert MW.get(sc).nodes["B"] == (27.5, 0.3)
    _same_as_fresh(sc, "corner")


def test_a_corner_dragged_across_a_wall_changes_the_rooms():
    MW = _MW()
    sc = _example()
    rooms = len(MW.get(sc).rooms)
    MW.move_corner(sc, "E", 26.0, -3.0)                                  # the inside wall's end dragged out of the hall
    _same_as_fresh(sc, "corner across")
    assert len(MW.get(sc).rooms) <= rooms


def test_wall_room_opening_and_column_changes_rebuild_in_place():
    MW = _MW()
    sc = _example()
    slots = MW.SLOTS_CHANGED[0]
    MW.set_wall(sc, "wBE", thickness=0.35)
    _same_as_fresh(sc, "wall thickness")
    MW.set_wall(sc, "wCD", height=7.5, plinth=0.4)
    _same_as_fresh(sc, "wall height")
    MW.set_room(sc, "shop", eaves=7.0, lamps="line")
    _same_as_fresh(sc, "room eaves")
    MW.set_room(sc, "shop", roof="pitched", pitch=12.0, roof_lights=1)
    _same_as_fresh(sc, "room roof")
    MW.set_room(sc, "hall", columns="grid", column_across=7.0)
    _same_as_fresh(sc, "room columns")
    oid = MW.add_opening(sc, "wAB", 15.5, "door")
    assert MW.TIMES["rebuilt"] <= 6
    _same_as_fresh(sc, "add opening")
    MW.set_opening(sc, oid, width=1.2, at=15.0, kind="double")
    _same_as_fresh(sc, "opening settings")
    MW.remove_opening(sc, oid)
    assert oid not in {o.id for o in MW.get(sc).openings}
    _same_as_fresh(sc, "remove opening")
    cid = MW.add_column(sc, 12.0, 11.0, section="HEA 200")
    _same_as_fresh(sc, "add column")
    MW.set_column(sc, cid, turn=45.0, height=4.0)
    _same_as_fresh(sc, "column settings")
    MW.remove_column(sc, cid)
    _same_as_fresh(sc, "remove column")
    assert MW.SLOTS_CHANGED[0] == slots, "a change of geometry rewrote material slots"


def test_removing_walls_and_corners_rebuilds_in_place():
    MW = _MW()
    sc = _example()
    MW.remove_wall(sc, "wBE")                                            # the two rooms become one
    assert len(MW.get(sc).rooms) == 1
    _same_as_fresh(sc, "remove wall")
    sc = _example()
    MW.remove_corner(sc, "D")
    _same_as_fresh(sc, "remove corner")
    assert not MW.get(sc).rooms or len(MW.get(sc).rooms) == 1


def test_a_drawn_chain_rebuilds_in_place():
    MW = _MW()
    sc = _example()
    ch = D.Chain(MW.copy(sc), thickness=0.2)
    assert ch.click((16.5, 0.05), 0.25) == "added"                      # on the hall's bottom wall (between doors)
    assert ch.click((16.5, 21.95), 0.25) == "ended"                     # on its top wall: a T-joint each end
    made = MW.apply_chain(sc, ch)
    assert len(made) == 1 and len(MW.get(sc).rooms) == 3
    _same_as_fresh(sc, "chain")
    with pytest.raises(W.WorkshopError):
        MW.apply_chain(sc, D.Chain(MW.get(sc)))


def test_a_first_chain_makes_the_workshop():
    MW = _MW()
    sc = _scene()
    ch = D.Chain(W.Workshop(), thickness=0.3)
    for p in ((0, 0), (12, 0), (12, 8), (0, 8)):
        ch.click(p, 0.25)
    assert ch.click((0.05, 0.05), 0.25) == "closed"
    MW.apply_chain(sc, ch)
    assert len(MW.get(sc).rooms) == 1 and len(MW.objects(sc)) > 4


def test_shell_and_full():
    MW = _MW()
    sc = _example()
    mk = sc.fresing.maker
    full = set(MW.objects(sc))
    mk.detail = "SHELL"
    shell = set(MW.objects(sc))
    assert shell < full and shell == set(W.part_names(MW.get(sc), detail="simple"))
    assert len(MW.lamp_object(sc).data.vertices) == 0
    MW.move_corner(sc, "C", 41.0, 0.0)
    _same_as_fresh(sc, "corner in the shell")
    mk.detail = "FULL"
    assert set(MW.objects(sc)) == (set(W.part_names(MW.get(sc), detail="full"))
                                   - MW._leaf_names(MW._claims(MW.get(sc))))   # 0622a: their leaves are the doors'
    assert len(MW.lamp_object(sc).data.vertices) > 0
    _same_as_fresh(sc, "full again")
    with pytest.raises(W.WorkshopError):
        MW.set_detail(sc, "MEDIUM")


def test_a_big_hall_full_and_shell():
    MW = _MW()
    sc = _scene()
    MW.new_from(sc, W.rectangle(120.0, 40.0, eaves=14.0, roof="pitched", pitch=8.0))
    full = dict(MW.TIMES)
    sc.fresing.maker.detail = "SHELL"
    NUMBERS["hall_120x40"] = {"full": {k: v for k, v in full.items() if k != "problems"},
                              "shell": {k: v for k, v in MW.TIMES.items() if k != "problems"}}
    assert full["parts"] > MW.TIMES["parts"]


# ------------------------------------------------------------------------------------------- materials and hooks

def test_a_new_material_choice_rewrites_the_slots_of_its_parts_only():
    MW = _MW()
    sc = _example()
    slots = MW.SLOTS_CHANGED[0]
    MW.set_room(sc, "shop", roof_material="trapezoidal")
    assert MW.SLOTS_CHANGED[0] > slots
    roof = MW.objects(sc)["roof shop"]
    assert any(m.name == "FR ws roof_out · trapezoidal" for m in roof.data.materials)
    assert all("trapezoidal" not in m.name for m in MW.objects(sc)["floor hall"].data.materials)
    _same_as_fresh(sc, "material choice")


def test_looks_answer_first_and_look_choices_are_a_table():
    MW = _MW()
    sc = _scene()
    mine = bpy.data.materials.new("my brick")

    def look(kind, choice):
        return mine if kind == "wall_out" else None
    MW.LOOKS.insert(0, look)                                             # first: 0621's looks answer too
    try:
        MW.new_from(sc, W.example())
        wall = MW.objects(sc)["wall wAB"]
        mi = np.empty(len(wall.data.polygons), np.int32)
        wall.data.polygons.foreach_get("material_index", mi)
        used = {wall.data.materials[i] for i in mi}
        assert mine in used and not any(m.name == "FR ws wall_out" for m in used)
    finally:
        MW.LOOKS.remove(look)
    assert MW.LOOK_CHOICES == {}                                         # 0621 fills it


class _Leaf:
    """A stand-in for 0622's doors that open: claims the roller doors, counts its calls."""

    def __init__(self):
        self.calls = []

    def claims(self, ws, o):
        return o.kind == "roller"

    def make(self, scene, ws, oid, coll):
        self.calls.append(("make", oid))

    def update(self, scene, ws, oid):
        self.calls.append(("update", oid))

    def remove(self, scene, oid):
        self.calls.append(("remove", oid))


def test_leaf_hooks_make_update_and_remove_their_doors():
    MW = _MW()
    sc = _scene()
    hook = _Leaf()
    after = []
    kept = list(MW.LEAF_HOOKS), list(MW.AFTER)                         # 0622a: the app's doors are hooked in –
    MW.LEAF_HOOKS[:], MW.AFTER[:] = [], []                               # this test's stand-in hook alone
    MW.LEAF_HOOKS.append(hook)
    MW.AFTER.append(lambda scene, ws, names: after.append(set(names)))
    try:
        MW.new_from(sc, W.example())
        rollers = sorted(o.id for o in MW.get(sc).openings if o.kind == "roller")
        assert sorted(oid for k, oid in hook.calls if k == "make") == rollers
        obs = MW.objects(sc)
        assert all(f"opening {oid} leaf" not in obs for oid in rollers)
        assert all(f"opening {oid} frame" in obs for oid in rollers)
        assert after and after[-1] == set(obs)
        hook.calls.clear()
        MW.set_room(sc, "shop", eaves=6.5)                               # touches no roller door's wall
        assert not [c for c in hook.calls if c[0] in ("make", "remove")]
        MW.set_opening(sc, rollers[0], width=4.5)
        assert hook.calls[-1] == ("update", rollers[0])
        MW.set_opening(sc, rollers[0], kind="sectional")                  # not claimed any more: its leaf is built
        assert hook.calls[-1] == ("remove", rollers[0])
        assert f"opening {rollers[0]} leaf" in MW.objects(sc)
        _same_as_fresh(sc, "leaf hook")
        hook.calls.clear()
        MW.remove_opening(sc, rollers[1])
        assert hook.calls == [("remove", rollers[1])]
    finally:
        MW.LEAF_HOOKS[:], MW.AFTER[:] = kept


# ---------------------------------------------------------------------------------------- the picked item's fields

def test_the_picked_rooms_fields_read_and_write_the_text():
    MW = _MW()
    sc = _example()
    mk = sc.fresing.maker
    assert mk.pick == "" and mk.room_eaves == 6.0                        # nothing picked: the plain value
    mk.room_eaves = 7.0                                                  # … and a set does nothing
    assert MW.get(sc).room("hall").eaves == 9.0
    mk.pick = "room hall"
    assert (mk.room_name, mk.room_eaves, mk.room_roof, mk.room_ridge) == ("Hall", 9.0, "PITCHED", "LONG")
    assert (mk.room_columns, mk.room_lamps, mk.room_roof_lights) == ("WALLS", "HIGHBAY", 2)
    t0 = time.perf_counter()
    mk.room_eaves = 8.0
    NUMBERS["room_eaves"] = dict(rebuilt=MW.TIMES["rebuilt"], total_s=round(time.perf_counter() - t0, 4))
    assert MW.get(sc).room("hall").eaves == 8.0 and abs(mk.room_eaves - 8.0) < 1e-6
    mk.room_roof = "MONO"
    mk.room_ridge = "SHORT"
    mk.room_ridge_angle = 30.0
    assert MW.get(sc).room("hall").ridge == 30.0 and mk.room_ridge == "ANGLE"
    mk.room_name = "Assembly"
    assert MW.get(sc).room("hall").name == "Assembly"
    # optional settings: by the size table (None) or the user's own number
    assert "PARAPET" in mk.room_by_size and mk.room_parapet == W.sizes(8.0).parapet
    mk.room_parapet = 0.8
    assert MW.get(sc).room("hall").parapet == 0.8 and "PARAPET" not in mk.room_by_size
    mk.room_by_size = mk.room_by_size | {"PARAPET"}
    assert MW.get(sc).room("hall").parapet is None
    mk.room_by_size = mk.room_by_size - {"OVERHANG"}
    assert MW.get(sc).room("hall").overhang == W.sizes(8.0).overhang
    mk.room_lamp_spacing = 0.4                                           # float32 0.4000000059: stored as typed
    assert MW.get(sc).room("hall").lamp_spacing == 0.4                   # (from code: the page's field stops at 0.5)
    assert any("0.40" in t for t in MW.problems(sc))                     # … and check() names it
    _same_as_fresh(sc, "room fields")


def test_the_picked_wall_opening_column_and_corner_fields():
    MW = _MW()
    sc = _example()
    mk = sc.fresing.maker
    mk.pick = "wall wAB"
    assert abs(mk.wall_thickness - 0.3) < 1e-6 and mk.wall_by_size == {"HEIGHT"}
    assert abs(mk.wall_height - MW.heights(sc)["wAB"]) < 1e-5
    mk.wall_thickness = 0.4
    assert MW.get(sc).wall("wAB").thickness == 0.4                       # not 0.4000000059604645
    mk.wall_by_size = set()
    assert MW.get(sc).wall("wAB").height is not None
    mk.pick = "opening o1"
    assert mk.opening_type == "ROLLER" and abs(mk.opening_at - 9.0) < 1e-6
    mk.opening_type = "SECTIONAL"
    mk.opening_flip = True
    mk.opening_open = 0.5                       # task 0622b: a door that opens moves its joint, not the text
    o = MW.get(sc).opening("o1")
    assert (o.kind, o.flip) == ("sectional", True)
    from fresing_render.blender import maker_doors
    if maker_doors.joint(sc, "o1") is not None:          # (task 0699: its joint keeps the roller's name)
        assert abs(mk.opening_open - 0.5) < 1e-5 and o.open == 0.0
    else:
        assert o.open == 0.5
    cid = MW.add_column(sc, 5.0, 5.0)
    mk.pick = "column " + cid
    assert (mk.column_x, mk.column_y, mk.column_by_size) == (5.0, 5.0, {"HEIGHT"})
    mk.column_turn = 15.0
    assert MW.get(sc).columns[-1].turn == 15.0
    mk.pick = "corner F"
    assert (mk.corner_x, mk.corner_y) == (0.0, 22.0)
    mk.corner_y = 23.0
    assert MW.get(sc).nodes["F"] == (0.0, 23.0)
    _same_as_fresh(sc, "fields")
    mk.pick = "wall nothing"
    text = mk.workshop
    assert abs(mk.wall_thickness - 0.3) < 1e-6                           # no such wall: the field's plain value
    mk.wall_thickness = 0.5                                              # … and a set does nothing
    assert mk.workshop == text
    assert MW.remove_picked(sc) == ""
    mk.pick = "column " + cid
    assert MW.remove_picked(sc) == "The column removed." and mk.pick == ""


def test_a_wrong_change_is_refused_in_words_and_changes_nothing():
    MW = _MW()
    sc = _example()
    text = sc.fresing.maker.workshop
    with pytest.raises(W.WorkshopError, match="no setting"):
        MW.set_room(sc, "hall", height=3.0)
    with pytest.raises(W.WorkshopError, match="stays in its wall"):
        MW.set_opening(sc, "o1", wall="wBC")
    with pytest.raises(W.WorkshopError):
        MW.add_opening(sc, "nowhere", 1.0)
    with pytest.raises(W.WorkshopError):
        MW.move_corner(sc, "Z", 1.0, 1.0)
    assert sc.fresing.maker.workshop == text
    sc2 = _scene()
    with pytest.raises(W.WorkshopError, match="no workshop"):
        MW.move_corner(sc2, "A", 0.0, 0.0)


def test_problems_in_words():
    MW = _MW()
    sc = _scene()
    assert MW.problem_line(sc) == "" and MW.problems(sc) == []
    MW.new_from(sc, W.example())
    assert MW.problem_line(sc) == "No problems."
    MW.set_room(sc, "shop", eaves=80.0)
    said = MW.problems(sc)
    assert said and "80" in said[0] and "{" not in said[0]
    assert MW.problem_line(sc).startswith(said[0])
    MW.set_opening(sc, "o1", width=40.0)
    assert "(and" in MW.problem_line(sc)


# ------------------------------------------------------------------------------- undo, save, a copy, a newer format

def test_undo_goes_back_two_steps():
    MW = _MW()
    sc = _example()
    bpy.ops.ed.undo_push(message="made")
    first_text, first = sc.fresing.maker.workshop, _meshes(sc)
    MW.move_corner(sc, "B", 28.0, 0.0)
    bpy.ops.ed.undo_push(message="corner")
    MW.set_room(sc, "hall", eaves=11.0)
    bpy.ops.ed.undo_push(message="eaves")
    assert MW.get(sc).room("hall").eaves == 11.0
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    assert MW.get(sc).room("hall").eaves == 9.0 and MW.get(sc).nodes["B"] == (28.0, 0.0)
    bpy.ops.ed.undo()
    sc = bpy.context.scene
    assert sc.fresing.maker.workshop == first_text
    assert MW.get(sc).nodes["B"] == (26.0, 0.0)
    assert _meshes(sc) == first
    MW.move_corner(sc, "C", 41.0, 0.0)                                   # and it goes on from there
    _same_as_fresh(sc, "after undo")


def test_save_reopen_and_a_copy_of_the_project(tmp_path):
    MW = _MW()
    sc = _example()
    MW.move_corner(sc, "B", 27.0, 0.0)
    text = sc.fresing.maker.workshop
    meshes = _meshes(sc)
    path = str(tmp_path / "ws.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    copy_path = str(tmp_path / "ws copy.blend")
    bpy.ops.wm.save_as_mainfile(filepath=copy_path, copy=True)
    NUMBERS["file"] = dict(json_bytes=len(text), blend_bytes=os.path.getsize(path))
    for p in (path, copy_path):
        bpy.ops.wm.open_mainfile(filepath=p)
        sc = bpy.context.scene
        assert sc.fresing.maker.workshop == text
        assert _meshes(sc) == meshes                                     # the meshes are saved: nothing rebuilt
        assert sc.fresing.maker.collection is not None and MW.lamp_object(sc) is not None
        MW.set_room(sc, "shop", eaves=6.6)                               # and it goes on from there
        _same_as_fresh(sc, "after reopen")


def test_a_newer_format_and_a_broken_text_are_refused_in_words():
    MW = _MW()
    sc = _example()
    n = len(MW.objects(sc))
    mk = sc.fresing.maker
    data = W.to_data(MW.get(sc))
    data["format"] = W.FORMAT + 1
    mk.workshop = json.dumps(data)
    assert MW.get(sc) is None
    said = MW.problems(sc)
    assert len(said) == 1 and "newer" in said[0]
    with pytest.raises(W.WorkshopError, match="newer"):
        MW.build(sc)
    with pytest.raises(W.WorkshopError, match="newer"):
        MW.move_corner(sc, "A", 1.0, 1.0)
    assert len(MW.objects(sc)) == n                                      # what stands is left as it is
    mk.pick = "room hall"
    assert mk.room_eaves == 6.0                                          # a redraw never stops: the plain value
    for bad in ("not json", "[1, 2]", '{"nodes": 5}', "{" * 5000):
        mk.workshop = bad
        assert MW.get(sc) is None and MW.problems(sc) and "{" not in MW.problem_line(sc)[:1]


def test_remove_the_workshop():
    MW = _MW()
    sc = _example()
    meshes = [ob.data.name for ob in MW.objects(sc).values()]
    MW.remove(sc)
    assert not MW.has_workshop(sc) and MW.collection(sc, make=False) is None
    assert not any(bpy.data.meshes.get(n) for n in meshes)
    assert bpy.data.collections.get(MW.COLLECTION) is None
    MW.build(sc)                                                         # no workshop: nothing, no error
    assert MW.objects(sc) == {}


def test_the_cache_follows_the_text_and_a_load():
    MW = _MW()
    sc = _example()
    a = MW.get(sc)
    assert MW.get(sc) is a                                               # read once per text
    MW._on_load()
    assert MW._CACHE["ws"] is None and MW.get(sc) is not a
    assert MW._on_load in bpy.app.handlers.load_post


# ------------------------------------------------------------------------------------------- from the plan's layers

def _plan_scene(tmp_path):
    from fresing_render.blender import maker_plan
    sc = _scene()
    maker_plan.set_up_test(sc, str(tmp_path), "DXF", in_picture=False)
    return sc


def test_walls_and_doors_from_the_plans_layers(tmp_path):
    MW = _MW()
    sc = _plan_scene(tmp_path)
    t0 = time.perf_counter()
    said = MW.from_layer(sc, "A-WALL", eaves=7.0, roof="pitched")
    ws = MW.get(sc)
    assert said.startswith("4 walls") and len(ws.walls) == 4 and len(ws.rooms) == 1 and not ws.openings
    info = W.layout(ws)[0]
    xs = [p[0] for p in info.outline]
    ys = [p[1] for p in info.outline]
    assert abs(max(xs) - min(xs) - 40.0) < 0.02 and abs(max(ys) - min(ys) - 22.0) < 0.02
    said = MW.doors_from_layer(sc, "A-DOOR")
    NUMBERS["from_layers"] = dict(total_s=round(time.perf_counter() - t0, 4), words=said)
    ws = MW.get(sc)
    assert said.startswith("1 door found") and len(ws.openings) == 1
    o = ws.openings[0]
    assert o.kind == "roller" and abs(o.width - 5.0) < 0.02
    assert not [p for p in W.check(ws) if p.stops]
    _same_as_fresh(sc, "doors from layer")
    assert MW.doors_from_layer(sc, "A-DOOR").endswith("Move one of them.")  # the same door again: refused
    assert len(MW.get(sc).openings) == 1


def test_walls_from_a_layer_added_to_a_workshop(tmp_path):
    MW = _MW()
    sc = _plan_scene(tmp_path)
    MW.from_layer(sc, "A-WALL")
    n_walls = len(MW.get(sc).walls)
    MW.from_layer(sc, "A-WALL", replace=False)                           # the same walls again: nothing doubled
    assert len(MW.get(sc).walls) == n_walls
    assert "No walls" in MW.from_layer(sc, "S-GRID")                     # single lines: no walls, nothing changed
    assert len(MW.get(sc).walls) == n_walls
    _same_as_fresh(sc, "walls added")


def test_walls_from_the_examples_own_plan_lines():
    MW = _MW()
    sc = _scene()
    traced = T.walls_from_layer(T.lines_of(W.example()), layer="A-WALL")
    MW.new_from(sc, traced.to_workshop(eaves=6.0, roof="pitched"))
    assert len(MW.get(sc).rooms) >= 2


# -------------------------------------------------------------------------------------------- Place the machine

def test_place_the_machine_moves_roots_only():
    from mathutils import Vector

    from fresing_render.blender import build, panel_cache
    MW = _MW()
    sc = _example()
    roots = []
    for i, x in enumerate((0.0, 4.0)):
        root = bpy.data.objects.new(f"Model {i}", None)
        sc.collection.objects.link(root)
        root[build.PROP_ROOT] = True
        root.location = (x, 0.0, 0.0)
        part = bpy.data.objects.new(f"Part {i}", bpy.data.meshes.new(f"p{i}"))
        sc.collection.objects.link(part)
        part.parent = root
        roots.append((root, part))
    panel_cache.drop()
    bpy.context.view_layer.update()
    basis = [p.matrix_basis.copy() for _r, p in roots]
    assert MW.place_machine(sc, 13.0, 11.0, 90.0) == 2
    bpy.context.view_layer.update()
    assert [p.matrix_basis for _r, p in roots] == basis                  # the parts are never touched
    a, b = (r.matrix_world.translation for r, _p in roots)
    mid = (a + b) / 2
    assert (mid - Vector((13.0, 11.0, 0.0))).length < 1e-5
    assert abs((b - a).length - 4.0) < 1e-5 and abs((b - a).x) < 1e-5   # still 4 m apart, turned 90°
    assert MW.place_machine(_scene(), 1.0, 1.0) == 0                     # no model: nothing


# ----------------------------------------------------------------------------------------------- on a big scene

def test_a_change_on_a_big_scene():
    """What a change costs with 25,000 other objects in the scene (0498's floors): a corner move and a room setting
    with one update each – ≤ 0.35 s on the web machine (4 cores); the box here leaves room for a slow runner."""
    MW = _MW()
    sc = _scene()
    me = bpy.data.meshes.new("tri")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    coll = bpy.data.collections.new("many")
    for i in range(25000):
        coll.objects.link(bpy.data.objects.new(f"o{i}", me))
    sc.collection.children.link(coll)
    bpy.context.view_layer.update()
    MW.new_from(sc, W.example())
    bpy.context.view_layer.update()
    mk = sc.fresing.maker
    slots = MW.SLOTS_CHANGED[0]
    t0 = time.perf_counter()
    for i in range(5):
        mk.workshop = mk.workshop + " "
        bpy.context.view_layer.update()
    t_text = (time.perf_counter() - t0) / 5
    corner, room = [], []
    for k in range(3):
        t0 = time.perf_counter()
        MW.move_corner(sc, "B", 26.0 + 0.5 * (k + 1), 0.0)
        bpy.context.view_layer.update()
        corner.append(time.perf_counter() - t0)
        mk.pick = "room hall"
        t0 = time.perf_counter()
        mk.room_eaves = 9.0 + k + 1
        bpy.context.view_layer.update()
        room.append(time.perf_counter() - t0)
    NUMBERS["big_scene_25k"] = dict(text_write_and_update_s=round(t_text, 4),
                                    move_corner_with_update_s=[round(t, 4) for t in corner],
                                    room_eaves_with_update_s=[round(t, 4) for t in room])
    print("\nbig scene (25,000 objects):", NUMBERS["big_scene_25k"])
    assert MW.SLOTS_CHANGED[0] == slots
    assert min(corner) < 1.0 and min(room) < 1.0, NUMBERS["big_scene_25k"]
