"""Task 0905e2: what an independent tester found wrong with the trains in the app; one test for each fault (they failed before)."""

from __future__ import annotations

SECS = 138      # until a run has recorded it (task 1022)

from dataclasses import replace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.blender import animation, joints, rail_drive as T, rails, vehicle_rig as VR  # noqa: E402
from fresing_render.core import rail_drive as R  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core.rail_net import Place  # noqa: E402
from test_rail_drive_own import fresh, registered  # noqa: E402,F401


def lines(*rows):
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    rails.put(sc, N.Net("NL", tuple(N.Track(f"t{i + 1}", r, use="side") for i, r in enumerate(rows))))
    return sc


def copied(sc, ob, dx, dy=0.0):
    """Shift+D of a vehicle with all that hangs on it."""
    new = {}
    for o in [ob, *ob.children_recursive]:
        c = o.copy()
        sc.collection.objects.link(c)
        new[o] = c
    for o, c in new.items():
        if o.parent in new:
            c.parent = new[o.parent]
            c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
    new[ob].location.x += dx
    new[ob].location.y += dy
    bpy.context.view_layer.update()
    return new[ob]


def goods(sc, wagons=2, m=200.0, track="t1", way=1, kind="GOODS"):
    return T.put(sc, T.ready_cars(kind, wagons), Place(track, m, way))


def send(sc, it, track, m, **kw):
    T.write(sc, it, replace(T.read(it), goals=(R.Goal(track, m, **kw),)))
    return T.add_step(sc, it)


def build_(sc):
    return animation.bake(sc, animation.active(sc))["warnings"]


@pytest.mark.parametrize("which", [0, 1])
def test_one_copied_vehicle_leaves_the_other_train_alone(which):
    sc = lines(((0, 0), (900, 0)))
    it = goods(sc)
    bpy.context.view_layer.update()
    had = [o.name for o in T.cars(sc, it)]
    c = copied(sc, T.cars(sc, it)[which], 400.0)
    new = T.take(sc, c)
    assert [o.name for o in T.cars(sc, new)] == [c.name] and T.read(new).at.m > 500.0
    assert T.mark(c)[0] != T.mark(T.cars(sc, it)[0])[0]
    T.remove(sc, new, vehicles_too=True)
    assert [o.name for o in T.cars(sc, T.items(sc)[0])] == had


def test_two_steps_of_an_own_model_stand_still_between():
    sc, root = fresh("test_car")
    it = T.take(sc, root, Place("t1", 100.0, 1))
    a, b = send(sc, it, "t1", 200.0, wait=6.0)
    b2 = a.blocks.add()
    b2.kind, b2.train, b2.start_rule = "TRAIN", it.name, "AFTER"
    T.retime(sc, a, b2)
    animation.resolve_times(a)
    warnings = build_(sc)
    assert not [w for w in warnings if "same time" in w], warnings
    ride, fps, xs = T.ride_of(sc, it), animation.fps_of(a), []
    for f in np.linspace((ride.seconds - 5.5) * fps, ride.seconds * fps - 1, 8).astype(int):
        sc.frame_set(int(f))
        xs.append(tuple(root.matrix_world.translation))
    assert np.ptp(np.array(xs), axis=0).max() < 0.005
    animation.clear_keys(sc)


def test_the_wheels_of_an_own_model_turn_without_a_set_up_first():
    sc, root = fresh("test_car")
    assert VR.of_top(sc, root) is None
    it = T.take(sc, root, Place("t1", 100.0, 1))
    assert T.NOTE[0] == "" and VR.is_made(VR.of_top(sc, root))
    a, _b = send(sc, it, "t1", 300.0)
    assert build_(sc) == []
    sc.frame_set(int(T.ride_of(sc, it).seconds * animation.fps_of(a)))
    rolls = [joints.get_value(j) for k, j in VR.joints_of(sc, VR.of_top(sc, root)).items() if k.endswith(".roll")]
    assert len(rolls) == 4 and min(abs(v) for v in rolls) > 100.0
    animation.clear_keys(sc)


def test_wheels_that_cannot_be_set_up_are_said(monkeypatch):
    sc, root = fresh("test_car")
    n = len(VR.rigs(sc))

    def no(*_a, **_k):
        raise RuntimeError("One wheel is on two axles")
    monkeypatch.setattr(VR, "set_up", no)
    T.take(sc, root, Place("t1", 100.0, 1))
    assert "do not turn: One wheel" in T.NOTE[0] and len(VR.rigs(sc)) == n


def test_names_stay_unique_and_are_never_empty():
    sc = lines(((0, 0), (900, 0)), ((0, 30), (900, 30)))
    a, b = goods(sc), goods(sc, track="t2", kind="LOCO")
    _an, step = send(sc, a, "t1", 400.0)
    other, first = b.name, a.name
    a.name = other
    assert a.name != other and step.train == a.name
    a.name = "  "
    assert a.name.strip() and step.train == a.name
    a.name = first
    assert step.train == first and len({t.name for t in T.items(sc)}) == 2
