"""Ready-made steps in the + of 6 Animation (task 0480e): take apart · hold · back, explode · hold · back, turn around,
fly through the cameras. The plan in plain Python, then each group added by its button in Blender as a Python module
(the steps made, their kinds / order / times), built, and – on the crane – checked for clashes."""

import math
import os

import numpy as np
import pytest

from fresing_render.core import anim_presets as P
from fresing_render.core import sequence as seq_core


# ---------------------------------------------------------------------------
# the plan (no Blender)
# ---------------------------------------------------------------------------

def test_take_apart_lasts_about_its_run_whatever_the_parts():
    for n in (2, 7, 40, 400):
        st = P.plan(P.APART, n_parts=n)
        assert [s.kind for s in st] == ["SEQUENCE", "SEQUENCE"]
        assert [s.settings["seq_mode"] for s in st] == ["APART", "TOGETHER"]
        assert [s.start_rule for s in st] == ["AFTER", "AT"] and st[1].gap == P.HOLD
        run = seq_core.duration(n, st[0].settings["seq_part_time"], P.APART_OVERLAP / 100)
        assert st[0].duration == pytest.approx(run)
        assert run <= P.APART_RUN + 1e-9 or st[0].settings["seq_part_time"] == P.MIN_PART_TIME
        assert st[0].settings["seq_part_time"] <= P.MAX_PART_TIME
    assert P.plan(P.APART, n_parts=2)[0].settings["seq_part_time"] == P.MAX_PART_TIME   # (few parts: 1 s each)
    assert P.length(P.plan(P.APART, n_parts=7)) == pytest.approx(2 * P.APART_RUN + P.HOLD)


def test_explode_is_three_steps_on_one_view():
    st = P.plan(P.EXPLODE, view="V")
    assert [s.kind for s in st] == ["XVIEW"] * 3
    assert [(s.settings["xview_from"], s.settings["xview_to"]) for s in st] == [(0, 100), (100, 100), (100, 0)]
    assert all(s.settings["xview"] == "V" and s.start_rule == "AFTER" for s in st)
    assert P.length(st) == 2 * P.EXPLODE_RUN + P.HOLD


def test_camera_groups_and_refusals():
    (t,) = P.plan(P.TURN)
    assert (t.kind, t.settings["camera_mode"], t.settings["orbit_angle_deg"], t.easing) == ("CAMERA", "ORBIT", 360, "LINEAR")
    assert P.plan(P.FLY, n_cameras=2)[0].duration == P.FLY_MIN
    assert P.plan(P.FLY, n_cameras=5)[0].duration == 4 * P.FLY_LEG
    assert P.refusal(P.FLY, n_cameras=1).startswith("Save at least two cameras")
    assert P.refusal(P.APART, n_parts=1).startswith("Nothing to take apart")
    assert P.refusal(P.EXPLODE, has_model=False) == "Import a model first"
    assert P.refusal(P.TURN) == ""
    assert all(P.TIPS[k].startswith("Adds ") for k in P.PRESETS)


# ---------------------------------------------------------------------------
# in Blender
# ---------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, cameras, ops_anim_presets, ops_import, xviews  # noqa: E402

HERE = os.path.dirname(__file__)
SEQ = os.path.join(HERE, "data", "test_sequence.step")
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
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


def load(path=SEQ):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def ob(sc, name):
    return next(o for o in sc.objects if o.get("fr_name") == name)


def places(sc):
    bpy.context.view_layer.update()
    return {o.get("fr_uid"): np.array(o.matrix_world) for o in sc.objects if o.get("fr_kind") in ("part", "assembly")}


def worst(a, b):
    return max(float(np.abs(a[k] - b[k]).max()) for k in a)


def ready(preset, **kw):
    return bpy.ops.fresing.anim_ready("EXEC_DEFAULT", preset=preset, **kw)


