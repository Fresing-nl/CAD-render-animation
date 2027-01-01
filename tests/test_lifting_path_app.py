"""Task 0348 (Lifting L6a): the lift path and the checks along it in the app – Blender as a Python module.

An AT-40 (mobile, outriggers) with the pump skid hung on its hook, and a CC-100 (crawler, tracks) from the library:
Propose writes ordinary "Move joint" steps that land the load on the clicked point; Check along the path finds the same
worst moment as every frame (fewer moments worked out); Go there; out of date after a change; the lift data box; the
time of a joint drag with the plan and without."""

from __future__ import annotations

import math
import os
import sys
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steady  # noqa: E402  (task 0745)
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lifting as core  # noqa: E402

registered = T.registered                     # the module fixture (register once, read_homefile at the end)


def _mods():
    from fresing_render.blender import animation, joints, lifting as BL, lifting_path as LP, lifting_rig as RG
    return BL, RG, LP, joints, animation


def _skid_on_at40():
    BL, RG, LP, _j, _a = _mods()
    sc = T._new()
    c = T._crane(sc)
    ld = T._skid(sc)
    T._above(sc, c, ld, 4.6 - ld.clearance)
    RG.hang(sc, c, ld)
    L = BL.plan(sc)
    L.allowable_kpa, L.mat_size = 250.0, (1.2, 1.2)
    return sc, c, ld


def test_propose_check_go_there_and_the_data_box():
    BL, RG, LP, joints, animation = _mods()
    sc, c, ld = _skid_on_at40()
    hook = BL.hook_world(sc, c)
    pt = np.array((hook[0] + 3.0, hook[1] - 5.0, 0.0))
    pr = LP.propose(sc, point=tuple(pt))
    assert pr.ok, pr.reason
    a = LP.path_anim(sc)
    assert a is not None and LP.is_proposed(a)
    assert [b.kind for b in a.blocks] == ["JOINT"] * len(a.blocks)
    labels = [b.name for b in a.blocks]
    # task 0852m: it starts and ends standing
    assert labels[:2] == ["Lift · Take the load", "Lift · Hoist clear"] and "Lift · Slew" in labels
    assert labels[-2:] == ["Lift · Lower", "Lift · Set down"]
    out = LP.check(sc, reference=True)
    ids = [r["id"] for r in out["rows"]]
    assert ids[:4] == ["C1", "C10", "SETUP", "C5"] and "C3" in ids and "C4" in ids and "BACK" in ids
    # the search finds every check's worst moment of the frame-by-frame reference, with far fewer moments
    every = {r["id"]: r for r in out["every"]["rows"]}
    for r in out["rows"]:
        e = every[r["id"]]
        if e["use"] is not None:
            assert r["use"] >= e["use"] - 1e-6, (r["id"], r["use"], e["use"])
        assert core.worst_status([r["status"], e["status"]]) == r["status"]
    assert out["evaluations"] * 3 < out["every"]["evaluations"]
    print(f"\nsearch {out['evaluations']} moments {out['seconds'] * 1000:.0f} ms; every frame "
          f"{out['every']['evaluations']} moments {out['every']['seconds'] * 1000:.0f} ms")
    # the load stands on the set-down point at the end
    sc.frame_set(int(out["frames"][1]))
    assert abs(LP.load_bottom(ld, shown=True) - pt[2]) < 0.01
    cog = BL.cog_world(ld)
    assert np.linalg.norm(cog[:2] - pt[:2]) < 0.02
    # Go there: the frame of the worst crane use
    c1 = next(r for r in out["rows"] if r["id"] == "C1")
    assert LP.go_to(sc, "C1") == pytest.approx(c1["t"])
    assert sc.frame_current == int(c1["t"])
    assert not LP.stale(sc)
    # the lift data box: a label on the hook block with the numbers at the frame shown
    BL.plan(sc).data_box = True
    lab = LP.data_box_label(sc)
    assert lab is not None and sc.fresing.callouts_on
    from fresing_render.blender import callouts
    rows = callouts.label_text(sc, lab).split("\n")
    ro = BL.readout(sc, c, ld)
    assert rows[0] == "Lift data" and rows[2] == f"Radius {ro.radius:.1f} m"
    assert rows[3] == f"Crane use {ro.use * 100:.0f} %" and rows[4].startswith("Worst so far: ")
    BL.plan(sc).data_box = False
    assert LP.data_box_label(sc) is None
    # out of date after a change of the ground or the path
    BL.plan(sc).allowable_kpa = 200.0
    assert LP.stale(sc)
    LP.check(sc)
    assert not LP.stale(sc)
    a.blocks[1].duration += 1.0
    assert LP.stale(sc)


