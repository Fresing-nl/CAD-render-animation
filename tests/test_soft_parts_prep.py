"""Prep P0648 (branch prep/0648-soft-parts, never merged): the soft-part reader and the deformer on the invented set.

* the reader (``core/soft_parts``) reads every shape of ``tools/make_test_soft.py`` – turned and moved, as an import
  gives it – back to the numbers it was made with;
* the node group "FR soft axial" (``blender/soft_parts``) draws exactly ``core/soft_parts.axial`` (point by point);
* the wire stays round, the closed end turns keep their size, a spring is never shorter than solid, hooks ride with
  their seat, a bellows' cuffs keep their size.
"""

import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import make_test_soft as maker  # noqa: E402
from fresing_render.core import soft_parts as S  # noqa: E402

MM = 0.001
TWO_PI = 2 * math.pi

# what the reader must give back (made -> read): absolute in mm / turns
READS = {
    "closed": dict(turns=0.05, dead=0.05, wire=0.05, od=0.1),
    "closed_ground": dict(turns=0.05, dead=0.05, wire=0.1, od=0.1),
    "open_ground": dict(turns=0.05, wire=0.1, od=0.1),
    "open": dict(turns=0.05, wire=0.05, od=0.1),
    "left_hand": dict(turns=0.05, dead=0.05, wire=0.05, od=0.1),
    "squeezed": dict(turns=0.05, dead=0.05, wire=0.05, od=0.1),
    "extension": dict(wire=0.1, od=0.5),           # 12-sided wire, loops beside the body: 1.5 % (open point)
    "rect_wire": dict(od=0.2),
}


def _read(name):
    v, f, n, facts, M = maker.placed(name)
    if facts["kind"] == "bellows":
        return v, f, facts, M, S.bellows(v, f)
    return v, f, facts, M, S.spring(v, f)


@pytest.mark.parametrize("name", sorted(READS))
def test_reader_reads_the_spring_back(name):
    v, f, facts, M, r = _read(name)
    assert r["kind"] == facts["kind"]
    tilt = math.degrees(math.acos(min(1.0, abs(float(np.dot(r["axis"], M[:3, 2]))))))
    assert tilt < 0.2, f"axis {tilt:.3f}° off"
    for k, tol in READS[name].items():
        made = facts[k] * (1 if k in ("turns", "dead") else 1 / MM)
        read = r[k] * (1 if k in ("turns", "dead") else 1 / MM)
        assert abs(made - read) <= tol, f"{k}: made {made:.4f}, read {read:.4f}"
    if name == "left_hand":
        assert r["hand"] == "left"
    if name in ("closed_ground", "open_ground"):
        assert "ground" in r["ends"]
    if name == "extension":
        assert r["ends"] == "hooks" and abs(r["turns"] - facts["turns"]) < 0.3


@pytest.mark.parametrize("name", ["bellows_v", "bellows_round"])
def test_reader_reads_the_bellows_back(name):
    v, f, facts, M, r = _read(name)
    assert r["kind"] == "bellows"
    assert r["folds"] == facts["folds"]
    for k, made in (("od", facts["od"]), ("id", facts["id"]), ("free", facts["length"])):
        assert abs(r[k] - made) < 0.2 * MM, k


def test_classify_tells_the_kinds_apart():
    want = {"closed": "spring", "extension": "spring", "rect_wire": "spring", "bellows_v": "bellows",
            "bellows_round": "bellows", "buffer": "block"}
    for name, kind in want.items():
        v, f, n, facts, M = maker.placed(name)
        assert S.classify(v, f) == kind, name


def test_numpy_map_keeps_the_wire_round_and_stops_at_solid():
    v, f, facts, M, r = _read("closed")
    for L in (0.070, 0.055, r["solid"] + 0.001):
        w = S.axial(v, r, L)
        # the wire's centre at each point = the point minus its offset from the centre line: same offset before/after
        u = np.asarray(r["axis"])
        h0 = (v - r["origin"]) @ u
        h1 = (w - r["origin"]) @ u
        # every point moves only along the axis, and by the same amount as its neighbours on the same wire section
        moved = h1 - h0
        side = (w - v) - np.outer(moved, u)
        assert np.abs(side).max() < 1e-9
    lo = S.axial(v, r, 0.0)
    hh = (lo - r["origin"]) @ np.asarray(r["axis"])
    assert hh.max() - hh.min() >= r["solid"] - 0.05 * MM, "shorter than solid"


