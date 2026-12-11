"""Task 0606: the Make lifting gear window's state API, tested by an agent that did not write it (independent tester,
subagent D). Written from the brief (tasks/0606-own-gear-window.md), tasks/0606_prep/DESIGN.md and 0605's hand-over
(tasks/0605/OWN-GEAR-API.md): door 1 (a STEP file) and door 2 (parts of the project), refusals in words, clicks along
rays, the window's own undo, WLLs never guessed, positions, sling angle, Use once, Save to my library, Edit…, the .glb
beside a library item, the operators without a model, a load forgetting the window's gear.

The ten faults these tests found (FINDING 1-10 in the task report) are fixed; their tests now pass. Blender as a
Python module; the test gear is the invented ``fresing_render/data/test_gear_*.step``; everything is written to temp folders."""

from __future__ import annotations

import json
import os
import struct

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import lifting_own as LO  # noqa: E402
from fresing_render.core import lifting_own_model as LM  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "fresing_render", "data")


def gear(name: str) -> str:
    return os.path.join(DATA, f"test_gear_{name}.step")


@pytest.fixture(scope="module", autouse=True)
def registered(tmp_path_factory):
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    from fresing_render.blender import ops_import
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("own_gear_cache")))
    yield
    ops_import.use_cache_root(None)
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def OG():
    from fresing_render.blender import own_gear
    return own_gear


@pytest.fixture
def fresh(tmp_path):
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path / "out")
    OG().reset()
    f = OG().F()
    f.angle_from = "PLUMB"
    f.click_as = "AUTO"
    return sc


@pytest.fixture
def library(tmp_path, monkeypatch):
    """The Mine folders pointed at a temp folder: Save to my library never reaches the real home library."""
    from fresing_render.blender import locations
    from fresing_render.core import locations as L
    monkeypatch.setenv(locations.ENV, str(tmp_path / "config" / L.STATE_FILE))
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "Docs"))
    locations.forget()
    locations.set_mine_root(str(tmp_path / "mine"))
    for f in locations.paths("lifting") or [p.path for p in locations.folders("lifting")]:
        os.makedirs(f, exist_ok=True)
        locations.made(f)
    lib = locations.save_folder("lifting")
    assert lib and os.path.realpath(lib).startswith(os.path.realpath(str(tmp_path)))
    yield lib
    locations.forget()


def read(name: str):
    assert OG().read_file_now(gear(name)) == ""
    return OG().S["item"]


def ticked(where):
    return [q for q in getattr(OG().S["item"], where) if q.sure]


def red_ids():
    return {c.id for c in OG().checks() if c.level == LO.RED}


def ray_to(p):
    """The ray (origin, direction) into the round face whose hole lies nearest to ``p``."""
    S = OG().S
    best = None
    for o, d, _dia, _part in OG().hole_rays():
        hit = OG().look(o, d)
        if hit is None or hit[1] < 0:
            continue
        c = OG().hole(hit[1])[0]
        dist = float(np.linalg.norm(np.asarray(c, float) - np.asarray(p, float)))
        if best is None or dist < best[0]:
            best = (dist, o, d)
    assert best is not None and S["item"] is not None
    return best


def free_hole():
    """A ray into a round hole that no listed point is near (a click there adds a point), or None."""
    for o, d, dia, _part in OG().hole_rays():
        hit = OG().look(o, d)
        if hit is None or hit[1] < 0:
            continue
        c, _ax, bore, _plate, _p = OG().hole(hit[1])
        if bore is None:
            continue
        if OG().near_point(c, bore) is None:
            return o, d
    return None


def snapshot_numbers():
    it = OG().S["item"]
    return ([(tuple(np.round(q.p, 6)), q.sure, q.where) for q in it.top + it.bottom + it.left_out],
            it.kind, it.wll, [(p.name, p.wll, tuple(p.bottom)) for p in it.positions])


# ---------------------------------------------------------------------------------------------------------------------
# door 1: a STEP file

def test_door1_reads_the_file_and_nothing_enters_the_project(fresh):
    n_obj, n_me = len(bpy.data.objects), len(bpy.data.meshes)
    it = read("hframe")
    assert len(ticked("top")) == 1 and len(ticked("bottom")) == 4
    assert OG().S["door"] == "FILE" and OG().S["mesh"] is not None
    assert len(bpy.data.objects) == n_obj and len(bpy.data.meshes) == n_me
    assert it.wll is None and OG().F().wll == 0.0                  # never guessed
    assert "no_wll" in red_ids()
    assert OG().first_open() == "wll"                              # the only thing the app cannot propose


@pytest.mark.parametrize("what", ["empty", "missing", "txt", "garbage_step", "folder"])
def test_door1_refusals_are_words(fresh, tmp_path, what):
    if what == "empty":
        path = ""
    elif what == "missing":
        path = str(tmp_path / "nothere.step")
    elif what == "txt":
        path = str(tmp_path / "notes.txt")
        open(path, "w").write("ISO-10303-21;\n")
    elif what == "garbage_step":
        path = str(tmp_path / "broken.step")
        open(path, "wb").write(b"this is no STEP file at all\x00\xff" * 20)
    else:
        path = str(tmp_path)
    words = OG().read_file_now(path, timeout=120)
    assert isinstance(words, str) and words.strip(), what
    assert "Traceback" not in words
    assert OG().S["item"] is None
    assert OG().S["job"] is None


