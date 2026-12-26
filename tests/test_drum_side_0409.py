"""Task 0409: the drum side of the cable-lay line in the app – the wire on the test drum (tests/data/test_spool.step)
eases off the drum and onto its sheave without a kink at the fleet angle, and the drum's layers ride over the turns
below them. The pure maths: tests/test_drum_side_0409_independent.py and tests/test_spool_core.py."""

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import fresing_render  # noqa: E402
from fresing_render.blender import joints, paths, spool  # noqa: E402
from fresing_render.core import spool as S  # noqa: E402

MODEL = os.path.join(HERE, "data", "test_spool.step")


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("drum_side"))
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="normal") == {"FINISHED"}
    spool.set_up_test_model(sc)
    yield sc
    fresing_render.unregister()


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def pay(sc, cable, metres):
    joints.set_value(joints.find(sc, paths.find(sc, cable).joint), metres, use_limits=False)
    update()
    paths.refresh(sc)
    update()


def _turns(line):
    """The turn (degrees) at every inner point of a polyline."""
    d = np.diff(line, axis=0)
    d = d / np.linalg.norm(d, axis=1, keepdims=True)
    return np.degrees(np.arccos(np.clip((d[1:] * d[:-1]).sum(axis=1), -1.0, 1.0)))


def test_the_wire_leaves_the_drum_without_a_kink(made):
    """Where the free wire starts, it runs on along the wound rope's own direction (the ease), and it bends onto the
    straight to its first sheave a little at a time: no chord turns by more than the fleet angle there, and the first
    chord is within a few degrees of the wound rope (before 0409: the straight met it with the fleet angle at once)."""
    sc = made
    sp = spool.find(sc, "Drum")
    item = paths.find(sc, "Wire")
    path = spool.path_of(sc, sp)
    for p in (-20.0, 0.0, 7.5, 25.0):
        pay(sc, "Wire", p)
        line = np.asarray(paths.shape_now(sc, item), dtype=float)
        # the wound rope's way at the leave point, in the world
        L = float(sp.wound) - spool.payout(sc, sp)
        t = np.asarray(S.tangent(path, L), dtype=float) @ (spool._flip(sp) @ spool._rz(float(sp.phase)))[:3, :3].T
        t = np.array(joints.find(sc, sp.joint).motion.matrix_world.to_3x3()) @ t      # (the turned spool frame)
        first = line[1] - line[0]
        straight = line[1 + paths.EASE] - line[0]
        fleet = math.degrees(math.acos(np.clip(float(_unit(t) @ _unit(straight)), -1.0, 1.0)))
        start = math.degrees(math.acos(np.clip(float(_unit(t) @ _unit(first)), -1.0, 1.0)))
        assert start < max(0.35 * fleet, 0.2), (p, start, fleet)
        assert _turns(line[:paths.EASE + 3]).max() < max(0.6 * fleet, 0.3), (p, fleet)


def _unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


def test_the_full_drum_rides_over_its_crossings(made):
    """The drawn rope on the test drum: layer 2 and up ride over the turns below (up to a whole d higher than the
    valley radius), the first layer lies at r1; no turn sinks into another (the drawn polyline: ≥ 0.98 d apart)."""
    sc = made
    sp = spool.find(sc, "Drum")
    path = spool.path_of(sc, sp)
    pts, Ls = spool.polyline_of(sc, sp)
    d = spool.diameter(sc, sp)
    r = np.hypot(pts[:, 0], pts[:, 1])
    _phi, _a, _r, k = S.at(path, Ls)
    own = path.kind[S._index(path, Ls)[0]] != S.CLIMB
    # (every second drawn point lies a little outside the path: the chords keep the length; ≤ 0.5 mm here)
    assert np.allclose(r[(k == 0) & own], path.spool.r1, atol=5e-4)
    for layer in range(1, path.layer_count):
        m = (k == layer) & own
        valley = float(S.layer_radius(path, layer))
        assert r[m].min() >= valley - 1e-4 and r[m].max() <= valley + layer * d * (1 - S.COS30) + 5e-4
        assert r[m].max() - r[m].min() > 0.25 * d * (1 - S.COS30), layer         # it does ride
    L, gap = S.turn_gaps(path, 0.0, min(path.total, 80.0), step=d / 3.0)
    assert gap.min() >= 0.98 * d, gap.min() / d


def test_a_drum_drawn_before_rides_only_once_set_up_again(made):
    """A project from before task 0409 (its spool has no ``fr_spool_ride``): its drum keeps every layer on one radius –
    the tables, rope and layers it was drawn with stay as they are (no rebuild by itself, the draw key unchanged) – and
    rides once it is set up again (a setting changed)."""
    sc = made
    sp = spool.find(sc, "Drum")
    assert spool.rides(sp)
    key = spool._key(sc, sp)
    del sp[spool.RIDE]
    sp = spool.find(sc, "Drum")
    assert not spool.rides(sp) and spool._key(sc, sp) == key          # (after_draw sees no change: no rebuild)
    path = spool.path_of(sc, sp)
    assert path.c is None and np.allclose(path.r0[path.kind == S.HELIX],
                                          S.layer_radius(path, path.layer[path.kind == S.HELIX]))
    spool.changed(sc, sp)
    sp = spool.find(sc, "Drum")
    assert spool.rides(sp) and spool.path_of(sc, sp).c is not None
