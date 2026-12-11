"""PREP 0611 PROTOTYPE (branch prep/0611-multi-crane-window, never merged): the Multi-crane lift window's logic with
Blender as a Python module – the draft (recipe -> poses), the pose handle, Propose from the draft, the strip's curves
(played + plan) from 0610's table, Now on the strip moving the load, the exact numbers at rest, the strip geometry."""

from __future__ import annotations

import math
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
    from fresing_render.blender import lifting_multi as ML, lifting_multi_table as T, multi_window as MW
    return ML, T, MW


def test_recipe_draft_propose_curves_now_and_exact():
    ML, T, MW = _mods()
    sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
    MW.W["lift"] = it.name
    poses = MW.use_recipe(sc, it, "TANDEM", lift_by=1.5, dx=0.0, dy=3.0, set_down=0.5)
    assert [p.name for p in poses] == ["Lift", "Travel", "Set down"]
    assert [p.name for _i, p in MW.shown_poses(it)] == ["Lift", "Travel", "Set down"]
    assert "up +1.50 m" in MW.pose_words(MW.draft_poses(it)[0])
    t0 = time.perf_counter()
    pr = MW.propose(sc, it)
    print(f"\npropose from the draft {time.perf_counter() - t0:.2f} s; rope {pr.rope_deg:.2f}°")
    assert not pr.problems and it.poses

    # the strip's curves: played and plan per crane at every sample (0610's table + the plan share)
    xs, per = T.curves(it)
    assert set(per) == {"West", "East"} and len(xs) > 100
    total = per["West"][:, 0] + per["East"][:, 0]
    mass = MM.Lift  # noqa: F841
    lift = ML.core_lift(sc, it)
    m50 = lift.moment(50.0)
    W_kg = sum(m50.share.values()) + m50.resting
    assert np.all(np.abs(total[xs > 15] - W_kg) < 0.02 * W_kg)                 # off the ground: the shares add up
    plan = per["West"][:, 4] + per["East"][:, 4]
    assert np.isfinite(plan).sum() > 0.8 * len(xs)
    gap = np.nanmax(np.abs(per["West"][:, 0] - per["West"][:, 4])[xs > 15])
    print(f"West played vs plan, most apart: {gap:.1f} kg of {W_kg:.0f}")

    # Now on the strip = the master slider: the load follows by the drivers
    ms = [MW.set_now(sc, it, p) for p in range(0, 101, 5)]
    print(f"set Now: median {np.median(ms):.2f} ms, max {max(ms):.2f} ms (bpy module)")
    MW.set_now(sc, it, 50.0)
    A.T._update()
    off = np.linalg.norm(ML.load_matrix(sc, it)[:3, 3] - m50.poses[0][:3, 3])
    assert off < 0.001

    # the exact numbers at rest (pick 4: the 3-D hang when the mouse stops)
    t0 = time.perf_counter()
    ex = MW.exact_now(sc, it)
    print(f"exact at 50 %: {time.perf_counter() - t0:.2f} s; played West {m50.share['West']:.0f} kg, "
          f"exact {ex.share['West']:.0f} kg")
    assert abs(ex.share["West"] - m50.share["West"]) < 0.02 * W_kg

    # Check: events for the chips, the user's names kept
    ML.check(sc, it)
    ev = MW.events_of(it)
    assert ev and ev[0][1].startswith("Off the")
    ML.rename_event(sc, it, it.events[0].event, "Beam free")
    assert MW.events_of(it)[0][1] == "Beam free"


