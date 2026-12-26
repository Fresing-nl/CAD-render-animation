"""Task 0682 (crash hunt 0670 C3, C4): the live hose and cable update never swaps a mesh behind undo's back.

Blender's undo keeps an object that did not change between two undo steps as it is in memory. The live update writes
after the last undo step (a depsgraph handler), and it used to give the shapes object a NEW mesh when the number of
points changed (a Build, a via point, Stop): the next Ctrl+Z freed that mesh and left the shapes object pointing at it
– "Mesh … is outside of main database", then a crash (0670: Shape the route → 2 clicks → Ctrl+Z; crane set-up Save →
Ctrl+Z). Now every shapes mesh is rewritten IN PLACE (``flex.fit_points``), and nothing is written while an undo
loads (``undo_pre`` … ``undo_post``). The real app's Ctrl+Z is tested in ``tools/ui_test_live_undo.py``.

Blender as a Python module (no undo stack here: the handlers are called as Blender calls them)."""

import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import fresing_render  # noqa: E402
from fresing_render.blender import animation, flex, joints, paths, spool  # noqa: E402

HOSES = os.path.join(HERE, "data", "test_flex_hoses_a.step")
CABLES = os.path.join(HERE, "data", "test_paths_a.step")
SPOOL = os.path.join(HERE, "data", "test_spool.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    flex._STATE["undoing"] = False
    fresing_render.unregister()


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    return str(tmp_path_factory.mktemp("live_undo"))


@pytest.fixture(autouse=True)
def not_undoing():
    flex._STATE["undoing"] = False
    yield
    flex._STATE["undoing"] = False


def load(folder, path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = folder
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def ident(me):
    """Which datablock this is (the same mesh in memory, not only the same name)."""
    return me.session_uid, me.as_pointer()


def points(me) -> np.ndarray:
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    return co.reshape(-1, 3)


# ---------------------------------------------------------------------------
# the helper
# ---------------------------------------------------------------------------

def test_fit_points_keeps_the_datablock_and_gives_the_attributes():
    me = bpy.data.meshes.new("fit test")
    me.vertices.add(4)
    was = ident(me)
    flex.fit_points(me, 10, (("fr_x", "FLOAT_VECTOR"), ("fr_s", "FLOAT")))
    assert ident(me) == was and len(me.vertices) == 10
    assert me.attributes["fr_x"].data_type == "FLOAT_VECTOR" and me.attributes["fr_s"].data_type == "FLOAT"
    flex.fit_points(me, 3, (("fr_s", "FLOAT"),), edges=2)
    assert ident(me) == was and len(me.vertices) == 3 and len(me.edges) == 2 and "fr_s" in me.attributes
    me.attributes.remove(me.attributes["fr_s"])
    me.attributes.new("fr_s", "FLOAT_VECTOR", "POINT")          # a wrong kind is made again, the size kept
    flex.fit_points(me, 3, (("fr_s", "FLOAT"),), edges=2)
    assert me.attributes["fr_s"].data_type == "FLOAT" and len(me.vertices) == 3
    flex.fit_points(me, 0)
    assert ident(me) == was and not len(me.vertices)
    bpy.data.meshes.remove(me)


# ---------------------------------------------------------------------------
# hoses (blender/flex.py)
# ---------------------------------------------------------------------------

@pytest.fixture()
def hoses(folder):
    sc = load(folder, HOSES)
    flex.set_up_test_hoses(sc)
    update()
    return sc


def test_a_hose_shapes_mesh_is_written_in_place_when_its_size_changes(hoses):
    """0670 C3: the live update after a change of the points (a Build, Stop, a via point) gave the shapes object a
    new mesh – the one an undo freed under it."""
    sc = hoses
    sh = flex._shapes(sc)
    assert sh is not None
    me = sh.data
    was, n_meshes, per = ident(me), len(bpy.data.meshes), int(sh[flex._PER])
    co = np.zeros((7, per, 3), np.float32)
    flex._write_shapes(sc, (co, co + 1, co + 2), 1)              # what a Build writes: 7 frames
    assert ident(sh.data) == was and len(sh.data.vertices) == 7 * per and len(bpy.data.meshes) == n_meshes
    assert flex._layout_of(sh) == (7, per, 1)
    one = np.full((1, per, 3), 0.5, np.float32)
    flex._write_shapes(sc, (one, one, one), 0)                   # Stop: back to one moment
    assert ident(sh.data) == was and len(sh.data.vertices) == per and len(bpy.data.meshes) == n_meshes
    assert np.allclose(points(sh.data), 0.5)
    x = np.empty(per * 3, np.float32)
    sh.data.attributes["fr_x"].data.foreach_get("vector", x)
    assert np.allclose(x, 0.5)


def test_a_build_and_stop_keep_the_hoses_shapes_mesh(hoses):
    sc = hoses
    sh = flex._shapes(sc)
    was = ident(sh.data)
    a = sc.fresing.animations.add()
    a.name, a.tail, a.fps = "Luff", 0.0, "25"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing, b.use_from = "JOINT", "Luff", 0.0, 1.0, "LINEAR", True
    b.to_angle = 0.2
    r = animation.bake(sc, a)
    assert not r["warnings"], r["warnings"]
    assert flex._layout_of(flex._shapes(sc))[0] > 1
    assert ident(flex._shapes(sc).data) == was
    animation.clear_keys(sc)
    update()
    flex._live(sc, force=True)
    assert flex._layout_of(flex._shapes(sc))[0] == 1 and ident(flex._shapes(sc).data) == was


def test_no_live_hose_update_while_an_undo_loads(hoses):
    sc = hoses
    it = flex.find(sc, "HYDRAULIC HOSE ARM")
    sh = flex._shapes(sc)
    before = points(sh.data).copy()
    flex._on_undo_pre(sc)                                        # Blender's undo_pre
    assert flex.undoing()
    joints.set_value(joints.find(sc, "Luff"), 0.25)
    update()
    flex._follow(sc)
    assert np.array_equal(points(flex._shapes(sc).data), before), "written while the undo loads"
    flex._on_undo(sc)                                            # undo_post: the hoses follow again
    assert not flex.undoing()
    update()
    flex._follow(sc)
    assert not np.array_equal(points(flex._shapes(sc).data), before), f"{it.name}: did not follow after the undo"


def test_redo_pre_and_load_end_the_wait_too(hoses):
    h = bpy.app.handlers
    assert flex._on_undo_pre in h.undo_pre and flex._on_undo_pre in h.redo_pre
    assert flex._on_undo in h.undo_post and flex._on_undo in h.redo_post
    flex._on_undo_pre(None)
    flex._on_load(None)
    assert not flex.undoing()


def test_a_shapes_object_made_by_the_live_update_asks_for_an_undo_step(hoses):
    """A live update that has to MAKE the shapes object (it was not there) says so: the window then pushes an undo
    step right after it (``_step_after_live``; a background Blender keeps no undo history)."""
    sc = hoses
    sh = flex._shapes(sc)
    me = sh.data
    del sc[flex._KEY]
    bpy.data.objects.remove(sh)
    bpy.data.meshes.remove(me)
    flex.forget()
    seen = []
    real = flex._step_after_live

    def spy():
        seen.append(flex._STATE["made"])
        real()
    flex._step_after_live = spy
    try:
        joints.set_value(joints.find(sc, "Luff"), 0.1)
        update()
        flex._follow(sc)
    finally:
        flex._step_after_live = real
    assert flex._shapes(sc) is not None
    assert seen and seen[0] is True and flex._STATE["made"] is False
    seen.clear()
    flex._step_after_live = spy
    try:
        joints.set_value(joints.find(sc, "Luff"), 0.2)
        update()
        flex._follow(sc)                                         # an ordinary move makes nothing
    finally:
        flex._step_after_live = real
    assert seen and not any(seen)


# ---------------------------------------------------------------------------
# cables (blender/paths.py) and the spool's window (blender/spool.py)
# ---------------------------------------------------------------------------

@pytest.fixture()
def cables(folder):
    sc = load(folder, CABLES)
    paths.set_up_test_model(sc)
    update()
    paths.refresh(sc, force=True)
    return sc


def test_a_cable_shapes_mesh_is_written_in_place_when_its_size_changes(cables):
    """0670 C4: crane set-up Save took the built keys off; the cables' live update then wrote one moment into a NEW
    mesh – Ctrl+Z then read a freed one ("Mesh 'TYRE' is outside of main database", then a crash)."""
    sc = cables
    it = sc.fresing.cables[0]
    sh = paths._shapes(sc, it)
    assert sh is not None
    was, n_meshes = ident(sh.data), len(bpy.data.meshes)
    per = int(sh.get(paths._PER, 0)) or 10
    pts = np.zeros((5, per, 3), np.float32)
    s = np.tile(np.arange(per, dtype=np.float32), (5, 1))
    paths._write_shapes(sc, it, pts, s, 1)
    assert ident(sh.data) == was and len(sh.data.vertices) == 5 * per and len(bpy.data.meshes) == n_meshes
    paths._write_shapes(sc, it, pts[:1] + 0.25, s[:1], 0)
    assert ident(sh.data) == was and len(sh.data.vertices) == per and len(bpy.data.meshes) == n_meshes
    assert np.allclose(points(sh.data), 0.25)
    v = np.empty(per, np.float32)
    sh.data.attributes[paths.S_ATTR].data.foreach_get("value", v)
    assert np.allclose(v, np.arange(per))


def test_a_build_and_stop_keep_the_cables_shapes_mesh(cables):
    sc = cables
    it = sc.fresing.cables[0]
    was = ident(paths._shapes(sc, it).data)
    a = next(x for x in sc.fresing.animations if x.name == "Cable over sheaves")
    r = animation.bake(sc, a)
    assert not r["warnings"], r["warnings"]
    sh = paths._shapes(sc, it)
    assert paths._layout_of(sh)[0] > 1 and ident(sh.data) == was
    animation.clear_keys(sc)
    update()
    paths.refresh(sc, force=True)
    sh = paths._shapes(sc, it)
    assert paths._layout_of(sh)[0] == 1 and ident(sh.data) == was


def test_no_live_cable_update_while_an_undo_loads(cables):
    sc = cables
    it = sc.fresing.cables[0]
    assert it.moving
    before = points(paths._shapes(sc, it).data).copy()
    flex._on_undo_pre(sc)
    joints.set_value(joints.find(sc, "Luff"), 0.2)
    update()
    paths._follow(sc)
    assert np.array_equal(points(paths._shapes(sc, it).data), before), "written while the undo loads"
    paths._on_undo(sc)                                           # cables' undo_post ends it too
    assert not flex.undoing()
    update()
    paths._follow(sc)
    assert not np.array_equal(points(paths._shapes(sc, it).data), before)


def test_the_spools_window_is_written_in_place(folder):
    sc = load(folder, SPOOL)
    spool.set_up_test_model(sc)
    update()
    sp = spool.find(sc, "Drum")
    spool._write_window(sc, sp, 5.0, 6.0)                       # a short stretch first, then a longer one
    sh = spool._made(sc, sp, "shapes")
    was, n_meshes, n1 = ident(sh.data), len(bpy.data.meshes), len(sh.data.vertices)
    spool._write_window(sc, sp, 0.0, 50.0)
    sh = spool._made(sc, sp, "shapes")
    assert ident(sh.data) == was and len(bpy.data.meshes) == n_meshes
    n = len(sh.data.vertices)
    assert n > n1 and len(sh.data.edges) == n - 1 and spool.S_ATTR in sh.data.attributes
    L = np.empty(n, np.float32)
    sh.data.attributes[spool.S_ATTR].data.foreach_get("value", L)
    assert L[0] <= L[-1] and list(sh["fr_window"]) == pytest.approx([float(L[0]), float(L[-1])])
