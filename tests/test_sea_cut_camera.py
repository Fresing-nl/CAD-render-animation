"""Task 0532d piece C (owner note n6, DESIGN.md section 5): the sea's cut-away fitted to the camera so it sees the
hanging cable and its touch-down through the box – "Keep the touch-down in view" (``FRSettings.sea_cut_camera``), the
button "Fit to the camera" (``fresing.sea_cut_fit``), the fit at the end of Build from the animation's camera without
a pass through the frames, and the panel's line. Model: tests/data/test_sea.step, ``paths_sea.set_up_test_model`` (15 m
of water, layback 20 m) on the Sea surroundings with the cut-away on."""

import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, paths, paths_sea, sea_cut, surroundings, world  # noqa: E402
from fresing_render.core import sea_cut_fit as CF  # noqa: E402

HERE = os.path.dirname(__file__)
MODEL = os.path.join(HERE, "data", "test_sea.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def folder(tmp_path_factory):
    return str(tmp_path_factory.mktemp("seacut"))


@pytest.fixture()
def sea(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    paths.forget()
    sc = bpy.context.scene
    s = sc.fresing
    s.out_folder = folder
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    s.background, s.env_detail, s.sea_state = "SEA", "SIMPLE", "CALM"
    s.water_level, s.sea_depth = 2.0, 15.0
    bpy.context.view_layer.update()
    paths_sea.set_up_test_model(sc)
    s.sea_cutaway = True
    world.apply(sc, s)
    return sc


def cable(sc):
    return paths.find(sc, paths_sea.TEST_CABLE)


def side_camera(sc, out=40.0, up=15.0, along=0.5):
    """A camera to the side of the hanging cable, ``up`` m over the water, ``out`` m out from the lay line."""
    it = cable(sc)
    T, tdp = paths_sea.tdp_world(sc, it, cad=True)
    u = np.array(it.sea_dir, dtype=float)
    u[2] = 0.0
    u /= np.linalg.norm(u)
    side = np.cross([0.0, 0.0, 1.0], u)
    p = T + along * (tdp - T) + side * out
    p[2] = paths_sea.waterline(sc) + up
    cam = sc.camera
    if cam is None:
        cam = bpy.data.objects.new("Side camera", bpy.data.cameras.new("Side camera"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam.location = tuple(p)
    bpy.context.view_layer.update()
    return cam


def drawn_key(sc):
    return json.loads(surroundings.root_object()["fr_key"])["cut"]["box"]


def test_a_side_camera_sees_the_touch_down_only_after_the_fit(sea):
    sc = sea
    side_camera(sc)
    base = paths_sea.cut_box(sc)
    assert surroundings.sea_cut_box(sc)["width"] == pytest.approx(base["width"])       # nothing fitted yet
    before = sea_cut.seen(sc)
    assert before is not None and before < 0.5                   # today's box: most of the cable hidden
    assert sea_cut.status(sc) == (sea_cut.NOT_YET, False)
    assert bpy.ops.fresing.sea_cut_fit() == {"FINISHED"}
    assert sea_cut.seen(sc) == pytest.approx(1.0)
    box = surroundings.sea_cut_box(sc)
    assert box["width"] > base["width"] and box["length"] >= base["length"] - 1e-9
    o, u, _v = CF.frame(box)
    assert float((o - np.array(base["origin"])) @ u) == pytest.approx(0.0, abs=1e-3)   # never forward under the hull
    # the sea was built again for the new box (its key holds the fitted box)
    assert drawn_key(sc)[5] == pytest.approx(round(box["width"], 2))
    stored = json.loads(cable(sc).part[sea_cut.FIT])
    assert stored["seen"] == pytest.approx(1.0) and not stored["capped"]
    assert sea_cut.status(sc) == (sea_cut.SEEN, False)
    # fitted again for the same camera: nothing written, nothing built
    assert sea_cut.fit_now(sc)["changed"] is False


def test_a_camera_almost_at_the_water_caps_the_box_and_says_so(sea):
    sc = sea
    side_camera(sc, out=60.0, up=0.05)
    base = paths_sea.cut_box(sc)
    got = sea_cut.fit_now(sc)
    assert got["state"] == "fitted" and got["capped"] and got["seen"] < 1.0
    box = surroundings.sea_cut_box(sc)
    assert box["width"] <= sea_cut.MOST * base["width"] + 1e-6 and box["length"] <= sea_cut.MOST * base["length"] + 1e-6
    assert sea_cut.status(sc) == (sea_cut.LOW, True)
    assert "raise it" in sea_cut.LOW


def test_the_tick_off_gives_todays_box_and_a_new_touch_down_drops_the_fit(sea):
    sc = sea
    side_camera(sc)
    base = paths_sea.cut_box(sc)
    sea_cut.fit_now(sc)
    assert surroundings.sea_cut_box(sc)["width"] > base["width"]
    sc.fresing.sea_cut_camera = False
    world.apply(sc, sc.fresing)
    got = surroundings.sea_cut_box(sc)
    assert got["width"] == pytest.approx(base["width"]) and got["origin"] == pytest.approx(base["origin"])
    assert drawn_key(sc)[4:] == [round(base["length"], 2), round(base["width"], 2)]
    assert sea_cut.status(sc) == (sea_cut.OFF, False)
    sc.fresing.sea_cut_camera = True
    assert surroundings.sea_cut_box(sc)["width"] > base["width"]
    # another layback: the box the fit was grown from is gone – today's box until it is fitted again
    it = cable(sc)
    it.sea_layback = 30.0
    paths_sea.changed(sc, cable(sc))
    new = paths_sea.cut_box(sc)
    assert new["length"] != pytest.approx(base["length"])
    assert surroundings.sea_cut_box(sc)["width"] == pytest.approx(new["width"])
    assert sea_cut.status(sc) == (sea_cut.MOVED, False)


def test_no_camera_writes_nothing(sea):
    sc = sea
    sc.camera = None
    assert sea_cut.fit_now(sc)["state"] == "no camera"
    assert sea_cut.FIT not in cable(sc).part
    assert bpy.ops.fresing.sea_cut_fit() == {"CANCELLED"}


def test_build_fits_to_the_camera_without_a_pass_through_the_frames(sea):
    sc = sea
    cam = side_camera(sc)
    # the camera moves during the animation (keys of its own): from beside the stern to far aft
    it = cable(sc)
    T, tdp = paths_sea.tdp_world(sc, it, cad=True)
    a = sc.fresing.animations[paths_sea.TEST_ANIMATION]
    p0 = np.array(cam.location)
    cam.keyframe_insert("location", frame=1)
    cam.location = tuple(p0 + (tdp - T) * np.array([1.0, 1.0, 0.0]))
    cam.keyframe_insert("location", frame=200)
    cam.location = tuple(p0)
    calls = [0]

    def count(scene, *_a):
        calls[0] += 1
    bpy.app.handlers.frame_change_pre.append(count)
    try:
        info = animation.bake(sc, a)
        during = calls[0]
        calls[0] = 0
        sea_cut.after_build(sc, info)
        assert calls[0] == 0                               # the fit reads the camera's keys, never a frame
        sc.fresing.sea_cut_camera = False
        calls[0] = 0
        animation.bake(sc, a)
        assert calls[0] == during                          # Build with the fit: not one frame more than without
    finally:
        bpy.app.handlers.frame_change_pre.remove(count)
    sc.fresing.sea_cut_camera = True
    stored = json.loads(cable(sc).part[sea_cut.FIT])
    assert stored["seen"] == pytest.approx(1.0) and not stored["capped"]
    assert sea_cut.seen(sc) == pytest.approx(1.0)
    # both ends of the camera's move were looked at
    frames = sea_cut._frames(sc)
    places = sea_cut.camera_places(sc, sc.camera, frames)
    assert frames[0] == sc.frame_start and frames[-1] == sc.frame_end
    assert float(np.linalg.norm(places[-1] - places[0])) > 10.0
    for f, p in ((frames[0], places[0]), (frames[-1], places[-1])):
        sc.frame_set(f)
        assert np.array(sc.camera.matrix_world.translation) == pytest.approx(p, abs=1e-4)


def test_the_panel_rows_keep_their_height(sea):
    """The tick, the button and the line under them; the line is as many rows in every state (the panel stays
    still) and red only when the camera is too low."""
    from test_paths_panel import Layout

    from fresing_render.blender import ui_sea
    sc = sea
    s = sc.fresing

    rows = []

    class Rows(Layout):
        def _child(self, *a, **k):
            return Rows(self.errors, self.texts)

        row = column = box = split = grid_flow = _child

        def label(self, *a, **k):
            rows.append(k.get("text", ""))
            super().label(*a, **k)

    def drawn():
        errors, texts = [], []
        rows.clear()
        ui_sea._cut_camera(Rows(errors, texts), bpy.context, s)
        assert not errors, errors
        return texts, len(rows)

    side_camera(sc)
    first, n = drawn()
    assert first[0] == "Keep the touch-down in view" and any(t.startswith("Fitted to the camera") for t in first)
    sea_cut.fit_now(sc)
    seen, n_seen = drawn()
    assert any(t.startswith("The touch-down is seen") for t in seen)
    side_camera(sc, out=60.0, up=0.05)
    sea_cut.fit_now(sc)
    low, n_low = drawn()
    assert any("too low" in t for t in low)
    s.sea_cut_camera = False
    off, n_off = drawn()
    assert any(t.startswith("The box reaches") for t in off)
    assert n == n_seen == n_low == n_off >= 1
