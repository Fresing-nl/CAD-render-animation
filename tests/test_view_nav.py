"""Task 0564: moving the 3D view where the pointer is – the maths (core/view_nav.py) and the key list's rows."""

import math
import random

import numpy as np
import pytest

from fresing_render.core import keys as core_keys
from fresing_render.core import view_nav as V

bpy = pytest.importorskip("bpy")
import mathutils  # noqa: E402 (comes with bpy)
Quaternion, Vector = mathutils.Quaternion, mathutils.Vector


def _rand_rot(rnd):
    q = Quaternion((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
    q.normalize()
    return tuple(q)


def _matrix(q):
    """The turn's matrix in float64 by Rodrigues' formula (mathutils works in float32)."""
    w, x, y, z = q
    n = math.sqrt(w * w + x * x + y * y + z * z)
    w, x, y, z = w / n, x / n, y / n, z / n
    s = math.sqrt(max(1 - w * w, 0.0))
    if s < 1e-12:
        return np.eye(3)
    k = np.array([x, y, z]) / s
    a = 2 * math.atan2(s, w)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


def _view_coords(loc, rot, dist, p):
    """Where a world point is in the view (Blender: eye at loc + rot (0, 0, dist), looking along -z)."""
    m = _matrix(rot)
    e = np.array(loc, float) + m @ np.array([0, 0, dist])
    return Vector(tuple(m.T @ (np.array(p, float) - e)))


def _screen(loc, rot, dist, p, ortho=False):
    c = _view_coords(loc, rot, dist, p)
    if ortho:
        return (c.x / dist, c.y / dist)
    return (c.x / -c.z, c.y / -c.z)


def test_quaternion_helpers_match_mathutils():
    rnd = random.Random(1)
    for _ in range(50):
        a, b = _rand_rot(rnd), _rand_rot(rnd)
        v = (rnd.uniform(-5, 5), rnd.uniform(-5, 5), rnd.uniform(-5, 5))
        ab = np.array(V.q_mul(a, b))
        ref = np.array(tuple(Quaternion(a) @ Quaternion(b)))
        assert min(abs(ab - ref).max(), abs(ab + ref).max()) < 1e-5            # mathutils is float32
        assert abs(np.array(V.q_rotate(a, v)) - _matrix(a) @ np.array(v)).max() < 1e-9
        assert abs(np.array(V.q_matrix(a)) - _matrix(a)).max() < 1e-12


@pytest.mark.parametrize("ortho", [False, True])
def test_pivot_at_keeps_the_picture(ortho):
    """The pivot moves to the point's depth; the eye (perspective), the direction and the picture stay (< 1e-6 m)."""
    rnd = random.Random(2)
    for _ in range(200):
        rot = _rand_rot(rnd)
        loc = (rnd.uniform(-50, 50), rnd.uniform(-50, 50), rnd.uniform(-50, 50))
        dist = rnd.uniform(0.01, 300)
        e = V.eye(loc, rot, dist)
        f = V.forward(rot)
        side = V.q_rotate(rot, (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), 0.0))
        point = tuple(e[i] + f[i] * rnd.uniform(0.001, 500) + side[i] for i in range(3))
        got = V.pivot_at(loc, rot, dist, point, ortho)
        assert got is not None
        nloc, ndist = got
        others = [tuple(rnd.uniform(-60, 60) for _ in range(3)) for _ in range(5)] + [point]
        if ortho:
            assert ndist == dist
        else:
            assert (Vector(V.eye(nloc, rot, ndist)) - Vector(e)).length < 1e-6
            assert abs(ndist - V.depth_of(loc, rot, dist, point)) < 1e-6
            others = [p for p in others if _view_coords(loc, rot, dist, p).z < -1e-3]
        for p in others:
            a = _screen(loc, rot, dist, p, ortho)
            b = _screen(nloc, rot, ndist, p, ortho)
            assert abs(a[0] - b[0]) < 1e-6 and abs(a[1] - b[1]) < 1e-6
        # the new pivot lies on the view's middle line at the point's depth
        c = _view_coords(nloc, rot, ndist, nloc)
        assert abs(c.x) < 1e-6 and abs(c.y) < 1e-6


def test_pivot_behind_the_eye_is_refused():
    rot = (1.0, 0.0, 0.0, 0.0)                     # looks down -z
    assert V.pivot_at((0, 0, 0), rot, 5.0, (0.0, 0.0, 6.0)) is None
    assert V.pivot_at((0, 0, 0), rot, 5.0, (0.0, 0.0, 5.0)) is None


def test_min_step():
    assert V.min_step(0.0) == V.MIN_STEP_FLOOR
    assert V.min_step(9.0) == pytest.approx(0.09)                    # 1 % of a 9 m crane
    assert V.min_step(9.0, 0.2) == pytest.approx(0.02)              # a tenth of a 0.2 m part
    assert V.min_step(9.0, 0.004) == V.MIN_STEP_FLOOR               # never below 1 mm
    assert V.min_step(130.0, 50.0) == pytest.approx(1.3)            # never above 1 % of the model
    assert V.min_step(0.0, 5.0) == pytest.approx(0.5)               # the model's size not known yet: the part decides


def test_zoom_floor_keeps_the_eye_and_never_stalls():
    rnd = random.Random(3)
    for _ in range(50):
        rot = _rand_rot(rnd)
        loc = tuple(rnd.uniform(-5, 5) for _ in range(3))
        dist = rnd.uniform(1e-4, 0.05)
        nloc, ndist = V.zoom_floor(loc, rot, dist, 0.05)
        assert ndist == pytest.approx(0.05)
        assert (Vector(V.eye(nloc, rot, ndist)) - Vector(V.eye(loc, rot, dist))).length < 1e-9
    assert V.zoom_floor((1, 2, 3), (1, 0, 0, 0), 0.2, 0.05) == ((1, 2, 3), 0.2)       # far enough: unchanged
    assert V.zoom_floor((1, 2, 3), (1, 0, 0, 0), 0.01, 0.05, ortho=True) == ((1, 2, 3), 0.01)
    # a zoom that takes a sixth of the distance a tick (Blender's wheel) keeps moving the eye by >= step / 6
    loc, rot, dist, step = (0.0, 0.0, 0.0), (1.0, 0.0, 0.0, 0.0), 2.0, 0.01
    z = []
    for _ in range(200):
        loc, dist = V.zoom_floor(loc, rot, dist, step)
        e0 = V.eye(loc, rot, dist)
        dist /= 1.2
        z.append(e0[2] - V.eye(loc, rot, dist)[2])
    assert min(z) >= step / 6 - 1e-12


def test_empty_space_leaves_the_view():
    """No hit, far enough: the view's numbers are exactly the same (the view never jumps)."""
    loc, rot, dist = (1.0, 2.0, 3.0), _rand_rot(random.Random(4)), 7.0
    assert V.plan_zoom(loc, rot, dist, None, 9.0, 0.0, zoom_in=True) == (loc, dist)
    assert V.plan_zoom(loc, rot, dist, None, 9.0, 0.0, zoom_in=False) == (loc, dist)


def test_turn_about_keeps_the_point_on_the_screen():
    rnd = random.Random(5)
    for _ in range(100):
        rot0 = _rand_rot(rnd)
        loc0 = tuple(rnd.uniform(-5, 5) for _ in range(3))
        dist = rnd.uniform(0.5, 20)
        e = V.eye(loc0, rot0, dist)
        f = V.forward(rot0)
        side = V.q_rotate(rot0, (rnd.uniform(-1, 1), rnd.uniform(-1, 1), 0.0))
        pivot = tuple(e[i] + f[i] * rnd.uniform(0.2, 10) + side[i] for i in range(3))
        rot = V.turntable(rot0, rnd.uniform(-200, 200), rnd.uniform(-200, 200), math.radians(0.4))
        loc = V.turn_about(loc0, rot0, rot, pivot)
        a = _view_coords(loc0, rot0, dist, pivot)
        b = _view_coords(loc, rot, dist, pivot)
        assert (a - b).length < 1e-6


def test_turntable_is_blenders():
    """Sideways = about the world's z, up / down = about the view's horizon; no roll; back and forth comes home."""
    rot0 = tuple(mathutils.Euler((math.radians(60), 0, math.radians(30))).to_quaternion())
    sens = math.radians(0.4)
    r = V.turntable(rot0, 100, 0, sens)
    diff = Quaternion(r) @ Quaternion(rot0).inverted()
    axis, angle = diff.to_axis_angle()
    assert abs(abs(axis.z) - 1) < 1e-5 and angle == pytest.approx(100 * sens, abs=1e-5)
    r2 = V.turntable(r, -100, 0, sens)
    assert Quaternion(r2).rotation_difference(Quaternion(rot0)).angle < 1e-5
    r3 = V.turntable(rot0, 0, 50, sens)
    x_world = Quaternion(r3) @ Vector((1, 0, 0))
    assert abs(x_world.z) < 1e-5                                     # the horizon stays level
    assert Quaternion(r3).rotation_difference(Quaternion(rot0)).angle == pytest.approx(50 * sens, abs=1e-5)
    assert V.reverse_of(rot0) == 1.0
    upside_down = tuple(Quaternion(rot0) @ Quaternion((0, 0, 1), math.pi))
    assert V.reverse_of(upside_down) == -1.0


def test_trackball_from_the_middle():
    rect = (0, 0, 800, 600)
    rot0 = (1.0, 0.0, 0.0, 0.0)
    assert Quaternion(V.trackball(rot0, rect, (400, 300), (400, 300), 1.0)).angle < 1e-9
    r = V.trackball(rot0, rect, (400, 300), (500, 300), 1.0)
    assert Quaternion(r).angle > 0.1
    axis = Quaternion(r).axis
    assert abs(axis.y) > 0.99                                        # a sideways drag turns about the screen's up


def test_clip_near_keeps_a_fitting_value():
    assert V.clip_near(0.01, 5.0) == 0.01                           # 1/500 of the depth: fine
    assert V.clip_near(0.01, 200.0) == pytest.approx(2.0)           # far away: 1/20000 is too little precision
    assert V.clip_near(1.0, 0.5) == pytest.approx(0.005)            # close: a 1 m near clip would cut the part
    assert V.clip_near(0.01, 0.0) == 0.01
    assert V.clip_near(1e-9, 1e-4) == V.CLIP_NEAR_MIN


def test_clip_range_fits_the_model():
    near, far = V.clip_range(0.01, 1000.0, 9.0, 14.0)                # the crane: Blender's own values fit
    assert (near, far) == (0.01, 1000.0)
    near, far = V.clip_range(0.01, 1000.0, 130.0, 200.0)             # a 130 m ship from 200 m
    assert 0.135 <= near <= 6.75 and far >= 2 * (200 + 130)
    near, far = V.clip_range(0.01, 1000.0, 2000.0, 3000.0)           # a wind park
    assert far >= 10000 and near > 0.01


def test_frame_shows_the_box():
    mid, dist = V.frame((0, 0, 0), (2, 4, 6), 50.0)
    assert mid == (1, 2, 3)
    radius = math.sqrt(4 + 16 + 36) / 2
    assert dist * math.sin(math.atan(36 / 100)) == pytest.approx(radius * V.FRAME_MARGIN)


def test_the_double_click_and_home_cannot_be_given_to_a_function():
    own = {k: core_keys.own_key(k, {}) for k in core_keys.OWN}
    got = core_keys.check_new("measure", "MIDDLEMOUSE", {}, own, [])
    assert not got.ok and "middle mouse" in got.refusal.lower()
    got = core_keys.check_new("measure", "HOME", {}, own, [])
    assert not got.ok and "whole model" in got.refusal
    assert core_keys.check_new("measure", "HOME", {"ctrl": True}, own, []).ok
    assert all(v[0] != "fresing.view_whole" for v in core_keys.OWN.values())


def test_the_key_list_rows():
    bpy = pytest.importorskip("bpy")
    from fresing_render.blender import keys
    rows = keys._view_rows(bpy.context)
    text = [(r.what, r.key) for r in rows]
    assert ("Show the whole model", "Double-click middle mouse") in text
    assert ("Show the whole model", "Home (Blender's Frame All in Full access)") in text
    assert any("where the pointer is" in w and "Middle mouse drag" == k for w, k in text)
    assert any("where the pointer is" in w and "Mouse wheel" == k for w, k in text)
    assert not any(w == "Zoom to everything" for w, _k in text)


# ---------------------------------------------------------------------------------------------------------------------
# Task 0747: a view whose 32-bit matrix cannot be inverted (the owner's blank view and "matrix does not have an inverse"
# at every wheel tick) – the near clip's floor, the safe ray, and the view healing itself at a wheel tick, a turn, Home.
# ---------------------------------------------------------------------------------------------------------------------

Matrix = mathutils.Matrix
FAR_PLACE = (1.0e5, 1.0e5, 1.0e5)                       # ops_setup.FAR: the page windows' empty place


def _persmat(loc, rot, dist, near, far, width=1600, height=900, lens=50.0):
    """A perspective view's matrix as Blender works it out: window matrix @ view matrix, in mathutils' 32-bit numbers."""
    q = Quaternion(rot)
    eye = Vector(loc) + q @ Vector((0.0, 0.0, dist))
    view = (Matrix.Translation(eye) @ q.to_matrix().to_4x4()).inverted()
    half = near * 36.0 / (2.0 * lens)
    r, t = half, half * height / width
    win = Matrix(((near / r, 0, 0, 0), (0, near / t, 0, 0),
                  (0, 0, -(far + near) / (far - near), -2 * far * near / (far - near)), (0, 0, -1, 0)))
    return win @ view, view


def _singular(m) -> bool:
    det = m.determinant()
    if det == 0.0 or not math.isfinite(det):
        return True
    try:
        m.inverted()
    except ValueError:
        return True
    return False


def _turns(n, seed):
    rnd = random.Random(seed)
    return [_rand_rot(rnd) for _ in range(n)]


@pytest.mark.parametrize("near", [1e-5, 1e-4, 1e-3, 0.01])
@pytest.mark.parametrize("away", [200.0, 400.0, 1000.0, 3000.0, 10000.0])
def test_the_near_clips_floor_keeps_the_matrix_invertible(near, away):
    """The lead's table (far clip 5 km): the near clip raised to the floor of the view's reach never gives a singular
    matrix – whatever it was (0707 lowered it to 0.01 mm next to a wall)."""
    for i, rot in enumerate(_turns(300, int(near * 1e6) + int(away))):
        d = Vector(_rand_rot(random.Random(i))[1:]).normalized()
        dist = (1.0, away / 2, away)[i % 3]
        loc = tuple(d * away)
        safe = V.clip_near_safe(near, loc, rot, dist)
        assert safe >= near and safe >= V.clip_floor(loc, rot, dist)
        m, _v = _persmat(loc, rot, dist, safe, max(5000.0, safe * 1000))
        assert not _singular(m), (near, away, i, safe)


def test_without_the_floor_the_owners_view_is_singular():
    """The owner's case in Blender's own maths: 0.01 mm near clip, the eye 1 km from the world's middle."""
    bad = sum(_singular(_persmat((0.0, 0.0, 0.0), rot, 1000.0, 1e-5, 1000.0)[0]) for rot in _turns(200, 7))
    assert bad > 100
    # … and the page windows' empty place with Blender's 0.01 m (the brief: 1.5 % of the turns)
    bad = sum(_singular(_persmat(FAR_PLACE, rot, 1.0, 0.01, 1000.0)[0]) for rot in _turns(1000, 8))
    assert bad > 0
    assert not any(_singular(_persmat(FAR_PLACE, rot, 1.0, V.clip_near_safe(0.01, FAR_PLACE, rot, 1.0), 1000.0)[0])
                   for rot in _turns(1000, 8))


def test_the_floor_is_a_share_of_the_reach_and_never_lowers():
    rot = (1.0, 0.0, 0.0, 0.0)                                    # looking down; the eye `dist` above the pivot
    assert V.clip_floor((0, 0, 0), rot, 1.0) == V.CLIP_NEAR_MIN    # close to the world's middle: the old minimum
    assert V.clip_floor((0, 0, 0), rot, 2000.0) == pytest.approx(2000.0 * V.CLIP_SAFE)
    assert V.clip_floor((3000, 4000, 0), rot, 1.0) == pytest.approx(math.sqrt(5000 ** 2 + 1) * V.CLIP_SAFE)
    assert V.clip_near_safe(0.01, (0, 0, 0), rot, 5.0) == 0.01   # never lowered
    assert V.clip_near_safe(1e-5, (0, 0, 0), rot, 240.0) == pytest.approx(240.0 * V.CLIP_SAFE)
    assert V.usable((0, 0, 0, 1, 0, 0, 0, 5.0)) and not V.usable((0, float("nan"), 0, 1, 0, 0, 0, 5.0))
    assert not V.usable((0, 0, 0, 1, 0, 0, 0, 0.0)) and not V.usable((0, 0, float("inf"), 1, 0, 0, 0, 5.0))


# --- stand-ins for a window's 3D view: Blender's matrices worked out in 32-bit as Blender does at a draw -------------

class _Screen(dict):
    pass


class _Window:
    def __init__(self, **marks):
        self.screen = _Screen(marks)


class _Space:
    type = "VIEW_3D"

    def __init__(self, near, far=1000.0):
        self.clip_start = near
        self.clip_end = far
        self.lens = 50.0
        self.lock_object = None
        self.lock_cursor = False
        self.region_3d = None


class _RV3D:
    """A RegionView3D: its perspective matrix is worked out only at ``update()`` (Blender: at a draw, or
    ``RegionView3D.update``)."""

    def __init__(self, space, loc, rot, dist):
        self.space = space
        space.region_3d = self
        self.view_location = Vector(loc)
        self.view_rotation = Quaternion(rot)
        self.view_distance = float(dist)
        self.view_perspective = "PERSP"
        self.lock_rotation = False
        self.is_orthographic_side_view = False
        self.updates = 0
        self.update()

    @property
    def is_perspective(self):
        return self.view_perspective != "ORTHO"

    def update(self):
        self.updates += 1
        self.perspective_matrix, self.view_matrix = _persmat(
            self.view_location, self.view_rotation, self.view_distance, self.space.clip_start, self.space.clip_end)


class _Region:
    def __init__(self, kind, x, y, w, h, data=None):
        self.type, self.x, self.y, self.width, self.height, self.data = kind, x, y, w, h, data


class _Spaces:
    def __init__(self, active):
        self.active = active


class _Area:
    type = "VIEW_3D"

    def __init__(self, rv3d):
        self.spaces = _Spaces(rv3d.space)
        self.regions = [_Region("HEADER", 0, 870, 1600, 30), _Region("WINDOW", 0, 0, 1600, 900, rv3d)]
        self.width, self.height = 1600, 900
        self.redraws = 0

    def tag_redraw(self):
        self.redraws += 1


class _Event:
    def __init__(self, x=800, y=450):
        self.mouse_x, self.mouse_y = x, y
        self.type, self.value = "WHEELUPMOUSE", "PRESS"


class _Op:
    """``self`` of an operator's invoke."""

    def __init__(self, **props):
        self.__dict__.update(props)
        self.reports = []

    def report(self, kind, text):
        self.reports.append((tuple(kind), text))


class _Ctx:
    def __init__(self, area, window=None):
        self.area = area
        self.window = window or _Window()
        self.scene = bpy.context.scene
        self.preferences = bpy.context.preferences
        self.window_manager = type("WM", (), {"modal_handler_add": lambda self, op: None})()

    def evaluated_depsgraph_get(self):
        return bpy.context.evaluated_depsgraph_get()

    def temp_override(self, **kw):
        return bpy.context.temp_override()


def _owners_view():
    """The owner's view: 0.01 mm near clip (0707 lowered it next to a wall), the eye 240 m out from the hall."""
    space = _Space(1e-5)
    rot = tuple(Quaternion((1, 0, 0), math.radians(90)))           # looking along +y at the hall's front wall
    rv3d = _RV3D(space, (3.0, -0.15, 2.5), rot, 241.2)
    return space, rv3d, _Area(rv3d)


@pytest.fixture
def addon():
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy.context.scene
    fresing_render.unregister()


def _hall(scene, kind_model: bool):
    """A 30 x 15 x 7 m box at the world's middle: a model part, or the workshop the maker made."""
    from fresing_render.blender import build, maker_workshop
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(15.0, 7.5, 3.5))
    ob = bpy.context.object
    ob.scale = (30.0, 15.0, 7.0)
    if kind_model:
        ob[build.PROP_KIND] = sorted(build.MODEL_KINDS)[0]
    else:
        coll = maker_workshop.collection(scene)
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        coll.objects.link(ob)
    bpy.context.view_layer.update()
    return ob


