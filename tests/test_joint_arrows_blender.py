"""Task 0502: the shown joint's arrow in Blender – drawn from the joint's value now, in the user's style, with its
label. Uses the luffer test model of tests/test_cylinder_parts.py (revision C)."""

import math
import os
import types

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, joint_show, joints  # noqa: E402

HERE = os.path.dirname(__file__)
LUFFER_C = os.path.join(HERE, "data", "test_cylinder_c.step")
P0 = Vector((0.3, 0.6, 1.8))
Y = Vector((0, 1, 0))


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=LUFFER_C, quality="draft") == {"FINISHED"}
    arm = next(o for o in sc.objects if o.get(build.PROP_NAME) == "ARM.ASM")
    joints.create(sc, "ROTATE", [arm], P0, Y, name="Luff")
    sc.fresing.joints_index = 0
    yield sc
    joint_show.clear()


def _style(monkeypatch, **kw):
    want = dict(joint_show.STYLE_DEFAULTS, **kw)
    monkeypatch.setattr(joint_show, "style", lambda: dict(want))


def test_the_owners_picks_are_the_defaults():
    assert joint_show.STYLE_DEFAULTS == {"slide": "LIMITS", "rotate": "LIMITS", "edge": True, "behind": "FAINT",
                                         "label": "NAME_VALUE", "size": "AUTO"}
    from fresing_render.blender import prefs
    props = prefs.FRESING_AP_prefs.bl_rna.properties
    for key, want in joint_show.STYLE_DEFAULTS.items():
        assert props["joint_arrow_" + key].default == want


def test_rotate_arrow_follows_the_value_and_points_along_the_parts(scene):
    j = scene.fresing.joints["Luff"]
    sh = joint_show._arrow()
    assert sh is not None and not sh.fill                       # no limits: the curved arrow alone
    assert joint_show.label() == "Luff · 0.0°"
    j.use_limits = True
    j.rot_min, j.rot_max = math.radians(-10), math.radians(60)
    sh0 = joint_show._arrow()
    assert sh0.fill and sh0.dots
    o, d = joints.axis_world(j)
    # at the CAD position the dot at now lies in the direction of the arm's middle, seen along the axis
    mn, mx = build.world_bounds(joint_show._held()["main"])
    to_mid = (Vector(mn) + Vector(mx)) * 0.5 - o
    to_mid -= d * to_mid.dot(d)
    assert (Vector(sh0.dots[0]) - o).angle(to_mid) < math.radians(1.0)
    joints.set_value(j, math.radians(30))
    bpy.context.view_layer.update()
    sh = joint_show._arrow()
    assert joint_show.label() == "Luff · 30.0°"
    a0, a1 = Vector(sh0.dots[0]) - o, Vector(sh.dots[0]) - o
    assert abs(math.degrees(a0.angle(a1)) - 30.0) < 0.01
    assert a0.cross(a1).dot(d) > 0                              # the positive way: right hand about the axis
    assert max((Vector(p) - Vector(q)).length for p, q in zip(sh.fill, sh0.fill)) < 1e-5   # the wedge stays put


def test_slide_arrow_dot_at_the_value(scene, monkeypatch):
    joint_show.clear()
    arm = next(o for o in scene.objects if o.get(build.PROP_NAME) == "ARM.ASM")
    jj = joints.create(scene, "SLIDE", [arm], P0, Vector((1, 0, 0)), name="Push")
    jj = scene.fresing.joints["Push"]
    jj.use_limits = True
    jj.slide_min, jj.slide_max = -0.1, 0.4
    joints.set_value(jj, 0.25)
    scene.fresing.joints_index = [x.name for x in scene.fresing.joints].index("Push")
    assert joint_show.active()["name"] == "Push"
    sh = joint_show._arrow()
    o, d = joints.axis_world(jj)
    assert (Vector(sh.dots[0]) - (o + d * 0.25)).length < 1e-5
    assert joint_show.label() == "Push · 250.0 mm"
    for st in ("LINE", "SOLID", "BAR"):
        _style(monkeypatch, slide=st)
        assert joint_show._arrow() is not None
    _style(monkeypatch, label="NONE")
    assert joint_show.label() == ""


def test_every_rotate_style_from_the_settings(scene, monkeypatch):
    for st in ("LIMITS", "CURVED", "RING", "SOLID"):
        _style(monkeypatch, rotate=st)
        sh = joint_show._arrow()
        assert sh is not None and (sh.lines or sh.light), st


def test_fainter_draws_two_passes():
    assert [t for t, _f in joint_show._passes({"behind": "FAINT"})] == ["GREATER", "LESS_EQUAL"]
    assert joint_show._passes({"behind": "OVER"}) == (("NONE", 1.0),)
    assert joint_show._passes({"behind": "FAINT"})[0][1] < 0.5