def test_red_jacks_up_in_the_path_and_counterweight_above_the_chart():
    BL, RG, LP, joints, animation = _mods()
    sc, c, ld = _skid_on_at40()
    c.counterweight = 10.0                          # the AT-40's charts go to 8 t
    jack = joints.find(sc, c.name + " · Jacks")
    joints.set_value(jack, 0.0)                     # jacks up: on its wheels
    BL._update()
    rows = {r.id: r for r in LP.live_rows(sc, force=True)}
    assert rows["SETUP"].status == core.RED and "jacks are up" in rows["SETUP"].words
    assert rows["BACK"].status != core.NOT_CHECKED and "more than the chart's 8.00 t" in rows["BACK"].words
    assert "the chart is for 8.00 t" in rows["C1"].words


def test_own_animation_as_the_path():
    BL, RG, LP, joints, animation = _mods()
    sc, c, ld = _skid_on_at40()
    s = sc.fresing
    a = s.animations.add()
    a.name = "My lift"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.use_from = "JOINT", c.name + " · Slew", 0.0, 4.0, True
    b.to_angle = math.radians(90.0)
    LP.use_animation(sc, "My lift")
    assert not LP.is_proposed(a)
    out = LP.check(sc)
    assert out["anim"] == "My lift" and out["rows"]


def test_crawler_from_the_library_tracks():
    BL, RG, LP, joints, animation = _mods()
    sc = T._new()
    c = T._crane(sc, "CC-100", (0.0, 20.0, 0.0))
    ld = T._box_load(sc, 4.0, (2.0, 1.0, 1.0))
    T._above(sc, c, ld)
    BL.plan(sc).allowable_kpa = 300.0
    hook = BL.hook_world(sc, c)
    pr = LP.propose(sc, point=(hook[0] - 6.0, hook[1] + 4.0, 0.0))
    assert pr.ok, pr.reason
    out = LP.check(sc)
    ids = [r["id"] for r in out["rows"]]
    assert "C6" in ids and "C5" not in ids and "SETUP" not in ids
    c6 = next(r for r in out["rows"] if r["id"] == "C6")
    assert c6["use"] is not None and "kPa" in c6["words"]
    assert next(r for r in out["rows"] if r["id"] == "C2")["status"] == core.NOT_CHECKED     # the box is not hung


