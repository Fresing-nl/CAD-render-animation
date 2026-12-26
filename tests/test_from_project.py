"""Bring a model from another project (task 0523): 1 Import > Add model from project… – the core (``copy.bring``,
``copy.read_project``), a second import of the same file beside the first, Move by…. Blender as a module (no window);
the window in a real app: tools/ui_test_from_project.py."""

import json
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (build, copy, cylinders, joints, lesson, logic, paths, place,  # noqa: E402
                                    spool, workspaces)

DATA = os.path.join(os.path.dirname(__file__), "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
PATHS = os.path.join(DATA, "test_paths_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _fresh(path=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if path:
        assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


def _save(path):
    bpy.ops.wm.save_as_mainfile(filepath=str(path), copy=True)
    return str(path)


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def roots(scene):
    return {r.get(build.PROP_NAME): r for r in build.model_roots(scene)}


@pytest.fixture(scope="module")
def winch_project(tmp_path_factory):
    """A project with the cable paths model, its wire rope read from CAD and the winch drum on it."""
    scene = _fresh(PATHS)
    paths.set_up_test_model(scene, winch=True)
    path = _save(tmp_path_factory.mktemp("winch") / "winch project.blend")
    return path


def test_the_drum_and_cable_come_along(winch_project):
    """The drum project's drum + cable brought into a crane project: the cable pays out, the drum turns, nothing of
    the other project is left in this one."""
    scene = _fresh(CRANE)
    s = scene.fresing
    before = {k: len(getattr(bpy.data, k)) for k in ("scenes", "objects", "collections", "worlds", "cameras", "libraries",
                                                       "texts")}
    listing = copy.read_project(winch_project)
    assert not listing["error"], listing
    assert [m["name"] for m in listing["scenes"][0]["models"]] and listing["scenes"][0]["models"][0]["parts"] > 5
    assert {k: len(getattr(bpy.data, k)) for k in before} == before        # reading left nothing behind
    p = copy.bring(scene, winch_project)
    assert p["cables"] == 1 and p["drums"] == 1, p
    assert not [x for x in p["left"] if "Cable" in x or "Drum" in x], p["left"]
    assert len(bpy.data.scenes) == 1 and not [o for o in bpy.data.objects if o.name.startswith(copy.TMP)]
    assert not [i for k, c in copy._kinds() for i in c if i.name.startswith(copy.TMP)]
    names = sorted(roots(scene))
    assert len(names) == 2 and "TEST.CRANE" in names, names
    cable = s.cables[0]
    assert cable.name == "Wire rope" and paths.broken(scene, cable) == "", paths.broken(scene, cable)
    sp = s.spools[0]
    assert sp.cable == cable.name and sp.part is not None
    drum = joints.find(scene, sp.joint) if getattr(sp, "joint", "") else None
    a = np.array(paths.shape_now(scene, cable))
    j = joints.find(scene, cable.joint)
    turn0 = joints.get_value(drum) if drum is not None else None
    joints.set_value(j, 0.5)
    update()
    b = np.array(paths.shape_now(scene, paths.find(scene, "Wire rope")))
    assert float(np.abs(b - a).max()) > 1e-4                      # the cable moved
    if drum is not None:
        assert abs(joints.get_value(drum) - turn0) > 1e-3       # the drum turned


def _bounds_apart(scene, a, b) -> bool:
    (al, ah), (bl, bh) = place.bounds(scene, a), place.bounds(scene, b)
    return any(ah[i] <= bl[i] + 1e-6 or bh[i] <= al[i] + 1e-6 for i in range(3))


@pytest.fixture(scope="module")
def two_modules(tmp_path_factory):
    """Two projects, each with one module of a 'ship' placed where it stands on the ship (the crane at x 5 m, the
    cable paths model at y -3 m, turned 90°)."""
    folder = tmp_path_factory.mktemp("modules")
    out = []
    for step, M in ((CRANE, Matrix.Translation((5.0, 0.0, 0.0))),
                    (PATHS, Matrix.Translation((0.0, -3.0, 0.0)) @ Matrix.Rotation(math.radians(90), 4, "Z"))):
        scene = _fresh(step)
        r = build.model_roots(scene)[0]
        place.move(scene, [r], M)
        build.set_mat(r, build.PROP_REST_BASIS, r.matrix_basis)
        update()
        out.append((_save(folder / f"module {len(out) + 1}.blend"), r.get(build.PROP_NAME),
                    [list(v) for v in r.matrix_world]))
    return out


def test_two_modules_line_up_at_their_own_coordinates(two_modules):
    """Modules of one ship made in two projects come into a third where they stood in their own: same world place."""
    scene = _fresh()
    for path, _name, _W in two_modules:
        p = copy.bring(scene, path)
        assert len(p["roots"]) == 1 and "Brought" in " ".join(copy.summary(p)), p
    update()
    got = roots(scene)
    for _path, name, W in two_modules:
        r = got[name]
        assert float(np.abs(np.asarray(r.matrix_world) - np.asarray(W)).max()) < 1e-5, (name, r.matrix_world, W)
    a, b = got.values()
    assert _bounds_apart(scene, a, b)


def test_beside_lands_beside_what_is_there(two_modules):
    path, name, W = two_modules[0]
    scene = _fresh(CRANE)                     # the same crane where the module would land
    first = roots(scene)["TEST.CRANE"]
    p = copy.bring(scene, path, beside=True)
    update()
    r = bpy.data.objects[p["roots"][0]]
    assert r.get(build.PROP_NAME) == "TEST.CRANE (2)"
    assert _bounds_apart(scene, first, r)
    (fl, fh), (rl, rh) = place.bounds(scene, first), place.bounds(scene, r)
    width = rh.x - rl.x
    assert rl.x >= fh.x - 1e-6                                           # past the first, along +X only
    move = r.matrix_world.translation - Vector([row[3] for row in W[:3]])
    assert abs(move.y) < 1e-6 and abs(move.z) < 1e-6 and move.x > 0
    assert abs(move.x / (1.1 * width) - round(move.x / (1.1 * width))) < 1e-4    # whole steps of width + a tenth


def test_a_look_that_differs_here_is_kept(tmp_path):
    """The other project painted the crane's parts red; here their group has the plain look: the brought parts keep
    red in a group of their own ("<name> (2)"), this project's crane keeps its look."""
    scene = _fresh(CRANE)
    s = scene.fresing
    used = {o.get(build.PROP_GROUP) for o in scene.objects if o.get(build.PROP_KIND) == "part"}
    gname = next(g.name for g in s.groups if g.name in used and g.count)
    s.groups[gname].color = "RAL 3020"
    path = _save(tmp_path / "red crane.blend")
    scene = _fresh(CRANE)
    s = scene.fresing
    plain = s.groups[gname].color
    assert plain != "RAL 3020"
    p = copy.bring(scene, path)
    here = s.groups[gname]
    assert here.color == plain
    red = [g for g in s.groups if g.color == "RAL 3020"]
    assert len(red) == 1 and red[0].name == f"{gname} (2)", [(g.name, g.color) for g in s.groups]
    brought = [o for o in scene.objects if o.get(build.PROP_KIND) == "part"
               and build.model_root_of(o) is bpy.data.objects[p["roots"][0]]]
    assert brought and any(o.get(build.PROP_GROUP) == red[0].name for o in brought)
    assert any("looks different here" in x for x in p.get("looks", [])), p.get("looks")


def test_a_subassembly_comes_frozen(two_modules):
    path, _name, _W = two_modules[0]
    listing = copy.read_project(path)
    model = listing["scenes"][0]["models"][0]
    sub = next(x for x in model["subs"] if x["name"] == "BOOM.ASM")
    scene = _fresh()
    p = copy.bring(scene, path, uids=[sub["uid"]])
    r = bpy.data.objects[p["roots"][0]]
    assert r.get(copy.FROZEN) and copy.refused_update(r)
    assert "module 1.blend" in r.get(copy.COPY_OF, ""), r.get(copy.COPY_OF)


def test_what_cannot_be_brought_is_refused(tmp_path, two_modules):
    scene = _fresh(CRANE)
    n = len(bpy.data.objects)
    with pytest.raises(RuntimeError, match="no project"):
        copy.bring(scene, CRANE)
    with pytest.raises(RuntimeError, match="There is no file"):
        copy.bring(scene, str(tmp_path / "gone.blend"))
    path = _save(tmp_path / "open.blend")
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    n = len(bpy.data.objects)
    with pytest.raises(RuntimeError, match="the project that is open"):
        copy.bring(scene, path)
    # a project from a newer app: refused, nothing of it left
    other = _fresh(CRANE)
    other["fr_format"] = 9999
    newer = str(tmp_path / "newer.blend")
    bpy.data.libraries.write(newer, {other})
    scene = _fresh()
    n = len(bpy.data.objects)
    assert "newer Fresing Render" in copy.read_project(newer)["error"]
    with pytest.raises(RuntimeError, match="newer Fresing Render"):
        copy.bring(scene, newer)
    assert len(bpy.data.objects) == n and len(bpy.data.scenes) == 1


def test_a_second_import_of_the_same_file_lands_beside():
    scene = _fresh(CRANE)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    update()
    rs = build.model_roots(scene)
    assert len(rs) == 2 and _bounds_apart(scene, *rs)
    (al, ah), (bl, bh) = place.bounds(scene, rs[0]), place.bounds(scene, rs[1])
    assert abs(al.y - bl.y) < 1e-6 and abs(al.z - bl.z) < 1e-6        # along X only
    assert scene.fresing.last_message.startswith("Imported test_crane_a.step")


def test_move_by_along_an_axis_and_an_edge():
    from fresing_render.blender import ops_place
    scene = _fresh(CRANE)
    st = scene.fresing.place
    r = roots(scene)["TEST.CRANE"]
    ops_place.set_lock(r, False)
    for o in scene.objects:
        o.select_set(False)
    r.select_set(True)
    bpy.context.view_layer.objects.active = r
    st.space = "WORLD"
    w0 = r.matrix_world.translation.copy()
    st.by_distance, st.by_axis = 4.0, "Y"
    assert bpy.ops.fresing.place_move_by() == {"FINISHED"}
    update()
    assert (r.matrix_world.translation - w0 - Vector((0, 4.0, 0))).length < 1e-5
    # an edge of the base's top face: Move by follows its direction
    base = next(o for o in scene.objects if o.type == "MESH" and o.get(build.PROP_NAME) == "BASE")
    me = base.data
    top = max(me.polygons, key=lambda f: (f.normal.z, f.area))
    pt = base.matrix_world @ me.vertices[top.vertices[0]].co
    assert bpy.ops.fresing.place_pick_edge(part=base.name, face=top.index, point=tuple(pt)) == {"FINISHED"}
    assert st.by_axis == "EDGE" and st.by_edge_part
    d = Vector(st.by_edge)
    assert abs(d.length - 1.0) < 1e-5 and abs(d.z) < 1e-5
    w1 = r.matrix_world.translation.copy()
    st.by_distance = -0.5
    assert bpy.ops.fresing.place_move_by() == {"FINISHED"}
    update()
    assert (r.matrix_world.translation - w1 - d * -0.5).length < 1e-5
    st.by_edge = (0.0, 0.0, 0.0)
    with pytest.raises(RuntimeError):
        place.by_delta(scene, r, "WORLD", "EDGE", 1.0, (0.0, 0.0, 0.0))


def test_names_this_project_has_too_are_read_as_their_own(winch_project):
    """The other project's scene and model have the names of this project's ("Scene", "TEST.PATHS"): the window
    still lists them by their own names, and Add with what it lists works (found by the real-app test)."""
    scene = _fresh(PATHS)
    listing = copy.read_project(winch_project, again=True)
    sc = listing["scenes"][0]
    assert sc["name"] == scene.name and [m["name"] for m in sc["models"]] == ["TEST.PATHS"], listing
    p = copy.bring(scene, winch_project, uids=[sc["models"][0]["uid"]], scene_name=sc["name"], beside=True)
    assert p["cables"] == 1 and p["drums"] == 1
    assert sorted(roots(scene)) == ["TEST.PATHS", "TEST.PATHS (2)"]
    assert not [o for o in bpy.data.objects if o.name.startswith(copy.TMP)] and len(bpy.data.scenes) == 1


# ---------------------------------------------------------------------------
# task 0551c: the window draws, the list is read without opening the project, only the chosen model comes in,
# a brought model is never the project's first, Pick an edge follows the CAD face's outline
# ---------------------------------------------------------------------------

class _Layout:
    """A layout that writes down what is drawn (texts, icons, settings)."""

    def __init__(self, out):
        self._out = out

    def __getattr__(self, name):
        def call(*args, **kw):
            if kw.get("text"):
                self._out.append(kw["text"])
            if kw.get("icon"):
                self._out.append("icon:" + kw["icon"])
            if name == "prop" and len(args) > 1:
                self._out.append("prop:" + args[1])
            return _Layout(self._out)
        return call


def test_the_window_draws_a_picked_project_with_its_model_ticked(winch_project):
    """0550 row 1: with a project picked the window drew "could not draw its form (cannot access local variable
    'bpy' …)" – no model list, no tick. What the path's update runs, then the window's draw."""
    from types import SimpleNamespace

    from fresing_render.blender import ops_from_project as fp
    _fresh(CRANE)
    copy._READ.clear()
    d = SimpleNamespace(path=winch_project, picks="", beside=False)
    got = fp._read(d)
    assert not got["error"] and not got["older"], got
    out = []
    fp.draw_window(d, _Layout(out), SimpleNamespace(region=None))
    drawn = " | ".join(out)
    assert "TEST.PATHS" in drawn and " part" in drawn, drawn          # the model with its part count
    assert "icon:CHECKBOX_HLT" in out, drawn                          # ticked: the only model
    assert "prop:beside" in out, drawn                               # Beside what is there
    assert "Read the project" not in drawn and "could not" not in drawn, drawn


def test_the_list_is_read_without_opening_the_project(winch_project, tmp_path):
    """0551 #1: the list comes from what the project's save wrote into it – nothing of it comes into this project;
    a project without that list (saved by an older version) is read in a temporary place, never into this one."""
    from fresing_render.blender import models_listing
    _fresh(CRANE)
    assert models_listing.read(winch_project) is not None          # the save wrote it
    kinds = ("scenes", "objects", "meshes", "materials", "collections", "libraries", "texts", "images")
    before = {k: len(getattr(bpy.data, k)) for k in kinds}
    got = copy.read_project(winch_project, again=True)
    assert not got["error"] and got["scenes"][0]["models"][0]["name"] == "TEST.PATHS", got
    assert {k: len(getattr(bpy.data, k)) for k in kinds} == before
    # an older project: no list inside (written as a plain library file, no save handler)
    scene = _fresh(PATHS)
    older = str(tmp_path / "older.blend")
    bpy.data.libraries.write(older, {scene})
    _fresh(CRANE)
    assert models_listing.read(older) is None
    quick = copy.read_project(older, quick=True)
    assert quick["older"] and not quick["scenes"] and not quick["error"], quick
    before = {k: len(getattr(bpy.data, k)) for k in kinds}
    full = copy.read_project(older)
    assert not full["older"] and [m["name"] for m in full["scenes"][0]["models"]] == ["TEST.PATHS"], full
    assert {k: len(getattr(bpy.data, k)) for k in kinds} == before


@pytest.fixture(scope="module")
def two_models_project(tmp_path_factory):
    """One project with two models: the crane and the cable paths model."""
    scene = _fresh(CRANE)
    assert bpy.ops.fresing.import_step(filepath=PATHS, quality="draft") == {"FINISHED"}
    assert len(build.model_roots(scene)) == 2
    return _save(tmp_path_factory.mktemp("two") / "two models.blend")


def test_add_brings_only_the_chosen_model(two_models_project, monkeypatch):
    """0551 #1 / 0552 F1: only the ticked model's objects come into this project – never the other project's whole
    scene; afterwards nothing of the other project is linked or left."""
    scene = _fresh(CRANE)
    listing = copy.read_project(two_models_project, again=True)
    sc = listing["scenes"][0]
    pick = next(m for m in sc["models"] if m["name"] == "TEST.PATHS")
    own = len(bpy.data.objects)
    seen = []
    made = copy._make_objects

    def spy(*args, **kw):                    # what this project holds when the copies are made
        seen.append(len([o for o in bpy.data.objects if o.library is None]))
        return made(*args, **kw)
    monkeypatch.setattr(copy, "_make_objects", spy)
    p = copy.bring(scene, two_models_project, uids=[pick["uid"]], scene_name=sc["name"], beside=True)
    assert seen == [own], (seen, own)        # none of the other project's objects was copied in to read it
    assert sorted(roots(scene)) == ["TEST.CRANE", "TEST.PATHS"], sorted(roots(scene))
    brought = [o for o in scene.objects if build.model_root_of(o) is roots(scene)["TEST.PATHS"]]
    added = len(bpy.data.objects) - own
    assert added >= len(brought) and added - len(brought) < 20, (added, len(brought))
    assert len(bpy.data.libraries) == 0 and len(bpy.data.scenes) == 1
    assert not [i for k, c in copy._kinds() for i in c if i.library is not None]
    for o in brought:                        # what the copies use is this project's own
        assert o.library is None and (o.data is None or o.data.library is None)
        for sl in o.material_slots:
            assert sl.material is None or sl.material.library is None


def test_a_brought_model_is_not_the_first_model(winch_project):
    """0550 row 8: the model brought from a project made earlier became "first" (its import time came along), so
    Save As proposed the module's name."""
    from fresing_render.blender import project_name
    scene = _fresh(CRANE)
    assert project_name.first_model(scene).get(build.PROP_NAME) == "TEST.CRANE"
    copy.bring(scene, winch_project)
    assert project_name.first_model(scene).get(build.PROP_NAME) == "TEST.CRANE"


def test_an_older_project_runs_through_the_format_chain(winch_project, monkeypatch):
    """0551 #4: a project of an older format is carried to this one's by the upgrade chain before it is read – in
    memory only (its file stays as it is)."""
    from fresing_render.blender import compat
    core = compat.core
    scene = _fresh(CRANE)
    found = core.FORMAT                    # task 0671a: the open project is at this version's format (1 before the baseline)
    called = []

    def step(scenes):
        called.append([sc.name for sc in scenes])
    monkeypatch.setattr(core, "FORMAT", found + 1)
    monkeypatch.setattr(core, "BASELINE_FORMAT", found)
    monkeypatch.setattr(core, "STEPS", (core.Step(found, found + 1, "test step", "copy:nothing"),))
    monkeypatch.setattr(compat, "_resolve", lambda s: step)
    mtime = os.path.getmtime(winch_project)
    p = copy.bring(scene, winch_project)
    assert called == [["Scene"]] and p["roots"], called
    assert os.path.getmtime(winch_project) == mtime


def _deck(turn_deg: float = 0.0):
    """A 10 x 1 m deck plate: ONE CAD face of three triangles – the long side in two pieces, two diagonals inside."""
    scene = bpy.context.scene
    me = bpy.data.meshes.new("DECK")
    me.from_pydata([(0, 0, 0), (5, 0, 0), (10, 0, 0), (10, 1, 0), (0, 1, 0)], [], [(0, 1, 4), (1, 2, 4), (2, 3, 4)])
    me["fr_face_starts"] = [0, 3]
    ob = bpy.data.objects.new("DECK", me)
    scene.collection.objects.link(ob)
    ob[build.PROP_KIND] = "part"
    ob[build.PROP_NAME] = "DECK"
    ob.rotation_euler = (0.0, 0.0, math.radians(turn_deg))
    update()
    return ob


def test_pick_an_edge_follows_the_cad_face_outline():
    """0551 #2/#3: clicked near the middle of the deck's long side, Pick an edge gives that side (not a diagonal
    inside the face, 5.7° off), its whole length, the same sign from any triangle; it is one undo step."""
    from fresing_render.blender import ops_place
    assert "UNDO" in ops_place.FRESING_OT_place_pick_edge.bl_options
    scene = _fresh()
    st = scene.fresing.place
    ob = _deck(30.0)
    W = ob.matrix_world
    want = (W.to_3x3() @ Vector((1, 0, 0))).normalized()
    for face, local in ((1, (5.0, 0.4, 0.0)), (2, (5.0, 0.0, 0.0)), (0, (2.5, 0.3, 0.0))):
        st.by_edge = (0.0, 0.0, 0.0)
        assert bpy.ops.fresing.place_pick_edge(part=ob.name, face=face, point=tuple(W @ Vector(local))) \
            == {"FINISHED"}
        d = Vector(st.by_edge)
        angle = math.degrees(d.angle(want))
        assert angle < 1e-3, (face, angle, d)
    d, length = place.edge_direction(ob, 1, W @ Vector((7.0, 0.2, 0.0)))
    assert abs(length - 10.0) < 1e-5 and math.degrees(d.angle(want)) < 1e-3, (d, length)
    d2, _l = place.edge_direction(ob, 0, W @ Vector((5.0, 0.95, 0.0)))     # the far side, the same way round
    assert math.degrees(d2.angle(want)) < 1e-3, d2


def test_the_copy_tooltip_names_cables_and_drums():
    """0550 (E): the Copy tooltip says what comes along – cables and their drums too."""
    text = bpy.ops.fresing.copy.get_rna_type().description
    assert "cables" in text and "drums" in text, text


def test_the_model_list_reads_the_importers_names():
    """``models_listing`` runs on its own in a background Blender (no package imports): its names must stay the
    importer's."""
    from fresing_render.blender import models_listing as ml
    for k in ("PROP_UID", "PROP_NAME", "PROP_KIND", "PROP_ROOT", "PROP_CAD_PARENT", "MODEL_KINDS", "JOINT_KINDS"):
        assert getattr(ml, k) == getattr(build, k), k


def test_a_background_read_ends_after_another_project_is_opened(winch_project, monkeypatch, tmp_path):
    """The window's background read (an older project, or a big one open here) is polled by a timer that outlives
    opening another project (independent review of 0551c: a plain timer was dropped and "Reading…" never ended);
    Cancel / the end leave no file behind."""
    import json
    import subprocess
    from fresing_render.blender import models_listing, ops_from_project as fp
    got = models_listing.read(winch_project)
    assert got is not None
    started = []

    class Proc:                              # stands in for the background Blender: writes its answer at once
        def __init__(self, args, **kw):
            started.append(args)
            out = args[args.index("--") + 1]
            with open(out, "w", encoding="utf-8") as f:
                json.dump(got, f)

        def poll(self):
            return 0

        def wait(self, timeout=None):
            return 0

        def kill(self):
            pass
    monkeypatch.setattr(fp, "_blender_exe", lambda: str(tmp_path / "blender"))
    monkeypatch.setattr(subprocess, "Popen", Proc)
    _fresh(CRANE)
    copy._READ.clear()
    assert fp.start_reading(winch_project)
    assert started and started[0][-1] == winch_project and fp.reading(winch_project) >= 0
    out = fp.READING["out"]
    bpy.ops.wm.read_factory_settings(use_empty=True)      # another project opened while it reads
    assert bpy.app.timers.is_registered(fp._poll_reading)
    assert fp._poll_reading() is None                    # (what the timer does next)
    assert fp.reading() < 0 and not os.path.exists(out) and not os.path.exists(out + ".part")
    kept = fp.kept(winch_project)
    assert kept and not kept["error"] and kept["scenes"][0]["models"][0]["name"] == "TEST.PATHS", kept
    assert winch_project in fp.READ_DONE


def test_a_save_writes_the_model_list_only_when_the_models_changed(tmp_path, monkeypatch):
    """Task 0708 (review 0668 H 9): every save made the model list again – a pass over every object (0.1 s at 25,000
    parts, 0.5 s at 100,000). Now a save works it out only when the models may have changed: a save after a move or
    nothing keeps it; a new model, a rename or a removed model writes it again."""
    from fresing_render.blender import models_listing
    calls = []
    real = models_listing.listing
    monkeypatch.setattr(models_listing, "listing", lambda *a, **k: calls.append(1) or real(*a, **k))
    scene = _fresh(CRANE)
    logic.cached_tree(scene)                                         # (the tree the side panel keeps)
    path = str(tmp_path / "list.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    made = len(calls)
    r = build.model_roots(scene)[0]
    r.location.x += 1.0                                               # a move: the tree stays
    update()
    bpy.ops.wm.save_mainfile()
    bpy.ops.wm.save_mainfile()
    assert len(calls) == made, "a save after a move made the list again"
    assert bpy.ops.fresing.import_step(filepath=PATHS, quality="draft") == {"FINISHED"}
    update()
    bpy.ops.wm.save_mainfile()
    assert len(calls) == made + 1
    assert [m["name"] for m in _listed()] == ["TEST.CRANE", "TEST.PATHS"]
    p = roots(scene)["TEST.PATHS"]
    p.name = "PATHS RENAMED"                                          # a rename (no fr_name: the object's name counts)
    del p[build.PROP_NAME]
    logic.drop_tree_cache()                                           # (what the app's update handler does at a rename)
    bpy.ops.wm.save_mainfile()
    assert len(calls) == made + 2
    assert "PATHS RENAMED" in [m["name"] for m in _listed()]
    txt = bpy.data.texts[models_listing.NAME]                         # the text changed by hand: written again
    txt.from_string("{}")
    bpy.ops.wm.save_mainfile()
    assert len(_listed()) == 2
    _fresh(CRANE)
    assert [m["name"] for m in models_listing.read(path)["scenes"][0]["models"]] == ["PATHS RENAMED", "TEST.CRANE"]


def _listed():
    import json
    from fresing_render.blender import models_listing
    return json.loads(bpy.data.texts[models_listing.NAME].as_string())["scenes"][0]["models"]


# ---------------------------------------------------------------------------
# task 0625c: workshops in Add model from project… – a project's workshop row, saved workshops, Replace / Add
# ---------------------------------------------------------------------------

def _shop(scene, name="Shed", at=(0.0, 0.0), width=10.0):
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.core import workshop as W
    from fresing_render.core import workshop_presets as P
    MW.new_from(scene, P.placed(W.rectangle(width, 8.0, 4.0, "flat", name=name), to=at))
    return MW.get(scene)


def _empty():
    from fresing_render.blender import maker_workshop as MW
    scene = _fresh()
    MW.forget()
    return scene


def _window(path, picks="", beside=False, how="replace"):
    from types import SimpleNamespace
    return SimpleNamespace(path=path, picks=picks, beside=beside, how=how)


def _drawn(d):
    from types import SimpleNamespace

    from fresing_render.blender import ops_from_project as fp
    out = []
    fp.draw_window(d, _Layout(out), SimpleNamespace(region=None, scene=bpy.context.scene))
    return out


@pytest.fixture(scope="module")
def shop_only(tmp_path_factory):
    """A project whose scene holds only a workshop (no model)."""
    scene = _empty()
    _shop(scene, "Shed", at=(30.0, 0.0))
    return _save(tmp_path_factory.mktemp("shop") / "shed only.blend")


@pytest.fixture(scope="module")
def shop_and_crane(tmp_path_factory):
    """A project with the crane and a workshop round it."""
    from fresing_render.blender import maker_workshop as MW
    scene = _fresh(CRANE)
    MW.forget()
    _shop(scene, "Crane hall", at=(0.0, 0.0), width=14.0)
    return _save(tmp_path_factory.mktemp("shopcrane") / "crane hall.blend")


def test_a_project_with_only_a_workshop_is_listed_and_brought(shop_only):
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.blender import ops_from_project as fp
    scene = _fresh(CRANE)
    MW.forget()
    crane = roots(scene)["TEST.CRANE"]
    was = crane.matrix_world.copy()
    copy._READ.clear()
    d = _window(shop_only)
    got = fp._read(d)
    assert not got["error"] and got["scenes"] and got["scenes"][0].get("workshop"), got
    assert d.picks == "Scene\tworkshop"                          # the only thing to bring: ticked
    drawn = " | ".join(_drawn(d))
    assert "Workshop  ·  1 room" in drawn and "0 models · 1 workshop" in drawn, drawn
    assert "The workshop here:" not in drawn                   # this project has none: nothing to replace
    assert bpy.ops.fresing.add_from_project(path=shop_only, picks=d.picks) == {"FINISHED"}
    ws = MW.get(scene)
    assert ws is not None and ws.name == "Shed"
    from fresing_render.core import workshop_presets as P
    x0, _y0, x1, _y1 = P.bounds(ws)
    assert abs((x0 + x1) / 2 - 30.0) < 1e-6                     # Beside off: its own place (round x 30 m)
    assert crane.matrix_world == was                             # the machine never moves
    assert fp.NOTE and fp.NOTE[0].startswith("Workshop from shed only.blend: Shed: 1 room"), fp.NOTE
    assert not bpy.data.libraries and len(bpy.data.scenes) == 1


def test_a_workshop_and_a_model_together(shop_and_crane):
    """Both ticked, Beside on: the crane lands beside the one here and the workshop goes round the machines; this
    project's own workshop is replaced, or added to."""
    from fresing_render.blender import maker_presets as MS
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.blender import ops_from_project as fp
    from fresing_render.core import workshop_presets as P
    for how, rooms in (("replace", 1), ("add", 2)):
        scene = _fresh(PATHS)
        MW.forget()
        _shop(scene, "Here", at=(-80.0, 0.0))
        copy._READ.clear()
        d = _window(shop_and_crane, beside=True, how=how)
        got = fp._read(d)
        sc = got["scenes"][0]
        assert [m["name"] for m in fp.models_of(sc)] == ["TEST.CRANE"] and sc["workshop"], got
        d.picks = "\n".join([fp._key(sc["name"], fp.models_of(sc)[0]["uid"]), fp._key(sc["name"], fp.WORKSHOP)])
        drawn = " | ".join(_drawn(d))
        assert "The workshop here:" in drawn and "prop:how" in drawn, drawn
        assert bpy.ops.fresing.add_from_project(path=shop_and_crane, picks=d.picks, beside=True,
                                                how=how) == {"FINISHED"}
        assert sorted(n for n in roots(scene) if n != "Workshop doors") == ["TEST.CRANE", "TEST.PATHS"]
        ws = MW.get(scene)
        assert len(ws.rooms) == rooms, (how, len(ws.rooms))
        if how == "replace":
            assert ws.name == "Crane hall"
            assert P.main_room_middle(ws) == pytest.approx(MS.models_middle(scene), abs=1e-6)
        assert any(ln.startswith("Brought") for ln in fp.NOTE) and any("Workshop from" in ln for ln in fp.NOTE), \
            fp.NOTE


def test_a_saved_workshop_is_listed_and_brought(tmp_path, monkeypatch):
    from fresing_render.blender import locations
    from fresing_render.blender import maker_presets as MS
    from fresing_render.blender import maker_workshop as MW
    from fresing_render.blender import ops_from_project as fp
    from fresing_render.core import locations as L
    monkeypatch.setenv(locations.ENV, str(tmp_path / "config" / L.STATE_FILE))
    monkeypatch.setattr(locations, "documents", lambda: str(tmp_path / "Docs"))
    locations.forget()
    try:
        mine = tmp_path / "My workshops"
        mine.mkdir()
        assert locations.add_mine("surroundings", str(mine))
        locations.wait_reach()
        scene = _empty()
        _shop(scene, "Hall 7", at=(50.0, 0.0))
        path = MS.save(scene, "Hall 7", str(mine))
        scene = _fresh(CRANE)
        MW.forget()
        shops = fp.saved_workshops(again=True)
        assert [(e.name, e.badge) for e in shops] == [("Hall 7", "Mine")], shops
        d = _window("", picks=fp.saved_key(path))
        fp._read(d)                                              # no project picked: the saved tick stays
        assert d.picks == fp.saved_key(path)
        drawn = " | ".join(_drawn(d))
        assert "Saved workshops" in drawn and "Hall 7  ·  Mine" in drawn and "icon:CHECKBOX_HLT" in drawn, drawn
        assert bpy.ops.fresing.add_from_project(path="", picks=d.picks) == {"FINISHED"}
        assert MW.get(scene).name == "Hall 7" and MS.source_of(scene)["level"] == "mine"
        assert fp.NOTE and fp.NOTE[0].startswith("Saved workshop Hall 7: 1 room"), fp.NOTE
    finally:
        locations.forget()
        fp._SAVED_LIST["t"] = -1.0


def test_the_workshops_door_model_and_the_ticks_apart():
    """The workshop's own door model (maker_doors, "fr-ws-doors") is never a model to tick – it comes with the
    workshop; the three kinds of tick keys are read apart."""
    from fresing_render.blender import ops_from_project as fp
    sc = {"name": "Scene", "models": [{"name": "Workshop doors", "uid": "fr-ws-doors", "subs": []},
                                      {"name": "M", "uid": "u1", "subs": []}]}
    assert [m["uid"] for m in fp.models_of(sc)] == ["u1"]
    picks = "\n".join(["Scene\tu1", "Scene\tworkshop", fp.saved_key("/x/Hall 3.frsurr")])
    assert fp.picked(picks) == [("Scene", "u1")]
    assert fp.picked_workshops(picks) == ["Scene"] and fp.picked_saved(picks) == ["/x/Hall 3.frsurr"]


# ---------------------------------------------------------------------------
# task 0881d (review 0865b, finding 10): the own materials of every paint scheme come along, not only of the one shown
# ---------------------------------------------------------------------------

NIGHT_DATA = {"format": "fresing-material", "format_version": "1.1", "id": "rusty1", "name": "My rusty paint",
              "base": "paint_gloss", "changes": {"color": "#884400", "wear": 0.8, "rust": 0.9}}


def _two_groups(scene):
    """The names of two groups with parts of the crane."""
    used = [o.get(build.PROP_GROUP) for o in build.iter_parts(scene)]
    names = sorted({g for g in used if g and scene.fresing.groups.get(g) is not None})
    return names[0], names[1]


def _blend_entry(scene):
    """An own material made in the shader editor, as the picker keeps it: "FRM …" in the project, used by nothing."""
    mat = bpy.data.materials.new("FRM Picture paint")
    mat.use_nodes = True
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.new("fr test picture", 8, 8)
    tex.image.pack()
    mat.node_tree.links.new(tex.outputs[0], mat.node_tree.nodes["Principled BSDF"].inputs[0])
    mat.use_fake_user = True
    mat["fr_own_key"], mat["fr_own_stamp"] = "own:tex1", "1"
    data = {"format": "fresing-material", "format_version": "1.1", "id": "tex1", "name": "Picture paint",
            "base": "paint_satin", "changes": {}, "blend": {"file": "material.blend", "material": "Picture paint"}}
    pm = scene.fresing.project_materials.add()
    pm.name, pm.title, pm.blend_mat, pm.data = "own:tex1", "Picture paint", mat.name, json.dumps(data)
    return pm


@pytest.fixture(scope="module")
def schemes_project(tmp_path_factory):
    """Crane + cable paths model, three paint schemes: "Standard" shows, "Night" (an own rusty paint) and "Tender" (an
    own Blender material with a picture) do not."""
    from fresing_render.blender import material_picker as MP
    scene = _fresh(CRANE)
    assert bpy.ops.fresing.import_step(filepath=PATHS, quality="draft") == {"FINISHED"}
    s = scene.fresing
    a, b = _two_groups(scene)
    pm = s.project_materials.add()
    pm.name, pm.title, pm.data = "own:rusty1", "My rusty paint", json.dumps(NIGHT_DATA)
    _blend_entry(scene)
    logic.save_scheme(s, "Standard")
    plain = {n: (s.groups[n].material, s.groups[n].color) for n in (a, b)}
    for scheme, group, key in (("Night", a, "own:rusty1"), ("Tender", b, "own:tex1")):
        MP.apply(bpy.context, s.groups[group], MP.find(scene, key))
        logic.save_scheme(s, scheme)
        logic.apply_scheme(scene, "Standard")
        g = s.groups[group]
        g.material, g.color = plain[group]
        g.mat_key, g.wear, g.rust = "", 0.0, 0.0
    logic.save_scheme(s, "Standard")
    return _save(tmp_path_factory.mktemp("schemes") / "schemes.blend"), a, b


def _frm():
    return [m for m in bpy.data.materials if m.name.startswith("FRM ")]


def _check_schemes(scene, p, a, b):
    s = scene.fresing
    assert sorted(x.name for x in s.project_materials) == ["own:rusty1", "own:tex1"], p["notes"]
    brought = [o for o in build.iter_parts(scene) if build.model_root_of(o).name in p["roots"]]

    def group_of(name):                      # (the brought parts' group may be "<name> (2)" here)
        looks = [lk.group for sch in s.schemes for lk in sch.looks if lk.group.startswith(name)]
        return next(g for g in looks if any(o.get(build.PROP_GROUP) == g for o in brought))
    logic.apply_scheme(scene, "Night")
    g = s.groups[group_of(a)]
    assert (g.mat_key, round(g.wear, 2), round(g.rust, 2), g.color) == ("own:rusty1", 0.8, 0.9, "#884400")
    logic.apply_scheme(scene, "Tender")
    g = s.groups[group_of(b)]
    assert g.mat_key == "own:tex1" and g.material == "blender_material"
    (mat,) = _frm()                          # one copy, kept as the picker keeps it, with its picture
    assert mat.library is None and mat.use_fake_user and s.project_materials["own:tex1"].blend_mat == mat.name
    part = next(o for o in brought if o.get(build.PROP_GROUP) == g.name)
    shown = part.material_slots[0].material
    pictures = [n.image for n in shown.node_tree.nodes if n.type == "TEX_IMAGE"]
    assert pictures and pictures[0] is not None and pictures[0].library is None, shown.name
    assert not [x for x in p.get("looks", []) if "could not come along" in x]
    assert len(bpy.data.libraries) == 0


def test_add_brings_the_materials_of_every_paint_scheme(schemes_project):
    path, a, b = schemes_project
    scene = _fresh(os.path.join(DATA, "test_car.step"))
    p = copy.bring(scene, path)
    assert len(p["roots"]) == 2
    _check_schemes(scene, p, a, b)
    copy.bring(scene, path)                  # a second time: no second copy of a material
    assert sorted(x.name for x in scene.fresing.project_materials) == ["own:rusty1", "own:tex1"]
    assert len(_frm()) == 1, [m.name for m in _frm()]


def test_paste_brings_the_materials_of_every_paint_scheme(schemes_project):
    path, a, b = schemes_project
    bpy.ops.wm.open_mainfile(filepath=path)
    names = "\n".join(r.name for r in build.model_roots(bpy.context.scene))
    assert bpy.ops.fresing.copy(names=names) == {"FINISHED"}
    scene = _fresh(os.path.join(DATA, "test_car.step"))     # (the copy's file is written as this project goes)
    assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}
    _check_schemes(scene, copy.LAST_BRING, a, b)


def test_an_own_material_of_the_same_key_here_stays(schemes_project):
    path, _a, _b = schemes_project
    scene = _fresh(CRANE)
    pm = scene.fresing.project_materials.add()
    pm.name, pm.title, pm.data = "own:rusty1", "Mine", json.dumps(dict(NIGHT_DATA, name="Mine"))
    copy.bring(scene, path)
    assert [x.title for x in scene.fresing.project_materials if x.name == "own:rusty1"] == ["Mine"]


def test_a_material_that_cannot_come_is_named(schemes_project, tmp_path):
    """The other project lost the two materials its hidden schemes name: the note says which scheme's and no entry
    without its Blender material is brought (the scheme could not be shown)."""
    path, _a, _b = schemes_project
    bpy.ops.wm.open_mainfile(filepath=path)
    s = bpy.context.scene.fresing
    bpy.data.materials.remove(bpy.data.materials[s.project_materials["own:tex1"].blend_mat])
    s.project_materials.remove(s.project_materials.find("own:rusty1"))
    broken = _save(tmp_path / "lost.blend")
    scene = _fresh(CRANE)
    p = copy.bring(scene, broken)
    assert not list(scene.fresing.project_materials)
    said = " ".join(copy.summary(p))
    assert "The material 'Picture paint' of paint scheme 'Tender' could not come along" in said, said
    assert "A material of your own of paint scheme 'Night' could not come along" in said, said
    logic.apply_scheme(scene, "Tender")      # and showing it is no error
