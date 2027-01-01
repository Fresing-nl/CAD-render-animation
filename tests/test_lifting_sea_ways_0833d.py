"""Task 0833d: the calculation behind the path's clearance at sea – obstacles that move against the crane (by hand), and the
way of every vessel read without setting a frame, against the places Blender draws."""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import lifting, lifting_zones as Z


def cube(lo, hi):
    v = np.array([(x, y, z) for z in (lo[2], hi[2]) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])], float)
    t = np.array([(0, 2, 3), (0, 3, 1), (4, 5, 7), (4, 7, 6), (0, 1, 5), (0, 5, 4), (2, 6, 7), (2, 7, 3), (0, 4, 6),
                  (0, 6, 2), (1, 3, 7), (1, 7, 5)])
    return v, t


def shift(x):
    M = np.eye(4)
    M[0, 3] = x
    return M


def lift(swing, quay_x=4.2):
    """A 1 m block; a wall on her own deck 4.4 m from it; a quay ``quay_x`` m from it that the ship moves against."""
    b = Z.body("LOAD", "load", None, *cube((0, 0, 0), (1, 1, 1)))
    ob = Z.Triangles([("DECK HOUSE", *cube((5.4, 0, 0), (6.4, 1, 1))), ("QUAY", *cube((1 + quay_x, 0, 0), (2 + quay_x, 1, 1)))])
    still = Z.Clearances([b], ob, lambda _j, _v: np.eye(4), {}, ["structure", "structure"])
    return still, still.moving([None, "quay"], {"quay": lambda: shift(swing["x"])})


def test_the_distance_to_the_quay_by_hand():
    """The ship surges x towards the quay: gap = 4.2 - x (no source needed: a sum); what rides on her deck stays at 4.4 m.
    Needed 3.05 m, amber below 3.05 / 0.75 = 4.07 m."""
    swing = {"x": 0.0}
    still, sea = lift(swing)
    assert -still.row({}).measure == pytest.approx(4.2, abs=1e-6)
    for x, status in ((0.0, lifting.OK), (0.1, lifting.OK), (0.2, lifting.AMBER), (1.1, lifting.AMBER), (1.2, lifting.RED)):
        swing["x"] = x
        r = sea.row({})
        assert r.status == status and "QUAY" in r.words, (x, r.words)
        assert -r.measure == pytest.approx(4.2 - x, abs=1e-6)
    # she surges 2 m away: the deck house on her own deck is the nearest again, at its own 4.4 m
    swing["x"] = -2.0
    r = sea.row({})
    assert -r.measure == pytest.approx(4.4, abs=1e-6) and "DECK HOUSE" in r.words
    # only what does not ride along
    only = still.moving([None, "quay"], {"quay": lambda: shift(1.5)}, keep=[1])
    assert -only.row({}).measure == pytest.approx(2.7, abs=1e-6)


def test_kinds_are_named_once():
    swing = {"x": 0.0}
    _s, sea = lift(swing, quay_x=60.0)
    swing["x"] = -30.0
    far = Z.Clearances([sea.bodies[0]], Z.Triangles([("A", *cube((60, 0, 0), (61, 1, 1))),
                                                     ("B", *cube((70, 0, 0), (71, 1, 1)))]),
                       lambda _j, _v: np.eye(4), {}, ["structure"] * 2, groups=[None, "q"], against={"q": lambda: np.eye(4)})
    r = far.row({})
    assert r.status == lifting.OK and r.words.count("structures") <= 1 and r.limit.count("structures") <= 1


# ---- several vessels, each on her line ------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import sail_scenes as S  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    import fresing_render
    S.empty()
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.mark.parametrize("built", [False, True])
def test_every_vessel_goes_her_own_way(built):
    from fresing_render.blender import animation, lifting_sea as SEA, vessel_motion as VM
    sc, a, b, quay, on, off, _ua, _ub = S.fleet("NORTH_SEA", line=built)
    S.no_camera(sc)
    if built:
        animation.bake(sc, sc.fresing.animations[0])
    obs = {o.name: o for o in (a, b, quay, on, off)}
    ways = {n: SEA.Way(o) for n, o in obs.items()}
    assert ways[a.name].key == ways[on.name].key != ways[b.name].key           # the person stands on the first one
    assert not ways[quay.name].key and not ways[off.name].key
    assert ways[a.name].keyed == built
    far = 0.0
    for f in (1, 60, 133, 250):
        S.at(sc, f)
        for n, o in obs.items():
            got, want = np.array(ways[n].at(*SEA.now(sc))), np.array(VM.moved(o))
            far = max(far, float(np.abs(want - np.eye(4)).max()))
            # 1 mm where the thing stands (the matrices are about the world's origin)
            p = np.array([*o.matrix_world.translation, 1.0])
            assert np.linalg.norm((got - want) @ np.linalg.inv(want) @ p) < 1e-3, (n, f)
    assert far > (50.0 if built else 0.02) and math.isfinite(far)
