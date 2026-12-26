"""PREP 0610 PROTOTYPE (branch prep/0610-multi-crane-app, never merged): a multi-crane lift in the project – Blender as
a Python module.

Two AT-100s face a 12 t beam on two lift points (one leg each); the tandem recipe (lift, travel, set down) is proposed
into the project: each crane's lead motions + one master slider. The crane joints follow the core's values, the load
follows the PLAYED hang by table drivers on the slider joint (no Python per frame), the events become the slider's
stops under the user's names, a save + reopen gives the same lift, Delete takes everything away."""

from __future__ import annotations

import math
import os
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lead_motions as LMC  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402

registered = T.registered
OUT = "/tmp/fr_multi_lift_app"


def _mods():
    from fresing_render.blender import joints, lead_motions as LMA, lifting as BL, lifting_multi as ML, \
        lifting_rig as RG
    return BL, RG, ML, LMA, joints


def _two_cranes_and_a_beam():
    BL, RG, ML, LMA, joints = _mods()
    sc = T._new(step=None)
    t0 = time.perf_counter()
    c1 = BL.place(bpy.context, os.path.join(T.DATA, "lifting", "AT-100"), (-6.0, -10.0, 0.0), 0.0, "West")
    c2 = BL.place(bpy.context, os.path.join(T.DATA, "lifting", "AT-100"), (6.0, -10.0, 0.0), 0.0, "East")
    for c in (c1, c2):
        BL.apply_pose(sc, c, "Set up")
    print(f"\ntwo cranes placed in {time.perf_counter() - t0:.1f} s")
    ld = BL.new_box(sc, (9.0, 0.6, 1.0), 12.0, location=(0.0, 0.0, 0.0), name="Beam")
    T._update()
    box = ld.box
    RG.add_point(sc, ld, box, np.array(box.matrix_world @ __import__("mathutils").Vector((-4.0, 0.0, 1.0))))
    RG.add_point(sc, ld, box, np.array(box.matrix_world @ __import__("mathutils").Vector((4.0, 0.0, 1.0))))
    for p in ld.points:
        p.length = 5.0
    it = ML.add(sc, ld, [c1, c2], "Beam in tandem")
    it.cranes[0].limit, it.cranes[0].limit_by = 75.0, "J. Smit"
    it.cranes[1].limit, it.cranes[1].limit_by = 75.0, "J. Smit"
    it.plumb_limit, it.plumb_by = 2.0, "J. Smit"
    ML.hold(it, ld.points[0].name, "West")
    ML.hold(it, ld.points[1].name, "East")
    return sc, c1, c2, ld, it


def _app_values(sc, crane_names):
    BL, _RG, _ML, _LMA, _j = _mods()
    return {k: BL.values(sc, next(c for c in BL.plan(sc).cranes if c.name == k)) for k in crane_names}