def select(sc, o):
    for x in sc.objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def first_step(sc):
    """A step already in the film (a joint swinging the unit), so the group is added after it."""
    from mathutils import Vector
    from fresing_render.blender import joints
    u = ob(sc, UNIT)
    j = joints.create(sc, "ROTATE", [u], Vector((0.3, 0.0, 0.0)), Vector((0, 0, 1)), name="Turn unit")
    j.use_limits, j.rot_min, j.rot_max = True, -0.6, 0.6
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
    a = animation.active(sc)
    a.tail = 0.0
    return a


def test_take_apart_hold_back_on_the_spindle_unit():
    sc = load()
    a = first_step(sc)
    cad = places(sc)
    select(sc, ob(sc, UNIT))
    assert ready(P.APART) == {"FINISHED"}
    assert [b.kind for b in a.blocks] == ["JOINT", "SEQUENCE", "SEQUENCE"]
    j, apart, back = a.blocks
    assert (apart.seq_mode, back.seq_mode) == ("APART", "TOGETHER")
    assert apart.target_name == back.target_name == UNIT and apart.seq_count >= 3 and back.seq_id != apart.seq_id
    assert apart.start == pytest.approx(animation.block_end(j))                  # after the last step
    assert back.start == pytest.approx(animation.block_end(apart) + P.HOLD)      # the hold
    assert apart.duration == pytest.approx(back.duration) and apart.duration <= P.APART_RUN + 1e-6
    assert animation.block_label(apart) == f"Take apart {UNIT}" and ops_anim_presets.STATS["steps"] == 2
    res = animation.bake(sc, a)
    assert not res["warnings"], res["warnings"]
    held = animation.frame_of(a, animation.block_end(apart) + P.HOLD / 2)
    sc.frame_set(held)
    apart_now = places(sc)
    assert worst(apart_now, cad) > 0.01                                          # apart while held
    sc.frame_set(sc.frame_end)
    end = places(sc)
    sc.frame_set(animation.frame_of(a, animation.block_end(j)))
    before = places(sc)
    assert worst(end, before) < 1e-5                                             # together again, where it was


def test_explode_hold_back_make_one_now_and_a_picked_view():
    sc = load()
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = animation.active(sc)
    a.tail = 0.0
    cad = places(sc)
    assert ready(P.EXPLODE, view=ops_anim_presets.MAKE_NEW) == {"FINISHED"}
    assert len(sc.fresing.exploded_views) == 1
    v = sc.fresing.exploded_views[0]
    assert v.kind == "LEVELS" and v.target == ""
    assert worst(places(sc), cad) < 1e-9                                          # nothing moved by the click
    assert [(b.kind, b.xview, b.xview_from, b.xview_to) for b in a.blocks] == [
        ("XVIEW", v.name, 0.0, 100.0), ("XVIEW", v.name, 100.0, 100.0), ("XVIEW", v.name, 100.0, 0.0)]
    t = [(b.start, b.duration) for b in a.blocks]
    assert t == [(0.0, P.EXPLODE_RUN), (P.EXPLODE_RUN, P.HOLD), (P.EXPLODE_RUN + P.HOLD, P.EXPLODE_RUN)]
    res = animation.bake(sc, a)
    assert not res["warnings"], res["warnings"]
    sc.frame_set(animation.frame_of(a, P.EXPLODE_RUN + P.HOLD / 2))
    assert worst(places(sc), cad) > 0.005                                        # exploded in the hold
    sc.frame_set(sc.frame_end)
    assert worst(places(sc), cad) < 1e-5                                         # back together
    # the same view picked by name: three more steps after them, no second view
    assert ready(P.EXPLODE, view=v.name) == {"FINISHED"}
    assert len(sc.fresing.exploded_views) == 1 and len(a.blocks) == 6
    assert a.blocks[3].start == pytest.approx(2 * P.EXPLODE_RUN + P.HOLD)
    assert ready(P.EXPLODE, view="Gone") == {"CANCELLED"} and len(a.blocks) == 6