def test_a_refused_file_keeps_the_gear_already_read(fresh, tmp_path):
    """A wrong pick in the file dialog must not throw away the gear the user has been working on."""
    read("hframe")
    assert OG().start_file(str(tmp_path / "nothere.step"))
    assert OG().S["item"] is not None


def test_cancel_without_a_job_is_quiet(fresh):
    assert OG().cancel_file() is False
    assert OG().reading() == (False, 0.0)


# ---------------------------------------------------------------------------------------------------------------------
# door 2: parts in the project

def _import(name):
    assert bpy.ops.fresing.import_step(filepath=gear(name), quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    from fresing_render.blender import build
    roots = build.model_roots(bpy.context.scene)
    assert roots
    return roots[-1]


def test_door2_takes_the_selected_parts_and_their_children(fresh):
    root = _import("hframe")
    n_obj = len(bpy.data.objects)
    assert OG().take_objects(bpy.context, [root]) == ""
    assert OG().S["door"] == "PROJECT"
    assert len(ticked("top")) == 1 and len(ticked("bottom")) == 4
    assert len(OG().S["parts"]) == 8                                # the maker's 8 parts
    assert len(bpy.data.objects) == n_obj


def test_door2_one_part_alone_is_only_that_part(fresh):
    root = _import("hframe")
    from fresing_render.blender import logic
    meshes = [o for o in logic.descendants(root) if o.type == "MESH"]
    assert OG().take_objects(bpy.context, [meshes[0]]) == ""
    assert len(OG().S["parts"]) == 1


def test_door2_refusals_are_words(fresh):
    assert OG().take_objects(bpy.context, []).strip()
    me = bpy.data.meshes.new("empty")
    ob = bpy.data.objects.new("Empty mesh", me)
    bpy.context.scene.collection.objects.link(ob)
    words = OG().take_objects(bpy.context, [ob])
    assert words.strip() and OG().S["item"] is None
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    bpy.context.scene.collection.objects.link(cam)
    assert OG().take_objects(bpy.context, [cam]).strip()


def test_door2_selected_operator_with_nothing_selected(fresh):
    for o in bpy.context.scene.objects:
        o.select_set(False)
    assert bpy.ops.fresing.own_gear_selected() == {"CANCELLED"}
    assert OG().S["msg"] and OG().S["bad"]


# ---------------------------------------------------------------------------------------------------------------------
# clicks

def test_a_click_on_a_ticked_point_unticks_and_ticks_it_again(fresh):
    it = read("hframe")
    q = it.bottom[0]
    _d, o, d = ray_to(q.p)
    words = OG().click_ray(o, d)
    assert not q.sure and "not ticked" in words
    OG().click_ray(o, d)
    assert q.sure or it.bottom[0].sure


def test_a_click_on_nothing_says_why_and_changes_nothing(fresh):
    read("hframe")
    before = snapshot_numbers()
    h = len(OG().S["history"])
    words = OG().click_ray((1000.0, 1000.0, 1000.0), (0.0, 0.0, 1.0))
    assert words.startswith("Not") and len(words) > 10
    assert snapshot_numbers() == before and len(OG().S["history"]) == h


def test_a_click_on_a_flat_face_says_why_and_changes_nothing(fresh):
    it = read("hframe")
    lo, hi = np.asarray(it.lo, float), np.asarray(it.hi, float)
    before = snapshot_numbers()
    # straight down onto the frame, through the middle of its plan: a flat top face, far from every point
    words = None
    for fx in np.linspace(0.3, 0.7, 9):
        for fy in np.linspace(0.3, 0.7, 9):
            p = lo + (hi - lo) * np.array([fx, fy, 0.0])
            o = (p[0], p[1], hi[2] + 5.0)
            hit = OG().look(o, (0.0, 0.0, -1.0))
            if hit is None or hit[1] >= 0 or OG().near_point(hit[0], 0.0) is not None:
                continue
            words = OG().click_ray(o, (0.0, 0.0, -1.0))
            break
        if words:
            break
    assert words is not None, "no flat face found to click"
    assert words.startswith("Not")
    assert snapshot_numbers() == before


def test_a_click_in_a_free_hole_adds_a_point_and_undo_takes_it_away(fresh):
    it = read("hframe")
    ray = free_hole()
    assert ray is not None, "the H-frame has decoy holes that no point uses"
    n = len(it.top) + len(it.bottom)
    words = OG().click_ray(*ray)
    assert words.startswith("Added"), words
    it = OG().S["item"]
    assert len(it.top) + len(it.bottom) == n + 1
    assert OG().undo() is True
    it = OG().S["item"]
    assert len(it.top) + len(it.bottom) == n


def test_click_as_top_or_bottom_is_obeyed(fresh):
    read("hframe")
    ray = free_hole()
    OG().F().click_as = "TOP"
    n = len(OG().S["item"].top)
    assert OG().click_ray(*ray, click_as="TOP").startswith("Added")
    assert len(OG().S["item"].top) == n + 1 and OG().S["item"].top[-1].where == "top"


def test_a_click_on_a_grey_row_adds_it(fresh):
    """A grey row (left out by the finder, 'one click to add'): made here from the H-frame's hook A, as the finder
    would leave it, then clicked in the view."""
    it = read("hframe")
    q = it.bottom.pop(0)
    q.sure, q.where = False, ""
    it.left_out.append(q)
    p = np.asarray(q.p, float)
    _d, o, d = ray_to(p)
    words = OG().click_ray(o, d)
    it = OG().S["item"]
    assert words.startswith("Added"), words
    assert not it.left_out and len(it.bottom) == 4
    assert any(b.sure and np.allclose(b.p, p, atol=1e-6) for b in it.bottom)


def test_a_click_never_adds_a_bolted_joint_pattern(fresh):
    read("hollow")
    for o, d, _dia, part in OG().hole_rays():
        if part == "Rohr":
            OG().click_ray(o, d)
            break
    else:
        pytest.fail("no ray into the tube")
    it = OG().S["item"]
    assert not [q for q in it.top + it.bottom if q.kind == "pattern"]


def test_toggle_a_grey_row_from_the_list_adds_it(fresh):
    it = read("hollow")
    n = len(it.left_out)
    words = OG().toggle("", 0)
    assert words.startswith("Added") and len(OG().S["item"].left_out) == n - 1
    assert OG().toggle("top", 99).startswith("Not")
    assert OG().toggle("side", 0).startswith("Not")


def test_hole_rays_hit_their_own_round_face(fresh):
    read("hframe")
    rays = OG().hole_rays()
    assert len(rays) == len(OG().S["axes"]) == 11
    hits = 0
    for o, d, dia, _p in rays:
        hit = OG().look(o, d)
        hits += hit is not None and hit[1] >= 0
        assert dia > 0
    assert hits == len(rays)


# ---------------------------------------------------------------------------------------------------------------------
# the window's own undo

def test_each_change_is_one_step_and_undo_after_undo(fresh):
    it = read("hframe")
    q0, q1 = it.bottom[0], it.bottom[1]
    OG().toggle("bottom", 0)
    OG().toggle("bottom", 1)
    assert len(OG().S["history"]) == 2
    assert OG().undo()
    it = OG().S["item"]
    assert not it.bottom[0].sure and it.bottom[1].sure
    assert OG().undo()
    it = OG().S["item"]
    assert it.bottom[0].sure and it.bottom[1].sure and q0 is not None and q1 is not None
    assert OG().undo() is False and OG().S["msg"]


def test_undo_with_an_empty_history_and_no_gear(fresh):
    assert OG().undo() is False
    assert OG().S["msg"]


def test_undo_of_a_click_keeps_a_wll_typed_after_it(fresh):
    read("hframe")
    OG().toggle("bottom", 0)
    OG().F().wll = 12.0
    assert OG().undo()
    assert OG().S["item"].bottom[0].sure
    assert OG().F().wll == pytest.approx(12.0) and OG().S["item"].wll == pytest.approx(12.0)


def test_at_most_fifty_steps_are_kept(fresh):
    read("hframe")
    for _ in range(57):
        OG().toggle("bottom", 0)
    assert len(OG().S["history"]) == 50
    n = 0
    while OG().undo():
        n += 1
    assert n == 50


def test_the_kind_switch_is_one_undo_step(fresh):
    read("hframe")
    f = OG().F()
    assert f.kind == "FRAME"
    f.kind = "TOOL"
    assert OG().S["item"].kind == "TOOL"
    assert OG().undo()
    assert OG().S["item"].kind == "FRAME" and OG().F().kind == "FRAME"


def test_undo_does_not_touch_the_project(fresh):
    read("hframe")
    OG().F().wll = 12.0
    OG().use_once(fresh)
    OG().toggle("bottom", 0)
    OG().undo()
    assert len(fresh.fresing.lifting.own_gear) == 1


# ---------------------------------------------------------------------------------------------------------------------
# WLL, positions, mass, sling angle

def test_wll_red_until_typed(fresh):
    read("beam")
    assert "no_wll" in red_ids()
    with pytest.raises(LO.OwnError):
        OG().use_once(fresh)
    assert len(fresh.fresing.lifting.own_gear) == 0
    OG().F().wll = 6.0
    assert not red_ids()
    assert OG().S["item"].wll == pytest.approx(6.0)


def test_adjustable_beam_one_wll_per_position(fresh):
    it = read("adjust")
    f = OG().F()
    assert [p.name for p in f.positions] == ["4 m", "3 m", "2 m"]
    assert [c.id for c in OG().checks() if c.level == LO.RED].count("no_position_wll") == 3
    f.positions[0].wll = 8.0
    f.positions[1].wll = 10.0
    assert "no_position_wll" in red_ids()
    f.positions[2].wll = 12.0
    assert not red_ids()
    it = OG().S["item"]
    assert [p.wll for p in it.positions] == pytest.approx([8.0, 10.0, 12.0])
    OG().set_position(2)
    assert it.position == 2 and f.position == 2
    OG().set_position(7)                                          # not there: nothing changes
    assert it.position == 2
    data = LO.read_copy(json.loads(_use_once_json(fresh)))
    back = LO.read(data)
    assert [p.wll for p in back.positions] == pytest.approx([8.0, 10.0, 12.0])
    assert back.position == 2


def _use_once_json(scene):
    OG().use_once(scene)
    return scene.fresing.lifting.own_gear[-1].data


def test_position_names_are_editable_and_kept_in_the_copy(fresh):
    read("adjust")
    f = OG().F()
    f.positions[0].name = "Wide"
    for p, w in zip(f.positions, (8.0, 10.0, 12.0)):
        p.wll = w
    back = LO.read(LO.read_copy(_use_once_json(fresh)))
    assert back.positions[0].name == "Wide"


def test_a_renamed_position_keeps_its_name_and_wll_after_a_click(fresh):
    it = read("adjust")
    f = OG().F()
    f.positions[0].name = "Wide"
    f.positions[0].wll = 8.0
    top = it.top[0]
    _d, o, d = ray_to(top.p)
    OG().click_ray(o, d)                    # untick a top point …
    OG().click_ray(o, d)                    # … and tick it again: the positions are the same holes
    it = OG().S["item"]
    assert it.positions[0].name == "Wide" and it.positions[0].wll == pytest.approx(8.0)


def test_a_click_keeps_the_typed_position_wlls(fresh):
    it = read("adjust")
    f = OG().F()
    for p, w in zip(f.positions, (8.0, 10.0, 12.0)):
        p.wll = w
    _d, o, d = ray_to(it.top[0].p)
    OG().click_ray(o, d)
    OG().click_ray(o, d)
    assert [p.wll for p in OG().S["item"].positions] == pytest.approx([8.0, 10.0, 12.0])


def test_sling_angle_from_the_plumb_and_from_the_level(fresh):
    read("beam")
    f = OG().F()
    f.wll = 6.0
    assert f.angle_from == "PLUMB"                                # the owner's default (Q1)
    f.angle = 30.0
    assert OG().S["item"].top_sling_angle_max == pytest.approx(30.0)
    f.angle_from = "LEVEL"
    f.angle = 60.0                                                 # 60° from the level = 30° from the plumb
    assert OG().S["item"].top_sling_angle_max == pytest.approx(30.0)
    f.angle = 0.0
    assert OG().S["item"].top_sling_angle_max is None              # the plate states none


def test_sling_angle_round_trip_through_use_once_and_edit(fresh):
    read("beam")
    f = OG().F()
    f.wll = 6.0
    f.angle_from = "LEVEL"
    f.angle = 50.0
    OG().use_once(fresh)
    assert OG().edit_project(fresh, OG().S["item"].name) == ""
    assert OG().S["item"].top_sling_angle_max == pytest.approx(40.0)
    assert OG().F().angle == pytest.approx(50.0) and OG().F().angle_from == "LEVEL"


def test_mass_on_the_plate_zero_and_typed(fresh):
    read("hollow")
    f = OG().F()
    f.wll = 5.0
    f.mass_plate = 0.0
    it = OG().S["item"]
    assert it.mass_plate is None and it.mass_from == "model" and it.mass == pytest.approx(it.mass_model)
    f.mass_plate = 0.314
    assert it.mass_from == "plate" and it.mass == pytest.approx(0.314)
    back = LO.read(LO.read_copy(_use_once_json(fresh)))
    assert back.mass_plate == pytest.approx(0.314, rel=1e-3)


def test_switching_the_kind_reaches_the_kept_data(fresh):
    read("hframe")
    f = OG().F()
    f.wll = 12.0
    f.kind = "TOOL"
    cp = json.loads(_use_once_json(fresh))
    item = cp["item"]
    assert item["kind"] == "lifting_tool" and item["rigging"].get("tool") == "special"
    assert sorted(f.bl_rna.properties["kind"].enum_items.keys() if False else LO.KINDS) == \
        sorted(["SPREADER", "FRAME", "YOKE", "TOOL"])


# ---------------------------------------------------------------------------------------------------------------------
# Use once

def test_use_once_is_one_row_with_its_mesh_and_no_object(fresh):
    read("hframe")
    OG().F().wll = 12.0
    n_obj = len(bpy.data.objects)
    words = OG().use_once(fresh)
    assert words and "Use once" in words
    rows = fresh.fresing.lifting.own_gear
    assert len(rows) == 1 and len(bpy.data.objects) == n_obj
    row = rows[0]
    assert row.name == OG().S["item"].name
    assert row.mesh is not None and len(row.mesh.vertices) > 100 and len(row.mesh.polygons) > 100
    data = LO.read_copy(row.data)
    assert data["name"] == row.name
    assert row.revision == 1
    # the model stands in the item's own frame: its top point over the origin
    back = LO.read(data)
    assert len([q for q in back.top if not q.spare]) == 1 and len(back.bottom) == 4


def test_use_once_again_other_numbers_raises_the_revision_same_numbers_not(fresh):
    read("hframe")
    f = OG().F()
    f.wll = 12.0
    OG().use_once(fresh)
    OG().use_once(fresh)
    rows = fresh.fresing.lifting.own_gear
    assert len(rows) == 1 and rows[0].revision == 1
    f.wll = 14.0
    OG().use_once(fresh)
    assert len(rows) == 1 and rows[0].revision == 2
    assert json.loads(rows[0].data)["revision"] == 2
    assert LO.read_copy(rows[0].data)["wll"] in (14.0, 14000.0, pytest.approx(14.0), pytest.approx(14000.0))


def test_another_gear_under_a_name_already_kept_replaces_that_row(fresh):
    read("hframe")
    OG().F().wll = 12.0
    OG().use_once(fresh)
    name = OG().S["item"].name
    read("beam")
    OG().F().wll = 6.0
    OG().F().name = name
    from fresing_render.blender import ops_own_gear
    assert ops_own_gear._replacing(bpy.context, "ONCE")               # the page asks first
    OG().use_once(fresh)
    rows = fresh.fresing.lifting.own_gear
    assert len(rows) == 1 and rows[0].revision == 2
    back = LO.read(LO.read_copy(rows[0].data))
    assert len(back.bottom) == 2                                       # the beam's, not the frame's


def test_use_once_without_a_gear_refuses_in_words(fresh):
    with pytest.raises(LO.OwnError) as e:
        OG().use_once(fresh)
    assert str(e.value).strip()


def test_keep_operator_once_adds_one_row(fresh):
    read("hframe")
    OG().F().wll = 12.0
    from fresing_render.blender import ops_own_gear
    assert "UNDO" in ops_own_gear.FRESING_OT_own_gear_keep.bl_options
    assert bpy.ops.fresing.own_gear_keep(how="ONCE") == {"FINISHED"}
    assert len(bpy.context.scene.fresing.lifting.own_gear) == 1


def test_keep_operator_once_is_one_undo_step(fresh):
    pytest.skip("Blender as a Python module has no undo stack (CLAUDE.md section 8: the undo argument crashes); "
                "the real-app test tools/ui_test_own_gear.py must cover Ctrl+Z after Use once")


def test_keep_operator_red_and_no_model_cancel_in_words(fresh):
    assert bpy.ops.fresing.own_gear_keep(how="ONCE") == {"CANCELLED"}
    assert OG().S["msg"] and OG().S["bad"]
    read("hframe")                                                  # no WLL typed: red
    assert bpy.ops.fresing.own_gear_keep(how="ONCE") == {"CANCELLED"}
    assert "WLL" in OG().S["msg"] and len(bpy.context.scene.fresing.lifting.own_gear) == 0


def test_remove_takes_the_row_and_its_mesh(fresh):
    read("hframe")
    OG().F().wll = 12.0
    OG().use_once(fresh)
    name = fresh.fresing.lifting.own_gear[0].name
    me_name = fresh.fresing.lifting.own_gear[0].mesh.name
    assert bpy.ops.fresing.own_gear_remove(name="not there") == {"CANCELLED"}
    assert bpy.ops.fresing.own_gear_remove(name=name) == {"FINISHED"}
    assert len(fresh.fresing.lifting.own_gear) == 0
    me = bpy.data.meshes.get(me_name)
    assert me is None or me.users == 0


# ---------------------------------------------------------------------------------------------------------------------
# Save to my library

def _files(folder):
    out = []
    for dp, _dn, fn in os.walk(folder):
        out += [os.path.relpath(os.path.join(dp, f), folder) for f in fn]
    return sorted(out)


def test_save_door1_writes_json_glb_png_and_the_step(fresh, library):
    read("hframe")
    OG().F().wll = 12.0
    words = OG().save_library(library)
    assert words
    stem = OG().library_target(library)
    base = os.path.splitext(stem)[0]
    for ext in (".json", ".glb", ".png", ".step"):
        assert os.path.isfile(base + ext), ext
    assert not [f for f in _files(library) if f.endswith(".part")]
    d = json.load(open(stem))
    assert d["format_version"] == "1.1" and d.get("revision", 1) == 1


def test_save_door2_writes_json_glb_png_and_no_step(fresh, library):
    root = _import("yoke")
    assert OG().take_objects(bpy.context, [root]) == ""
    OG().F().wll = 3.0
    OG().save_library(library)
    base = os.path.splitext(OG().library_target(library))[0]
    for ext in (".json", ".glb", ".png"):
        assert os.path.isfile(base + ext), ext
    assert not os.path.isfile(base + ".step") and not os.path.isfile(base + ".stp")


def test_a_second_save_replaces_and_raises_the_revision(fresh, library):
    read("hframe")
    f = OG().F()
    f.wll = 12.0
    OG().save_library(library)
    path = OG().library_target(library)
    from fresing_render.blender import ops_own_gear, locations
    assert locations.save_folder("lifting", make=False) == library
    assert ops_own_gear._replacing(bpy.context, "SAVE")              # asks first
    f.wll = 15.0
    OG().save_library(library)
    d = json.load(open(path))
    assert d["revision"] == 2
    assert len([x for x in _files(library) if x.endswith(".json")]) == 1


@pytest.mark.parametrize("name", ["HF/12 \\ frame: \"A\"?", "Gear.", "Ünïcødé ŝpreader ä", "con", "  padded  "])
def test_odd_names_save_and_open_again(fresh, library, name):
    read("hframe")
    f = OG().F()
    f.wll = 12.0
    f.name = name
    OG().save_library(library)
    path = OG().library_target(library)
    assert os.path.isfile(path), path
    assert os.path.realpath(path).startswith(os.path.realpath(library))
    assert OG().edit_library(path) == ""
    assert OG().S["item"].name == name.strip()
    assert len(OG().S["axes"]) == 11


def test_a_name_of_dots_is_refused_in_words_by_the_keep_button(fresh, library):
    read("hframe")
    f = OG().F()
    f.wll = 12.0
    f.name = "..."
    from fresing_render.blender import ops_own_gear
    q = ops_own_gear._replacing(bpy.context, "SAVE")                # must not raise
    assert isinstance(q, str)


def test_a_very_long_name_saves_or_is_refused_in_words(fresh, library):
    read("hframe")
    f = OG().F()
    f.wll = 12.0
    f.name = "Spreader " + "x" * 291
    name = f.name
    try:
        OG().save_library(library)
    except LO.OwnError as e:                                          # refused in words: fine
        assert "Errno" not in str(e)
        return
    except OSError as e:
        pytest.fail(f"raw OSError: {e}")
    path = OG().library_target(library)
    assert os.path.isfile(path) and OG().edit_library(path) == ""
    assert OG().S["item"].name == name


def test_save_without_a_folder_or_a_gear_refuses_in_words(fresh, library):
    with pytest.raises(LO.OwnError):
        OG().save_library(library)
    read("hframe")
    OG().F().wll = 12.0
    with pytest.raises(LO.OwnError) as e:
        OG().save_library("")
    assert "Locations" in str(e.value)


def test_keep_operator_save_goes_to_the_mine_folder(fresh, library):
    read("hframe")
    OG().F().wll = 12.0
    assert bpy.ops.fresing.own_gear_keep(how="SAVE") == {"FINISHED"}
    assert os.path.isfile(OG().library_target(library))


# ---------------------------------------------------------------------------------------------------------------------
# Edit…

def test_edit_from_the_project_brings_back_points_positions_wlls_and_holes(fresh):
    read("adjust")
    f = OG().F()
    for p, w in zip(f.positions, (8.0, 10.0, 12.0)):
        p.wll = w
    f.positions[1].name = "Middle"
    f.angle = 35.0
    n_axes = len(OG().S["axes"])
    before = OG().S["item"]
    nt, nb = len(ticked("top")), len(ticked("bottom"))
    name = before.name
    OG().use_once(fresh)
    OG().reset()
    assert bpy.ops.fresing.own_gear_edit(name=name) == {"FINISHED"}
    it = OG().S["item"]
    assert it is not None and it.name == name
    assert len(ticked("top")) == nt and len(ticked("bottom")) == nb
    assert [p.name for p in it.positions] == ["4 m", "Middle", "2 m"]
    assert [p.wll for p in it.positions] == pytest.approx([8.0, 10.0, 12.0])
    assert [p.wll for p in OG().F().positions] == pytest.approx([8.0, 10.0, 12.0])
    assert it.top_sling_angle_max == pytest.approx(35.0)
    assert len(OG().S["axes"]) == n_axes
    assert len(OG().hole_rays()) == n_axes


def _model_now():
    """The window's model as it would be kept: points, triangles, axes (k, 7) and each triangle's round face."""
    P, T, ax, af = OG()._model_in_frame()
    return P, T, ax, LM.tri_axis_of(len(T), af)


def _same_model(before):
    """The window's model now (after Edit…) is the kept one: the same points, triangles, round faces and the same
    triangles on each round face."""
    P, T, ax, ta = before
    pts, tris = OG().S["mesh"]
    assert pts.shape == P.shape and np.allclose(pts, P, atol=1e-5)
    assert (np.asarray(tris) == T).all()
    got = np.array([list(o) + list(d) + [r] for o, d, r in OG().S["axes"]], float).reshape(-1, 7)
    assert np.allclose(got, ax, atol=1e-5)
    assert (np.asarray(OG().S["tri_axis"]) == ta).all()


def test_edit_from_the_library_brings_back_holes_on_their_triangles(fresh, library):
    read("hframe")
    OG().F().wll = 12.0
    before = _model_now()
    OG().save_library(library)
    path = OG().library_target(library)
    OG().reset()
    assert bpy.ops.fresing.own_gear_edit(path=path) == {"FINISHED"}
    assert OG().S["item"].wll == pytest.approx(12.0) and OG().F().wll == pytest.approx(12.0)
    assert len(OG().S["axes"]) == 11
    _same_model(before)
    assert len(ticked("bottom")) == 4


def test_edit_from_the_project_door2_holes_on_their_triangles(fresh):
    root = _import("hframe")
    assert OG().take_objects(bpy.context, [root]) == ""
    OG().F().wll = 12.0
    before = _model_now()
    OG().use_once(fresh)
    name = OG().S["item"].name
    OG().reset()
    assert OG().edit_project(fresh, name) == ""
    assert len(OG().S["axes"]) == 11
    _same_model(before)


def test_save_edit_save_keeps_the_model_where_it_was(fresh, library):
    read("hframe")
    OG().F().wll = 12.0
    OG().save_library(library)
    path = OG().library_target(library)
    glb = os.path.splitext(path)[0] + ".glb"
    m1 = LM.read_glb(open(glb, "rb").read())
    OG().edit_library(path)
    OG().save_library(library)
    m2 = LM.read_glb(open(glb, "rb").read())
    assert m1["points"].shape == m2["points"].shape
    assert np.allclose(m1["points"], m2["points"], atol=1e-4)
    assert np.allclose(m1["axes"], m2["axes"], atol=1e-4)
    d = json.load(open(path))
    assert d.get("revision", 1) == 1                                 # same numbers: not a new revision


def test_edit_then_use_once_does_not_ask_and_keeps_one_row(fresh):
    read("beam")
    OG().F().wll = 6.0
    OG().use_once(fresh)
    name = OG().S["item"].name
    OG().edit_project(fresh, name)
    from fresing_render.blender import ops_own_gear
    assert ops_own_gear._replacing(bpy.context, "ONCE") == ""
    OG().F().wll = 7.0
    OG().use_once(fresh)
    rows = fresh.fresing.lifting.own_gear
    assert len(rows) == 1 and rows[0].revision == 2


def test_edit_of_a_name_not_kept_and_a_damaged_copy_say_why(fresh):
    assert OG().edit_project(fresh, "nothing").strip()
    assert bpy.ops.fresing.own_gear_edit(name="nothing") == {"CANCELLED"}
    read("beam")
    OG().F().wll = 6.0
    OG().use_once(fresh)
    row = fresh.fresing.lifting.own_gear[0]
    row.data = "{not json"
    words = OG().edit_project(fresh, row.name)
    assert words.strip() and "Traceback" not in words
    row.data = json.dumps({"format": "something else"})
    assert OG().edit_project(fresh, row.name).strip()


def _saved(library):
    read("hframe")
    OG().F().wll = 12.0
    OG().save_library(library)
    return OG().library_target(library)


def test_edit_library_damaged_json_says_why(fresh, library):
    path = _saved(library)
    open(path, "w").write("{ damaged")
    OG().reset()
    words = OG().edit_library(path)
    assert words.startswith("Not") and OG().S["item"] is None


def test_edit_library_missing_glb_opens_without_its_model(fresh, library):
    path = _saved(library)
    os.remove(os.path.splitext(path)[0] + ".glb")
    OG().reset()
    assert OG().edit_library(path) == ""
    assert OG().S["item"] is not None and OG().S["msg"]
    assert OG().hole_rays() == []
    assert "no_wll" not in red_ids()


def test_edit_library_damaged_glb_json_part_says_why(fresh, library):
    path = _saved(library)
    glb = os.path.splitext(path)[0] + ".glb"
    data = bytearray(open(glb, "rb").read())
    data[24:40] = b"\xff" * 16                                       # inside the JSON chunk
    open(glb, "wb").write(bytes(data))
    OG().reset()
    assert OG().edit_library(path) == ""
    assert OG().S["item"] is not None and OG().S["msg"]


@pytest.mark.parametrize("cut", [0, 7])
def test_edit_library_truncated_glb_says_why(fresh, library, cut):
    path = _saved(library)
    glb = os.path.splitext(path)[0] + ".glb"
    data = open(glb, "rb").read()
    open(glb, "wb").write(data[:cut])
    OG().reset()
    assert OG().edit_library(path) == ""
    assert OG().S["item"] is not None


def test_edit_library_foreign_glb_says_why(fresh, library):
    path = _saved(library)
    glb = os.path.splitext(path)[0] + ".glb"
    doc = json.dumps({"asset": {"version": "2.0"}, "meshes": [{"primitives": [{"attributes": {}}]}]}).encode()
    doc += b" " * (-len(doc) % 4)
    body = struct.pack("<II", len(doc), 0x4E4F534A) + doc
    open(glb, "wb").write(struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body)
    OG().reset()
    assert OG().edit_library(path) == ""
    assert OG().S["item"] is not None


def test_edit_library_of_something_not_gear_says_why(fresh, tmp_path):
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"name": "Crane", "kind": "mobile_crane"}))
    words = OG().edit_library(str(p))
    assert words.startswith("Not") and OG().S["item"] is None
    assert OG().edit_library(str(tmp_path / "missing.json")).startswith("Not")


