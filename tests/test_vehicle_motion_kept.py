"""Task 0967: Shuffle and Remove keep the user's motion, even when it starts at the original place."""
import pytest
from test_vehicle_sets import queue, scene, shapes  # noqa: F401 - fixtures

from fresing_render.blender import lamps, vehicle_sets as T

SPLIT_FROM = "test_vehicle_sets"


def ordered(scene, sid):
    return sorted(T.members(scene, sid), key=lambda o: T.by(o)[1])


@pytest.mark.parametrize("on_glow", [False, True])
def test_shuffle_keeps_a_driver_at_its_start(scene, on_glow):  # noqa: F811
    sid, _, _ = queue(scene)
    roots = ordered(scene, sid)
    assert not T.hands_on(scene, roots)
    trailer = roots[1]
    driven = next(o for o in trailer.children if lamps.GLOW in o) if on_glow else trailer
    driven.driver_add("location", 1).driver.expression = "frame - 1"
    scene.frame_set(21)
    assert driven.location.y == 20
    scene.frame_set(1)
    assert driven.location.y == 0
    T.shuffle(scene, sid)
    scene.frame_set(21)
    assert trailer in T.members(scene, sid)
    assert driven.location.y == 20


def test_only_added_drivers_count_on_lamps(scene):  # noqa: F811
    from fresing_render.blender import lamps_bench, vehicle_loads
    root = lamps_bench.truck(scene)
    lamps.add(scene, root, "WORKING")
    own, _ = vehicle_loads.split(root)
    beacon = next(o for o in own if lamps.LIGHT in o and o.animation_data)
    assert any(lamps.BEAM in o for o in own)
    assert not vehicle_loads.carrying([root])
    beacon.driver_add("location", 1).driver.expression = "frame - 1"
    assert vehicle_loads.carrying([root]) == {root}
