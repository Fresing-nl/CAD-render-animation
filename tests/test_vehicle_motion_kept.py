"""Task 0967: Shuffle and Remove keep the user's motion, even when it starts at the original place."""
import random

import pytest
from test_vehicle_keeps import cube, place, same
from test_vehicle_ready import truck
from test_vehicle_sets import queue, scene, shapes  # noqa: F401 - fixtures

from fresing_render.blender import lamps, parts, vehicle_sets as T, vehicles as B
from fresing_render.core.vehicles import many as M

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


@pytest.mark.parametrize("sideways", [.01, .001])
def test_shuffle_keeps_small_moves_across_a_far_queue(scene, sideways):  # noqa: F811
    a = M.ask(way="QUEUE", seed=2, number=3, only=("trailer",), line=((40000., 0.), (41000., 0.)))
    sid, _, _ = T.make(scene, a)
    first, second, third = ordered(scene, sid)
    first.location.y += sideways
    second.location.z += .001
    third.location.y += .04
    T.shuffle(scene, sid)
    after = ordered(scene, sid)
    assert [r.location.y for r in after] == pytest.approx([sideways, 0, .04])
    assert after[1].location.z == pytest.approx(.001)


@pytest.mark.parametrize("as_strip", [False, True])
def test_remove_keeps_the_origin_of_a_keyed_hold(scene, as_strip):  # noqa: F811
    mixer = B.add(scene, truck("mixer", "8x4"), parts=True)
    cargo = cube(scene, "Cargo")
    parts.hold_by(cargo, mixer, place(mixer).inverted())
    cargo.keyframe_insert("location", frame=1)
    cargo.location.x += 2
    cargo.keyframe_insert("location", frame=20)
    if as_strip:
        ad = cargo.animation_data
        ad.nla_tracks.new().strips.new("Load", 1, ad.action)
        ad.action = None
    mixer.location.x += 7

    def positions():
        for frame in (20, 1):
            scene.frame_set(frame)
            yield place(cargo).translation.x

    assert list(positions()) == pytest.approx([5, 3])
    B.remove(scene, mixer)
    assert place(cargo).translation.x == pytest.approx(3)
    assert list(positions()) == pytest.approx([5, 3])


@pytest.mark.parametrize("remove", [False, True])
def test_a_hundred_loads_at_five_frames(scene, remove):  # noqa: F811
    rng = random.Random(967 + remove)
    sid, _, _ = queue(scene, 6)
    trailers = ordered(scene, sid)[:-1]  # Leave one free to shuffle.
    loads = []
    for i in range(50):
        trailer = rng.choice(trailers)
        held = rng.choice((True, False))
        motion = rng.choice(("bare", "keys", "driver"))
        at = (rng.uniform(-7, 0), rng.uniform(-1, 1), rng.uniform(1, 3))
        cargo = cube(scene, f"Load {i} {motion}", None if held else trailer, at, rng.uniform(-3, 3))
        if held:
            parts.hold_by(cargo, trailer, trailer.matrix_world.inverted())
        if motion == "keys":
            cargo.keyframe_insert("location", frame=1)
            cargo.location.x += rng.uniform(-2, 2)
            cargo.keyframe_insert("location", frame=20)
        elif motion == "driver":
            cargo.driver_add("location", 1).driver.expression = f"{at[1]} + (frame - 1) / 10"
        loads.append(cargo)
    for trailer in trailers:
        trailer.location.x += rng.uniform(3, 8)
        trailer.rotation_euler.z += rng.uniform(-1, 1)

    def poses():
        for frame in (1, 5, 10, 15, 20):
            scene.frame_set(frame)
            yield frame, [o.matrix_world.copy() for o in loads]

    before = dict(poses())
    scene.frame_set(10)
    if remove:
        T.remove_set(scene, sid)
        assert not B.vehicles(scene)
    else:
        T.shuffle(scene, sid)
        assert all(t in T.members(scene, sid) for t in trailers)
    for frame, after in poses():
        for cargo, old, new in zip(loads, before[frame], after, strict=True):
            assert (old.translation - new.translation).length < .001, (cargo.name, frame)
            assert same(old, new), (cargo.name, frame)
