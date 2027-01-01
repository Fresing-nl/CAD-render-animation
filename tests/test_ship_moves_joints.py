"""Every ship's moving parts have the same joints at every level (task 1027: cut from ``test_ship_moves.py``, which took 3 - 7 minutes)."""
import bpy                                                       # noqa: F401  (before the app's modules)
import numpy as np
import pytest

from fresing_render.blender import boats as BB
from fresing_render.core.boats import bake, ship_frame as F
from test_ship_moves import DOWN, ship
from test_ship_scene import app, scene  # noqa: F401

SPLIT_FROM = "test_ship_scene"
SHIPS = [(d, {}) for d in sorted(F._TYPES)] + [("car_carrier", DOWN), ("car_carrier", {"length": 110, **DOWN}), ("car_carrier", {"length": 268}), ("heavy_transport", {"length": 217})]


def moves(sp, level) -> dict:
    """{(piece, part): its joint} as the scene gets them."""
    return {(i, n): q for i, p in enumerate(F.FRAME.layout(sp).pieces()) for n, q in bake.piece(p, level, 1.0, BB._folder())["meta"]["moves"].items()}


@pytest.mark.parametrize("design,own", SHIPS, ids=[f"{d}-{i}" for i, (d, _o) in enumerate(SHIPS)])
def test_every_ship_has_the_same_joints_at_every_level(scene, design, own):  # noqa: F811
    sp = ship(design, **own)
    near = moves(sp, "near")
    for level in ("close", "light"):
        if level == "close" and design in ("car_carrier", "heavy_transport") and own:
            continue                                                   # (once at Close-up is enough for the two large ones)
        got = moves(sp, level)
        assert set(got) == set(near), level
        for k, q in got.items():
            a = near[k]
            assert (q["how"], q["on"], q["lo"], q["hi"], q["free"]) == (a["how"], a["on"], a["lo"], a["hi"], a["free"]), (level, k)
            assert np.allclose((*q["at"], *q["axis"]), (*a["at"], *a["axis"]), atol=1e-6), (level, k)
