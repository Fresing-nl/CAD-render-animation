"""Task 1000a: a take-apart never goes through steel. Seventeen assemblies – with and without joints, cylinders,
mechanisms, stacks and copies – taken apart as a film, every frame checked by ``steel.py`` (manifold solids of the parts
as Blender plays them; nothing of the app's own checks). Before the task five of them showed parts inside each other.
Models: ``take_apart_models.py``; the rest of the task: ``test_take_apart_1000a_b.py``."""

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import steel  # noqa: E402
import take_apart_models as T  # noqa: E402
from take_apart_set import addon, load, movie, view  # noqa: E402,F401

FRAMES = 51


@pytest.mark.parametrize("name", sorted(T.MODELS))
def test_no_pair_overlaps_that_did_not_when_closed(name):
    sc, target = T.MODELS[name](load)
    v = view(sc, target)
    res = movie(sc, v, 100.0, 0.0)
    got = steel.film(sc, 1, FRAMES, FRAMES, under=target)
    assert got["parts"] >= 8 and got["tests"] > 0
    moved = sum(1 for o in steel.parts(sc, target) if _moves(sc, o))
    assert moved >= got["parts"] // 3, "hardly anything came apart: the check proves nothing"
    assert got["new"] == 0 and got["more"] == 0, {k[:2]: x[:2] for k, x in got["pairs"].items()}
    assert not [w for w in res["warnings"] if "through" in w], res["warnings"]


def _moves(sc, o) -> bool:
    sc.frame_set(1)
    a = np.array(o.matrix_world)
    sc.frame_set(FRAMES)
    return float(np.abs(np.array(o.matrix_world) - a).max()) > 1e-4


def test_the_counter_sees_the_old_fault():
    """The check itself: a piston moved sideways into its tube is counted, the closed cylinder is not."""
    sc, target = T.lift(load)
    obs = [T.ob(sc, "LIFT.CYL.PISTON"), T.ob(sc, "LIFT.CYL.TUBE")]
    c = steel.Count(sc, obs)
    c.close(c.places())
    assert c.at(c.places()) == []
    obs[0].location.y += 0.03
    bpy.context.view_layer.update()
    assert len(c.at(c.places())) == 1
