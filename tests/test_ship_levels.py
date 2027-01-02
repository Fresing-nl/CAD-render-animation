"""Task 0969: fifty random ships, keys on every joint and a keyed thing hung on each part: through all levels and back nothing is gone and nothing has moved."""
import random

import bpy
import numpy as np
import pytest
from mathutils import Matrix

from fresing_render.blender import boats as BB
from fresing_render.core import boats as B
from fresing_render.core.boats import bake, ship_frame as F
from test_ship_moves import DOWN, FRAMES, _places
from test_ship_scene import app, parts, scene  # noqa: F401

SPLIT_FROM = "test_ship_moves"


def _hold(root, rnd):
    """Keys on every joint of her and a thing with keys of its own hung on each. -> {name: object}"""
    turn = {}
    for p in F.FRAME.layout(BB.spec(root)).pieces():
        turn.update(bake.piece(p, root[BB.LEVEL], 1.0, BB._folder())["meta"]["moves"])
    hung = {}
    for name, ob in parts(root).items():
        if name.startswith("many "):
            continue
        if name != "body" and name.rstrip("_0123456789") in {n.rstrip("_0123456789") for n in turn}:
            for f in (1, 20):
                ob.rotation_euler = [rnd.uniform(-.6, .6) for _ in range(3)]
                ob.keyframe_insert("rotation_euler", frame=f)
        c = bpy.data.objects.new(f"on {name}", None)
        bpy.context.scene.collection.objects.link(c)
        c.parent = ob
        c.matrix_parent_inverse = Matrix.Translation([rnd.uniform(-2, 2) for _ in range(3)])
        for f in (1, 20):
            c.location = [rnd.uniform(-5, 5) for _ in range(3)]
            c.keyframe_insert("location", frame=f)
        hung[name] = c
    return hung


def _through_all_levels(scene, sp, seed, start):  # noqa: F811
    rnd = random.Random(seed)
    root = BB.add(scene, sp, at=(rnd.uniform(-90, 90), 8, 0), heading=rnd.uniform(-3, 3), level=start, lights=False)
    hung = _hold(root, rnd)
    mine = {n: o for n, o in parts(root).items() if o.animation_data}
    was = _places(scene, {**{f"part {n}": o for n, o in mine.items()}, **hung})
    keyed = {n: o.animation_data.action for n, o in mine.items()}
    order = [q for q in BB.LEVELS if q not in (start, "close")]
    rnd.shuffle(order)
    for level in (*order, start):
        scene.frame_set(rnd.choice(FRAMES))
        BB.set_level(scene, root, level, lights=False)
        now = parts(root)
        for n, o in mine.items():
            assert now.get(n) == o and o.animation_data.action == keyed[n], (seed, level, n)
            assert hung[n].parent == o, (seed, level, n)
        got = _places(scene, {**{f"part {n}": o for n, o in mine.items()}, **hung})
        for k, M in was.items():
            assert np.abs(got[k] - M).max() < 1e-3, (seed, level, k, float(np.abs(got[k] - M).max()))
    return root


@pytest.mark.parametrize("ten", (1, 4))
def test_fifty_random_ships_through_all_levels_lose_nothing(scene, ten):  # noqa: F811
    check_ten(ten)


def check_ten(ten):
    types = sorted(F._TYPES)
    for seed in range(10 * ten, 10 * ten + 10):
        d = types[seed % len(types)]
        own = {}
        if d == "car_carrier":
            own = {k: random.Random(seed).choice(("up", "down")) for k in DOWN}
        sp = B.random_spec(seed, {"design": (d,), **{k: (v,) for k, v in own.items()}})
        bpy.ops.wm.read_factory_settings(use_empty=True)
        _through_all_levels(bpy.context.scene, sp, seed, ("near", "light")[seed % 3 == 0])
