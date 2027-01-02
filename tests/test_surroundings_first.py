"""Task 0746: surroundings first, the machine later (``blender/surroundings_first.py`` and the places that ask it).

An empty project -> a workshop -> an import: the hall is made round the origin and the model lands inside it; an empty
project -> a terrain with a hill in the middle -> an import: a level pad under the model (real Ctrl+Z takes both away,
in a real Blender: ``tests/surroundings_first_undo_child.py``); the counts (1 Import counts machines only) and every
gate of the brief's point 1 (which section / output needs a machine, any model or anything). Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_surroundings_first.py
"""

from __future__ import annotations

import os
import re
import subprocess

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
BLENDER = os.environ.get("FRESING_TEST_BLENDER",
                         os.path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender"))


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    bpy.ops.wm.read_homefile(use_empty=True)
    fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    from fresing_render.blender import maker_terrain, maker_workshop, panel_cache, workspaces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    maker_workshop.forget()
    maker_terrain.forget()
    panel_cache.drop()
    sc.fresing.out_folder = str(tmp_path)
    return sc


def _sf():
    from fresing_render.blender import surroundings_first
    return surroundings_first


def _import(sc) -> None:
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    from fresing_render.blender import panel_cache
    panel_cache.drop()


def _sections(sc) -> set:
    from fresing_render.blender import ui_top
    from fresing_render.core import places
    return {sec for sec in places.SECTIONS if ui_top._own_poll(getattr(bpy.types, sec), bpy.context)}


def _machine_box(sc):
    from fresing_render.blender import build
    SF = _sf()
    want, memo = set(SF.machines(sc)), {}
    return build.world_bounds([ob for ob in build.iter_parts(sc) if build.model_root_of(ob, memo) in want])


ALL = {"FRESING_PT_import", "FRESING_PT_structure", "FRESING_PT_looks", "FRESING_PT_motion", "FRESING_PT_scene",
       "FRESING_PT_animation", "FRESING_PT_queue", "FRESING_PT_lifting"}


# ------------------------------------------------------------------------------------------------ the workshop first

def test_a_workshop_without_a_model_is_made_round_the_origin(scene):
    from fresing_render.blender import maker_simple as MS, maker_workshop as MW
    MS.make(scene, 20.0, 14.0, 6.0, "pitched", 10.0, doors=1)
    xs = [p[0] for p in MW.get(scene).nodes.values()]
    ys = [p[1] for p in MW.get(scene).nodes.values()]
    assert (min(xs) + max(xs)) / 2 == pytest.approx(0.0, abs=1e-6)
    assert (min(ys) + max(ys)) / 2 == pytest.approx(0.0, abs=1e-6)
    assert max(xs) - min(xs) == pytest.approx(20.0, abs=1e-6)


def test_workshop_then_import_the_model_stands_inside(scene):
    from fresing_render.blender import maker_simple as MS, maker_workshop as MW
    SF = _sf()
    MS.make(scene, 30.0, 20.0, 7.0, "pitched", 10.0, doors=2)
    nodes = dict(MW.get(scene).nodes)
    # the doors are a model, not a machine: 4 Motion, 5, 6, 7 light up, 1 Import says "no model yet"
    assert scene.fresing.model_count >= 1 and SF.machine_count(scene) == 0
    assert SF.import_status(scene) == "no model yet"
    assert _sections(scene) == ALL
    from fresing_render.blender import ui_top
    assert ui_top.next_step(scene)[0] == SF.NEXT_PLACE
    _import(scene)
    assert dict(MW.get(scene).nodes) == nodes                     # a workshop that exists is never moved
    mn, mx = _machine_box(scene)
    assert -15.0 < mn[0] and mx[0] < 15.0 and -10.0 < mn[1] and mx[1] < 10.0, (mn, mx)
    assert "stands inside" in scene.fresing.last_message, scene.fresing.last_message
    assert SF.machine_count(scene) == 1 and _sections(scene) == ALL
    assert SF.import_status(scene) not in ("", "no model yet")
    assert "models" not in SF.import_status(scene)                # the doors are never counted


def test_a_machine_outside_the_hall_is_told_place_the_machine(scene):
    from fresing_render.blender import maker_simple as MS, maker_workshop as MW
    MS.make(scene, 6.0, 5.0, 4.0, "flat", 10.0, doors=1)
    ws = MW.get(scene)                                             # the hall moved far away from where models land
    for k, (x, y) in list(ws.nodes.items()):
        ws.nodes[k] = (x + 100.0, y)
    MW.new_from(scene, ws)
    _import(scene)
    assert "Place the machine" in scene.fresing.last_message, scene.fresing.last_message


# ------------------------------------------------------------------------------------------------ the terrain first

def test_terrain_with_a_hill_then_import_gets_a_level_pad(scene):
    from fresing_render.blender import maker_terrain as MT
    SF = _sf()
    MT.make(scene, 60.0, 60.0, 0.5)
    t = MT.current(scene)
    t.dab("raise", 0.0, 0.0, 12.0, 3.0)                          # a hill in the middle
    MT.update(scene)
    assert float(MT.current(scene).height(np.array([0.0]), np.array([0.0]))[0]) > 0.5
    assert MT.pad_settings(scene) == {} and not MT.pad_off(scene)
    assert SF.pad_line(scene) == ("No level pad yet – the first machine you import gets one", False)
    assert SF.has(scene, SF.ANYTHING) and not SF.has(scene, SF.MODEL)
    assert _sections(scene) == ALL
    _import(scene)
    pad = MT.pad_settings(scene)
    assert pad, scene.fresing.last_message
    assert "level pad" in scene.fresing.last_message
    mn, mx = _machine_box(scene)
    x0, y0, x1, y1 = pad["rect"]
    assert x0 <= mn[0] and mx[0] <= x1 and y0 <= mn[1] and mx[1] <= y1
    xs, ys = np.meshgrid(np.linspace(mn[0], mx[0], 7), np.linspace(mn[1], mx[1], 7))
    assert np.abs(MT.current(scene).height(xs, ys)).max() < 1e-6        # the machine stands level at z = 0
    assert SF.pad_line(scene) == ("The machine stands on its level pad", False)


def test_a_pad_the_user_has_is_left_alone(scene):
    from fresing_render.blender import maker_terrain as MT
    from fresing_render.core import terrain as T
    MT.make(scene, 60.0, 60.0, 0.5)
    t = MT.current(scene)
    t.add_stamp(T.Pad(rect=(10.0, 10.0, 14.0, 14.0), z=0.0, id=MT.PAD))   # the user's own pad, somewhere else
    MT._put_meta(MT.collection(scene), t)
    MT.update(scene)
    _import(scene)
    assert MT.pad_settings(scene)["rect"] == pytest.approx((10.0, 10.0, 14.0, 14.0))
    assert "Fit the pad" in scene.fresing.last_message
    assert _sf().pad_line(scene)[1]


def test_doors_and_cranes_never_get_the_pad(scene):
    from fresing_render.blender import maker_simple as MS, maker_terrain as MT
    MS.make(scene, 20.0, 14.0, 6.0, "pitched", 10.0, doors=2)
    MT.make(scene, 60.0, 60.0, 0.5)
    assert MT.pad_settings(scene) == {}                            # only the doors: no machine, no pad
    assert not MT.fit_pad(scene)


# ------------------------------------------------------------------------------------------------ counts and gates

def test_empty_project_opens_every_section_and_scene_output(scene):
    SF = _sf()
    from fresing_render.blender import ui_top
    assert not SF.has(scene, SF.ANYTHING) and SF.place_kinds(scene) == []
    assert _sections(scene) == ALL
    for section in ALL:
        assert ui_top.shows_section(bpy.context, section), section
        assert getattr(bpy.types, section).poll(bpy.context), section
    assert SF.import_status(scene) == ""
    assert ui_top.next_step(scene)[0].startswith("Start here")
    for key in ("still", "anim", "queue"):
        assert SF.output_ok(scene, key)
    for key in ("web", "product", "turn"):
        assert SF.output_why(scene, key) == SF.NO_MODEL
    assert ui_top.FRESING_PT_make.poll(bpy.context)


def test_the_gates_of_point_1(scene):
    """Each section and output: what it needs, with only a place / only doors and cranes / a machine."""
    SF = _sf()
    assert _sections(scene) == ALL
    scene.fresing.background = "QUAY"                              # a background with something in it
    assert SF.place_kinds(scene) == ["background"]
    from fresing_render.blender import ui_top
    assert ui_top.FRESING_PT_make.poll(bpy.context)
    for key in ("still", "anim", "queue"):
        assert SF.output_ok(scene, key) and SF.output_why(scene, key) == ""
    for key in ("web", "product", "turn"):
        assert not SF.output_ok(scene, key) and "imported machine" in SF.output_why(scene, key)
    # the section panels' own polls agree with the tabs
    assert ui_top.shows_section(bpy.context, "FRESING_PT_scene")
    assert ui_top.shows_section(bpy.context, "FRESING_PT_structure")
    assert bpy.types.FRESING_PT_scene.poll(bpy.context) and bpy.types.FRESING_PT_queue.poll(bpy.context)
    assert bpy.types.FRESING_PT_structure.poll(bpy.context) and bpy.types.FRESING_PT_looks.poll(bpy.context)
    scene.fresing.background = "COLOR"
    assert not SF.has(scene, SF.ANYTHING)


def test_a_camera_frames_the_workshop_alone(scene):
    from fresing_render.blender import cameras, maker_simple as MS
    MS.make(scene, 24.0, 16.0, 6.0, "pitched", 10.0, doors=1)
    pts = cameras._points(scene)
    lo, hi = pts.min(0), pts.max(0)
    assert hi[0] - lo[0] > 23.0 and hi[1] - lo[1] > 15.0, (lo, hi)
    ob = cameras.add_camera(scene, "ISO")
    assert ob is not None and scene.camera is ob


# ------------------------------------------------------------------------------------------------ real undo

def test_ctrl_z_takes_the_model_and_the_pad_away_in_a_real_blender(tmp_path):
    if not os.path.isfile(BLENDER):
        pytest.skip("no real Blender here")
    r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python",
                        os.path.join(HERE, "surroundings_first_undo_child.py"), "--", REPO, str(tmp_path)],
                       capture_output=True, text=True, timeout=300)
    out = r.stdout + r.stderr
    done = re.search(r"^DONE (\d+)", out, re.M)
    assert done is not None, out[-3000:]
    checks = re.findall(r"^CHECK (\S+) (ok|FAIL.*)$", out, re.M)
    assert len(checks) >= 4, out[-3000:]
    bad = [c for c in checks if c[1] != "ok"]
    assert done.group(1) == "0" and not bad, (bad, out[-3000:])


