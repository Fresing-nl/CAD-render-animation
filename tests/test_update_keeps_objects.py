"""Task 0345: a model update keeps the old Blender objects of unchanged parts.

Before this task the whole new revision was built next to the old one (every object new, ".001" names), then the old
model was deleted. Now the new file's parts are paired with the old objects first: an unchanged part (same mesh, its
place may change), an assembly and the model root keep their object; only new and changed parts get objects; only the
old objects that are not kept are deleted. The tests named below fail on the code before the task; ``test_full_switch…``, ``test_crane_update…``,
``test_copy_keeps…`` and ``test_kept_weld_bodies…`` guard what keeping objects could break.

Point 1 – kept objects: ``test_a_to_a_keeps_every_object``, ``test_a_to_b_keeps_unchanged_and_makes_changed``.
Point 2 – names: ``test_import_copies_keep_the_cad_name``, ``test_no_suffix_names_after_an_update``.
Point 3 – hooks: ``test_kept_part_keeps_joint_paint_logo_and_place``, ``test_kept_unlocked_assembly_stays_unlocked``,
``test_copy_keeps_its_name``, ``test_kept_weld_bodies_keep_their_welds``, ``test_lead_motion_drives_the_kept_part``.
Point 4 – a failed update: ``test_failed_update_leaves_the_project_as_it_was``.
"""
import os
import re

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, decals, faces, joints, logic, ops_import, reimport  # noqa: E402
from fresing_render.importer import runner  # noqa: E402