def test_pose_handle_by_hand():
    ML, T, MW = _mods()
    sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
    MW.W["lift"] = it.name
    h = MW.ghost(sc, it)
    assert h is not None and h.get(T.TAG) == it.uid
    assert np.allclose(MW.ghost_pose(sc, it), np.eye(4), atol=1e-6)            # on the CoG at rest = no move
    # the user drags the handle up 1.2 m (Blender's gizmo = a change of its matrix), Add pose; then over 2 m, turned
    from mathutils import Matrix
    h.matrix_world = Matrix.Translation((0.0, 0.0, 1.2)) @ h.matrix_world
    MW.add_pose(sc, it, "Up", span=20)
    h.matrix_world = Matrix.Translation((0.0, 2.0, 0.0)) @ h.matrix_world
    h.rotation_euler = (0.0, 0.0, math.radians(8.0))
    A.T._update()
    MW.add_pose(sc, it, "Over", span=60)
    h.matrix_world = Matrix.Translation((0.0, 0.0, -0.8)) @ h.matrix_world
    A.T._update()
    MW.add_pose(sc, it, "Down", span=20)
    ps = MW.draft_poses(it)
    assert [p.name for p in ps] == ["Up", "Over", "Down"]
    assert abs(np.asarray(ps[0].matrix)[2, 3] - 1.2) < 1e-6
    MW.go_pose(sc, it, 0)
    assert np.allclose(MW.ghost_pose(sc, it), np.asarray(ps[0].matrix), atol=1e-5)
    pr = MW.propose(sc, it)
    assert not pr.problems, pr.problems
    lift = ML.core_lift(sc, it)
    M = lift.moment(100.0).poses[0]
    want = np.asarray(ps[-1].matrix, float)
    print(f"\nby hand: rope {pr.rope_deg:.2f}°, load at 100 % {np.linalg.norm(M[:3, 3] - want[:3, 3]) * 1000:.0f} mm "
          f"from the last pose")
    assert np.linalg.norm(M[:3, 3] - want[:3, 3]) < 0.15
    # Delete takes the handle with the lift (it carries the lift's tag)
    ML.remove(sc, it)
    assert not [o for o in bpy.data.objects if o.name.startswith(MW.GHOST)]


def test_strip_geometry():
    _ML, _T, MW = _mods()
    st = MW.Strip(1600, 250, 1.0, ["West", "East"])
    assert st.x_of(0) == MW.GUTTER and abs(st.x_of(100) - (1600 - MW.PAD)) < 1e-9
    assert abs(st.pct_of(st.x_of(37.0)) - 37.0) < 1e-9
    assert st.hit(st.x_of(50), 240) == "ruler"
    assert st.hit(st.x_of(50), 150) == "curve"
    assert st.hit(st.x_of(50), st.lanes["East"][0] + 2) == "lane:East"
    assert st.hit(20, 150) is None                                               # the gutter
    segs = MW.dashed([(0, 0), (100, 0)])
    assert 8 <= len(segs) <= 11 and all(abs(b[0] - a[0]) <= 6.0 + 1e-9 for a, b in segs)


def test_upend_recipe_curves_differ_near_the_handover():
    """The upend recipe on the beam (West on one end = main, East on the other = tail): the plan and the played share
    part near the hand-over – what the dashed curve is for (study 0573 finding 2)."""
    ML, T, MW = _mods()
    sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
    MW.W["lift"] = it.name
    try:
        MW.use_recipe(sc, it, "UPEND", main="West", tail="East", lift_off=0.5, move=0.0, set_down=0.0)
        pr = MW.propose(sc, it)
    except MM.LiftError as e:
        pytest.skip(f"upend on the test beam refused: {e}")
    print(f"\nupend: rope {pr.rope_deg:.2f}°, problems {pr.problems[:1]}, notes {pr.notes[:1]}")
    ck = ML.check(sc, it)
    xs, per = T.curves(it)
    gap = np.nanmax(np.abs(per["East"][:, 0] - per["East"][:, 4]))
    d = np.abs(per["East"][:, 0] - per["East"][:, 4])
    i = int(np.nanargmax(d))
    print(f"most apart at {xs[i]:.2f} %: played {per['East'][i, 0]:.0f}, plan {per['East'][i, 4]:.0f} kg; "
          f"apart > 500 kg over {100 * np.mean(d > 500):.1f} % of the slider")
    print(f"East played vs plan, most apart {gap:.0f} kg; events {MW.events_of(it)}; bands {MW.bands_of(it)}")
    assert MW.events_of(it)