def test_samples_are_parts_but_never_the_first_import(scene):
    from fresing_render.blender import build, project_name, samples
    for kind in samples.KINDS:
        assert bpy.ops.fresing.sample_add(kind=kind) == {"FINISHED"}
    assert len(samples.roots(scene)) == 7
    assert len(list(build.iter_parts(scene))) > 7
    assert project_name.first_model(scene) is None
    assert _sf().machine_count(scene) == 0
    assert bpy.ops.fresing.xv_new.poll()
    _import(scene)
    machine, = _sf().machines(scene)
    assert project_name.first_model(scene) == machine
    parts = {p.name for p in build.iter_parts(scene) if samples.TAG not in p}
    assert parts
    assert bpy.ops.fresing.sample_remove() == {"FINISHED"}
    assert {p.name for p in build.iter_parts(scene)} == parts
    assert _sf().machines(scene) == [machine] and not samples.roots(scene)
    assert not bpy.ops.fresing.sample_remove.poll()


def test_brochure_before_import(scene):
    from fresing_render.core.sales import BROCHURE_ORDER
    for preset in BROCHURE_ORDER:
        assert bpy.ops.fresing.brochure(preset=preset) == {"FINISHED"}
        assert scene.camera and scene.camera.get("fr_brochure")
        assert "check the scene" in scene.fresing.last_message