def test_turn_around_and_fly_through_the_cameras():
    sc = load()
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = animation.active(sc)
    a.tail = 0.0
    assert ready(P.FLY) == {"CANCELLED"} and len(a.blocks) == 0                 # no saved cameras yet: refused
    from mathutils import Vector
    c1 = cameras.add_camera(sc, "FRONT", name="Front")
    c2 = cameras.add_camera(sc, "RIGHT", name="Right")
    c3 = cameras.add_camera(sc, "ISO", name="Iso")
    sc.camera = c1
    assert ready(P.TURN) == {"FINISHED"}
    assert ready(P.FLY) == {"FINISHED"}
    turn, fly = a.blocks
    assert (turn.kind, turn.camera_mode, turn.duration, turn.start) == ("CAMERA", "ORBIT", P.TURN_S, 0.0)
    assert math.degrees(turn.orbit_angle) == pytest.approx(360.0)
    assert (fly.kind, fly.camera_mode, fly.path_look, fly.path_from_here) == ("CAMERA", "PATH", "MODEL", False)
    from fresing_render.blender import camera_path
    want = camera_path.from_cameras(sc)                  # (the import made one of its own: 4 in all)
    assert len(want) >= 3 and tuple(c3.matrix_world.translation) in want
    assert fly.start == pytest.approx(P.TURN_S) and fly.duration == pytest.approx(P.FLY_LEG * (len(want) - 1))
    assert np.allclose([tuple(p.co) for p in fly.path_points], want)
    res = animation.bake(sc, a)
    assert not res["warnings"], res["warnings"]
    cam = sc.camera
    sc.frame_set(animation.frame_of(a, P.TURN_S / 2))
    half = cam.matrix_world.translation.copy()
    sc.frame_set(1)
    start = cam.matrix_world.translation.copy()
    assert (half - start).length > 0.1                                           # half way round
    sc.frame_set(sc.frame_end)
    assert (cam.matrix_world.translation - Vector(want[-1])).length < 1e-3       # ends at the last camera


def test_crane_ready_made_film_builds_without_a_clash():
    """Every group on the test crane, one after another – the take-apart and the exploded view on the trolley, picked
    as a user picks them (taken apart or exploded by levels as a whole, the crane's pins leave through the boom and the
    base's cover through the base: 0480e's report) –: the film builds without a warning and with no clash."""
    from fresing_render.blender import clash
    sc = load(CRANE)
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = animation.active(sc)
    a.tail = 0.0
    cameras.add_camera(sc, "FRONT", name="Front")
    cameras.add_camera(sc, "ISO", name="Iso")
    trolley = ob(sc, "TROLLEY.ASM")
    v = sc.fresing.exploded_views.add()               # an exploded view of the trolley, picked from the list
    v.name, v.target, v.kind = "Trolley apart", trolley["fr_uid"], xviews.guess_kind(sc, trolley["fr_uid"])
    assert sum(1 for off, _w in xviews.plan_of(sc, v).values() if off.length > 1e-6) >= 2
    select(sc, trolley)
    for preset, kw in ((P.TURN, {}), (P.EXPLODE, {"view": v.name}), (P.APART, {}),
                       (P.FLY, {})):
        assert ready(preset, **kw) == {"FINISHED"}, preset
    assert len(a.blocks) == 1 + 3 + 2 + 1
    res = animation.bake(sc, a)
    assert not res["warnings"], res["warnings"]
    rows = clash.check(sc, store=False).rows
    assert not rows, [(r.a, r.b) for r in rows[:5]]


def test_each_entry_has_its_own_tooltip():
    from types import SimpleNamespace as NS
    d = ops_anim_presets.FRESING_OT_anim_ready.description
    tips = {k: d(None, NS(preset=k, view="")) for k in P.PRESETS}
    assert tips == P.TIPS
    assert "new exploded view" in d(None, NS(preset=P.EXPLODE, view=ops_anim_presets.MAKE_NEW))
    assert "'Spindle'" in d(None, NS(preset=P.EXPLODE, view="Spindle"))