def test_a_mechanism_shows_its_drive_joints_arrow(scene):
    """Task 0551h: a REAL mechanism (the four-bar of tests/data/test_linkage_a.step) – showing it draws its drive joint's
    arrow (it passed with the mechanism branch of ``shown_joint`` deleted: it made no mechanism)."""
    from fresing_render.blender import linkages
    joint_show.clear()
    scene.fresing.joints_index = -1
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_linkage_a.step"),
                                       quality="draft") == {"FINISHED"}

    def part(name):
        return next(o for o in scene.objects if o.get(build.PROP_NAME) == name)
    crank = part("FOURBAR.CRANK.ASM")
    m = linkages.create(scene, "FOURBAR", [[part("FOURBAR.COUPLER.ASM")], [part("FOURBAR.ROCKER.ASM")], [crank]],
                        base=part("FOURBAR.BASE.ASM"), drive=crank)
    drive = linkages.input_joint(scene, m)
    assert drive is not None and drive.name != "Luff"
    joint_show.show(scene, "mechanism", m.name)
    assert joint_show.shown_joint() is drive or joint_show.shown_joint().name == drive.name
    assert joint_show._arrow() is not None
    assert joint_show.label().startswith(drive.name)
    joint_show.clear()
    assert joint_show.shown_joint() is None and joint_show._arrow() is None and joint_show.label() == ""


def _wedge_lines(sh, o, d):
    """The wedge's two edge directions seen along the axis (the fan's first and last point)."""
    return Vector(sh.fill[1]) - o, Vector(sh.fill[-1]) - o


def test_the_wedge_is_the_same_at_every_value_it_is_shown_at(scene):
    """Task 0551h (review 0551, 0502 #1): shown again at 30° / 60° / −10° the limit wedge and the line "now" stay on
    the same place in the part – they turned ~5° before, with the parts' world box centre."""
    sc = scene
    j = sc.fresing.joints["Luff"]
    j.use_limits = True
    j.rot_min, j.rot_max = math.radians(-10), math.radians(60)
    o, d = joints.axis_world(j)
    joint_show.show(sc, "joint", "Luff")
    a0, b0 = _wedge_lines(joint_show._arrow(), o, d)
    joint_show.clear()
    for deg in (30, 60, -10):
        joints.set_value(j, math.radians(deg))
        bpy.context.view_layer.update()
        joint_show.show(sc, "joint", "Luff")
        sh = joint_show._arrow()
        a, b = _wedge_lines(sh, o, d)
        assert math.degrees(a0.angle(a)) < 0.01 and math.degrees(b0.angle(b)) < 0.01, deg
        # and the dot at the value now sits value away from the wedge's low edge
        dot = Vector(sh.dots[0]) - o
        assert abs(math.degrees(a.angle(dot)) - (deg + 10)) < 0.01, deg
        joint_show.clear()
    joints.set_value(j, 0.0)


def _box(name, lo, hi):
    import bmesh
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector([lo[k] if v.co[k] < 0 else hi[k] for k in range(3)])
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob[build.PROP_KIND], ob[build.PROP_NAME] = "part", name
    return ob


