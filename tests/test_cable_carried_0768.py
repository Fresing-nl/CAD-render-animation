"""Task 0768: cables carried by a moving part, on the invented model tests/data/test_carried.step
(tools/make_test_carried.py): a CARRIAGE on a slide way carries a cable clamped on it; from the clamp the cable lies over
two DECK ROLLERs on the deck and runs on past them (a free end).

Before 0768 the rollers stood still when the carriage dragged the cable over them (the cable's own speed is 0)."""
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import fresing_render  # noqa: E402
import make_test_carried as M  # noqa: E402
from fresing_render.blender import animation, build, drawn, flex, hover, joints, paths, paths_rollers  # noqa: E402

STEP = os.path.join(HERE, "data", "test_carried.step")
MM = 0.001
TRAVEL = 3.0                                # m the carriage moves (+x, away from the rollers)


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def named(sc, name, k=0):
    return [o for o in sc.objects if o.get(build.PROP_NAME) == name][k]


def load(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    update()
    return sc


def cast(sc, o, d):
    dg = bpy.context.evaluated_depsgraph_get()
    return hover.cast(sc, dg, Vector(np.asarray(o, float) * MM), Vector(d).normalized())


def carried(sc, speed_from: str = ""):
    """The slide joint "Travel" on the carriage, the cable drawn from the clamp over both deck rollers (a free end) –
    with ``speed_from`` its speed joint (Add cable's "Speed from"), else a joint of its own – and the animation
    "Carry": the carriage TRAVEL m away from the rollers in 2 s."""
    car = named(sc, "CARRIAGE.ASM")
    with joints._batch(sc, objs=[car]):
        j = joints.create(sc, "SLIDE", [car], Vector(M.CARRIAGE_O) * MM, Vector((1.0, 0.0, 0.0)), name="Travel")
        j.slide_min, j.slide_max, j.use_limits = 0.0, 5.0, True
    update()
    ob, i, loc, n = cast(sc, (M.CLAMP_X - 500.0, 0.0, M.LINE_Z), (1, 0, 0))
    a = drawn.spot(ob, i, loc, n)
    wheels = []
    for k, x in enumerate(M.ROLLERS_X):
        wheels.append((named(sc, "DECK ROLLER", k), np.array((x, 0.0, M.ROLLER_Z + M.ROLLER_R)) * MM, False))
    item, notes = paths.draw_cable(sc, a, wheels, None, name="Carried", joint=speed_from, look="POWER",
                                   diameter=M.CABLE_D * MM)
    an = sc.fresing.animations.add()
    an.name, an.tail, an.fps = "Carry", 0.0, "25"
    b = an.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", "Travel", 0.0, 2.0, "LINEAR"
    b.use_from, b.to_dist = True, TRAVEL
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    return paths.find(sc, "Carried"), notes


def roller_joints(sc):
    it = paths.find(sc, "Carried")
    return [joints.find(sc, c.joint) for c in it.contacts if c.kind in paths.TURNING]


def values_at(sc, frame):
    sc.frame_set(frame)
    update()
    return [joints.get_value(j) for j in roller_joints(sc)]


def test_rollers_turn_under_a_carried_cable(tmp_path):
    """The carriage drags the cable 3 m over the deck rollers: each turns 3 m / its radius, the way paying out turns
    it (before 0768: 0 – the cable's own speed is 0)."""
    sc = load(tmp_path)
    it, _notes = carried(sc)
    assert [c.kind for c in it.contacts] == ["ROLLER", "ROLLER"]
    r = animation.bake(sc, sc.fresing.animations[0])
    assert not r.get("warnings")
    assert values_at(sc, sc.frame_start) == pytest.approx([0.0, 0.0], abs=1e-6)
    want = TRAVEL / (M.ROLLER_R * MM)
    assert values_at(sc, sc.frame_end) == pytest.approx([want, want], rel=2e-3)
    mid = values_at(sc, (sc.frame_start + sc.frame_end) // 2)
    assert mid == pytest.approx([want / 2, want / 2], rel=2e-2)
    # Clear keys: the coupling to the cable's speed is back, the rollers at rest
    animation.clear_keys(sc)
    update()
    for j in roller_joints(sc):
        assert j.follows == it.joint and paths_rollers.WAS not in j.motion


def test_speed_from_the_carriage_is_counted_once(tmp_path):
    """Speed from = the carriage's slide joint: the cable pays nothing out (its travel already carries the cable), and
    the rollers turn by the drag alone – once, not twice."""
    sc = load(tmp_path)
    it, _notes = carried(sc, speed_from="Travel")
    assert paths.carried(sc, it)
    top, k, c, _sign = paths.pay_map(sc, it)
    assert top is not None and top.name == "Travel" and (k, c) == (0.0, 0.0)
    animation.bake(sc, sc.fresing.animations[0])
    want = TRAVEL / (M.ROLLER_R * MM)
    assert values_at(sc, sc.frame_end) == pytest.approx([want, want], rel=2e-3)
    from fresing_render.blender import cable_looks
    assert it.part[cable_looks.PAY] == pytest.approx(cable_looks.PAY_BIAS)       # nothing paid out at the end


def test_slides_maths():
    """``slides`` without Blender: a roller the cable is dragged over turns by the drag; a sheave turning on its
    carrier under a cable that stands turns back by the carrier's turn; a cable that runs round a sheave as it pays
    out gives no slide."""
    F = 5
    # a straight cable from (0,0,0) to (x_f, 0, 0), x_f growing 0.1 a frame; a roller under it at x = 0.5
    pts = np.zeros((F, 2, 3))
    pts[:, 1, 0] = 1.0 + 0.1 * np.arange(F)
    s = np.stack([np.zeros(F), pts[:, 1, 0]], axis=1)
    ok = np.ones(F, bool)
    c = np.array([[0.5, 0.0, -0.1]])
    a = np.array([[0.0, 1.0, 0.0]])
    e = np.array([[1.0, 0.0, 0.0]])
    ds, turn = paths_rollers.slides(pts, s, ok, [c], [a], [e], [None])
    assert ds[:, 0] == pytest.approx(0.0) and turn[:, 0] == pytest.approx(0.0)      # held at the start: no slide
    fb = paths_rollers.anchors(pts, ok, [c])
    assert fb.tolist() == [True]                                                    # the far end moves: held there
    ds, turn = paths_rollers.slides(pts, s, ok, [c], [a], [e], [None], fb)
    assert ds[:, 0] == pytest.approx(-0.1 * np.arange(F))
    # a sheave whose carrier turns about its axis (z) under a cable that stands: the turn of its reference
    ang = 0.2 * np.arange(F)
    refs = np.stack([np.cos(ang), np.sin(ang), np.zeros(F)], axis=1)
    pts2 = np.zeros((F, 3, 3))
    pts2[:, :, 0] = [-1.0, 0.0, 1.0]
    pts2[:, :, 1] = 1.0                                                            # passes 1 m beside the centre
    s2 = np.tile([0.0, 1.0, 2.0], (F, 1))
    ds, turn = paths_rollers.slides(pts2, s2, ok, [np.zeros((1, 3))], [np.array([[0.0, 0.0, 1.0]])], [refs], [1])
    assert ds[:, 0] == pytest.approx(0.0)
    assert np.abs(turn[:, 0]) == pytest.approx(ang)
    # which wheels the cable is dragged over: an end that moves, and not along with the wheel
    near, far = paths_rollers.end_moves(pts, ok, [c, np.stack([pts[:, 1, 0], np.zeros(F), np.full(F, -0.1)], 1)])
    assert near.tolist() == [False, False] and far.tolist() == [True, False]       # the second rides on that end
    near, far = paths_rollers.end_moves(pts2, ok, [np.zeros((1, 3))])
    assert not near.any() and not far.any()                                        # the ends stand


def _sailing(tmp_path, joint: str, carried_rule: bool, monkeypatch) -> list:
    """The moving model (a trolley travels aft 10.5 m with the cable's start in its clamp, the ship sails at 3 kn, the
    cable hangs into the sea from the horn): the layback at 1, 2, 4 and 9 s with ``joint`` as the cable's speed."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_moving.step"),
                                       quality="draft") == {"FINISHED"}
    update()
    orig = paths.add_cable
    monkeypatch.setattr(paths, "add_cable", lambda s, name, j="": orig(s, name, joint if name == paths.MOVING_CABLE
                                                                         else j))
    if not carried_rule:
        monkeypatch.setattr(paths, "carried", lambda s, item: False)
    paths.set_up_moving_model(sc, with_let_go=False)
    from fresing_render.blender import paths_sea
    animation.bake(sc, sc.fresing.animations[0])
    out = []
    for f in (26, 51, 101, 226):
        sc.frame_set(f)
        update()
        out.append(paths_sea.numbers(sc, paths.find(sc, paths.MOVING_CABLE))["layback"])
    monkeypatch.undo()
    return out


def test_speed_from_a_slide_joint_on_a_sailing_ship(tmp_path, monkeypatch):
    """The cable's speed from the trolley's slide joint "Travel" while the ship sails: the travel carries the cable
    once – the layback is the same as with the cable's own speed joint standing (before 0768 it was counted again as
    payout: the layback fell from 20 m to 0 in 4 s)."""
    own = _sailing(tmp_path / "own", "", True, monkeypatch)
    travel = _sailing(tmp_path / "travel", "Travel", True, monkeypatch)
    assert travel == pytest.approx(own, abs=1e-3)
    assert min(own[:3]) > 5.0
    twice = _sailing(tmp_path / "twice", "Travel", False, monkeypatch)          # the old rule, for the report
    assert twice[2] < 0.5


def test_a_cable_change_after_build_keeps_the_built_rollers(tmp_path):
    """The rollers' keys from Build stay when a setting of the cable changes afterwards (before: the change coupled
    them again and took the built animation off)."""
    assert paths._ROLLER_WAS == paths_rollers.WAS and paths._ROLLER_STILL == paths_rollers.STILL
    sc = load(tmp_path)
    carried(sc)
    animation.bake(sc, sc.fresing.animations[0])
    assert sc.fresing.anim_baked
    paths.find(sc, "Carried").mbr = 0.9
    update()
    assert sc.fresing.anim_baked
    want = TRAVEL / (M.ROLLER_R * MM)
    assert values_at(sc, sc.frame_end) == pytest.approx([want, want], rel=2e-3)
