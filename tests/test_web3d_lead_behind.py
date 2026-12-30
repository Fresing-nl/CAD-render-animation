"""Task 0866a: a follower that hangs behind another page joint goes along on the page too – at any depth.

A car's tie rod follows the wheel's travel (a height of its own) and rides on the steering, which rides on that same travel:
with Steer AND Left up moved it lay 9.5 mm beside the app, with one of them 0.04 mm. A truck's axle has more levels. And a
mechanism's link counts as the joint that drives it."""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import test_linkages as LK  # noqa: E402
import test_web3d_lifting as P  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, joints, lead_motions as LM, linkages, vehicle_rig as VR  # noqa: E402
from fresing_render.core import lead_motions as lm, web3d_lead as lead  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
MM = 0.2                                     # one slider alone: 0.04 mm (car), 0.1 mm (truck)


@pytest.fixture(scope="module", autouse=True)
def registered():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def load(name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, name), quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return bpy.context.scene


def worst(sc, m, obs, tops, moves) -> tuple:
    """(mm, part) the page is off the app at most with the sliders ``moves`` [(lead motion, %)]."""
    names = [x["name"] for x in m["st"]["lead"]["motions"]]
    for x in sc.fresing.lead_motions:
        x["position"] = 0.0
    for n in tops:
        joints.set_value(joints.find(sc, n), 0.0)
    for x, p in moves:
        LM.apply(sc, sc.fresing.lead_motions[x], float(p), refresh=True)
    LK.update()
    nodes = [P.node_of(m, o) for o in obs]
    got = lead.page_places(m["doc"], m["binary"], m["st"]["lead"], nodes, [(names.index(x), float(p)) for x, p in moves])
    out = []
    for o, k, M in zip(obs, nodes, got):
        pts = P.mesh_of(m, k)[1]
        out.append((float(np.linalg.norm(P.put(M, pts) - P.put(np.array(o.matrix_world), pts), axis=1).max()) * 1000.0,
                    o.get(build.PROP_NAME)))
    return max(out)


@pytest.mark.parametrize("model, body, moves", [
    ("test_car.step", "Body", {"Steer": ("steer", 0.5), "Left up": ("1L.travel", 0.05), "Right down": ("1R.travel", -0.04)}),
    ("test_truck.step", None, None)])
def test_steer_together_with_the_wheels_travel(tmp_path, model, body, moves):
    sc = load(model)
    if body is None:
        root = build.model_roots(sc)[0]
        rig = VR.pick_body(sc, [max((o for o in build.iter_parts(sc) if build.model_root_of(o) == root),
                                    key=lambda o: math.prod(o.dimensions))])
    else:
        rig = VR.pick_body(sc, [next(o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == body)])
    rig = VR.set_up(sc, rig.top, rig=rig)
    js = VR.joints_of(sc, rig)
    if moves is None:
        travel = sorted(k for k in js if k.endswith("travel") and not js[k].follows)
        assert len(travel) >= 2, sorted(js)
        moves = {"Steer": ("steer", 0.4), "Left up": (travel[0], 0.05), "Right down": (travel[1], -0.04)}
    for name, (key, to) in moves.items():
        LM.add(sc, name, [lm.Row(js[key].name, 0.0, to, easing="LINEAR")])
    m = P.export(sc, str(tmp_path), animation=False)
    obs = VR.parts_below(rig.top)
    tops = [j.name for j in js.values() if not j.follows]
    a, b, c = moves
    for go in ([(a, 100)], [(b, 100)], [(a, 50), (b, 50)], [(a, 100), (b, 100)], [(b, 100), (a, 100), (c, 70)],
               [(c, 100), (b, 30), (a, 80)]):
        off = worst(sc, m, obs, tops, go)
        assert off[0] <= MM, (go, off)


