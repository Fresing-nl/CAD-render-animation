"""Task 0348 (Lifting L6a): the lift path and the checks along it in the app – Blender as a Python module.

An AT-40 (mobile, outriggers) with the pump skid hung on its hook, and a CC-100 (crawler, tracks) from the library:
Propose writes ordinary "Move joint" steps that land the load on the clicked point; Check along the path finds the same
worst moment as every frame (fewer moments worked out); Go there; out of date after a change; the lift data box; the
time of a joint drag with the plan and without."""

from __future__ import annotations

import csv
import math
import os
from pathlib import Path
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


# 1023i – the lifting plan must see the crane under its own hook.

def test_from_the_panel_and_back_to_the_first_hit(monkeypatch):
    from types import SimpleNamespace
    from fresing_render.blender import ui_lifting as ui
    L, _rig, LP, _joints, _animation = _mods()
    sc = T._new(None)
    c = T._crane(sc)
    L.set_values(sc, c, {"Luff": 61.5, "Hoist": 11000, "Outriggers": 0, "Jacks": 0})
    L._update()
    before = L.values(sc, c)
    row = next(r for r in LP.live_rows(sc, force=True) if r.id == "ROOM")
    assert row.status == core.RED and row.measure > 0 and "mm" in row.words
    assert "block" in row.words and ("CHASSIS" in row.words or "OUTRIGGER" in row.words)
    assert L.values(sc, c) == before

    a = sc.fresing.animations.add()
    a.name = "Lower and lift clear again"
    for i, (start, end) in enumerate(((6, 11), (11, 6))):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.use_from = "JOINT", L.prefix(c) + "Hoist", 2 * i, 2, False
        b.from_dist, b.to_dist = start, end
    LP.use_animation(sc, a.name)
    out = LP.check(sc, reference=True)
    row = next(r for r in out["rows"] if r["id"] == "ROOM")
    assert out["frames"][0] < row["t"] < sum(out["frames"]) / 2
    assert "frame" in row["words"] and row["status"] == core.RED
    reference = next(r for r in out["every"]["rows"] if r["id"] == "ROOM")
    assert row["t"] <= reference["t"] <= row["t"] + 1
    button = SimpleNamespace()
    layout = SimpleNamespace(column=lambda **kw: layout)
    words = []

    def operator(name, text, icon):
        assert (name, text) == ("fresing.lifting_path_go", "Show it")
        return button

    layout.operator = operator
    monkeypatch.setattr(ui, "fold", lambda *a, **kw: None)
    monkeypatch.setattr(ui, "wrap", lambda col, context, text, **kw: words.append((text, kw["alert"])))
    ui._draw_rows(layout, None, [LP.P.Row.from_dict(row)], go=True)
    assert words == [(row["words"], True)]
    assert bpy.ops.fresing.lifting_path_go(check=button.check) == {"FINISHED"}
    assert sc.frame_current_final == pytest.approx(row["t"])
    assert any(r.id == "ROOM" for r in LP.live_rows(sc, force=True))


def _obstructions():
    path = Path(__file__).parents[1] / "tasks" / "1023" / "d" / "obstructed.csv"
    with path.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


@pytest.mark.parametrize("name", sorted({r["Class"] for r in _obstructions()} | {"CC-100", "CC-300", "CC-750", "CC-1600"}))
def test_steel_witnesses_and_parked_cranes(name):
    from fresing_render.blender import lifting_room
    sc = T._new(None)
    c = T._crane(sc, name)
    room = lifting_room.Room(sc, c, None)
    assert room.at(room.now) is None
    assert room.at({}) is None
    assert len(room.ends) == lifting_room.rope.falls_of(room.rig.data)
    if name == "AT-40":
        assert any(p.ob.name.startswith(lifting_room.rope.BLOCK) for p in room.block)
    rows = _obstructions()
    assert len(rows) == 141
    for row in rows:
        if row["Class"] != name:
            continue
        values = {k: float(row[k]) for k in room.now if k in row}
        hit = room.at(values)
        assert hit and hit.status == core.RED and hit.measure > 0, (name, values)
        if name == "KB-20" and values["Hoist"] in (267.495646, 1736.322326):
            assert "rope" in hit.words and "LOAD BED FLOOR" in hit.words, hit

    if name == "KB-20":
        lifting_room.lifting_hook_choice.hang(sc, c, True)
        T._update()
        fixed = lifting_room.Room(sc, c, None)
        assert fixed.block and fixed.head is None and fixed.at(fixed.now) is None


def test_only_the_sheave_rim_crosses_between_clear_frames():
    """A quick slew. Neither the saddle nor the chord between frames reaches the post."""
    from fresing_render.blender import lifting_room as R
    from fresing_render.core import lifting_reach as LR

    rig = LR.Kinematics({"rig": {"joints": [
        {"name": "Turn", "kind": "ROTATE", "point": [0]*3, "direction": [0, 0, 1]},
        {"name": "Lower", "kind": "SLIDE", "point": [0]*3, "direction": [0, 0, -1], "rides_on": "Turn"}]}})
    room = R.Room.__new__(R.Room)
    room.rig, room.hoist, room.scale = rig, "Lower", 1.
    room.load, room.lead, room.head = [], None, None
    rim = R.shapes.tube([(4, -.04, 1), (4, .04, 1)], .2, n=32)
    room.block = [R.Part("BLOCK SHEAVE", np.eye(4), shape=rim)]
    post = R.shapes.box((4.15, 0, 1), (.04, .02, .1))
    room.steel = {None: [R.Part("TEST POST", np.eye(4), shape=post)]}

    def read(t):
        return {"Turn": t * 90 - 40, "Lower": 0.}

    assert room.at(read(0)) is room.at(read(1)) is None
    hit = room.along(read, [0., 1.])
    assert hit and .42 < hit.t < .45 and "TEST POST" in hit.words
    assert room.at(read(hit.t)).measure == pytest.approx(hit.measure)


