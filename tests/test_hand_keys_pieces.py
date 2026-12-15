"""Task 0694 (user tests 0665 row 5, the owner's pick 4 ★): a key changed by hand on an exploded-view piece – or on any
part a step moves – rides with its step like a joint's key when the step gets another time. Before: the trolley's Z
key at the end of "Explode to …" stayed on its frame when the explode got shorter, now inside "Together from …".
Model: ``test_sequence.step`` (the spindle unit). Blender as a Python module."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, ops_import, xviews  # noqa: E402

HERE = os.path.dirname(__file__)
SEQ = os.path.join(HERE, "data", "test_sequence.step")
UNIT = "SPINDLE.UNIT"
RAISE = 0.05                      # m: the hand change of the piece's Z key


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


def make_view(sc, name="Spindle apart"):
    u = next(o for o in sc.objects if o.get("fr_name") == UNIT)
    v = sc.fresing.exploded_views.add()
    v.name = name
    v.target, v.kind, v.spread = u["fr_uid"], "STACK", 1.0
    xviews._S["quiet"] = True
    sc.fresing.exploded_views_index = len(sc.fresing.exploded_views) - 1
    xviews._S["quiet"] = False
    return v


def new_anim(sc):
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Play", "25", 0.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    return a


def step(a, kind, start, duration, **kw):
    b = a.blocks.add()
    b.kind, b.start, b.duration = kind, start, duration
    for k, v in kw.items():
        setattr(b, k, v)
    return b


def piece_curve(sc):
    """The Z location curve of a piece the explode moves furthest (the one whose two keys differ most)."""
    best = None
    for o in sc.objects:
        ad = o.animation_data
        if ad is None or ad.action is None or not o.get("fr_kind"):
            continue
        fc = animation._bag(o).fcurves.find("location", index=2)
        if fc is None or len(fc.keyframe_points) < 3:
            continue
        span = max(k.co[1] for k in fc.keyframe_points) - min(k.co[1] for k in fc.keyframe_points)
        if best is None or span > best[0]:
            best = (span, o)
    assert best is not None, "no piece keyed by the explode"
    return best[1]


def zkeys(ob):
    fc = animation._bag(ob).fcurves.find("location", index=2)
    return [(round(k.co[0], 3), round(k.co[1], 5)) for k in fc.keyframe_points]


def raise_key(ob, frame):
    fc = animation._bag(ob).fcurves.find("location", index=2)
    k = next(k for k in fc.keyframe_points if abs(k.co[0] - frame) < 1e-6)
    k.co[1] += RAISE
    k.handle_left[1] += RAISE
    k.handle_right[1] += RAISE
    return round(k.co[1], 5)


@pytest.mark.parametrize("how", ["shorter", "later"])
def test_a_piece_key_changed_by_hand_rides_with_its_step(how):
    sc = load()
    v = make_view(sc)
    a = new_anim(sc)
    step(a, "XVIEW", 0.0, 4.0, xview=v.name, xview_from=0.0, xview_to=100.0)
    step(a, "XVIEW", 6.0, 2.0, xview=v.name, xview_from=100.0, xview_to=0.0)
    r = animation.bake(sc, a)
    assert not r["warnings"], r["warnings"]
    ob = piece_curve(sc)
    end = animation.frame_of(a, 4.0)                  # the explode's last key (101)
    assert end in [f for f, _v in zkeys(ob)], zkeys(ob)
    want = raise_key(ob, end)
    if how == "shorter":
        a.blocks[0].duration = 3.0                    # its end: 101 -> 76; Together still at 151 – 201
        new_end = animation.frame_of(a, 3.0)
    else:
        a.blocks[0].start = 1.0                       # 26 – 126; the together step stays
        new_end = animation.frame_of(a, 5.0)
    r = animation.bake(sc, a)
    got = zkeys(ob)
    assert (float(new_end), pytest.approx(want, abs=1e-4)) in got, (got, r["warnings"])
    assert not any(abs(f - end) < 1e-6 and abs(z - want) < 1e-4 for f, z in got), got   # not left on its old frame
    assert any("Kept your own change" in w for w in r["warnings"]), r["warnings"]
    animation.clear_keys(sc)


def test_a_piece_key_inside_the_together_step_is_not_moved_by_the_explode():
    """The other step's keys stay with THEIR step: shortening the explode leaves a change inside Together where it is
    in Together (the Together step keeps its time)."""
    sc = load()
    v = make_view(sc)
    a = new_anim(sc)
    step(a, "XVIEW", 0.0, 4.0, xview=v.name, xview_from=0.0, xview_to=100.0)
    step(a, "XVIEW", 6.0, 2.0, xview=v.name, xview_from=100.0, xview_to=0.0)
    animation.bake(sc, a)
    ob = piece_curve(sc)
    last = animation.frame_of(a, 8.0)
    want = raise_key(ob, last)
    a.blocks[0].duration = 3.0
    r = animation.bake(sc, a)
    assert (float(last), pytest.approx(want, abs=1e-4)) in zkeys(ob), (zkeys(ob), r["warnings"])
    animation.clear_keys(sc)
