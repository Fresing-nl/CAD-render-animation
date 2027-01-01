"""1037c. The standard Z-bar loader, using the table and hose limits in tasks/1037/REF-loader.md."""

SECS = 27      # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core.vehicles import machine_frame as F, modular as M


def loader(**choices):
    return F.FRAME.layout({**F.starts("wheel_loader")["loader_20t"][1], **choices})


def test_single_stage():
    rig = loader().rig
    assert len(rig.rams) == 5
    assert all(len(rig.tubes(c)) == 2 for c in rig.rams)


def test_table_at_cutting_edge():
    lay = loader()
    r = lay.rig
    moves = {m.id: m for m in r.moves}
    assert (moves["steer"].lo, moves["steer"].hi) == (-40, 40)
    assert moves["tip"].lo == pytest.approx(-45, rel=.05)
    # Pick the forward corner on the underside of the actual wear blade.
    bucket = next(pc for pc in lay.pieces(True) if pc.module.id == "buckets")
    parts = M.placed(M.model_of(bucket, "close", False, F.BUDGET), bucket).parts
    points = np.vstack([p.V for p in parts if p.name == "BUCKET EDGE"])
    lip = points[points[:, 0].argmax()].copy()
    lip[1] = 0
    dump = r.solve({"raise": moves["raise"].hi, "tip": moves["tip"].lo})
    x, _, z = dump.at("bucket", lip)
    assert z == pytest.approx(2.950, rel=.05)
    assert x - lay.tyre["tyre_r"] == pytest.approx(1.150, rel=.05)
    # Hydraulic contribution by virtual work, small displacement about level.
    c = next(c for c in r.rams if c.id == "tip")

    def stroke(tip):
        s = r.solve({"raise": moves["raise"].lo, "tip": tip})
        return np.array([np.linalg.norm(s.at(*c.b) - s.at(*c.a)), s.at("bucket", lip)[2]])

    d, dz = stroke(.01) - stroke(0)
    assert abs(stroke(0)[1]) < .006
    assert 31400 * math.pi * .075**2 * d / dz == pytest.approx(158, rel=.05)


def test_thirty_poses_and_line_ends():
    from fresing_render.core.vehicles.machine_parts._loader20 import HOSES
    r = loader(coupler="quick").rig
    hoses = {q.id: q for q in r.lines if q.shape == "loader_hose"}
    assert len(hoses) == 18
    assert {"joint_pressure", "joint_return", "joint_steer_a", "joint_steer_b", "coupler_lock", "coupler_release"} <= hoses.keys()
    for a in np.linspace(-40.7, 48, 6):
        for t, b in zip((-45, -20, 0, 20, 36), (-40, 40, 0, 20, -20)):
            s = r.solve({"raise": a, "tip": t, "steer": b})
            routed = []
            for q in hoses.values():
                p = q.path(s.at, s.p)
                # Compare the jackets in world space, including the pair on the turning half.
                world = p @ s.M[q.on][:3, :3].T + s.M[q.on][:3, 3]
                for other, points in routed:
                    gap = q.v["r"] + other.v["r"]
                    if (world.min(0) > points.max(0)+gap).any() or (world.max(0) < points.min(0)-gap).any():
                        continue
                    assert np.linalg.norm(world[:, None] - points, axis=2).min() > gap, (q.id, other.id)
                routed.append((q, world))
                edges = np.diff(p, axis=0)
                lengths = np.linalg.norm(edges, axis=1)
                assert lengths.sum() == pytest.approx(q.v["long"], abs=.0001)
                turns = np.diff(edges / lengths[:, None], axis=0)
                radius = lengths.min() / np.linalg.norm(turns, axis=1).max()
                assert radius - q.v["r"] >= HOSES[q.v["part"]][1], q.id
            for c in r.rams:
                for end in ("cap","rod"):
                    hose = hoses[c.id + "_" + end]
                    pipe = next(q for q in r.lines if q.id == hose.id+"_pipe")
                    assert np.allclose(hose.path(s.at,s.p)[-1], pipe.path(s.at,s.p)[0])
    for s in map(r.solve, r.tried()):
        for c in r.rams:
            d = np.linalg.norm(s.at(*c.b)-s.at(*c.a))
            lo, hi = r.sizes()[c.id]
            assert lo < d < hi, (c.id, d)
        for q in hoses.values():
            q.path(s.at, s.p)


def test_distances_cost_no_more():
    lay = loader()
    for level, limit in (("near", 30118), ("light", 2920)):
        model = M.joined(lay.pieces(), lay.axle_list(), level, False, F.BUDGET)
        assert sum(len(p.T) for p in model.parts) <= limit

def test_rear_wheels_swing_together():
    lay = loader()
    hinge = lay.hinges()["rear_axle"]
    assert hinge["how"] == "x"
    assert abs(hinge["far"]) == 8
    assert all(lay.rig.nodes["wheel_r"+q].on == "rear_axle" for q in "lr")
    assert any(p.kind == "axle" and p.node == "rear_axle" for p in lay.pieces())


def test_custom_frame_sizes_keep_their_hoses():
    for width in (2.35, 2.99):
        for wheelbase in (2.82, 3.58):
            r = loader(width=width, wheelbase=wheelbase, coupler="quick").rig
            for a in np.linspace(-40.7, 48, 10):
                for t, b in ((-45, -40), (36, 40), (0, 0)):
                    s = r.solve({"raise": a, "tip": t, "steer": b})
                    for q in r.lines:
                        assert np.isfinite(q.path(s.at, s.p)).all(), (width, wheelbase, a, q.id)


def test_both_arms_have_the_full_profile():
    pc = next(p for p in loader().pieces() if p.module.id == "loader20_arms")
    parts = M.model_of(pc, "close", False, F.BUDGET).parts
    widths = [np.ptp(p.V[:, 0]) for p in parts if p.name == "LIFT ARM"]
    assert len(widths) == 2 and min(widths) > 2.76


def test_lower_link_clears_the_crossmember():
    # The low point comes between the end stops, with the bucket partway forward.
    import machine_hits as H
    lay = loader(to_raise=-40.7, to_tip=-20, to_steer=40)
    assert not H.hits(lay, nodes=True)


def test_lock_feeds_land_on_cylinder_clear_of_bars():
    from mathutils.bvhtree import BVHTree

    def tree(p):
        return BVHTree.FromPolygons(p.V.tolist(), p.T.tolist(), all_triangles=True)

    parts = [p for pc in loader(coupler="quick").pieces() if pc.module.id in ("loader_lock", "quick", "bucket_ears")
             for p in M.placed(M.model_of(pc, "close", False, F.BUDGET), pc).parts]
    lock = next(tree(p) for p in parts if p.name == "LOCK CYLINDER")
    bars = [tree(p) for p in parts if p.name in ("EAR PLATE", "COUPLER TOP", "COUPLER BAR")]
    feeds = [tree(p) for p in parts if p.name == "LOCK FEED"]
    assert len(feeds) == 2
    for feed in feeds:
        assert feed.overlap(lock)
        assert not any(feed.overlap(bar) for bar in bars)


def test_unreachable_pin_height_reports_the_limit_and_keeps_a_drawable_pose():
    lay = loader(arm_height=7.)
    assert any("arm_height" in c.fields for c in lay.clashes)
    assert lay.limits()["arms"] == loader(arm_height=4.10).limits()["arms"]
