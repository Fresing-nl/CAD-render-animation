"""Task 0931: 100 sets by chance, five shuffles each – what is the user's is where it was (half of them; the other half: _b: a job of its own size)."""
import random

import bpy
import pytest
from test_vehicle_keeps import HANDS, alive, cube, place, same, update
from test_vehicle_sets import curtain, queue, scene, shapes  # noqa: F401 - the set-up

from fresing_render.blender import vehicle_sets as T, vehicles as B
from fresing_render.core.vehicles import many as M

SPLIT_FROM = "test_vehicle_sets"


@pytest.mark.parametrize("part", (0, 1))
def test_a_hundred_sets_and_five_shuffles_keep_everything(scene, part):  # noqa: F811
    """100 sets of two or three in fives beside each other: things put on, moved, turned, switched – after five shuffles each is where it was."""
    rnd = random.Random(931 + part)
    how = [HANDS[k] for k in ("lamps", "one lamp", "aside", "2 degrees")]
    for _block in range(5):
        sids = [T.make(scene, M.ask(way="QUEUE", seed=rnd.randrange(1, 9999), number=rnd.choice((2, 3)), only=("trailer",),
                                    line=((-100.0, 20.0 * k), (0.0, 20.0 * k))))[0] for k in range(5)]
        mine, things = {}, {}
        for sid in sids:
            got = T.members(scene, sid)
            r = rnd.choice(got)
            if rnd.random() < .5:
                things[cube(scene, f"Load {sid}", r, (rnd.uniform(-8, 0), rnd.uniform(-1, 1), rnd.uniform(1, 3)), rnd.uniform(-3, 3)).name] = r.name
            else:
                rnd.choice(how)(r)
            mine[r.name] = r[B.TEXT]
        update()
        where = {n: bpy.data.objects[n].matrix_world.copy() for n in (*mine, *things)}
        for _k in range(5):
            for sid in sids:
                T.shuffle(scene, sid)
        update()
        for n, m in where.items():
            assert alive(n) and same(bpy.data.objects[n].matrix_world, m), n
        assert all(bpy.data.objects[n][B.TEXT] == t for n, t in mine.items())
        assert all(bpy.data.objects[n].parent.name == r for n, r in things.items())
        for sid in sids:
            T.remove_set(scene, sid)
        assert all(alive(n) and same(place(bpy.data.objects[n]), where[n]) for n in things) and not B.vehicles(scene)
        bpy.data.batch_remove([bpy.data.objects[n] for n in things])
