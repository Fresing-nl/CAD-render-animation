"""Task 0610, piece B: the multi-crane lift's table – the load follows the master slider by table drivers (Blender as
a Python module).

Two AT-100s lift a 12 t beam (``test_lifting_multi_app._two_cranes_and_a_beam``) by the default proposal (a plain 1 m
lift). The table is refined until the load – its origin and its far corners – is within a millimetre of the played
hang at every 0.25 % of the slider; the job (stepped by hand here: no event loop) writes the same drivers as the inline
path; a hand edit makes the table stale and a remake makes it fresh; the share bars read in well under a millisecond;
a table with fewer bodies takes the extra empty's drivers away; a lift deleted while its job runs stops the job."""

from __future__ import annotations

import os
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_multi_app as A  # noqa: E402

from fresing_render.core import lifting_multi as MM  # noqa: E402

registered = A.registered


def _mods():
    from fresing_render.blender import joints, lifting_multi as ML, lifting_multi_table as TB
    return ML, TB, joints


@pytest.fixture(scope="module")
def lifted():
    """The beam proposed with the default poses (``tandem_poses(lift, lift_by=1.0)``)."""
    ML, TB, joints = _mods()
    sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
    lift = ML.core_lift(sc, it, with_motions=False)
    t0 = time.perf_counter()
    ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.0))
    print(f"\npropose + table {time.perf_counter() - t0:.2f} s: {TB.TIMING['table_n']} samples "
          f"({TB.TIMING['table_extra']} added by the refinement) in {TB.TIMING['table_s']:.2f} s")
    return sc, ld, it


def _drivers(emp) -> list:
    out = []
    for fc in sorted(emp.animation_data.drivers, key=lambda f: (f.data_path, f.array_index)):
        co = np.zeros(2 * len(fc.keyframe_points), dtype=np.float32)
        fc.keyframe_points.foreach_get("co", co)
        out.append((fc.data_path, fc.array_index, fc.driver.expression, co))
    return out


def _same(a, b) -> bool:
    return len(a) == len(b) and all(x[:3] == y[:3] and np.array_equal(x[3], y[3]) for x, y in zip(a, b))


def _corners(sc, it) -> np.ndarray:
    ML, _TB, _j = _mods()
    P = ML._rest_box(ML._load(sc, it))
    return np.c_[P, np.ones(len(P))]


def test_the_load_is_within_a_millimetre_of_the_played_hang_at_every_quarter_percent(lifted):
    ML, TB, joints = _mods()
    sc, ld, it = lifted
    lift = ML.core_lift(sc, it)
    j = ML.slider_of(sc, it)
    P = _corners(sc, it)
    # what the plain 1 % table would give (no refinement), worked out from its samples as the drivers play them
    xs0, Ms0, _b = TB.table(lift, None, refine=False)
    worst = worst0 = 0.0
    at = None
    # every 0.25 % and between them (0.11 % on: the refinement's samples lie on the quarter points)
    for x in np.r_[np.arange(0.0, 100.0 + 1e-9, 0.25), np.arange(0.11, 100.0, 0.25)]:
        joints.set_value(j, x / 100.0)
        bpy.context.view_layer.update()
        W = np.asarray(lift.moment(float(x)).poses[0])
        M = ML.load_matrix(sc, it)
        e = max(float(np.linalg.norm(M[:3, 3] - W[:3, 3])),
                float(np.sqrt((((P @ (M - W).T)[:, :3]) ** 2).sum(axis=1)).max()))
        if e > worst:
            worst, at = e, x
        T0 = TB.played(xs0, Ms0, float(x))[0]
        worst0 = max(worst0, float(np.linalg.norm(T0[:3, 3] - W[:3, 3])),
                     float(np.sqrt((((P @ (T0 - W).T)[:, :3]) ** 2).sum(axis=1)).max()))
    joints.set_value(j, 0.0)
    bpy.context.view_layer.update()
    print(f"every 0.25 % (and 0.11 % on): the load (origin and corners) off the played hang by ≤ {worst * 1000:.2f} mm "
          f"(at {at} %); the plain 1 % table ({len(xs0)} samples) ≤ {worst0 * 1000:.2f} mm")
    assert worst < 0.001
    assert worst <= worst0


def test_the_drivers_are_simple_expressions_seven_per_body(lifted):
    ML, TB, _j = _mods()
    sc, ld, it = lifted
    emps = TB.hang_empties(sc, it)
    assert len(emps) == len(ML.body_objects(sc, it)) == 1
    fcs = emps[0].animation_data.drivers
    assert len(fcs) == 7
    assert all(fc.driver.is_simple_expression for fc in fcs)
    assert {(fc.data_path, fc.array_index) for fc in fcs} == set(TB.CHANNELS)


def test_the_share_bars_read_in_well_under_a_millisecond(lifted):
    ML, TB, _j = _mods()
    sc, ld, it = lifted
    assert TB.ready(it)
    t0 = time.perf_counter()
    for k in range(1000):
        bars = TB.readout(sc, it, (k * 0.137) % 100.0)
    per = (time.perf_counter() - t0) * 1000.0 / 1000
    print(f"readout {per * 1000:.1f} µs a call")
    assert per < 1.0
    assert {b[0] for b in bars} == {"West", "East"}


