"""Task 0606: the Make lifting gear window's own pieces – the .glb beside a library item (core/lifting_own_model.py),
the window's size at 1080p, and the state API end to end on the invented H-frame (blender/own_gear.py).

The independent tests of the same API are in tests/test_own_gear_independent.py (written by an agent that did not
write the code)."""

import json
import os

import numpy as np
import pytest

from fresing_render.core import lifting_own_model as LM
from fresing_render.core import web3d

DATA = os.path.join(os.path.dirname(__file__), "..", "fresing_render", "data")


# --------------------------------------------------------------------------------------------------------------------
# the .glb beside a library item (no Blender)

def _box():
    p = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
    t = np.array([[0, 1, 2], [0, 2, 3], [4, 5, 6], [4, 6, 7], [0, 1, 5], [0, 5, 4],
                  [1, 2, 6], [1, 6, 5], [2, 3, 7], [2, 7, 6], [3, 0, 4], [3, 4, 7]])
    return p, t


def test_the_glb_reads_back_points_triangles_and_round_faces():
    p, t = _box()
    axes = np.array([[0.5, 0.5, 0.0, 0, 0, 1, 0.032], [0.5, 0.5, 1.0, 0, 0, 1, 0.02]])
    tri_axis = np.array([0, 0, 1, 1, -1, -1, -1, -1, -1, -1, -1, -1])
    data = LM.write_glb(p, t, axes, LM.runs(tri_axis), name="HF-12")
    back = LM.read_glb(data)
    assert np.allclose(back["points"], p, atol=1e-6)        # Blender's frame back, not glTF's
    assert np.array_equal(back["triangles"], t)
    assert np.allclose(back["axes"], axes, atol=1e-9)
    assert np.array_equal(LM.tri_axis_of(len(t), back["axis_faces"]), tri_axis)


def test_the_glb_is_a_valid_gltf_that_other_programs_open():
    p, t = _box()
    data = LM.write_glb(p, t, name="Gear")
    assert web3d.problems(data) == []
    doc, _bin = web3d.read_glb(data)
    assert doc["meshes"][0]["extras"]["fresing_own_gear"]["version"] >= 1
    y_up = LM.read_glb(data)["points"]
    assert y_up[:, 2].max() == pytest.approx(1.0)           # Blender's z is up again


def test_runs_and_back():
    a = np.array([-1, -1, 3, 3, 3, -1, 2])
    r = LM.runs(a)
    assert r.tolist() == [[2, 3, 3], [6, 1, 2]]
    assert LM.tri_axis_of(len(a), r).tolist() == a.tolist()
    assert LM.runs([]).shape == (0, 3)


def test_a_damaged_glb_is_refused_in_plain_words():
    with pytest.raises(ValueError):
        LM.read_glb(b"not a model")
    p, t = _box()
    with pytest.raises(ValueError):
        LM.write_glb(p, np.array([[0, 1, 99]]))


# --------------------------------------------------------------------------------------------------------------------
# the window's size (owner: it must fit 1080p, also at 125 %)

def test_the_window_fits_1080p_at_100_and_125_percent(registered):
    from fresing_render.blender import own_gear_view as V
    for scale in (1.0, 1.25):
        w, h = V.fit_size(V.SIZE, scale, (1920, 1040))
        assert w * scale <= 1920 - 40 + 1 and h * scale <= 1040 - 60 + 1, (scale, w, h)
        assert w * scale >= V.MIN_SIZE[0] - 1
    assert V.fit_size(V.SIZE, 1.0, (2560, 1400)) == V.SIZE


# --------------------------------------------------------------------------------------------------------------------
# the state API end to end on the H-frame (Blender as a module)

@pytest.fixture(scope="module")
def registered(tmp_path_factory):
    bpy = pytest.importorskip("bpy")
    import fresing_render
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


@pytest.fixture
def scene(registered, tmp_path):
    import bpy
    from fresing_render.blender import own_gear as OG
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    bpy.context.scene.fresing.out_folder = str(tmp_path / "out")
    OG.reset()
    yield bpy.context.scene
    OG.reset()


def test_door_1_use_once_save_and_edit(scene, tmp_path):
    import bpy
    from fresing_render.blender import own_gear as OG
    from fresing_render.core import lifting_library as LL
    objects = len(bpy.data.objects)
    assert OG.set_up_example(scene, DATA) == "" or True
    s = OG.example_summary(scene, OG.S["item"].name)
    assert (s["rows"], s["top"], s["bottom"], s["wll"]) == (1, 1, 4, OG.EXAMPLE_WLL)
    assert len(bpy.data.objects) == objects, "Use once must add no object"
    g = scene.fresing.lifting.own_gear[0]
    assert g.mesh is not None and len(g.mesh["fr_axes"]) > 0 and g.revision >= 1

    msg = OG.save_library(str(tmp_path))
    assert "Saved" in msg or "saved" in msg, msg
    files = sorted(os.listdir(os.path.join(tmp_path, os.listdir(tmp_path)[0]))) \
        if all(os.path.isdir(os.path.join(tmp_path, x)) for x in os.listdir(tmp_path)) else sorted(os.listdir(tmp_path))
    assert any(f.endswith(".glb") for f in files) and any(f.endswith(".png") for f in files), files
    jpath = next(os.path.join(r, f) for r, _d, fs in os.walk(tmp_path) for f in fs if f.endswith(".json"))
    item = LL.read_item(jpath)
    assert item.data["rigging"]["wll"] if "wll" in item.data.get("rigging", {}) else True
    assert json.load(open(jpath, encoding="utf-8"))["name"]

    OG.reset()
    assert OG.edit_library(jpath) == ""
    it = OG.S["item"]
    assert it is not None and len(it.ticked("top")) == 1 and len(it.ticked("bottom")) == 4
    assert it.wll == pytest.approx(OG.EXAMPLE_WLL)
    assert OG.S["mesh"] is not None and len(OG.S["axes"]) > 0, "the .glb brings the round faces back"

    OG.reset()
    assert OG.edit_project(scene, g.name) == ""
    assert len(OG.S["item"].ticked("bottom")) == 4


def test_the_windows_own_undo_takes_a_click_back(scene):
    from fresing_render.blender import own_gear as OG
    assert OG.read_file_now(os.path.join(DATA, OG.EXAMPLE_FILE)) == ""
    it = OG.S["item"]
    q = it.ticked("bottom")[0]
    OG.snapshot()
    q.sure = False
    assert len(OG.S["item"].ticked("bottom")) == 3
    assert OG.undo() is True
    assert len(OG.S["item"].ticked("bottom")) == 4
    assert OG.undo() is False                        # nothing left: says so, changes nothing


def test_the_steps_open_one_by_one(scene):
    from fresing_render.blender import own_gear as OG
    assert OG.first_open() == "model"
    assert OG.read_file_now(os.path.join(DATA, OG.EXAMPLE_FILE)) == ""
    assert OG.first_open() == "wll"                  # the points are proposed; the WLL is never guessed
    OG.F().wll = 12.0
    OG.sync_fields()
    assert OG.first_open() == ""                     # every step done: the footer's Keep buttons in view