def test_scene_jobs_before_import(scene):
    from fresing_render.blender import cameras, ui_add_list
    assert ui_add_list.shown(bpy.context)
    assert bpy.ops.fresing.lay_window.poll()
    cameras.add_camera(scene, "ISO")
    assert bpy.ops.fresing.queue_weathers.poll()
    assert bpy.ops.fresing.queue_weathers(w_CLEAR_DAY=True, w_SUNRISE=False, w_GREY_NORTH_SEA=False,
                                         w_NIGHT_SHIFT=False) == {"FINISHED"}
    assert len(scene.fresing.queue) == 1
    assert bpy.ops.fresing.camera_move_add(move="ORBIT") == {"FINISHED"}
    assert bpy.ops.fresing.email_clip.poll()


def test_first_placement_uses_footprint_and_keeps_old_camera(scene):
    from fresing_render.blender import after_first as first, cameras, samples
    assert first.before(scene, True) is None
    assert first.mismatch(1, 100) and first.mismatch(100, 1)
    assert not first.mismatch(1, 3)
    cam = cameras.add_camera(scene, "HIGH", 42)
    bpy.context.view_layer.update()
    saved = cam.matrix_world.copy()
    samples.add(scene, "plate")
    box = samples.add(scene, "box")
    box.location = (12., -5., 2.)
    bpy.context.view_layer.update()
    name, size, had = first.before(scene, True)
    assert name == box.name and had and size == pytest.approx(1.)
    _import(scene)
    assert scene.camera == cam and cam.matrix_world == saved
    root, = _sf().machines(scene)
    assert first.before(scene, False) is None
    assert bpy.ops.fresing.first_placement(root=root.name, sample=name, replace=True, had_camera=True,
                                          fit=True) == {"FINISHED"}
    assert first.foot(first.bounds(scene, root)) == pytest.approx((12., -5., 2.), abs=1e-4)
    assert len(samples.roots(scene)) == 1
    assert scene.camera != cam and cam.matrix_world == saved and cam.data.lens == 42