# ---------------------------------------------------------------------------------------------------------------------
# the .glb beside a library item (core/lifting_own_model)

def _doc_of(glb: bytes) -> dict:
    from fresing_render.core import web3d
    return web3d.read_glb(glb)[0]


def test_glb_round_trip_and_y_up():
    P = np.array([[1.0, 2.0, 3.0], [0, 0, 0], [0, 1, 0], [1, 0, 0]], np.float32)
    T = np.array([[0, 1, 2], [1, 2, 3]])
    ax = np.array([[0.1, 0.2, 0.3, 0, 0, 1, 0.04]])
    af = np.array([[1, 1, 0]])
    glb = LM.write_glb(P, T, ax, af, name="Ü/gear")
    doc = _doc_of(glb)
    from fresing_render.core import web3d
    _d, binary = web3d.read_glb(glb)
    pos = web3d.accessor_array(doc, binary, doc["meshes"][0]["primitives"][0]["attributes"]["POSITION"])
    assert np.allclose(pos[0], [1.0, 3.0, -2.0])                    # glTF is y up
    m = LM.read_glb(glb)
    assert np.allclose(m["points"], P) and (m["triangles"] == T).all()
    assert np.allclose(m["axes"], ax) and (m["axis_faces"] == af).all()


def test_glb_empty_model():
    try:
        glb = LM.write_glb(np.zeros((0, 3)), np.zeros((0, 3), int))
    except ValueError:
        return                                                       # refused in words: fine
    try:
        m = LM.read_glb(glb)
    except ValueError:
        return
    assert len(m["points"]) == 0 and len(m["triangles"]) == 0


