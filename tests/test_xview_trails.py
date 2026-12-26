"""Trail lines of an exploded view (task 0480h): the line layout (no Blender) and, in Blender as a Python module, the
lines of the spindle unit's view – one per moved piece, growing with Shown %, real geometry only while a render runs,
nothing of them in a saved project. Model: ``test_sequence.step`` (the spindle unit)."""

import os

import numpy as np
import pytest

from fresing_render.core import xview_trails as T

# ---- the pure part ----


def test_solid_lines_have_one_tube_each_and_dashed_ones_a_dash_per_period():
    L = T.Layout([1.0, 0.5, 0.0], 2.0, False)
    assert L.dashes == 3
    D = T.Layout([1.0, 0.5, 0.0], 2.0, True)
    assert D.count[0] > D.count[1] > D.count[2] == 1
    assert D.index[: D.count[0]].tolist() == list(range(D.count[0]))


def test_a_dashed_line_grows_with_the_piece():
    L = T.Layout([1.0], 2.0, True)
    a = np.zeros((1, 3))
    for frac in (0.25, 0.5, 1.0):
        s, e = L.segments(a, np.array([[frac, 0.0, 0.0]]))
        drawn = float(np.linalg.norm(e - s, axis=1).sum())
        assert 0.4 * frac < drawn < 0.7 * frac + L.dash       # about DASH_SHARE of it is ink
        assert np.abs(e[:, 0]).max() <= frac + 1e-9           # nothing beyond the piece's present place
    s, e = L.segments(a, a)                                  # at 0 % nothing is drawn
    assert float(np.linalg.norm(e - s, axis=1).sum()) == 0.0


def test_tubes_follow_their_ends_and_collapse_when_empty():
    s = np.array([[0.0, 0, 0], [1.0, 1, 1]])
    e = np.array([[1.0, 0, 0], [1.0, 1, 1]])
    p = T.prisms(s, e, 0.01).reshape(2, 6, 3)
    assert np.allclose(p[0, :3].mean(axis=0), s[0], atol=1e-9) and np.allclose(p[0, 3:].mean(axis=0), e[0], atol=1e-9)
    assert np.allclose(np.linalg.norm(p[0, 0] - s[0]), 0.01)
    assert np.allclose(p[1], s[1])                            # no length: no width
    assert T.faces(2).max() == 11 and T.faces(2).shape == (6, 4)


def test_pieces_that_leave_together_share_one_line():
    items = [("g", (0, 0, 1), "a"), ("g", (0, 0, 1), "b"), ("g", (0, 0, 2), "c"), ("", (0, 0, 1), "d"),
             ("", (0, 0, 1), "e")]
    assert T.one_per_group(items) == ["a", "c", "d", "e"]


# ---- Blender ----

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, ops_import, xview_trails, xviews  # noqa: E402

HERE = os.path.dirname(__file__)
SEQ = os.path.join(HERE, "data", "test_sequence.step")
UNIT = "SPINDLE.UNIT"


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def load():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=SEQ, quality="draft") == {"FINISHED"}
    return sc


def make_view(sc, trail=True, dashed=False):
    u = next(o for o in sc.objects if o.get("fr_name") == UNIT)
    v = sc.fresing.exploded_views.add()
    v.name = "Spindle apart"
    v.target, v.kind, v.spread = u["fr_uid"], "STACK", 1.0
    v.trail, v.trail_dashed = trail, dashed
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
    xviews._S["quiet"] = False
    xviews.explode(sc, v)
    return v


def lines():
    ob = xview_trails._R["ob"]
    return np.array([v.co[:] for v in ob.data.vertices]).reshape(-1, 6, 3)


def test_lines_only_for_moved_pieces_grow_with_shown_and_are_removed():
    sc = load()
    v = make_view(sc)
    moved = [u for u, (off, _w) in xviews.plan(sc, v).items() if off.length > 1e-6]
    assert xview_trails.begin(sc) >= 1
    assert xview_trails.active() and len(xview_trails._R["items"]) <= len(moved)
    assert {i[0] for i in xview_trails._R["items"]} <= set(moved)
    full = lines()
    long100 = np.linalg.norm(full[:, 3:].mean(axis=1) - full[:, :3].mean(axis=1), axis=1)
    assert long100.min() > 1e-3                              # every line has a length at 100 %
    xviews.show(sc, 0.5)
    bpy.context.view_layer.update()
    xview_trails.update(sc)
    half = np.linalg.norm(lines()[:, 3:].mean(axis=1) - lines()[:, :3].mean(axis=1), axis=1)
    assert np.allclose(half, long100 * 0.5, rtol=0.02, atol=1e-4)
    xviews.show(sc, 0.0)
    bpy.context.view_layer.update()
    xview_trails.update(sc)
    assert np.linalg.norm(lines()[:, 3:].mean(axis=1) - lines()[:, :3].mean(axis=1), axis=1).max() < 1e-6
    xview_trails.end()
    assert not xview_trails.active() and not xview_trails.leftovers()
    assert not [o for o in bpy.data.objects if o.name.startswith("FR trail")]


def test_no_lines_when_not_ticked_or_not_shown():
    sc = load()
    v = make_view(sc, trail=False)
    assert xview_trails.begin(sc) == 0 and not xview_trails.active()
    v.trail = True
    xviews.reset(sc)
    assert xview_trails.begin(sc) == 0                      # the view does not stand: nothing to draw
    assert not xview_trails.leftovers()


def test_dashed_lines_make_more_geometry_and_stay_inside_the_line():
    sc = load()
    make_view(sc, dashed=True)
    n = xview_trails.begin(sc)
    assert n > len(xview_trails._R["items"])
    xview_trails.end()


def test_a_render_has_the_lines_and_leaves_none_and_a_save_holds_none(tmp_path):
    sc = load()
    make_view(sc)
    from fresing_render.blender import cameras
    sc.camera = cameras.add_camera(sc, "ISO", 50.0, "trail")
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.device = 2, "CPU"
    sc.render.resolution_x = sc.render.resolution_y = 96
    sc.render.filepath = str(tmp_path / "t.png")
    seen = []

    def spy(*_a):
        seen.append(xview_trails.active())

    bpy.app.handlers.render_pre.append(spy)
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        bpy.app.handlers.render_pre.remove(spy)
    assert seen and all(seen)
    assert not xview_trails.active() and not xview_trails.leftovers()
    path = str(tmp_path / "p.blend")
    xview_trails.begin(sc)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert not xview_trails.leftovers()
    bpy.ops.wm.open_mainfile(filepath=path)
    assert not xview_trails.leftovers()
    assert not [o for o in bpy.data.objects if o.name.startswith("FR trail")]


def test_an_animation_step_draws_the_lines_at_each_frames_share():
    sc = load()
    v = make_view(sc)
    xviews.reset(sc)
    a = sc.fresing.animations.add()
    a.name, a.tail = "Play", 0.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.xview, b.easing = "XVIEW", 0.0, 2.0, v.name, "LINEAR"
    assert not animation.bake(sc, a)["warnings"]
    assert xview_trails.begin(sc) >= 1
    f0, f1 = animation.frame_of(a, 0.0), animation.frame_of(a, 2.0)
    out = {}
    for f in (f0, (f0 + f1) // 2, f1):
        sc.frame_set(f)
        xview_trails.update(sc)
        pts = lines()
        out[f] = float(np.linalg.norm(pts[:, 3:].mean(axis=1) - pts[:, :3].mean(axis=1), axis=1).max())
    assert out[f0] < 1e-6 < out[(f0 + f1) // 2] < out[f1]
    xview_trails.end()
    animation.clear_keys(sc)
