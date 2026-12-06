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
    assert joint_show.shown_joint().name == "Luff"
    joint_show.clear()
    assert joint_show.shown_joint() is None and joint_show._arrow() is None and joint_show.label() == ""


def test_style_reads_the_settings(monkeypatch):
    from fresing_render.blender import prefs
    fake = types.SimpleNamespace(joint_arrow_slide="BAR", joint_arrow_rotate="SOLID", joint_arrow_edge=False,
                                 joint_arrow_behind="OVER", joint_arrow_label="NONE", joint_arrow_size="LARGE")
    monkeypatch.setattr(prefs, "get", lambda: fake)
    assert joint_show.style() == {"slide": "BAR", "rotate": "SOLID", "edge": False, "behind": "OVER",
                                  "label": "NONE", "size": "LARGE"}