def test_glb_triangle_naming_a_missing_point():
    with pytest.raises(ValueError):
        LM.write_glb(np.zeros((3, 3)), np.array([[0, 1, 3]]))
    with pytest.raises(ValueError):
        LM.write_glb(np.zeros((3, 3)), np.array([[0, 1, -1]]))


def _patched_glb(edit):
    P = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0]], np.float32)
    glb = LM.write_glb(P, np.array([[0, 1, 2]]), np.array([[0, 0, 0, 0, 0, 1, 0.1]]), np.array([[0, 1, 0]]))
    from fresing_render.core import web3d
    doc, binary = web3d.read_glb(glb)
    edit(doc)
    js = json.dumps(doc).encode()
    js += b" " * (-len(js) % 4)
    body = struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(binary), 0x004E4942) + binary
    return struct.pack("<III", 0x46546C67, 2, 12 + len(body)) + body


@pytest.mark.parametrize("bad", ["axes_shape", "face_index", "face_past_end", "not_a_list", "strings"])
def test_glb_damaged_extras_keep_the_model(bad):
    def edit(doc):
        ex = doc["meshes"][0]["extras"][LM.KEY]
        if bad == "axes_shape":
            ex["axes"] = [[1, 2, 3]]
        elif bad == "face_index":
            ex["axis_faces"] = [[0, 1, 5]]
        elif bad == "face_past_end":
            ex["axis_faces"] = [[0, 9, 0]]
        elif bad == "not_a_list":
            ex["axes"] = 7
        else:
            ex["axes"] = [["a", "b", "c", "d", "e", "f", "g"]]
    m = LM.read_glb(_patched_glb(edit))
    assert len(m["points"]) == 3 and len(m["triangles"]) == 1
    # a damaged list of round faces is never handed on pointing past the axes or the triangles
    assert len(m["axis_faces"]) == 0 or (m["axis_faces"][:, 2].max() < len(m["axes"]))


