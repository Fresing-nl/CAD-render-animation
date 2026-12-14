"""Task 0579c: Shape – a screen's corners, edges and middle dragged on its face (``blender/ops_screen_shape.py``),
by the operator's own numbers (``fresing.screen_drag``) and by the helpers the modal uses. Real Blender as a Python
module (no undo history there: one undo step per drag is checked in the real app, ``tools/ui_test_screen_shape.py``)."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

import fresing_render  # noqa: E402
from fresing_render.blender import build, decals, ops_import, ops_screen_shape as shape, screens  # noqa: E402
from fresing_render.core import screens as core  # noqa: E402

DECALS_A = os.path.join(HERE, "data", "test_decals_a.step")
DECALS_B = os.path.join(HERE, "data", "test_decals_b.step")
DECALS_R = os.path.join(HERE, "data", "test_decals_r.step")
TOP = 5


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("cache"))]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    ops_import._ROOT_OVERRIDE[:] = []


def fresh(path=DECALS_A):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def part(sc, name):
    return next(o for o in build.iter_parts(sc) if o[build.PROP_NAME] == name)


def rect(it):
    return core.Rect(*tuple(it.rect))


def quad(it):
    """The screen quad's 4 corners in its face frame (m): what the view shows."""
    me = it.mesh
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)[:4]
    fr = screens.face_frame(it)
    a, r, u = (np.asarray(fr[k], dtype=float) for k in ("anchor", "right", "up"))
    return [(float((p - a) @ r), float((p - a) @ u)) for p in co]


def flat(pts):
    return [v for p in sorted(pts) for v in p]


def drag(it, k, to, **kw):
    return bpy.ops.fresing.screen_drag(key=it.key, handle=k, to=to, **kw)


def test_a_corner_keeps_the_shape_free_changes_it_and_the_quad_follows():
    sc = fresh()
    it = screens.add(part(sc, "PANEL"), TOP, (0.2, 0.15, 0.01), (0, 0, 1))
    r0 = rect(it)
    outer, holes = shape.outline(it)
    assert core.rect_in(r0, outer, holes)
    # the top-right corner pulled in: smaller, 16:9 kept, bottom-left stays
    to = (r0.x0 + r0.w * 0.5, r0.y0 + r0.h * 0.8)
    assert drag(it, 2, to) == {"FINISHED"}
    r1 = rect(it)
    assert (r1.x0, r1.y0) == pytest.approx((r0.x0, r0.y0)) and r1.w / r1.h == pytest.approx(16 / 9, rel=1e-6)
    assert r1.w < r0.w and it.shape == "W16_9"
    assert flat(quad(it)) == pytest.approx(flat(r1.corners()), abs=1e-6)
    # free (Shift): the corner goes where it is put, the shape becomes Own (its mm)
    to = (r1.x0 + 0.05, r1.y0 + 0.05)
    assert drag(it, 2, to, free=True) == {"FINISHED"}
    r2 = rect(it)
    assert (r2.x1, r2.y1) == pytest.approx(to) and it.shape == "OWN"
    assert (it.own_w, it.own_h) == pytest.approx((r2.w * 1000, r2.h * 1000), abs=0.01)
    assert "50 × 50" in sc.fresing.last_message
    # Fit again keeps the Own shape (square) and makes it as large as fits
    assert bpy.ops.fresing.screen_drag(key=it.key, fit=True) == {"FINISHED"}
    r3 = rect(it)
    assert r3.w == pytest.approx(r3.h, rel=1e-6) and r3.w > r2.w


def test_never_off_the_face_and_edges_and_middle():
    sc = fresh()
    it = screens.add(part(sc, "PANEL"), TOP, (0.2, 0.15, 0.01), (0, 0, 1))
    outer, holes = shape.outline(it)
    r0 = rect(it)
    assert drag(it, 2, (50.0, 50.0)) == {"FINISHED"}                  # far off the face: stops at its border
    assert core.rect_in(rect(it), outer, holes) and rect(it).w >= r0.w - 1e-9
    r1 = rect(it)
    assert drag(it, 7, (r1.x0 + 0.04, 0.0)) == {"FINISHED"}           # the left edge in by 40 mm
    r2 = rect(it)
    assert r2.x0 == pytest.approx(r1.x0 + 0.04) and (r2.x1, r2.y0, r2.y1) == pytest.approx((r1.x1, r1.y0, r1.y1))
    mid = core.handle_points(r2)[core.MIDDLE]
    assert drag(it, core.MIDDLE, (mid[0] - 0.01, mid[1] - 0.005)) == {"FINISHED"}
    r3 = rect(it)
    assert (r3.x0, r3.y0) == pytest.approx((r2.x0 - 0.01, r2.y0 - 0.005)) and r3.w == pytest.approx(r2.w)
    assert drag(it, core.MIDDLE, (mid[0] - 9.0, mid[1])) == {"FINISHED"}   # far left: at the face's left border
    r4 = rect(it)
    assert core.rect_in(r4, outer, holes) and r4.x0 == pytest.approx(min(p[0] for p in outer), abs=1e-6)


