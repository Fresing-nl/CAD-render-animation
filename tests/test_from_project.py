"""Bring a model from another project (task 0523): 1 Import > Add model from project… – the core (``copy.bring``,
``copy.read_project``), a second import of the same file beside the first, Move by…. Blender as a module (no window);
the window in a real app: tools/ui_test_from_project.py."""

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
    before = {k: len(getattr(bpy.data, k)) for k in ("scenes", "objects", "collections", "worlds", "cameras")}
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