def test_the_job_writes_the_same_drivers_as_the_inline_remake(lifted):
    ML, TB, _j = _mods()
    sc, ld, it = lifted
    assert TB.remake(sc, it)
    inline = _drivers(TB.hang_empty(sc, it))
    n_inline = TB.TIMING["table_n"]
    TB.forget(it.uid)
    assert TB.working(sc, it) is None
    TB.schedule(sc, it, now=False)                      # queued; no timer without an event loop: stepped by hand
    assert TB.working(sc, it) == 0.0
    seen, steps = [], 0
    t0 = time.perf_counter()
    while TB.step():
        steps += 1
        w = TB.working(sc, it)
        if w is not None:
            seen.append(w)
    print(f"the job: {steps + 1} steps, {time.perf_counter() - t0:.2f} s")
    assert TB.working(sc, it) is None
    assert any(0.0 < w < 1.0 for w in seen)
    assert seen == sorted(seen)                          # it only goes forward
    assert TB.ready(it) and not TB.stale(sc, it)
    assert TB.TIMING["table_n"] == n_inline
    assert _same(_drivers(TB.hang_empty(sc, it)), inline)


def test_a_hand_edit_makes_the_table_stale_and_a_remake_fresh(lifted):
    ML, TB, _j = _mods()
    sc, ld, it = lifted
    assert not TB.stale(sc, it)
    t0 = time.perf_counter()
    TB.stale(sc, it)
    print(f"stale {(time.perf_counter() - t0) * 1000:.2f} ms")
    kid = next(m for m in ML.generated(sc, it) if m.name != it.master)
    was = kid.rows[0].end
    kid.rows[0].end = max(kid.rows[0].start + 1.0, was - 1.0)
    assert ML.touched(sc, it) and TB.stale(sc, it)
    assert TB.refresh_if_stale(sc, it) is True           # (a background Blender: made at once)
    assert not TB.stale(sc, it)
    assert TB.refresh_if_stale(sc, it) is False
    kid.rows[0].end = was                                # put back: stale again (made from the edited row)
    assert TB.stale(sc, it)
    TB.schedule(sc, it, now=False)
    assert TB.refresh_if_stale(sc, it) is False          # already queued
    while TB._tick() is not None:                        # the timer's own function (it steps and redraws)
        pass
    assert not TB.stale(sc, it) and not ML.touched(sc, it)


def test_a_table_with_fewer_bodies_takes_the_extra_empty_away(lifted, monkeypatch):
    ML, TB, _j = _mods()
    sc, ld, it = lifted
    spare = bpy.data.objects.new("Spreader stand-in", None)
    sc.collection.objects.link(spare)
    xs = np.array([0.0, 50.0, 100.0])
    Ms = np.tile(np.eye(4), (3, 2, 1, 1))
    Ms[:, 1, 2, 3] = [0.0, 1.0, 2.0]                     # body 1 rises 2 m over the slider
    monkeypatch.setattr(ML, "body_objects", lambda scene, it_: [list(A._mods()[1].top_objects(ld)), [spare]])
    TB.write_drivers(sc, it, xs, Ms)
    TB.attach(sc, it)
    emps = TB.hang_empties(sc, it)
    assert len(emps) == 2 and len(emps[1].animation_data.drivers) == 7
    assert spare.constraints[TB.CON].target == emps[1]
    monkeypatch.undo()
    TB.write_drivers(sc, it, xs, Ms[:, :1])
    assert len(TB.hang_empties(sc, it)) == 1
    assert TB.CON not in spare.constraints
    bpy.data.objects.remove(spare, do_unlink=True)
    assert TB.remake(sc, it)


def test_core_points_watch_every_body():
    _ML, TB, _j = _mods()
    import test_lifting_multi as TM
    feet = [(x, y, 0.0) for x in (-3, 3) for y in (-1, 1)]
    load = MM.Load("Tank", 16000.0, (0.0, 0.0, 1.0), supports=[MM.Support(c) for c in feet])
    beam = TM.LH.Body(2000.0, (0.0, 0.0, 6.0), "spreader beam")
    cs = [TM.crane("Crane 1", "AT-100", (-6.0, -11.0), 0.75, "J. Smit"),
          TM.crane("Crane 2", "AT-100", (6.0, -11.0), 0.75, "J. Smit")]
    holds = [MM.Hold("Crane 1", (-4.0, 0.0, 6.2), 4.0, body=1), MM.Hold("Crane 2", (4.0, 0.0, 6.2), 4.0, body=1)]
    links = [MM.Link((1, (-3.0, 0.0, 5.8)), (0, (-3.0, 0.0, 2.0)), 3.8, "sling 1"),
             MM.Link((1, (3.0, 0.0, 5.8)), (0, (3.0, 0.0, 2.0)), 3.8, "sling 2")]
    lift = MM.Lift("Tank under a spreader", load, cs, holds, spreaders=[beam], links=links)
    pts = TB.core_points(lift)
    assert len(pts) == 2
    assert len(pts[0]) == 1 + 1 + 4 + 2                  # origin, CoG, four feet, two sling ends
    assert len(pts[1]) == 1 + 1 + 2 + 2                  # origin, CoG, two lift points, two sling ends


def test_a_lift_deleted_while_its_job_runs_stops_the_job(lifted):
    ML, TB, _j = _mods()
    sc, ld, it = lifted
    uid = it.uid
    TB.schedule(sc, it, now=False)
    TB.step()
    TB.step()
    assert TB.working(sc, it) is not None
    # the lift goes another way than ML.remove (Blender's undo, a script): the job finds no lift by its id and stops
    L = ML.lifts(sc)
    L.remove(next(i for i, x in enumerate(L) if x.uid == uid))
    n = 0
    while TB.step():
        n += 1
        assert n < 5
    assert TB._S["job"] is None and not TB._S["queue"]