def test_a_hole_on_the_face_stops_the_drag():
    sc = fresh(DECALS_R)                                    # a door panel 1200 x 800 with 10 screw holes
    door = part(sc, "PANEL")
    from test_screens import flat_face                      # noqa: E402 - the same face finder
    face, mid = flat_face(door)
    it = screens.add(door, face, tuple(mid), (0, 0, 1))
    outer, holes = shape.outline(it)
    assert len(holes) == 10
    for k in range(9):
        before = rect(it)
        p = core.handle_points(before)[k]
        for to in ((p[0] + 0.3, p[1] + 0.3), (p[0] - 0.3, p[1] - 0.3), (p[0] + 0.3, p[1] - 0.3)):
            assert drag(it, k, to, free=k % 2 == 0) == {"FINISHED"}
            assert core.rect_in(rect(it), outer, holes), (k, to)


def test_a_model_update_keeps_the_dragged_shape():
    sc = fresh()
    it = screens.add(part(sc, "PANEL"), TOP, (0.2, 0.15, 0.01), (0, 0, 1))
    r0 = rect(it)
    drag(it, 2, (r0.x0 + 0.06, r0.y0 + 0.04), free=True)
    key, want = it.key, tuple(it.rect)
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=DECALS_B, quality="draft", update_root=root.name) == {"FINISHED"}
    _p, it = screens.find(key)
    assert not it.lost and tuple(it.rect) == pytest.approx(want) and it.shape == "OWN"
    assert flat(quad(it)) == pytest.approx(flat(core.Rect(*want).corners()), abs=1e-6)


def test_a_drag_touches_only_that_screens_mesh():
    sc = fresh()
    panel = part(sc, "PANEL")
    a = screens.add(panel, TOP, (0.2, 0.15, 0.01), (0, 0, 1))
    b = screens.add(part(sc, "BOX"), TOP, (0.05, 0.05, 0.1), (0, 0, 1))
    b_before = quad(b)
    cad = decals.cad_mesh(panel)
    n_cad = len(cad.vertices)
    objs, meshes = len(bpy.data.objects), len(bpy.data.meshes)
    r = rect(a)
    drag(a, 0, (r.x0 + 0.02, r.y0 + 0.01))
    assert flat(quad(b)) == pytest.approx(flat(b_before)) and len(cad.vertices) == n_cad
    assert (len(bpy.data.objects), len(bpy.data.meshes)) == (objs, meshes)


def test_the_modal_helpers_ray_and_pixels():
    sc = fresh()
    panel = part(sc, "PANEL")
    it = screens.add(panel, TOP, (0.2, 0.15, 0.01), (0, 0, 1))
    r = rect(it)
    w = shape.face_to_world(it, panel, [(r.x0, r.y0), (r.x1, r.y1)])
    # a ray straight down onto the first world point comes back to the same face point
    got = shape.ray_to_face(it, panel, tuple(w[0] + type(w[0])((0, 0, 1.0))), (0, 0, -1))
    assert got == pytest.approx((r.x0, r.y0), abs=1e-6)
    assert shape.ray_to_face(it, panel, (0.2, 0.15, 2.0), (1, 0, 0)) is None       # along the face
    assert shape.ray_to_face(it, panel, (0.2, 0.15, 2.0), (0, 0, 1)) is None        # away from it
    assert shape.copy_of(it).name == panel.name


def test_while_the_mouse_moves_the_objects_stretch_and_the_release_writes_the_quad():
    """Shape's live steps move the screen's objects (cheaper than a mesh change on a big model); where they show it
    is where the quad will be; the release puts them back and writes the quad."""
    from mathutils import Matrix
    sc = fresh()
    panel = part(sc, "PANEL")
    it = screens.add(panel, TOP, (0.2, 0.15, 0.01), (0, 0, 1))
    r0 = rect(it)
    quad0 = quad(it)
    names = [o.name for o in screens.objects_of(it)]
    r, _how = shape.drag(it, 0, (r0.x0 + 0.03, r0.y0 + 0.02), keep_shape=False, start=r0, names=names)
    assert flat(quad(it)) == pytest.approx(flat(quad0))                    # the quad not written yet
    ob = bpy.data.objects[names[0]]
    fr = screens.face_frame(it)
    a, rr, u = (np.asarray(fr[k], dtype=float) for k in ("anchor", "right", "up"))
    shown = [np.asarray(ob.matrix_basis @ v.co) for v in it.mesh.vertices][:4]
    assert flat([(float((p - a) @ rr), float((p - a) @ u)) for p in shown]) == pytest.approx(flat(r.corners()), abs=1e-6)
    shape.finish(it, r, names)
    assert ob.matrix_basis == Matrix.Identity(4)
    assert flat(quad(it)) == pytest.approx(flat(r.corners()), abs=1e-6)