def test_the_owners_view_is_singular_and_the_ray_is_none_not_an_error():
    from fresing_render.blender import hover, ops_lifting
    _space, rv3d, area = _owners_view()
    assert _singular(rv3d.perspective_matrix)
    from bpy_extras import view3d_utils
    with pytest.raises(ValueError):                                 # what the owner got at every wheel tick
        view3d_utils.region_2d_to_vector_3d(area.regions[1], rv3d, (800, 450))
    ctx = _Ctx(area)
    assert hover._region_ray(ctx, _Event()) is None
    assert ops_lifting._region_ray(ctx, _Event()) is None


def test_lost_tells_the_clip_from_the_place():
    from fresing_render.blender import view_nav
    space, rv3d, area = _owners_view()
    assert view_nav.lost(_Window(), area, rv3d) == "clip"
    ok = _RV3D(_Space(0.01), (0, 0, 0), (1, 0, 0, 0), 15.0)
    assert view_nav.lost(_Window(), _Area(ok), ok) == ""
    far = _RV3D(_Space(1.0), FAR_PLACE, (1, 0, 0, 0), 1.0)
    assert view_nav.lost(_Window(), _Area(far), far) == "place"                  # the main window: no app mark
    assert view_nav.lost(_Window(fr_maker="maker"), _Area(far), far) == ""       # a page window: its own place
    nan = _RV3D(_Space(0.01), (0, 0, 0), (1, 0, 0, 0), 15.0)
    nan.view_distance = float("nan")
    assert view_nav.lost(_Window(), _Area(nan), nan) == "place"
    cam = _RV3D(_Space(1e-5), (0, 0, 0), (1, 0, 0, 0), 2000.0)
    cam.view_perspective = "CAMERA"
    assert view_nav.lost(_Window(), _Area(cam), cam) == ""                       # the camera's own