def test_personal_start_uses_saved_scene_and_template(scene, tmp_path, monkeypatch):
    from fresing_render.blender import cameras, scene_start
    monkeypatch.setattr(scene_start, "path", lambda: tmp_path / "mine.json")
    s = scene.fresing
    s.live_update = False
    s.background = "SKY"
    s.weather.hour = 17.5
    s.out_format, s.out_custom_w, s.out_custom_h = "custom", 1111, 555
    cam = cameras.add_camera(scene, "HIGH", 42)
    cam.location.x += 3
    from fresing_render.blender import logic
    group = logic.ensure_group(s, "Evening blue")
    group.color, group.wear = "#234567", .25
    assert bpy.ops.fresing.scene_start_save() == {"FINISHED"}
    location = tuple(cam.location)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    assert bpy.ops.fresing.scene_start_apply() == {"FINISHED"}
    s = scene.fresing
    assert s.groups["Evening blue"].color == "#234567" and s.groups["Evening blue"].wear == .25
    assert s.background == "SKY" and s.weather.hour == 17.5
    assert (s.out_custom_w, s.out_custom_h) == (1111, 555)
    assert scene.camera.data.lens == 42 and tuple(scene.camera.location) == pytest.approx(location)
    assert not s.model_count


def test_remove_sample_takes_its_joint_with_it(scene):
    from fresing_render.blender import build, samples
    samples.add(scene, "cylinder")
    part, = build.iter_parts(scene)
    part.select_set(True)
    bpy.context.view_layer.objects.active = part
    assert bpy.ops.fresing.joint_add(kind="ROTATE", axis="Z") == {"FINISHED"}
    assert len(scene.fresing.joints) == 1
    assert bpy.ops.fresing.sample_remove() == {"FINISHED"}
    assert not scene.fresing.joints
    assert not list(scene.objects)


def test_remove_sample_milling_parts(scene):
    from fresing_render.blender import machining, samples
    bit = samples.add(scene, "cylinder").children[0]
    stock = samples.add(scene, "box").children[0]
    machining.add_bit(scene, bit)
    machining.set_workpiece(scene, stock)
    mill = machining.settings(scene)
    assert mill.bits and mill.workpiece == stock
    assert bpy.ops.fresing.sample_remove() == {"FINISHED"}
    assert not mill.bits and not mill.workpiece and not mill.workpiece_uid