def test_a_fall_between_two_clear_poses_cuts_a_thin_plate():
    from fresing_render.blender import lifting_room as R
    from fresing_render.core import lifting_reach as LR

    room = R.Room.__new__(R.Room)
    room.rig = LR.Kinematics({"rig": {"joints": [
        {"name": "Reach", "kind": "SLIDE", "point": [0]*3, "direction": [1, 0, 0]},
        {"name": "Lower", "kind": "SLIDE", "point": [0]*3, "direction": [0, 0, -1], "rides_on": "Reach"}]}})
    room.hoist, room.head, room.scale, room.radius = "Lower", "Reach", 1., .008
    room.load, room.block, room.lead = [], [], None
    room.ends = np.array([[[0., 0., 10.], [0., 0., 1.]]])
    plate = R.shapes.box((.65, 0., 2.5), (.05, .2, .003))
    room.steel = {None: [R.Part("THIN PLATE", np.eye(4), shape=plate)]}

    def read(t):
        return {"Reach": t * 1000., "Lower": 0.}

    assert room.at(read(0)) is room.at(read(1)) is None
    hit = room.along(read, [0., 1.])
    assert hit and .617 < hit.t < .625 and "hoist rope" in hit.words and "THIN PLATE" in hit.words


def test_load_box_can_stand_on_its_bed_but_not_go_through_it():
    from mathutils import Vector
    from fresing_render.blender import lifting_room as R, lifting_rig as RG
    from test_lifting_zones_app import _wall
    L, _rig, LP, _joints, _animation = _mods()

    sc = T._new(None)
    c = T._crane(sc)
    ld = T._box_load(sc, 4., (4., .6, 1.), cog_x=2.)
    for x in (-2., 2.):
        RG.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0., 1.))))
    for point in ld.points:
        point.length = math.hypot(2., 3.)
    T._above(sc, c, ld)
    assert RG.hang(sc, c, ld).ok
    bottom = LP.load_bottom(ld)
    x, y = L.cog_world(ld)[:2]
    bed = _wall(sc, (x-3, y-2, bottom-.15), (x+3, y+2, bottom), "TRUCK BED")
    bed.parent = c.root
    bed.matrix_parent_inverse = c.root.matrix_world.inverted()
    T._update()
    assert R.check(sc, c, ld) is None
    bed.location.z += .025
    T._update()
    row = R.check(sc, c, ld)
    assert row and "load box" in row.words and "TRUCK BED" in row.words
    assert row.measure == pytest.approx(.025, abs=.001)


def test_tandem_load_is_not_hung_twice():
    from test_lifting_multi_app import _two_cranes_and_a_beam
    from fresing_render.blender import lifting_multi as ML, lifting_room as R
    sc, west, east, ld, item = _two_cranes_and_a_beam()
    lift = ML.core_lift(sc, item, with_motions=False)
    poses = ML.MM.tandem_poses(lift, lift_by=1.5, travel=(0., 3.), set_down=.5)
    ML.propose(sc, item, poses)
    lift = ML.core_lift(sc, item)
    for crane in (west, east):
        room = R.Room(sc, crane, ld)
        assert not room.load
        for t in (0., 25., 50., 75., 100.):
            assert room.at(lift.joint_values(t)[crane.name]) is None


def test_saved_crate_actually_reaches_the_front_left_beam():
    """Check the new warning independently with rays through the two world meshes."""
    from types import SimpleNamespace
    from test_lifting_ground_independent import cad_crate_on_timbers
    from fresing_render.core import build_check
    L, _rig, LP, _joints, _animation = _mods()

    lift, point = cad_crate_on_timbers()
    lift.propose(point)
    sc = lift.sc
    row = next(r for r in LP.check(sc)["rows"] if r["id"] == "ROOM")
    assert "OUTRIGGER BEAM FL STAGE 2" in row["words"] and "load box" in row["words"]
    frame = LP.go_to(sc, "ROOM")
    T._update()
    beam = next(o for o in L.crane_objects(sc, lift.c) if o.get("fr_name") == "OUTRIGGER BEAM FL STAGE 2")
    for offset in (0, 4):
        sc.frame_set(int(frame) + offset, subframe=frame - int(frame))
        T._update()
        for ob in (lift.parts[0], beam):
            ob.data.calc_loop_triangles()
            mesh = SimpleNamespace(name=ob.name, V=np.array([ob.matrix_world @ v.co for v in ob.data.vertices]),
                                   T=np.array([t.vertices[:] for t in ob.data.loop_triangles]))
            solid = build_check._Part(0, mesh)
            p = np.array([-4.247281, 4.53818, 1.410])
            for axis in range(3):
                assert any(lo < p[axis] < hi for lo, hi in solid.spans(p, axis)), (frame + offset, ob.name)


def test_path_checked_before_hook_room_needs_a_fresh_check():
    """Main already wrote rules 3. Its clear result never looked inside the crane."""
    import json
    L, _, LP, _, _ = _mods()
    sc = T._new(None)
    L.plan(sc).path_result = json.dumps({
        "rules": 3, "sees": LP.SEES,
        "rows": [LP.P.Row("C1", "Capacity", "ok", t=34).to_dict()]})
    assert LP.older(sc)
    row, = LP.rows(sc)
    assert row.status == core.NOT_CHECKED and row.t is None
    assert "Check along the path again" in row.words
