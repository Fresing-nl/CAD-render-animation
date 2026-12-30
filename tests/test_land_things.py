"""Public contract for the land families, 1028b."""

import itertools
import json

import bpy  # noqa: F401 (mathutils)
import numpy as np
import pytest

from fresing_render.core import garden_things as G

LAND = """trough feeder salt_lick electric_fence field_gate stile round_bale square_bale wrapped_bale silage_heap
silage_clamp water_tank irrigation_reel irrigation_pipe beehive scarecrow hay_rack log_pile hunting_stand
wayside_sign wayside_bench picnic_table play_swing play_slide climbing_frame seesaw sand_pit spring_horse
goal small_goal basket tennis_net volleyball_net floodlight dugout small_stand allotment_shed
allotment_greenhouse compost headstone chapel_bench hand_pump""".split()


@pytest.mark.parametrize("name", LAND)
def test_land(name):
    t = G.things()[name]
    assert t.draw.__module__.split(".")[-2] == "land_things"
    shapes = set()
    for values in itertools.product(*t.choices.values(), range(t.forms)):
        a = G.ask(name, number=values[-1], **dict(zip(t.choices, values)))
        assert a == G.again(a) == json.loads(json.dumps(a))
        assert G.shape_key(a) == G.shape_key(G.again(a, wear=0.9, number=values[-1] + t.forms))
        info = G.info(a)
        assert info.on in ("soil", "grass", "any", "hard")
        lo, hi = np.array(info.box)
        for level, limit in zip(G.LEVELS, G.LIMITS[t.group]):
            mesh = G.draw(a, level)
            v, tri = mesh["V"], mesh["T"]
            assert 0 < len(tri) <= limit, (a, level, len(tri))
            assert 0 <= tri.min() and tri.max() < len(v)
            assert np.isfinite(v).all() and np.allclose(np.linalg.norm(mesh["N"], axis=1), 1, atol=0.001)
            assert len(mesh["mat"]) == len(tri) and mesh["mat"].max() < len(mesh["names"])
            for look in mesh["names"]:
                _, colour = G.base.split_look(look)
                if colour:
                    G.rgb(colour)
            assert -0.03 < v[:, 2].min() < 0.04 and hi[2] - 0.25 < v[:, 2].max() < hi[2] + 0.05, (a, level, v.min(0), v.max(0))
            if level == "near":
                shapes.add((len(v), hash(v.tobytes())))
                bounds = np.array([p for ring in [info.outline, *info.free] for p in ring])
                assert (v[:, :2].min(0) >= bounds.min(0) - 0.055).all() and (v[:, :2].max(0) <= bounds.max(0) + 0.055).all(), (
                    a,
                    v.min(0),
                    v.max(0),
                )
    assert len(shapes) >= (6 if name == "field_gate" else 3)