@pytest.mark.parametrize("near", [1e-5, 1e-4, 1e-3])
@pytest.mark.parametrize("away", [400.0, 1000.0, 3000.0, 10000.0])
def test_a_wheel_tick_heals_each_singular_case_of_the_table(near, away):
    from fresing_render.blender import view_nav
    for rot in _turns(40, int(away)):
        space = _Space(near, 5000.0)
        rv3d = _RV3D(space, (0.0, 0.0, 0.0), rot, away)
        if not _singular(rv3d.perspective_matrix):
            continue
        area = _Area(rv3d)
        op = _Op(kind="OUT")
        got = view_nav.FRESING_OT_view_pivot.invoke(op, _Ctx(area), _Event())
        assert got == {"FINISHED"} and op.reports and "lost" in op.reports[0][1]
        assert not _singular(rv3d.perspective_matrix) and space.clip_start >= near
        assert tuple(rv3d.view_location) == (0.0, 0.0, 0.0)                     # the place was fine: kept
        # the next tick is an ordinary one (no error, Blender's zoom gets it)
        assert view_nav.FRESING_OT_view_pivot.invoke(_Op(kind="OUT"), _Ctx(area), _Event()) == {"PASS_THROUGH"}


def test_the_owners_sequence_through_the_operators(addon):
    """The owner's view: the wheel, then a middle-mouse turn, then Home – never an exception; one step heals it."""
    from fresing_render.blender import view_nav
    _hall(addon, kind_model=False)
    for which in ("pivot", "turn", "home"):
        space, rv3d, area = _owners_view()
        op = _Op(kind="IN")
        cls = {"pivot": view_nav.FRESING_OT_view_pivot, "turn": view_nav.FRESING_OT_view_turn,
               "home": view_nav.FRESING_OT_view_home}[which]
        got = cls.invoke(op, _Ctx(area), _Event())
        assert got == {"FINISHED"}, which
        assert op.reports == [(("INFO",), view_nav.LOST_CLIP)], (which, op.reports)
        assert not _singular(rv3d.perspective_matrix), which
        assert space.clip_start == pytest.approx(V.clip_floor(tuple(rv3d.view_location), tuple(rv3d.view_rotation),
                                                              rv3d.view_distance)), which
    # the next wheel tick goes on as always: the pivot moves to the wall under the pointer, the near clip stays
    got = view_nav.FRESING_OT_view_pivot.invoke(_Op(kind="IN"), _Ctx(area), _Event())
    assert got == {"PASS_THROUGH"}


