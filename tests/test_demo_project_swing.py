"""Task 0803a: the demo ship's deck crane with a load that swings – in the made demo project (``tests/demo_made.py``).

The ship moves with the sea, so the hook is read in a pass through the frames; the hoist wire is a cable on a drum: it
is worked out after the swing and must end on the swinging hook block. "None" gives the film the demo always had.
"""

import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

bpy = pytest.importorskip("bpy")
pytest.importorskip("OCP")

from demo_made import _keys, _scene, made  # noqa: E402,F401
from fresing_render.blender import animation, demo, joints, paths, swing, vessel_motion  # noqa: E402

TOP = 1.8                                     # m: from the hoist joint's start up to the head sheave


def film(sc, travel: float = 7.0):
    """A short film at the sea: the hook goes down, then the crane slews and stops."""
    animation.clear_keys(sc, forget=True)
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Swing", "25", 0.0
    for name, t, d, to in ((demo.CRANE_TRAVEL, 0.0, 1.5, travel), (demo.SLEW, 1.5, 3.0, math.radians(50.0)),
                           (demo.SLEW, 9.9, 0.1, math.radians(50.0))):
        j = joints.find(sc, name)
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", name, t, d
        if j.kind == "SLIDE":
            b.to_dist = to
        else:
            b.to_angle = to
    return a


def look(sc, step: int = 5) -> dict:
    """At every ``step``-th frame: the hook block's place, the wire's end nearest it in the block's coordinates."""
    from fresing_render.blender import build
    hook = next(o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == "HOOK BLOCK")
    it = paths.find(sc, demo.CRANE_WIRE)
    M, end = [], []
    for f in range(1, sc.frame_end + 1, step):
        sc.frame_set(f)
        W = np.array(hook.matrix_world, dtype=float)
        P = paths.shape_now(sc, it)
        q = min((P[0], P[-1]), key=lambda x: np.linalg.norm(x - W[:3, :3] @ np.mean(hook.bound_box, axis=0) - W[:3, 3]))
        M.append(W)
        end.append(np.linalg.solve(W, np.r_[q, 1.0])[:3])
    return {"hook": np.array(M), "end": np.array(end)}


@pytest.fixture(scope="module")
def built(made):
    """The film without and with the swing: the keys, the places and what the bake said."""
    sc = _scene()
    assert vessel_motion.effective(sc)
    a, got = film(sc), {}
    hook = joints.find(sc, demo.HOOK)
    hook.swing_top = TOP
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(swing, "bake", lambda scene, frames: [])           # the Build as it was before this task
        animation.bake(sc, a)
        got["before"] = {"keys": _keys(sc), **look(sc)}
    for style in ("NONE", "LIVELY"):
        joints.find(sc, demo.HOOK).swing = style
        out = animation.bake(sc, a)
        got[style] = {"keys": _keys(sc), "said": out["warnings"], "last": list(swing.LAST), **look(sc)}
    yield sc, a, got
    animation.clear_keys(sc, forget=True)
    joints.find(sc, demo.HOOK).swing = "NONE"


def test_none_is_the_film_of_before_to_the_last_bit(built):
    _sc, _a, got = built
    a, b = got["before"], got["NONE"]
    assert set(a["keys"]) == set(b["keys"]) and all(np.array_equal(a["keys"][k], b["keys"][k]) for k in a["keys"])
    assert np.array_equal(a["hook"], b["hook"]) and np.array_equal(a["end"], b["end"])


def test_the_wire_ends_on_the_swinging_hook_block(built):
    sc, _a, got = built
    r = got["LIVELY"]["last"][0]
    top = math.degrees(r["angle"].max())
    still, swung = got["NONE"], got["LIVELY"]
    moved = np.linalg.norm(swung["hook"][:, :3, 3] - still["hook"][:, :3, 3], axis=1).max()
    off = np.linalg.norm(swung["end"] - still["end"][0], axis=1).max()
    print(f"largest angle {top:.2f} deg, the hook up to {moved:.3f} m aside, the wire's end off by {off * 1000:.3f} mm")
    assert r["read"] and 1.0 < top <= 8.0 and moved > 0.05
    assert off < 0.001


def test_the_sea_is_not_the_ground(built):
    """Nothing stands under the hook but water: the load is guided nowhere."""
    sc, _a, got = built
    sw = got["LIVELY"]["last"][0]
    assert not sw["touch"] and not sw["hold"].any()


def test_the_ship_moves_differently_after_build(built):
    """The swing was worked out for the old motion: the animation asks for Build & play; the hook keeps its wire."""
    sc, _a, _got = built
    from fresing_render.blender import world
    assert sc.fresing.anim_baked and not sc.get(animation.STALE)
    st = vessel_motion.settings(sc)
    was = st.enabled
    try:
        st.enabled = not was
        world.apply(sc, sc.fresing)
        vessel_motion.follow(sc)
        assert sc.get(animation.STALE)
    finally:
        st.enabled = was
        world.apply(sc, sc.fresing)