def test_glb_negative_axis_index_is_dropped():
    m = LM.read_glb(_patched_glb(lambda doc: doc["meshes"][0]["extras"][LM.KEY].__setitem__(
        "axis_faces", [[0, 1, -3]])))
    assert len(m["axis_faces"]) == 0


@pytest.mark.parametrize("raw", [b"", b"glTF", b"\x00" * 40])
def test_glb_garbage_is_a_value_error(raw):
    try:
        LM.read_glb(raw)
    except ValueError:
        return
    except Exception as e:  # noqa: BLE001
        pytest.fail(f"{type(e).__name__}: {e} – read_glb promises ValueError")
    pytest.fail("garbage read as a model")


def test_runs_and_tri_axis_of_agree():
    ta = np.array([-1, 0, 0, 1, 1, 1, -1, 0, 2])
    r = LM.runs(ta)
    assert (LM.tri_axis_of(len(ta), r) == ta).all()
    assert LM.runs([]).shape == (0, 3)
    assert (LM.tri_axis_of(3, np.zeros((0, 3))) == -1).all()


# ---------------------------------------------------------------------------------------------------------------------
# operators without a model, and a load

@pytest.mark.parametrize("call", [
    lambda: bpy.ops.fresing.own_gear_tick(where="top", index=0),
    lambda: bpy.ops.fresing.own_gear_tick(where="", index=3),
    lambda: bpy.ops.fresing.own_gear_position(index=2),
    lambda: bpy.ops.fresing.own_gear_step(step="wll"),
    lambda: bpy.ops.fresing.own_gear_cancel(),
    lambda: bpy.ops.fresing.own_gear_keep(how="SAVE"),
    lambda: bpy.ops.fresing.own_gear_keep(how="ONCE"),
    lambda: bpy.ops.fresing.own_gear_edit(name=""),
    lambda: bpy.ops.fresing.own_gear_edit(path="/nowhere/x.json"),
    lambda: bpy.ops.fresing.own_gear_remove(name="x"),
    lambda: bpy.ops.fresing.own_gear_selected(),
    lambda: bpy.ops.fresing.own_gear_file(filepath="/nowhere/x.step"),
])
def test_operators_do_not_crash_without_a_model(fresh, library, call):
    try:
        res = call()
    except RuntimeError as e:
        assert "poll()" in str(e), str(e)                             # refused by its poll is fine, a traceback not
        return
    assert res in ({"FINISHED"}, {"CANCELLED"})
    assert len(bpy.context.scene.fresing.lifting.own_gear) == 0


