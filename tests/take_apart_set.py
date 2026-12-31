"""The set-up the tests of task 1000a share (``test_take_apart_1000a*.py``)."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, import_settings as IS, ops_import, xviews  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    IS.PENDING.clear()
    xviews._on_load()
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, name), quality="draft") == {"FINISHED"}
    return bpy.context.scene


def view(sc, target=None, kind="REALISTIC", name="Take apart"):
    v = sc.fresing.exploded_views.add()
    v.name, v.target, v.kind = name, target.get("fr_uid") if target is not None else "", kind
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
    xviews._S["quiet"] = False
    return v


def go_to(b, value):
    """The step ``b`` ends at ``value`` (rad for a turn, m for a slide)."""
    b.to_angle = b.to_dist = value


def movie(sc, v, a=0.0, z=100.0, seconds=2.0, before=(), after=(), easing="LINEAR"):
    """Builds [joint steps, ] the view from ``a`` to ``z`` %[, joint steps] at 25 fps; ``before`` / ``after`` =
    [(joint name, value, seconds)]. Returns what Build returns; the view's step starts at ``res['xview_at']``."""
    an = sc.fresing.animations.add()
    an.name, an.tail, an.fps = "Take apart film", 0.0, "25"
    t = 0.0

    def joint(name, value, secs):
        b = an.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", name, t, secs, "LINEAR"
        go_to(b, value)
        return t + secs
    for s in before:
        t = joint(*s)
    at = 1 + round(t * 25)
    b = an.blocks.add()
    b.kind, b.xview, b.start, b.duration = "XVIEW", v.name, t, seconds
    b.xview_from, b.xview_to, b.easing = a, z, easing
    t += seconds
    for s in after:
        t = joint(*s)
    res = dict(animation.bake(sc, an))
    res["xview_at"] = at
    return res
