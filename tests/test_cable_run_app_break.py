"""Task 0879b, the independent tester's findings: each test failed on the code it was written against. One short build, shared
(the example's short line with a corner of 90 degrees)."""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

pytest.importorskip("bpy")

HERE = os.path.dirname(os.path.abspath(__file__))
CORNER = [(0.0, -65.4), (0.0, -83.4), (0.0, -101.4), (25.0, -101.4), (50.0, -101.4), (75.0, -101.4)]


@pytest.fixture(scope="module")
def app():
    import addon_utils
    import bpy

    import fresing_render
    fresing_render.register()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    from fresing_render.blender import animation
    from fresing_render.blender import cable_run as R
    from fresing_render.blender import cable_run_example as X
    assert "FINISHED" in bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", X.MODEL), quality="draft")
    scene = bpy.context.scene
    got = X.set_up(scene, short=True)
    was = R.read(scene)
    R.put(scene, CORNER, None, [2], False, was["z"])
    R.apply(scene, was=was)
    assert R.worked(scene).run is not None, R.worked(scene).why
    animation.bake(scene, got["animation"])
    yield scene, got
    from fresing_render.blender import soil
    soil._RUNS.clear()
    fresing_render.unregister()


@pytest.fixture()
def run(app):
    """The built run; line, sections, pieces, camera and soil as they were afterwards."""
    from fresing_render.blender import animation
    from fresing_render.blender import cable_run as R
    scene, got = app
    s = R.settings(scene)
    line, rows, own, soil, cam, stale = s.line, R.rows_of(scene), s.own_sections, scene.fresing.soil.kind, scene.camera and scene.camera.name, scene.get(animation.STALE)
    yield scene, got
    s.line = line
    s["own_sections"], s["own_takes"], s["camera"] = own, False, True
    scene.fresing.soil.kind = soil
    scene.camera = scene.objects.get(cam) if cam else None
    R.keep_rows(scene, rows)
    R._forget()
    R.apply(scene, sections=False)
    if not stale and animation.STALE in scene:
        del scene[animation.STALE]


def _line(scene, points, marks=()):
    from fresing_render.blender import cable_run as R
    q = R.read(scene)
    R.settings(scene)["own_sections"] = False
    R.put(scene, points, None, marks, False, q["z"])
    R.apply(scene)
    w = R.worked(scene)
    assert w.run is not None, w.why
    return w


def test_a_corner_of_90_degrees_keeps_the_cables_in_the_guide(run):
    from mathutils import Vector

    from fresing_render.blender import cable_run as R
    from fresing_render.blender import cable_run_example as X
    from fresing_render.blender import paths_ground
    scene, _got = run
    q, rows = R.kept(scene)
    lay, cable = R.lay_of(scene), X.cables_of(scene)[2]
    corner = float(R.worked(scene).run.point_s[2])
    bad = []
    for i in np.flatnonzero((rows[:, 4] > 20.0) & (rows[:, 4] < corner + 8.0))[::25]:
        scene.frame_set(q["f0"] + int(i))
        mouth = np.array(lay.guide.matrix_world @ Vector(lay.mouth))
        p = np.asarray(paths_ground.shape_now(scene, cable)[0], float)
        off = float(np.linalg.norm(p - mouth, axis=1).min())
        if off > 1.0:
            bad.append((round(float(rows[i, 4]), 1), round(off, 1)))
    assert not bad, f"(metre, m from the guide's mouth to its cable): {bad}"


@pytest.mark.parametrize("heading", (-90, 90, 180, -120))
def test_a_straight_line_is_not_too_tight_whichever_way_it_goes(run, heading):
    a = math.radians(heading)
    scene, _got = run
    w = _line(scene, [(20.0, -125.0), (20.0 + 60.0 * math.cos(a), -125.0 + 60.0 * math.sin(a))])
    assert not [f.words for f in w.run.findings if f.tight]


def test_pieces_of_a_film_that_changed_are_not_queued_as_they_were(run):
    """The queue builds the film again: the old pieces' pictures show something else then."""
    import bpy

    from fresing_render.blender import animation
    from fresing_render.blender import cable_run as R
    scene, _got = run
    R.settings(scene).takes[0].seconds = 25.0
    assert animation.is_stale(scene)
    before = len(scene.fresing.queue)
    try:
        bpy.ops.fresing.run_queue()
    except RuntimeError:
        pass                                                    # refused in words: fine
    made = [(j.piece_first, j.piece_last) for j in scene.fresing.queue[before:]]
    while len(scene.fresing.queue) > before:
        scene.fresing.queue.remove(len(scene.fresing.queue) - 1)
    want = [tuple(p) for p in R.film_of(scene, R.item_of(scene), 25.0).sched.pieces]
    assert made in ([], want)


def test_another_soil_makes_another_pit_at_once(run):
    from fresing_render.blender import cable_run as R
    scene, _got = run
    R.worked(scene)
    scene.fresing.soil.kind = "MUD"
    now = R.worked(scene)
    R._forget()
    fresh = R.worked(scene)                                      # as after opening the project again
    assert (now.pit.soil, round(now.ends, 2)) == (fresh.pit.soil, round(fresh.ends, 2))


def test_a_typed_start_does_not_delete_the_section(run):
    from fresing_render.blender import cable_run as R
    scene, _got = run
    s = R.settings(scene)
    n = len(s.sections)
    assert n > 1
    s.sections[1].start = 0.2                                    # a drag of the field to the left goes through this
    assert len(s.sections) == n