def test_fields_typed_without_a_gear_do_nothing(fresh):
    f = OG().F()
    f.wll = 3.0
    f.name = "Nothing"
    f.kind = "YOKE"
    f.mass_plate = 1.0
    assert OG().S["item"] is None and OG().checks() == []
    assert OG().first_open() == "model"


def test_opening_another_project_forgets_the_gear(fresh, tmp_path):
    read("hframe")
    OG().F().wll = 12.0
    OG().toggle("bottom", 0)
    blend = str(tmp_path / "other.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend, copy=True)
    bpy.ops.wm.open_mainfile(filepath=blend)
    S = OG().S
    assert S["item"] is None and S["history"] == [] and S["mesh"] is None and S["scene"] == ""


def test_a_project_kept_gear_survives_save_and_open(fresh, tmp_path):
    read("hframe")
    OG().F().wll = 12.0
    OG().use_once(fresh)
    name = OG().S["item"].name
    blend = str(tmp_path / "kept.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend)
    bpy.ops.wm.open_mainfile(filepath=blend)
    sc = bpy.context.scene
    rows = sc.fresing.lifting.own_gear
    assert len(rows) == 1 and rows[0].mesh is not None and len(rows[0].mesh.vertices)
    assert OG().edit_project(sc, name) == ""
    assert len(OG().S["axes"]) == 11