def test_a_page_windows_place_in_the_main_window_shows_the_whole_model(addon):
    from fresing_render.blender import view_nav
    _hall(addon, kind_model=True)
    space = _Space(0.01)
    rv3d = _RV3D(space, FAR_PLACE, (1, 0, 0, 0), 1.0)
    area = _Area(rv3d)
    op = _Op(kind="IN")
    got = view_nav.FRESING_OT_view_pivot.invoke(op, _Ctx(area), _Event())
    assert got == {"FINISHED"} and op.reports[0][1] == view_nav.LOST_PLACE
    assert (Vector(rv3d.view_location) - Vector((15.0, 7.5, 3.5))).length < 1e-3     # the hall's middle
    assert 20.0 < rv3d.view_distance < 80.0 and not _singular(rv3d.perspective_matrix)
    assert view_nav.heals()[-1] == "place"


def test_show_the_whole_model_without_a_model_frames_the_workshop(addon):
    from fresing_render.blender import ui_header
    _hall(addon, kind_model=False)
    assert ui_header.whole_model_box(addon) is None
    lo, hi = ui_header.made_surroundings_box(addon)
    assert tuple(round(v, 3) for v in lo) == (0.0, 0.0, 0.0) and tuple(round(v, 3) for v in hi) == (30.0, 15.0, 7.0)
    space, rv3d, area = _owners_view()
    assert ui_header.show_whole(addon, area, rv3d)
    assert (Vector(rv3d.view_location) - Vector((15.0, 7.5, 3.5))).length < 1e-3
    near, far = V.clip_range(1e-5, 1000.0, (Vector(hi) - Vector(lo)).length, rv3d.view_distance)
    assert space.clip_start == pytest.approx(near) and space.clip_start > 1e-3
    rv3d.update()
    assert not _singular(rv3d.perspective_matrix)


