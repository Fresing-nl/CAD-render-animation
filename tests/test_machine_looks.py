"""Task 0891b: the machines drawn after real ones – limits, sizes, what moves and what must follow (no Blender scene)."""
import functools

import bpy  # noqa: F401 – brings mathutils
import numpy as np
import pytest

from fresing_render.core.vehicles import looks, machine_kit as K

FORK = "forklift_diesel"
LIMITS = {"close": 200000, "near": 60000, "light": 6000}


@functools.lru_cache(maxsize=8)
def made(level, lift=0.0, tilt=0.0, only=None):
    return K.machine(FORK, level, lift=lift, tilt=tilt, **({"only": only} if only else {}))


def mast(lift=0.0, tilt=0.0):
    """Only the mast and what hangs on it: made in a second."""
    return made("near", lift, tilt, "mast+forks")


def points(m, *names, node=None):
    return np.concatenate([p.V for p in m.parts if p.name in names and (node is None or p.node == node)])


@pytest.mark.parametrize("level", LIMITS)
def test_limits_and_sizes(level):
    m = made(level)
    assert K.triangles(m.parts) <= LIMITS[level]
    V = np.concatenate([p.V for p in m.parts])
    assert np.isfinite(V).all()
    assert {p.mat for p in m.parts} <= set(looks.KEYS)                                       # one that is missing stops it only when it is put in a scene
    for p in m.parts:
        assert len(p.N) == len(p.V) and p.T.max() < len(p.V), p.name
        assert np.allclose(np.linalg.norm(p.N, axis=1), 1, atol=2e-3), p.name
    assert abs(V[:, 0].min() + 2.539) < .04 and abs(V[:, 0].max() - 1.712) < .02
    assert abs(V[:, 2].min()) < .02
    assert abs(max(points(m, q)[:, 2].max() for q in ("MAST RAIL", "INNER RAIL")) - 2.425) < .01                  # (the outer rails end lower: the lift lugs pass over them)


def test_what_moves_is_a_part_of_its_own():
    m = made("light")
    assert {"body", "mast", "mast_in", "forks", "tilt", "tilt_rod", "wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"} <= {p.node for p in m.parts}
    assert any(a.steered for a in m.axles) and any(a.driven for a in m.axles)


@pytest.mark.parametrize("lift", (0.5, 1.0))
def test_the_forks_go_up_and_everything_follows(lift):
    low, up = mast(), mast(lift)
    rise = points(up, "FORK")[:, 2].min() - points(low, "FORK")[:, 2].min()
    assert abs(rise - 3.10 * lift) < 1e-6
    assert abs(points(up, "INNER RAIL")[:, 2].max() - points(low, "INNER RAIL")[:, 2].max() - 1.55 * lift) < 1e-6
    # the rails still hold each other, the rods still sit in their cylinders
    assert points(up, "INNER RAIL")[:, 2].min() < points(up, "MAST RAIL")[:, 2].max() - .30
    assert points(up, "LIFT ROD")[:, 2].min() < points(up, "LIFT CYLINDER")[:, 2].max()
    assert points(up, "LIFT ROD")[:, 2].max() > points(up, "INNER RAIL")[:, 2].max() - .10


def test_the_chain_keeps_its_length_and_its_ends():
    """From the anchor on the outer mast over the wheel to the carriage: as long low as up, and it reaches both."""
    length = []
    for lift in (0, .5, 1.0):
        m = mast(lift)
        c = points(m, "CHAIN", node="mast_in")
        c = c[c[:, 1] > 0]
        top, front, back = c[:, 2].max(), c[c[:, 0] > .29], c[c[:, 0] < .26]
        length.append(2 * top - front[:, 2].min() - back[:, 2].min())
        assert abs(front[:, 2].min() - (.690 + 3.10 * lift)) < .05 and abs(back[:, 2].min() - 1.300) < .05
    assert np.ptp(length) < .035


@pytest.mark.parametrize("tilt", (-5.0, 8.0))
def test_the_tilt_cylinder_reaches_the_leaning_mast(tilt):
    m = mast(0.0, tilt)
    lug = [p for p in m.parts if p.name == "TILT LUG" and p.node == "mast" and p.V[:, 1].min() > 0][0].V
    rod = np.concatenate([p.V for p in m.parts if p.node == "tilt_rod" and p.V[:, 1].min() > 0])
    d = np.linalg.norm(rod[:, None, [0, 2]] - lug[None][:, :, [0, 2]], axis=2).min()
    assert d < .02
    assert points(m, "FORK")[:, 2].min() > -.15


def test_the_look_lies_near_the_real_one():
    """The numbers of tools/machine_measure.py that the owner's page shows: outlines within 20 mm on average, slopes within 2 degrees."""
    import os
    import sys
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools"))
    import machine_measure as M
    d = M.forklift()
    for what, _r, _o, off, unit in d["glass"]:
        limit = 2 if unit == "°" else 20 if "average" in what else 30
        assert abs(off) <= limit, (what, off)
    for what, _r, _o, off, _u in d["sizes"]:
        assert abs(off) <= (55 if "raised" in what else 10), (what, off)
    deep = {w: v for w, _want, v in d["steps"]}                       # what makes it real is depth (0885): glass behind its frame, lamps flush, dark behind gaps
    assert 0 < deep["Door pane behind the door's frame"] <= 20
    assert abs(next(v for w, v in deep.items() if w.startswith("Tail lamp"))) <= 7
    assert deep["Radiator behind the fins"] >= 50 and deep["Vents in the side cover, deep"] >= 15