def test_propose_play_check_reopen_and_delete():
    BL, RG, ML, LMA, joints = _mods()
    sc, c1, c2, ld, it = _two_cranes_and_a_beam()
    lift = ML.core_lift(sc, it, with_motions=False)
    poses = MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5)
    pr = ML.propose(sc, it, poses)
    print(f"propose {ML.TIMING['propose_s']:.2f} s, write {ML.TIMING['write_s']:.2f} s "
          f"(table {ML.TIMING['table_n']} samples {ML.TIMING['table_s']:.2f} s); rope {pr.rope_deg:.2f}°")
    assert pr.rope_deg <= 1.0 and not pr.problems

    # ---- the lead motions: one master in the menu, each crane's phases out of it, all made by the lift ----
    master = LMA.find(sc, it.master)
    gen = ML.generated(sc, it)
    assert master is not None and master.in_menu and master.made_by == it.uid
    kids = [m for m in gen if m.name != master.name]
    assert len(kids) == sum(len(v) for v in pr.machines.values()) and all(not m.in_menu for m in kids)
    assert {m.name.split(" · ")[0] for m in kids} == {"West", "East"}
    assert [r.kind for r in master.rows].count("JOINT") == 1           # the slider joint
    assert not ML.touched(sc, it)

    # ---- the master slider: the crane joints are the core's, the load is the played hang ----
    lift = ML.core_lift(sc, it)
    worst_j = worst_load = 0.0
    times = []
    for p in (0.0, 7.3, 25.0, 50.0, 61.7, 88.0, 100.0):
        t0 = time.perf_counter()
        master.position = p
        times.append((time.perf_counter() - t0) * 1000.0)
        bpy.context.view_layer.update()
        want = lift.joint_values(p)
        have = _app_values(sc, want)
        for k in want:
            for jn, v in want[k].items():
                if jn in have[k]:
                    worst_j = max(worst_j, abs(have[k][jn] - v) / (1.0 if "lew" in jn or "uff" in jn else 1.0))
        M = ML.load_matrix(sc, it)
        W = lift.moment(p).poses[0]
        worst_load = max(worst_load, float(np.linalg.norm(M[:3, 3] - W[:3, 3])))
    print(f"slider step {np.median(times):.1f} ms (median); joints off by ≤ {worst_j:.2e} (deg / mm); "
          f"load off the played hang by ≤ {worst_load * 1000:.2f} mm (between samples too)")
    assert worst_j < 1e-3
    assert worst_load < 0.01
    # the load is where the plan has it at the end (set down 0.5 m above its start, 3 m along y)
    master.position = 100.0
    bpy.context.view_layer.update()
    cog = BL.cog_world(ld)
    assert cog[1] == pytest.approx(3.0, abs=0.05)

    # ---- the drop-down's share bars come from the table: no hang worked out while it draws ----
    t0 = time.perf_counter()
    for _ in range(100):
        bars = ML.readout(sc, it, 50.0)
    per = (time.perf_counter() - t0) * 10.0
    m50 = lift.moment(50.0)
    for k, kg, use, deg, st in bars:
        assert kg == pytest.approx(m50.share[k], abs=5.0)
    print(f"share bars from the table {per:.3f} ms: " + ", ".join(f"{k} {kg / 1000:.2f} t {use * 100:.0f} % "
                                                                  f"{deg:.1f}° {st}" for k, kg, use, deg, st in bars))

    # ---- check: events -> stops; the user's name is kept by the event's id ----
    ck = ML.check(sc, it)
    print(f"check {ML.TIMING['check_s']:.2f} s: events {[(e.name, round(e.at, 1)) for e in ck.events]}")
    assert ck.events and ck.events[0].data["id"] == "off"
    ML.rename_event(sc, it, "off", "Beam free")
    assert "Beam free" in [st.name for st in master.stops]
    ML.check(sc, it)
    assert "Beam free" in [st.name for st in LMA.find(sc, it.master).stops]

    # ---- save + reopen: the same lift is read back (no Propose) ----
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "multi.blend")
    master.position = 40.0
    share_before = ML.core_lift(sc, it).moment(40.0).share
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    BL.forget()
    it = ML.lifts(sc)[0]
    again = ML.core_lift(sc, it)
    m = again.moment(40.0)
    for k, v in share_before.items():
        assert m.share[k] == pytest.approx(v, abs=1.0), (k, m.share[k], v)
    assert m.plan_share is not None
    assert [e.name for e in it.events][0] == "Beam free"
    bpy.context.view_layer.update()
    assert float(np.linalg.norm(ML.load_matrix(sc, it)[:3, 3] - m.poses[0][:3, 3])) < 0.01

    # ---- the slider joint carries the load in a Build (keys on a joint, drivers on the empty) ----
    j = joints.find(sc, it.slider_joint)
    joints.set_value(j, 0.25)
    bpy.context.view_layer.update()
    assert float(np.linalg.norm(ML.load_matrix(sc, it)[:3, 3] - again.moment(25.0).poses[0][:3, 3])) < 0.01

    # ---- drivers Blender runs without Python (Auto Run off) ----
    emp = ML.hang_empty(sc, it)
    assert len(emp.animation_data.drivers) == 7
    assert all(fc.driver.is_simple_expression for fc in emp.animation_data.drivers)

    # ---- Build: a Lead motion step on the lift's slider keys the slider joint; the load follows by the drivers ----
    from fresing_render.blender import animation
    joints.set_value(j, 0.0)
    master = LMA.find(sc, it.master)
    master.position = 0.0
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.fps = "25"
    b = LMA.add_step(sc, a, master, 0.0, 100.0, start=0.0, seconds=8.0, use_from=True)
    t0 = time.perf_counter()
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    print(f"build {time.perf_counter() - t0:.2f} s")
    f0, f1 = animation.frame_of(a, b.start), animation.frame_of(a, b.start + b.duration)
    worst = 0.0
    for f in range(f0, f1 + 1, 7):
        sc.frame_set(f)
        p = joints.get_value(j) * 100.0
        worst = max(worst, float(np.linalg.norm(ML.load_matrix(sc, it)[:3, 3] - again.moment(p).poses[0][:3, 3])))
        want = again.joint_values(p)
        have = _app_values(sc, want)
        for k in want:
            for jn, v in want[k].items():
                assert abs(have[k].get(jn, v) - v) < 1e-2, (f, k, jn, have[k].get(jn), v)
    print(f"built frames: load off the played hang by ≤ {worst * 1000:.2f} mm")
    assert worst < 0.01
    animation.clear_keys(sc)

    # ---- a touch-up by hand is noticed ----
    kid = next(m for m in ML.generated(sc, it) if m.name != it.master)
    kid.rows[0].end = max(kid.rows[0].start + 1.0, kid.rows[0].end - 1.0)
    assert ML.touched(sc, it)

    # ---- delete: everything the lift made goes, the load is back where it stood ----
    ML.remove(sc, it)
    bpy.context.view_layer.update()
    assert not [m for m in sc.fresing.lead_motions if m.made_by]
    assert not [jj for jj in sc.fresing.joints if jj.name.endswith(ML.SLIDER)]
    assert not [o for o in bpy.data.objects if o.name.startswith(ML.HANG)]
    ld = BL.plan(sc).loads[0]
    assert np.array(ld.box.matrix_world)[:3, 3] == pytest.approx((0.0, 0.0, 0.0), abs=1e-6)