def test_a_workshops_doors_alone_are_not_the_whole_model(addon):
    """The workshop's doors are a model root of their own: with no model imported, Show the whole model frames the
    workshop round them, not one door (found by the real-app test of task 0747)."""
    from fresing_render.blender import build, maker_doors, ui_header
    _hall(addon, kind_model=False)
    root = bpy.data.objects.new("Workshop doors", None)                       # the doors' model root (task 0746:
    addon.collection.objects.link(root)                                        # it counts in model_count)
    root[build.PROP_ROOT] = True
    root[maker_doors.ROOT_TAG] = True
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(5.0, 0.5, 1.5))        # a door in the front wall
    door = bpy.context.object
    door[build.PROP_KIND] = sorted(build.MODEL_KINDS)[0]
    door.parent = root
    bpy.context.view_layer.update()
    assert ui_header.whole_model_box(addon) is not None and not ui_header._has_model(addon)
    space, rv3d, area = _owners_view()
    assert ui_header.show_whole(addon, area, rv3d)
    assert (Vector(rv3d.view_location) - Vector((15.0, 7.5, 3.5))).length < 1e-3
    # a real model beside the workshop: the model is what is shown whole
    del root[maker_doors.ROOT_TAG]
    from fresing_render.blender import panel_cache
    panel_cache.drop()
    assert ui_header._has_model(addon)
    assert ui_header.show_whole(addon, area, rv3d)
    assert (Vector(rv3d.view_location) - Vector((5.0, 0.5, 1.5))).length < 1e-3