@pytest.mark.parametrize("shape", ["L-jib", "ring"])
def test_the_wedge_is_the_same_for_an_l_shaped_jib_and_a_part_centred_on_its_axis(shape):
    """Task 0551h: an L-shaped jib (the box centre was 23° off) and a slewing ring (a box centred on the axis gave a random
    angle): the reference is fixed in the part, so it is the same whatever the value at the click."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    if shape == "L-jib":
        parts = [_box("jib", (0, -0.2, -0.2), (4, 0.2, 0.2)), _box("hang", (-1, -0.2, -1.5), (-0.4, 0.2, -0.2))]
        axis = Vector((0, 1, 0))
    else:
        parts = [_box("ring", (-1, -1, -0.1), (1, 1, 0.1)), _box("lug", (0.6, -0.1, 0.1), (1.0, 0.1, 0.4))]
        axis = Vector((0, 0, 1))
    root = bpy.data.objects.new("model", None)
    sc.collection.objects.link(root)
    root[build.PROP_KIND], root[build.PROP_NAME] = "assembly", "MODEL"
    foot = _box("foot", (-0.5, -0.5, -3.0), (0.5, 0.5, -2.5))       # a still part: the moving ones are not the whole model
    for ob in (*parts, foot):
        ob.parent = root
    joints.create(sc, "ROTATE", parts, Vector((0, 0, 0)), axis, name="Slew", base=foot)
    j = sc.fresing.joints["Slew"]
    j.use_limits = True
    j.rot_min, j.rot_max = math.radians(-20), math.radians(80)
    sc.fresing.joints_index = 0
    o, d = joints.axis_world(j)
    seen = []
    for deg in (0, 35, 70, -15):
        joints.set_value(j, math.radians(deg))
        bpy.context.view_layer.update()
        joint_show.show(sc, "joint", "Slew")
        a, _b = _wedge_lines(joint_show._arrow(), o, d)
        seen.append(a)
        joint_show.clear()
    joints.set_value(j, 0.0)
    for a in seen[1:]:
        assert math.degrees(seen[0].angle(a)) < 0.01, shape


def test_style_reads_the_settings(monkeypatch):
    from fresing_render.blender import prefs
    fake = types.SimpleNamespace(joint_arrow_slide="BAR", joint_arrow_rotate="SOLID", joint_arrow_edge=False,
                                 joint_arrow_behind="OVER", joint_arrow_label="NONE", joint_arrow_size="LARGE")
    monkeypatch.setattr(prefs, "get", lambda: fake)
    assert joint_show.style() == {"slide": "BAR", "rotate": "SOLID", "edge": False, "behind": "OVER",
                                  "label": "NONE", "size": "LARGE"}


def test_the_wedge_has_its_two_numbers_in_the_users_units(scene):
    """Task 0551h (user tests 0550 F6): "-10°" / "60°" at the wedge's ends; a slide's bar "0 mm" / "450 mm"."""
    from fresing_render.core import units
    j = scene.fresing.joints["Luff"]
    assert joint_show._arrow().numbers == []                    # no limits: no numbers
    j.use_limits = True
    j.rot_min, j.rot_max = math.radians(-10), math.radians(60)
    nums = [t for _p, t in joint_show._arrow().numbers]
    assert nums == [units.show(math.radians(-10), "angle", mdec=1, trim=True),
                    units.show(math.radians(60), "angle", mdec=1, trim=True)]
    assert nums[0].endswith("°") and nums[0].lstrip("−-").startswith("10") and nums[1].startswith("60")
    assert joint_show.limit_texts(j, None) is None
    # a slide joint: 0 … 450 mm
    arm = next(o for o in scene.objects if o.get(build.PROP_NAME) == "ARM.ASM")
    s = joints.create(scene, "SLIDE", [arm], P0, Y, name="Reach", stack=False)
    s.use_limits = True
    s.slide_min, s.slide_max = 0.0, 0.45
    assert joint_show.limit_texts(s, joints.limits(s)) == (units.show(0.0, "size", mdec=1, trim=True),
                                                           units.show(0.45, "size", mdec=1, trim=True))
    assert joint_show.limit_texts(s, joints.limits(s))[1] == "450 mm"


class _Rec:
    """A layout that records the property names drawn into it; every other call answers with a layout of the same kind."""

    def __init__(self, seen):
        self.seen = seen
        self.alignment = self.scale_y = self.active = self.enabled = self.alert = None

    def prop(self, data, name, **kw):
        self.seen.append(name)

    def panel(self, idname, default_closed=True):
        self.seen.append("panel:" + idname)
        return _Rec(self.seen), _Rec(self.seen)

    def operator(self, idname, **kw):
        seen = self.seen

        class _Op:                                       # task 0481a: the app's own fold row is a fold_toggle button
            def __setattr__(self, k, v):
                if idname == "fresing.fold_toggle" and k == "key" and "fold:" + v not in seen:
                    seen.append("fold:" + v)
        return _Op()

    def __getattr__(self, name):
        return lambda *a, **k: _Rec(self.seen)


def test_arrow_look_fold_draws_the_six_arrow_settings(scene, monkeypatch):
    """Task 0551h (user tests 0550 F6): 4 Motion > Joints has the closed fold "Arrow look" with the same six settings as
    Fresing Settings > Colours > Joint arrows – drawn by ``ui_settings.draw_joint_arrows`` (one source)."""
    from fresing_render.blender import prefs, ui_motion, ui_settings
    from fresing_render.blender import ui as _ui
    monkeypatch.setattr(prefs, "get", lambda: types.SimpleNamespace())
    monkeypatch.setattr(_ui, "_OPEN_FOLDS", True)      # task 0481a: the app's own folds – drawn only when open
    seen = []
    ui_motion._arrow_look(bpy.context, _Rec(seen))
    assert "fold:fr_joint_arrow_look" in seen
    want = [f"joint_arrow_{k}" for k in ("slide", "rotate", "edge", "behind", "label", "size")]
    assert [n for n in seen if n.startswith("joint_arrow_")] == want
    assert list(ui_settings.ARROW_SETTINGS) == want