def test_hooks_ride_with_their_seat():
    v, f, facts, M, r = _read("extension")
    u = np.asarray(r["axis"])
    L = r["free"] + 0.020
    w = S.axial(v, r, L)
    h = (v - r["origin"]) @ u
    top = h > r["body1"] + 1e-6
    bot = h < r["body0"] - 1e-6
    assert top.any() and bot.any()
    d_top = (w[top] - v[top]) @ u
    d_bot = (w[bot] - v[bot]) @ u
    assert np.ptp(d_top) < 1e-9 and abs(d_top.mean() - 0.020) < 1e-9
    assert np.abs(d_bot).max() < 1e-9


# ---------------------------------------------------------------------------------------------------- in Blender

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402
from fresing_render.blender import soft_parts as B  # noqa: E402


def _scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def _setup(name, W=None):
    """The part (its mesh as the import gives it, the object placed by ``W``) between two empties."""
    scene = _scene()
    v, f, facts, M, r = _read(name)
    ob = B.mesh_object(name, v, f)
    W = Matrix.Identity(4) if W is None else W
    ob.matrix_world = W
    a = bpy.data.objects.new("seat A", None)
    b = bpy.data.objects.new("seat B", None)
    for e in (a, b):
        scene.collection.objects.link(e)
    org = W @ Vector(r["origin"])
    a.matrix_world = Matrix.Translation(org)
    b.matrix_world = Matrix.Translation(W @ (Vector(r["origin"]) + Vector(r["axis"]) * r["free"]))
    bpy.context.view_layer.update()
    B.add(ob, a, b, r)
    bpy.context.view_layer.update()
    return ob, a, b, v, r


def _move_b(ob, b, r, dL, lateral=(0, 0, 0)):
    """Seat B along the spring's axis by dL (and across it), in the part's coordinates -> world."""
    u = Vector(r["axis"])
    lat = Vector(lateral)
    lat = lat - u * lat.dot(u)                 # across the axis only
    world = ob.matrix_world.to_3x3() @ (u * dL + lat)
    b.matrix_world = Matrix.Translation(b.matrix_world.translation + world)
    bpy.context.view_layer.update()


W_TILTED = Matrix.Translation((1.2, -0.4, 0.3)) @ Matrix.Rotation(0.7, 4, Vector((0.2, 0.9, -0.3)).normalized())


@pytest.mark.parametrize("name", ["closed", "left_hand", "extension", "bellows_v", "rect_wire"])
def test_node_group_draws_the_numpy_map(name):
    ob, a, b, v, r = _setup(name, W_TILTED)
    np.testing.assert_allclose(B.evaluated_points(ob), v, atol=2e-6)       # at the CAD place: as drawn
    for dL, lat in ((-0.012, (0, 0, 0)), (0.009, (0, 0, 0)), (-0.006, (0.002, -0.001, 0.0))):
        _move_b(ob, b, r, dL, lat)
        L = r["free"] + dL
        u = np.asarray(r["axis"])
        lat_v = np.asarray(lat, float)
        want = S.axial(v, r, L, lateral=lat_v - u * (lat_v @ u))
        got = B.evaluated_points(ob)
        np.testing.assert_allclose(got, want, atol=5e-6, err_msg=f"{name} dL={dL} lat={lat}")
        _move_b(ob, b, r, -dL, tuple(-x for x in lat))


def test_node_group_stops_at_solid_and_moves_with_seat_a():
    ob, a, b, v, r = _setup("closed", W_TILTED)
    _move_b(ob, b, r, -0.070)                  # far past solid
    got = B.evaluated_points(ob)
    u = np.asarray(r["axis"])
    hh = (got - r["origin"]) @ u
    assert hh.max() - hh.min() >= r["solid"] - 0.05 * MM
    _move_b(ob, b, r, 0.070)
    # the whole thing carried: both seats moved together = the spring moves along, unchanged
    shift = Vector((0.05, 0.02, -0.03))
    for e in (a, b):
        e.matrix_world = Matrix.Translation(e.matrix_world.translation + shift)
    bpy.context.view_layer.update()
    local = np.asarray(ob.matrix_world.inverted().to_3x3() @ shift)
    np.testing.assert_allclose(B.evaluated_points(ob), v + local, atol=5e-6)