def test_a_follower_behind_a_joint_on_a_mechanism(tmp_path):
    """The scissor lift's platform goes up with its drive joint; on it a pin turns by a joint of its own, and the plate hung on
    the pin follows the drive joint: behind two page joints, the first of them through the mechanism."""
    sc = load("test_linkage_a.step")
    m = LK.scissor(sc)
    drive = linkages.input_joint(sc, m).name
    pin, plate = LK.ob(sc, "LIFT.PLATFORM.PIN"), LK.ob(sc, "LIFT.PLATFORM")
    x, z = LK.axis_xz(pin)
    at = Vector((x, pin.matrix_world.translation.y, z))
    joints.create(sc, "ROTATE", [pin], at, Vector((0, 1, 0)), name="Turn", base=LK.ob(sc, "LIFT.PLATFORM.ASM"))
    LK.update()
    joints.create(sc, "ROTATE", [plate], at + Vector((0.3, 0, 0)), Vector((0, 1, 0)), name="Tilt", base=pin)
    joints.set_follows(sc, joints.find(sc, "Tilt"), drive, ratio=0.5)
    LK.update()
    chains = {c[-1]: c for c in __import__("fresing_render.blender.web3d_lead", fromlist=["x"]).carriers_of(sc)}
    assert chains["Tilt"] == [drive, "Turn", "Tilt"]
    LM.add(sc, "Lift", [lm.Row(drive, 0.0, math.radians(40.0), easing="LINEAR")])
    LM.add(sc, "Turn", [lm.Row("Turn", 0.0, math.radians(35.0), easing="LINEAR")])
    page = P.export(sc, str(tmp_path), animation=False)
    obs = [o for o in build.iter_parts(sc) if str(o.get(build.PROP_NAME)).startswith("LIFT.")]
    for go in ([("Lift", 100)], [("Turn", 100)], [("Lift", 50), ("Turn", 50)], [("Turn", 100), ("Lift", 100)]):
        off = worst(sc, page, obs, [drive, "Turn"], go)
        assert off[0] <= MM, (go, off)


def test_one_that_follows_two_joints_behind_such_a_follower(tmp_path):
    """Task 0857b's second leader: a part on the tilting plate that turns with the drive joint AND with the pin's own joint."""
    sc = load("test_linkage_a.step")
    m = LK.scissor(sc)
    drive = linkages.input_joint(sc, m).name
    pin, plate = LK.ob(sc, "LIFT.PLATFORM.PIN"), LK.ob(sc, "LIFT.PLATFORM")
    flap = next(o for o in build.iter_parts(sc) if not str(o.get(build.PROP_NAME)).startswith("LIFT."))
    x, z = LK.axis_xz(pin)
    at = Vector((x, pin.matrix_world.translation.y, z))
    y = Vector((0, 1, 0))
    joints.create(sc, "ROTATE", [pin], at, y, name="Turn", base=LK.ob(sc, "LIFT.PLATFORM.ASM"))
    LK.update()
    joints.create(sc, "ROTATE", [plate], at + Vector((0.3, 0, 0)), y, name="Tilt", base=pin)
    LK.update()
    joints.create(sc, "ROTATE", [flap], at + Vector((0.5, 0, 0.1)), y, name="Flap", base=plate)
    joints.set_follows(sc, joints.find(sc, "Tilt"), drive, ratio=0.5)
    joints.set_follows(sc, joints.find(sc, "Flap"), drive, ratio=-0.8)
    joints.set_second(sc, joints.find(sc, "Flap"), "Turn", ratio=0.6)
    LK.update()
    LM.add(sc, "Lift", [lm.Row(drive, 0.0, math.radians(40.0), easing="LINEAR")])
    LM.add(sc, "Turn", [lm.Row("Turn", 0.0, math.radians(35.0), easing="LINEAR")])
    page = P.export(sc, str(tmp_path), animation=False)
    obs = [flap, plate, pin]
    for go in ([("Lift", 100)], [("Turn", 100)], [("Lift", 50), ("Turn", 50)], [("Turn", 100), ("Lift", 100)]):
        off = worst(sc, page, obs, [drive, "Turn"], go)
        assert off[0] <= MM, (go, off)


def test_what_has_to_be_freed():
    free = lead.to_free
    # a follower right on its top, and one beside it: they stay in the top's clip
    assert free([["A"], ["A", "b"], ["c"]], {"b": "A", "c": "A"}, {"b", "c"}, {"A", "S"}) == set()
    # A … S … b(A): freed; whatever follows A further out hangs behind a joint of its own too
    assert free([["A", "S", "b"]], {"b": "A"}, {"b"}, {"A", "S"}) == {"b"}
    assert free([["A", "S", "b", "s", "c"]], {"b": "A", "c": "A", "s": "S"}, {"b", "c", "s"}, {"A", "S"}) == {"b", "c", "s"}
    # two chains that want the opposite order of the same two
    got = free([["a", "s"], ["t", "b"]], {"a": "A", "b": "A", "s": "S", "t": "S"}, {"a", "b", "s", "t"}, {"A", "S"})
    assert got and not free([["a", "s"], ["t", "b"]], {k: v for k, v in {"a": "A", "b": "A", "s": "S", "t": "S"}.items()
                                                      if k not in got}, {"a", "b", "s", "t"} - got, {"A", "S"} | got)
    # what may not be freed stays, and the search ends
    assert free([["A", "S", "b"]], {"b": "A"}, set(), {"A", "S"}) == set()