def test_its_own_camera_ticked_later_is_there(run):
    import bpy

    from fresing_render.blender import cable_run as R
    scene, _got = run
    s = R.settings(scene)
    ob = bpy.data.objects.new("Mine", bpy.data.cameras.new("Mine"))
    scene.collection.objects.link(ob)
    s.camera = False
    was = R.camera(scene, new=False)
    was["fr_run_camera"] = False                                 # as in a project whose run was added with it off
    scene.camera = ob
    try:
        s.camera = True
        assert R.camera(scene, new=False) is not None
    finally:
        now = R.camera(scene, new=False)
        if now is not None:
            bpy.data.objects.remove(now)
        was["fr_run_camera"] = True
        scene.camera = was
        bpy.data.objects.remove(ob)


def test_a_line_on_the_sea_bed_opens_no_inland_pit(run):
    from fresing_render.blender import cable_run as R
    from fresing_render.blender import maker_coast
    scene, _got = run
    water = maker_coast.current(scene).place("WATER_LINE")[1]
    w = _line(scene, [(-20.0, water + 60.0), (20.0, water + 60.0), (60.0, water + 60.0)])
    assert {r.kind for r in R.settings(scene).sections} == {"WATER"}
    assert w.pit is None


def test_the_pit_is_at_the_inland_end_of_a_line_that_stops_on_the_beach(run):
    from fresing_render.blender import cable_run as R
    scene, _got = run
    w = _line(scene, [(20.0, -137.0), (0.0, -107.0), (0.0, -72.0), (-1.0, -30.0), (-2.0, 10.0)])
    kinds = [r.kind for r in R.settings(scene).sections]
    assert kinds[0] == "INLAND" and kinds[-1] == "BEACH"
    assert w.inland == "START"


def test_the_words_name_the_button_that_is_there(run):
    from fresing_render.blender import cable_run as R
    from fresing_render.blender import ops_cable_run
    scene, got = run
    row = R.digging(scene, got["machine"])[0]
    row.slot = False
    try:
        assert ops_cable_run.FRESING_OT_run_digs.bl_label in R.worked(scene).why
    finally:
        row.slot = True


def test_removing_the_run_takes_its_camera_too(run):
    import bpy

    from fresing_render.blender import cable_run as R
    scene, got = run
    keep = R.settings(scene).line
    try:
        assert bpy.ops.fresing.run_remove() == {"FINISHED"}
        assert R.camera(scene, new=False) is None and not (scene.camera and scene.camera.get("fr_run_camera"))
    finally:
        R.settings(scene).line = keep
        R.start_with(scene, got["machine"])


def test_the_film_goes_back_to_the_users_camera(run):
    """Its own camera off, or the run removed: not a camera that stands still from now on."""
    import bpy

    from fresing_render.blender import cable_run as R
    scene, _got = run
    ob = bpy.data.objects.new("Mine", bpy.data.cameras.new("Mine"))
    scene.collection.objects.link(ob)
    s = R.settings(scene)
    try:
        scene.camera = ob
        s.camera = False
        assert scene.camera is ob
        s.camera = True
        assert scene.camera is R.camera(scene, new=False)
        s.camera = False
        assert scene.camera is ob
    finally:
        bpy.data.objects.remove(ob)


def test_the_panel_says_what_is_wrong_before_build(run):
    from fresing_render.blender import cable_run as R
    scene, _got = run
    s = R.settings(scene)
    assert R.film_words(scene) == "" and not R.worked(scene).notes
    s.takes[1].start = s.takes[0].start + 1.0
    s.takes[1].end = s.takes[0].end + 2.0
    assert "overlap" in R.film_words(scene)
    s.takes[1].end = s.takes[0].end - 1.0
    assert "the same metres" in R.film_words(scene)
    s.takes[1].start, s.takes[1].end = 900.0, 910.0
    assert "past the end of the line" in R.film_words(scene)
    s.sections[len(s.sections) - 1].depth = 0.0
    assert "No open pit: the tool is up" in " ".join(R.worked(scene).notes)
    w = _line(scene, [(0.0, -30.0), (0.0, -60.0), (0.0, -900.0)])
    assert "leaves the ground" in " ".join(w.notes)


def test_a_pit_longer_than_the_line_is_refused_in_words(run):
    from fresing_render.blender import cable_run as R
    scene, _got = run
    s = R.settings(scene)
    _line(scene, [(0.0, -125.0), (0.0, -80.0), (0.0, -35.0)])
    long = s.pit_long
    try:
        s.pit_long = 100.0
        assert "too short for the pit" in R.worked(scene).why
    finally:
        s.pit_long = long


def test_the_words_are_in_the_users_units_whole_feet(run):
    from fresing_render.blender import cable_run as R
    from fresing_render.core import units
    scene, _got = run
    R.worked(scene)
    was = units.current()
    try:
        units.set_current(units.Choice(units.IMPERIAL))
        _line(scene, [(0.0, -60.0), (0.0, -101.4), (0.0, -130.0), (10.0, -101.0)])
        words = " ".join(f.words for f in R.worked(scene).run.findings)
        assert "At " in words and "′" not in words.split("At ", 1)[1].split(" the ", 1)[0], words
    finally:
        units.set_current(was)