HERE = os.path.join(os.path.dirname(__file__), "data")
CRANE_A = os.path.join(HERE, "test_crane_a.step")
CRANE_B = os.path.join(HERE, "test_crane_b.step")
SUFFIX = re.compile(r"\.\d{3}$")
MARK = "_test_0345"


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    os.environ.pop(runner.FULL_ENV, None)
    os.environ.pop(reimport.KEEP_OFF, None)
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def load(tmp_path, path):
    ops_import.use_cache_root(str(tmp_path / "cache"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def update_to(sc, path, ok=True):
    root = build.model_roots(sc)[0]
    try:
        res = bpy.ops.fresing.import_step(filepath=path, quality="draft", update_root=root.name)
    except RuntimeError:                         # an operator's error report, in a background Blender
        if ok:
            raise
        res = {"CANCELLED"}
    if ok:
        assert res == {"FINISHED"}, sc.fresing.last_message
    bpy.context.view_layer.update()
    return res


def model(sc):
    return [o for o in sc.objects if o.get(build.PROP_KIND) in build.MODEL_KINDS]


def mark(sc):
    """A mark on every model object: only the very same object still has it after the update."""
    for i, o in enumerate(model(sc)):
        o[MARK] = i
    return {o[MARK]: o.get(build.PROP_UID) for o in model(sc)}


def named(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


# ---- a small model written at test time ----------------------------------------------------------------------------

def _write(path, block_h=20.0, screw_len=30.0, plate_at=200.0, extra=False, plate_in_frame=True, rod=False):
    """BLOCK, three SCREW M6 - 12.9 (a name Blender reads as "base.number"), PLATE in sub-assembly FRAME (or at the
    top), RIB in FRAME; ``extra``: a COVER, ``rod``: a part whose CAD name ends in ".000"."""
    from fresing_render.demo_model import geom as G
    root = G.Asm("TEST.KEEP")
    root.add(G.Part("BLOCK", G.box(0, 0, 0, 100, 50, block_h), (0.8, 0.2, 0.2)), instance="BLOCK:1")
    for k in range(3):
        root.add(G.Part("SCREW M6 - 12.9", G.cyl(3, screw_len), (0.3, 0.3, 0.3)), G.T(20 + 30 * k, 0, 60),
                 instance=f"SCREW M6 - 12.9:{k + 1}")
    frame = G.Asm("FRAME")
    plate = G.Part("PLATE", G.box(0, 0, 0, 60, 60, 5), (0.2, 0.6, 0.2))
    (frame if plate_in_frame else root).add(plate, G.T(0, plate_at, 0), instance="PLATE:1")
    frame.add(G.Part("RIB", G.box(0, 0, 0, 10, 60, 30), (0.2, 0.6, 0.2)), G.T(70, plate_at, 0), instance="RIB:1")
    root.add(frame, instance="FRAME:1")
    if extra:
        root.add(G.Part("COVER", G.box(0, 0, 0, 40, 40, 2), (0.9, 0.9, 0.1)), G.T(300, 0, 0), instance="COVER:1")
    if rod:
        root.add(G.Part("ROD 20 x 300.000", G.cyl(10, 300), (0.5, 0.5, 0.5)), G.T(300, 100, 0),
                 instance="ROD 20 x 300.000:1")
    G.write_step(root, str(path))
    return str(path)


@pytest.fixture(scope="module")
def models(tmp_path_factory):
    d = tmp_path_factory.mktemp("keep_models")
    return {
        "a": _write(d / "keep_a.step"),
        "b": _write(d / "keep_b.step", block_h=25.0, plate_at=250.0, extra=True),   # BLOCK changed, FRAME's parts
        #                                                                             moved, COVER new
        "screws": _write(d / "keep_screws.step", screw_len=35.0),                     # the screws changed
        "moved": _write(d / "keep_moved.step", plate_at=250.0),                       # only FRAME's parts moved
        "out": _write(d / "keep_out.step", plate_in_frame=False),                     # PLATE at the top
        "rod": _write(d / "keep_rod.step", rod=True),                                 # a new part "….000"
    }


# ---- point 1 -------------------------------------------------------------------------------------------------------

def test_a_to_a_keeps_every_object(tmp_path, models):
    """The same file again: every object of the model is kept, nothing is made or deleted (before: all new)."""
    sc = load(tmp_path, models["a"])
    marks = mark(sc)
    names = sorted(o.name for o in model(sc))
    update_to(sc, models["a"])
    assert sorted(o.get(MARK) for o in model(sc)) == sorted(marks)
    assert sorted(o.name for o in model(sc)) == names
    assert build.LAST_TIMES["kept"] == len(marks)
    assert sc.fresing.report_title.startswith("Model updated: 6 parts kept, 0 new, 0 missing")


def test_a_to_b_keeps_unchanged_and_makes_changed(tmp_path, models):
    """BLOCK changed shape: a new object; the moved PLATE and RIB keep theirs at their new place; COVER is new; the
    old BLOCK object is deleted. The joint on BLOCK follows to the new object."""
    sc = load(tmp_path, models["a"])
    marks = mark(sc)
    plate = named(sc, "PLATE")
    update_to(sc, models["b"])
    kept = {o.get(build.PROP_NAME) for o in model(sc) if MARK in o}
    assert "BLOCK" not in kept and "COVER" not in kept
    assert {"PLATE", "RIB", "SCREW M6 - 12.9", "FRAME", "TEST.KEEP"} <= kept
    assert named(sc, "PLATE") == plate
    assert abs(plate.matrix_world.translation.y - 0.25) < 1e-6
    assert sum(1 for o in sc.objects if o.get(build.PROP_NAME) == "BLOCK") == 1
    assert len(model(sc)) == len(marks) + 1
    assert "1 part changed shape: BLOCK" in " ".join(n.text for n in sc.fresing.report_notes)


def test_full_switch_makes_every_object_new(tmp_path, models):
    """The hidden switch FRESING_UPDATE_NEW_OBJECTS=1 is the path before the task (every object new): the oracle's
    other side in tests/test_update_reuse.py uses the full path for the same."""
    sc = load(tmp_path, models["a"])
    mark(sc)
    os.environ[reimport.KEEP_OFF] = "1"
    try:
        update_to(sc, models["a"])
    finally:
        os.environ.pop(reimport.KEEP_OFF, None)
    assert not any(MARK in o for o in model(sc))


# ---- point 2 -------------------------------------------------------------------------------------------------------

def test_import_copies_keep_the_cad_name(tmp_path, models):
    """Hunt 10 row 7: the second copy of "SCREW M6 - 12.9" was "SCREW M6 - 12.001" (Blender read ".9" as a number)."""
    sc = load(tmp_path, models["a"])
    screws = sorted(o.name for o in model(sc) if o.get(build.PROP_NAME) == "SCREW M6 - 12.9")
    assert screws == ["SCREW M6 - 12.9", "SCREW M6 - 12.9.001", "SCREW M6 - 12.9.002"]


def test_no_suffix_names_after_an_update(tmp_path, models):
    """0390's open point: the meshes of changed parts were "BLOCK.001" after an update; objects of changed copies
    lost the grade. Now objects and meshes keep their names, and the next update still finds the mesh."""
    sc = load(tmp_path, models["a"])
    before = sorted(o.name for o in model(sc))
    meshes = sorted({o.data.name for o in build.iter_parts(sc)})
    update_to(sc, models["screws"])
    assert sorted(o.name for o in model(sc)) == before
    assert sorted({o.data.name for o in build.iter_parts(sc)}) == meshes
    screw = named(sc, "SCREW M6 - 12.9")
    assert screw.data.name == "SCREW M6 - 12.9" and screw.data.get(build.MESH_OF) == screw.data.name
    update_to(sc, models["screws"])                            # the next update keeps that mesh (its key is there)
    assert build.LAST_TIMES["reused"] == build.LAST_TIMES["unique"]


def test_crane_update_has_no_suffix_names(tmp_path):
    sc = load(tmp_path, CRANE_A)
    names = {o.name for o in model(sc)}
    update_to(sc, CRANE_B)
    update_to(sc, CRANE_A)
    assert {o.name for o in model(sc)} == names
    made = [me.name for me in {o.data for o in build.iter_parts(sc)} if SUFFIX.search(me.name)
            and not any(o.get(build.PROP_NAME, "") == me.name for o in build.iter_parts(sc))]
    assert not made, made


# ---- point 3 -------------------------------------------------------------------------------------------------------

def _paint_and_logo(part):
    faces.paint(part, [0], "Paint test")
    starts = faces.face_starts(part.data)
    tri = np.empty(len(part.data.loops), np.int32)
    part.data.loops.foreach_get("vertex_index", tri)
    co = np.empty(len(part.data.vertices) * 3, np.float32)
    part.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    a, b, c = (Vector(co[i]) for i in tri.reshape(-1, 3)[int(starts[0])])
    decals.add(part, 0, (a + b + c) / 3.0, (b - a).cross(c - a).normalized(), "TEXT", text="KEEP")


def test_kept_part_keeps_joint_paint_logo_and_place(tmp_path, models):
    """A kept part keeps its joint, its painted face, its logo (one decal object, not two) and a place it was moved
    to (Place, task 0292). Before the task the place was read from the overwritten CAD matrix (lost) and the logo
    was added twice on the same object."""
    from fresing_render.blender import place
    sc = load(tmp_path, models["a"])
    rib, plate = named(sc, "RIB"), named(sc, "PLATE")
    _paint_and_logo(rib)
    joints.create(sc, "ROTATE", [rib], rib.matrix_world.translation.copy(), Vector((0, 0, 1)), name="Rib turn")
    joints.set_value(joints.find(sc, "Rib turn"), 0.3)
    assert not place.move(sc, [plate], Matrix.Translation((0.0, 0.0, 0.1)))
    bpy.context.view_layer.update()
    rib_world, plate_world = rib.matrix_world.copy(), plate.matrix_world.copy()
    mark(sc)
    update_to(sc, models["a"])
    assert MARK in rib and MARK in plate
    j = joints.find(sc, "Rib turn")
    assert j is not None and joints.members(j) == [rib] and abs(joints.get_value(j) - 0.3) < 1e-6
    assert np.allclose(np.array(rib.matrix_world), np.array(rib_world), atol=1e-6)
    assert np.allclose(np.array(plate.matrix_world), np.array(plate_world), atol=1e-6)
    assert place.is_placed(plate)
    assert "Paint test" in faces.groups_on(rib)
    logos = [it for it in list(rib.fresing_decals) + list(rib.data.fresing_decals)]
    assert len(logos) == 1 and not logos[0].lost
    assert sum(1 for o in sc.objects if decals.is_decal(o) and o.parent == rib) == 1


def test_kept_unlocked_assembly_stays_unlocked(tmp_path, models):
    sc = load(tmp_path, models["a"])
    frame = named(sc, "FRAME")
    logic.set_locked(frame, False)
    update_to(sc, models["b"])
    assert named(sc, "FRAME") == frame and not frame.get(build.PROP_LOCKED, True)


def test_copy_keeps_its_name(tmp_path, models):
    """A whole-model copy ("TEST.KEEP (2)") updated with its original keeps its own name. A guard for the kept root:
    the build gives it the file's name before ``copy.carry_root`` reads the copy's own."""
    from fresing_render.blender import copy
    sc = load(tmp_path, models["a"])
    root = build.model_roots(sc)[0]
    copy.paste(sc, [root])
    names = sorted(r.get(build.PROP_NAME) for r in build.model_roots(sc))
    update_to(sc, models["b"])
    assert sorted(r.get(build.PROP_NAME) for r in build.model_roots(sc)) == names
    assert len(build.model_roots(sc)) == 2


def test_kept_weld_bodies_keep_their_welds(tmp_path):
    """Welds from the CAD file (task 0323) on a weldment updated to the same file: every weld stays found. A guard for
    kept weld bodies: ``weld_cad.detect`` skipped bodies that already had welds, so a kept body's were all lost."""
    from fresing_render.blender import welds
    sc = load(tmp_path, os.path.join(HERE, "test_weldment.step"))
    before = sorted((it.name, it.lost) for it in welds.items(sc))
    update_to(sc, os.path.join(HERE, "test_weldment.step"))
    after = sorted((it.name, it.lost) for it in welds.items(sc))
    assert after == before
    assert not any(it.lost for it in welds.items(sc) if it.from_cad)


def test_lead_motion_drives_the_kept_part(tmp_path):
    from fresing_render import core
    from fresing_render.blender import lead_motions, tour
    from fresing_render.core import lead_motions as lm_core
    sc = load(tmp_path, CRANE_A)
    tour._boom_joint(sc)
    lm = lead_motions.add(sc, "Boom up", [lm_core.Row("Boom", 0.0, 0.4)])
    boom = joints.members(joints.find(sc, "Boom"))[0]
    mark(sc)
    update_to(sc, CRANE_A)
    assert MARK in boom and joints.members(joints.find(sc, "Boom"))[0] == boom
    lm = lead_motions.find(sc, "Boom up")
    lead_motions.apply(sc, lm, 100.0)
    assert abs(joints.get_value(joints.find(sc, "Boom")) - 0.4) < 1e-5
    del core


# ---- point 4 -------------------------------------------------------------------------------------------------------

def _state(sc):
    out = {}
    for o in model(sc):
        p = build.logical_parent(o)
        out[o.get(MARK)] = (o.name, o.get(build.PROP_UID), o.get(build.PROP_NAME), p.get(MARK) if p else None,
                            tuple(round(v, 6) for row in o.matrix_world for v in row), o.hide_render,
                            list(o.get(build.PROP_CAD_BASIS)), o.data.name if o.data else None)
    return out


def test_failed_update_leaves_the_project_as_it_was(tmp_path, models, monkeypatch):
    """A step fails half-way (after the kept objects took the new IDs and places and the new parts were made): the
    update is undone in place – the same objects with their old IDs, names, places and parents, the joint back on
    its part, no object or mesh left over."""
    from fresing_render.blender import tracks
    sc = load(tmp_path, models["a"])
    rib = named(sc, "RIB")
    logic.set_hidden(named(sc, "PLATE"), True)
    joints.create(sc, "ROTATE", [rib], rib.matrix_world.translation.copy(), Vector((0, 0, 1)), name="Rib turn")
    joints.set_value(joints.find(sc, "Rib turn"), 0.3)
    bpy.context.view_layer.update()
    mark(sc)
    before = _state(sc)
    n_objects, n_meshes = len(bpy.data.objects), len(bpy.data.meshes)

    calls = []

    def boom(*a, **k):                                         # the way back calls it again: then it works
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("failed on purpose")
        return real(*a, **k)
    real = tracks.after_model_update
    monkeypatch.setattr(tracks, "after_model_update", boom)
    assert update_to(sc, models["b"], ok=False) == {"CANCELLED"}
    assert "as it was" in sc.fresing.last_message, sc.fresing.last_message
    bpy.context.view_layer.update()
    assert _state(sc) == before
    assert len(bpy.data.objects) == n_objects and len(bpy.data.meshes) == n_meshes
    j = joints.find(sc, "Rib turn")
    assert j is not None and joints.members(j) == [rib] and abs(joints.get_value(j) - 0.3) < 1e-6
    monkeypatch.undo()
    update_to(sc, models["b"])                                 # and the update then works
    assert MARK in named(sc, "RIB")


# ---- found by the independent review -------------------------------------------------------------------------------

def _fail_once(monkeypatch):
    """The tracks' hook fails at its first call (the update), works at the second (the way back)."""
    from fresing_render.blender import tracks
    calls = []
    real = tracks.after_model_update

    def boom(*a, **k):
        calls.append(1)
        if len(calls) == 1:
            raise RuntimeError("failed on purpose")
        return real(*a, **k)
    monkeypatch.setattr(tracks, "after_model_update", boom)


def _keys(ob) -> dict:
    return {k: (ob[k].to_list() if hasattr(ob[k], "to_list") else ob[k]) for k in ob.keys()}


def test_way_back_restores_a_placed_kept_parts_file_place(tmp_path, models, monkeypatch):
    """A part placed by hand (Place) whose CAD place moves in the new revision; the update fails later. The way back
    puts its file place (``fr_file_basis``) back too, so the next update still adds the CAD move (review finding 1:
    it kept the new revision's and the plate missed the move)."""
    from fresing_render.blender import place
    sc = load(tmp_path, models["a"])
    plate = named(sc, "PLATE")
    assert not place.move(sc, [plate], Matrix.Translation((0.0, 0.0, 0.1)))
    bpy.context.view_layer.update()
    keys = _keys(plate)
    _fail_once(monkeypatch)
    assert update_to(sc, models["moved"], ok=False) == {"CANCELLED"}
    assert _keys(plate) == keys
    monkeypatch.undo()
    update_to(sc, models["moved"])
    t = named(sc, "PLATE").matrix_world.translation
    assert (t.y, t.z) == pytest.approx((0.25, 0.1), abs=1e-6)


def test_way_back_keeps_a_kept_part_out_of_an_excluded_assembly(tmp_path, models, monkeypatch):
    """PLATE moves into the excluded FRAME in the new revision; the update fails later: PLATE is not excluded after
    the way back (review finding 2: the exclusion spread to it stayed)."""
    sc = load(tmp_path, models["out"])
    logic.exclude([named(sc, "FRAME")], True)
    bpy.context.view_layer.update()
    plate = named(sc, "PLATE")
    was = (plate.get(build.PROP_EXCLUDED), plate.hide_select, plate.hide_render, plate.hide_viewport)
    _fail_once(monkeypatch)
    assert update_to(sc, models["a"], ok=False) == {"CANCELLED"}
    assert (plate.get(build.PROP_EXCLUDED), plate.hide_select, plate.hide_render, plate.hide_viewport) == was


def test_a_new_parts_mesh_keeps_a_cad_names_own_number(tmp_path, models):
    """A part named "ROD 20 x 300.000" that comes with an update has the same object and mesh names as in a fresh
    import (review finding 3: the mesh lost its ".000")."""
    sc = load(tmp_path, models["rod"])
    fresh = sorted((o.name, o.data.name) for o in build.iter_parts(sc))
    sc = load(tmp_path, models["a"])
    update_to(sc, models["rod"])
    assert sorted((o.name, o.data.name) for o in build.iter_parts(sc)) == fresh


def test_changed_weld_parts_keep_every_weld(tmp_path):
    """The PC check's Heavy weld frame (12 cells, 36 welds from the CAD file), then revision B with two fins taller:
    every weld kept, none lost, none twice. Found by the first full run: the old fins, still hanging from the kept
    frame, were seen by the weld finder beside the new ones (38 welds, 2 lost)."""
    from fresing_render.blender import weld_cad
    from fresing_render.pccheck import checks  # noqa: F401  (loads heavy the way the PC check does)
    from fresing_render.pccheck import heavy
    a, b = str(tmp_path / "welds_a.step"), str(tmp_path / "welds_b.step")
    info = heavy.make_weld_frame(a, 12, "A")
    heavy.make_weld_frame(b, 12, "B")
    sc = load(tmp_path, a)
    assert weld_cad.stats(sc)["welds"] == info["welds"] == 36
    update_to(sc, b)
    st = weld_cad.stats(sc)
    assert (st["welds"], st["lost"]) == (36, 0)