def test_drag_is_no_slower_with_the_plan(monkeypatch):
    """A joint dragged: set_value + a view-layer update per step (as pccheck's stress.drag), plus what a redraw of
    the plan asks for (the use bar beside the hook: live rows, at most every LIVE_EVERY s). With the path checked and
    the data box on against the same scene without them."""
    BL, RG, LP, joints, animation = _mods()
    from fresing_render.blender import lifting_zones
    # as in the app (task 0660): while the crane moves the rest of the scene is not looked at again. A Blender without a
    # window looks at every object each time, and the crane made again (task 0848) has 280 parts instead of 81
    monkeypatch.setattr(lifting_zones, "DEFER", [True])
    sc, c, ld = _skid_on_at40()
    j = joints.find(sc, c.name + " · Slew")
    hook = BL.hook_world(sc, c)
    assert LP.propose(sc, point=(hook[0] + 3.0, hook[1] - 5.0, 0.0)).ok
    LP.check(sc)
    animation.clear_keys(sc)

    def move(degrees):
        joints.set_value(j, math.radians(degrees))
        bpy.context.view_layer.update()

    def drag(plan: bool, n=40):
        """Processor ms per step (this thread's: Blender's worker threads spin while they wait and swing a process's
        time) of the drag's own work, the mouse's 8 ms gap left out; the plan's part goes to ``looks`` (a redraw that
        worked the rows out) or ``idle`` (one that gave the last ones)."""
        work = 0.0
        for i in range(n):
            t0 = time.thread_time()
            move(i * 0.5)
            if plan:
                t1, k = time.thread_time(), LP._LIVE["count"]
                LP.bar_numbers(sc)                      # what one redraw does
                (looks if LP._LIVE["count"] > k else idle).append(time.thread_time() - t1)
            work += time.thread_time() - t0
            time.sleep(GAP)                             # the time between two mouse moves (125 per second)
        return work / n * 1000.0

    # Task 0745: this thread's processor time, the best of 5 tries each, scaled to the web machine by the yardstick of
    # tests/steady.py measured between the tries; a step = that work + the mouse's 8 ms gap (as written, never the
    # clock's oversleep).
    # The clock's median failed the first line on slower runners (0.458 ms against 5 % of 8.88 ms, 14 Dec).
    GAP = 0.008
    BL.plan(sc).data_box = True
    # Task 0813: how many looks fall in 40 steps is the clock's doing (2 on a quiet machine, 4 on a busy one, each 14
    # times a plain redraw): the plan's work per step = a plain redraw + a look's share of the steps between two looks.
    looks, idle = [], []
    with_, without, yard = [], [], [steady.yardstick()]
    count0 = LP._LIVE["count"]
    t_all = time.perf_counter()
    for _ in range(5):
        without.append(drag(False))
        with_.append(drag(True))
        yard.append(steady.yardstick())
    t_all = time.perf_counter() - t_all
    k = steady.Y_REF / min(yard)
    wo, w = min(without) * k + GAP * 1000.0, min(with_) * k + GAP * 1000.0
    look, plain = (sorted(x)[len(x) // 4] * k * 1000.0 for x in (looks, idle))
    p = plain + look * min(1.0, wo / (LP.LIVE_EVERY * 1000.0))
    live = LP._LIVE["count"] - count0
    print(f"\ndrag step (with 8 ms between mouse moves): {wo:.2f} ms without the plan, {w:.2f} ms with it; the plan's "
          f"own work {p:.3f} ms per step, a look {look:.1f} ms (live rows worked out {live} times in {t_all:.2f} s; processor time on the "
          f"web machine's yardstick, x {k:.2f})")
    assert live <= t_all / LP.LIVE_EVERY + 5, live     # the live rows at most every LIVE_EVERY s (one per drag start)
    # Count the work separately from timing it. Force a changed pose once, then a cached
    # redraw of that same pose. The number of timer ticks during the drag is machine-dependent.
    move_steps, _ = steady.steps(lambda: move(22))
    LP._LIVE["at"] = -1.0
    before = LP._LIVE["count"]
    fresh, values = steady.steps(lambda: LP.bar_numbers(sc))
    assert values is not None and LP._LIVE["count"] == before + 1
    cached, again = steady.steps(lambda: LP.bar_numbers(sc))
    assert again == values and LP._LIVE["count"] == before + 1
    print("work per move, fresh and cached redraw", move_steps, fresh, cached)
    assert 0 < move_steps <= 410, move_steps            # 272 on the AT-40
    assert 0 < fresh <= 6400, fresh                    # 4275
    assert 0 < cached <= 83, cached                    # 55
    # Keep broad time checks for waits and work inside Blender and NumPy.
    assert p <= 0.15 * wo, (p, wo, look)
    pair = min((b * k + GAP * 1000.0) / (a * k + GAP * 1000.0) for a, b in zip(without, with_))
    assert pair <= 1.30, (pair, w, wo)


def test_no_forbidden_words_in_the_path_code():
    import inspect
    import re

    from fresing_render.blender import lifting_path, ops_lifting, ui_lifting
    from fresing_render.core import lifting_path as CP
    for mod in (lifting_path, CP, ops_lifting, ui_lifting):
        strings = core.without_signoff(" ".join(re.findall(r'"([^"\n]*)"', inspect.getsource(mod))))
        for w in core.FORBIDDEN_WORDS:
            assert not re.search(rf"\b{w}\b", strings, re.I), (mod.__name__, w)
