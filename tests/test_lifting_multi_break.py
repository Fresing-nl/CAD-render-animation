"""Task 0610 piece E: the independent tester's attempts to break the multi-crane lift in the app (Blender as a Python
module). Written from the brief (tasks/0610-multi-crane-app.md: picks, the lead's answers, Done when) by an agent that
did not write ``blender/lifting_multi*.py`` / ``ui_lifting_multi.py``.

Set-up as the app's own test: two AT-100s ("West", "East") and a 12 t beam 9 m long on two lift points with 5 m legs.
The load is judged by the beam box's REAL place (its 8 corners, Child Of included), against the played hang
``lift.moment(p).poses[0]`` (rest → now) times the box's place at rest.

Not here: Ctrl+Z (Blender as a module has no undo stack – the worker tests it in the real app); the render queue (a
background Blender per job – the Build test proves the same drivers)."""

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
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lifting_multi as MM  # noqa: E402

registered = T.registered
OUT = "/tmp/fr_multi_lift_break"
MASS = 12000.0                         # kg, the beam


def _mods():
    from fresing_render.blender import joints, lead_motions as LMA, lifting as BL, lifting_multi as ML, \
        lifting_multi_table as TB, lifting_rig as RG
    return BL, RG, ML, LMA, joints, TB


def _upd():
    bpy.context.view_layer.update()


def _corners(ob) -> np.ndarray:
    """4 x 8 homogeneous corners of the object's own box (its local coordinates)."""
    c = np.array([list(v) + [1.0] for v in ob.bound_box], float)
    return c.T


def _proposed(recipe="travel"):
    """Two cranes + the beam, proposed with a tandem recipe. Returns a dict with the scene and what the tests need."""
    BL, RG, ML, LMA, joints, TB = _mods()
    sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
    _upd()
    rest = np.array(ld.box.matrix_world, float)
    lift = ML.core_lift(sc, it, with_motions=False)
    if recipe == "travel":
        poses = MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5)
    else:
        poses = MM.tandem_poses(lift, lift_by=1.0)
    pr = ML.propose(sc, it, poses)
    assert not pr.problems, pr.problems
    _upd()
    return {"sc": sc, "it_name": it.name, "uid": it.uid, "rest": rest, "pr": pr, "box": ld.box.name,
            "load": ld.name}


def _it(sc, name):
    _BL, _RG, ML, *_ = _mods()
    it = ML.find(sc, name)
    assert it is not None, f"the lift “{name}” is gone"
    return it


def _box_off(sc, box_name, rest, W) -> float:
    """m: how far the beam's corners are from where the hang ``W`` (rest → now) puts them."""
    ob = bpy.data.objects[box_name]
    C = _corners(ob)
    have = np.array(ob.matrix_world, float) @ C
    want = W @ rest @ C
    return float(np.max(np.linalg.norm((have - want)[:3], axis=0)))


def _set(sc, it, p):
    _BL, _RG, ML, *_ = _mods()
    m = ML.master_of(sc, it)
    assert m is not None, "the lift's master slider was not found"
    m.position = p
    _upd()
    return m


def _everything_gone(sc, uid, box_name, rest, why="", lift_name=""):
    BL, RG, ML, LMA, joints, TB = _mods()
    left_m = [m.name for m in sc.fresing.lead_motions if m.made_by == uid]
    assert not left_m, f"{why}: lead motions made by the lift are left: {left_m}"
    left_j = [j.name for j in sc.fresing.joints if j.motion is not None and j.motion.get(TB.TAG) == uid]
    left_j += [j.name for j in sc.fresing.joints if lift_name and j.name == lift_name + ML.SLIDER]
    assert not left_j, f"{why}: the slider joint is left: {left_j}"
    left_o = [o.name for o in bpy.data.objects if o.get(TB.TAG) == uid or (lift_name and (
        o.name.startswith(TB.HANG + lift_name) or o.name.startswith(ML.ANCHOR + lift_name)))]
    assert not left_o, f"{why}: hang / anchor empties are left: {left_o}"
    box = bpy.data.objects[box_name]
    cons = [c.name for c in box.constraints if c.type == "CHILD_OF"]
    assert not cons, f"{why}: Child Of constraints are left on the beam: {cons}"
    assert not [x for x in ML.lifts(sc) if x.uid == uid], f"{why}: the lift item is still in the plan"
    _upd()
    off = float(np.max(np.abs(np.array(box.matrix_world, float) - rest)))
    assert off < 1e-5, f"{why}: the beam is not back where it stood (off by {off:.6f})"


# ---------------------------------------------------------------------------------------------------------------------
# reopen

def test_reopen_keeps_shares_event_names_drivers_and_the_bars():
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc, rest = d["sc"], d["rest"]
    it = _it(sc, d["it_name"])
    ck = ML.check(sc, it)
    assert ck.events, "Check found no events"
    ids = [e.data["id"] for e in ck.events]
    ML.rename_event(sc, it, ids[0], "Beam free of the ground")
    PCTS = (3.0, 17.25, 33.3, 50.0, 64.8, 91.1, 100.0)
    lift = ML.core_lift(sc, it)
    before = {p: dict(lift.moment(p).share) for p in PCTS}
    bars_before = {p: ML.readout(sc, it, p) for p in PCTS}
    assert all(bars_before.values()), "the share bars are empty right after Propose"
    _set(sc, it, 40.0)

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "reopen.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    BL.forget()
    it = _it(sc, d["it_name"])

    # the user's name of the event is kept, also after a new Check
    names = {e.event: e.name for e in it.events}
    assert names.get(ids[0]) == "Beam free of the ground", f"event names after reopen: {names}"
    ML.check(sc, it)
    it = _it(sc, d["it_name"])
    names = {e.event: e.name for e in it.events}
    assert names.get(ids[0]) == "Beam free of the ground", f"event names after reopen + Check: {names}"
    assert "Beam free of the ground" in [s.name for s in ML.master_of(sc, it).stops], \
        "the renamed event is not a stop of the master after reopen + Check"

    # the same shares (within 0.1 % of the load's mass)
    again = ML.core_lift(sc, it)
    for p in PCTS:
        sh = again.moment(p).share
        for k, v in before[p].items():
            assert abs(sh[k] - v) / MASS * 100.0 <= 0.1, \
                f"share of {k} at {p} % after reopen: {sh[k]:.1f} kg, before {v:.1f} kg"

    # the load is still on its drivers: the slider moves it as the played hang
    worst = 0.0
    for p in (0.0, 12.0, 40.0, 77.0, 100.0):          # the table's samples (between them: its own test)
        _set(sc, it, p)
        worst = max(worst, _box_off(sc, d["box"], rest, again.moment(p).poses[0]))
    assert worst < 0.001, f"after reopen the beam is {worst * 1000:.2f} mm off the played hang at a sample"
    emp = ML.hang_empty(sc, it)
    assert emp is not None and emp.animation_data is not None and len(emp.animation_data.drivers) == 7, \
        "the hang empty lost its 7 table drivers in the save"

    # the share bars: made again by the scheduled job (inline in a background Blender), then by remake
    if not ML.readout(sc, it, 50.0):
        TB.schedule(sc, it)
    got = ML.readout(sc, it, 50.0)
    assert got, "readout is still empty after the scheduled job ran"
    assert TB.remake(sc, it), "remake refused a lift that plays"
    it = _it(sc, d["it_name"])
    for p in PCTS:
        now = {k: kg for k, kg, *_ in ML.readout(sc, it, p)}
        for k, kg, *_ in bars_before[p]:
            assert abs(now[k] - kg) / MASS * 100.0 <= 0.1, \
                f"bar of {k} at {p} % after reopen: {now[k]:.1f} kg, before {kg:.1f} kg"


# ---------------------------------------------------------------------------------------------------------------------
# the master renamed, a generated motion renamed / edited / deleted

def test_master_renamed_is_still_found_untouched_and_takes_the_stops():
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc = d["sc"]
    it = _it(sc, d["it_name"])
    m = ML.master_of(sc, it)
    m.name = "My own tandem slider"
    it = _it(sc, d["it_name"])
    m2 = ML.master_of(sc, it)
    assert m2 is not None and m2.name == "My own tandem slider", "the renamed master is not found"
    assert ML.slider_of(sc, it) is not None, "the slider joint is not found after the master was renamed"
    assert not ML.touched(sc, it), "renaming the master counts as touching a generated motion"
    assert not ML.problems(sc, it), f"problems after renaming the master: {ML.problems(sc, it)}"
    ck = ML.check(sc, it)
    m2 = LMA.find(sc, "My own tandem slider")
    assert m2 is not None and m2.made_by == it.uid
    stops = [s.name for s in m2.stops]
    for e in ck.events:
        assert e.name in stops, f"Check did not set the event “{e.name}” as a stop of the renamed master: {stops}"
    ML.rename_event(sc, it, ck.events[0].data["id"], "Free")
    assert "Free" in [s.name for s in LMA.find(sc, "My own tandem slider").stops]
    # the renamed master still plays the lift
    lift = ML.core_lift(sc, it)
    _set(sc, it, 60.0)
    off = _box_off(sc, d["box"], d["rest"], lift.moment(60.0).poses[0])
    assert off < 0.001, f"the renamed master moves the beam {off * 1000:.2f} mm off the played hang"
    # the editor's Delete on the renamed master asks, and deletes the lift
    assert ML.master_question(sc, LMA.find(sc, "My own tandem slider")), "no question for the renamed master"


def test_a_generated_motion_edited_is_touched_and_said():
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc = d["sc"]
    it = _it(sc, d["it_name"])
    master = ML.master_of(sc, it)
    kid = next(m for m in ML.generated(sc, it) if m.name != master.name)
    assert not ML.touched(sc, it)
    r = next(r for r in kid.rows if r.kind == "JOINT")
    r.v1 = r.v1 + 0.05                               # the user changes one row's value at 100 %
    assert ML.touched(sc, it), "a generated crane motion edited by hand is not 'touched'"
    probs = ML.problems(sc, it)
    assert probs and all(isinstance(p, str) and " " in p for p in probs), \
        f"problems do not say in words that a crane's motion was changed: {probs}"


def test_a_generated_motion_renamed_still_plays_or_is_said():
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc = d["sc"]
    it = _it(sc, d["it_name"])
    master = ML.master_of(sc, it)
    kid = next(m for m in ML.generated(sc, it) if m.name != master.name)
    kid.name = kid.name + " (mine)"
    it = _it(sc, d["it_name"])
    lift = ML.core_lift(sc, it)
    _set(sc, it, 0.0)
    m = _set(sc, it, 50.0)
    want = lift.joint_values(50.0)
    have = A._app_values(sc, want)
    off = max(abs(have[k].get(jn, v) - v) for k in want for jn, v in want[k].items())
    if off > 1e-3:
        assert ML.touched(sc, it) or ML.problems(sc, it), \
            (f"after a crane motion was renamed the master plays the cranes {off:.3f} off and nothing says so "
             f"(master rows: {[r.child for r in m.rows if r.kind == 'LEAD']})")


def test_a_generated_motion_deleted_is_said():
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc = d["sc"]
    it = _it(sc, d["it_name"])
    master = ML.master_of(sc, it)
    kid = next(m for m in ML.generated(sc, it) if m.name != master.name)
    gone_name = kid.name
    i = next(i for i, m in enumerate(sc.fresing.lead_motions) if m.name == gone_name)
    LMA.remove(sc, i)
    it = _it(sc, d["it_name"])
    assert ML.master_of(sc, it) is not None, "deleting a crane's motion lost the master"
    probs = ML.problems(sc, it)
    assert any("deleted" in p or "gone" in p or gone_name in p for p in probs), \
        f"a deleted crane motion ({gone_name}) is not said: {probs}"
    assert ML.touched(sc, it), "a deleted crane motion does not count as touched"


def test_a_generated_motion_deleted_then_delete_cleans_up():
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc = d["sc"]
    it = _it(sc, d["it_name"])
    master = ML.master_of(sc, it)
    kid = next(m for m in ML.generated(sc, it) if m.name != master.name)
    LMA.remove(sc, next(i for i, m in enumerate(sc.fresing.lead_motions) if m.name == kid.name))
    it = _it(sc, d["it_name"])
    ML.remove(sc, it)
    _everything_gone(sc, d["uid"], d["box"], d["rest"], "Delete after a crane motion was deleted", d["it_name"])


# ---------------------------------------------------------------------------------------------------------------------
# a crane taken out of the plan

def _crane_out(name="West", at=50.0):
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc = d["sc"]
    it = _it(sc, d["it_name"])
    _set(sc, it, at)
    BL.remove(sc, next(c for c in BL.plan(sc).cranes if c.name == name))
    _upd()
    return d, sc


def _at_rest(d, why):
    box = bpy.data.objects[d["box"]]
    _upd()
    off = float(np.max(np.abs(np.array(box.matrix_world, float) - d["rest"])))
    assert off < 1e-5, f"{why}: the beam is not at rest (off by {off:.4f} m)"


def test_a_crane_taken_out_leaves_the_lift_said_and_the_load_at_rest():
    BL, RG, ML, LMA, joints, TB = _mods()
    d, sc = _crane_out()
    it = _it(sc, d["it_name"])
    assert len(ML.lifts(sc)) == 1, "the lift went with its crane"
    probs = ML.problems(sc, it)
    assert any("West" in p for p in probs), f"problems do not name the crane taken out: {probs}"
    for p in (0.0, 50.0, 100.0):
        if ML.master_of(sc, it) is not None:
            _set(sc, it, p)
        _at_rest(d, f"with a crane taken out, slider at {p} %")
    it = _it(sc, d["it_name"])
    try:
        TB.schedule(sc, it)                         # the table job (after a reopen / touch-up)
    except Exception as ex:  # noqa: BLE001
        pytest.fail(f"the table job raised with a crane taken out: {ex!r}")
    _at_rest(d, "the table job ran with a crane taken out")
    ML.after_model_update(sc)
    _at_rest(d, "a model update with a crane taken out")


def test_a_crane_taken_out_propose_refuses_in_words_and_leaves_the_load_at_rest():
    BL, RG, ML, LMA, joints, TB = _mods()
    d, sc = _crane_out()
    it = _it(sc, d["it_name"])
    with pytest.raises(Exception) as e:
        ML.propose(sc, it, ML.saved_poses(it))
    assert "West" in str(e.value), f"Propose refused without naming the crane: {e.value!r}"
    _at_rest(d, "Propose refused (crane taken out) but hung the load on the lift again (lifting_multi.propose's "
                "except re-attaches)")
    it = _it(sc, d["it_name"])
    try:
        res = bpy.ops.fresing.multi_propose(lift=it.name)
    except RuntimeError as ex:
        res = {"CANCELLED"}
        assert "West" in str(ex), f"the Propose button refused without naming the crane: {ex}"
    assert res != {"FINISHED"}, "the Propose button ran with a crane taken out"
    _at_rest(d, "the Propose button refused (crane taken out) but hung the load again")


def test_a_crane_taken_out_then_delete_cleans_up_everything():
    BL, RG, ML, LMA, joints, TB = _mods()
    d, sc = _crane_out()
    it = _it(sc, d["it_name"])
    ML.remove(sc, it)
    _everything_gone(sc, d["uid"], d["box"], d["rest"], "Delete after a crane was taken out", d["it_name"])


def test_a_crane_taken_out_then_reopened_stays_at_rest():
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc, rest = d["sc"], d["rest"]
    it = _it(sc, d["it_name"])
    _set(sc, it, 70.0)
    BL.remove(sc, next(c for c in BL.plan(sc).cranes if c.name == "East"))
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "crane_gone.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    BL.forget()
    it = _it(sc, d["it_name"])
    try:
        TB.schedule(sc, it)                         # what after_load runs in the UI
    except Exception as ex:  # noqa: BLE001
        pytest.fail(f"the table job after a reopen raised with a crane taken out: {ex!r}")
    _upd()
    box = bpy.data.objects[d["box"]]
    off = float(np.max(np.abs(np.array(box.matrix_world, float) - rest)))
    assert off < 1e-5, f"after a reopen the lift with a crane taken out carries the load again (off {off:.4f} m)"
    assert any("East" in p for p in ML.problems(sc, it))


def test_propose_again_with_the_slider_at_50_percent_measures_the_load_at_rest():
    """A second Propose (the user changed a limit, or touched a motion) while the master stands at 50 %: the load must
    be measured where it stood, not where it hangs."""
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc, rest = d["sc"], d["rest"]
    it = _it(sc, d["it_name"])
    share1 = dict(ML.core_lift(sc, it).moment(30.0).share)
    _set(sc, it, 50.0)
    ML.propose(sc, it, ML.saved_poses(it))
    _upd()
    it = _it(sc, d["it_name"])
    _at_rest(d, "Propose again at 50 %, then the slider at 0 %")
    lift = ML.core_lift(sc, it)
    for k, v in share1.items():
        sh = lift.moment(30.0).share[k]
        assert abs(sh - v) / MASS * 100.0 <= 0.1, \
            f"Propose again at 50 % changed {k}'s share at 30 %: {sh:.0f} / {v:.0f} kg"
    _set(sc, it, 100.0)
    off = _box_off(sc, d["box"], rest, lift.moment(100.0).poses[0])
    assert off < 0.001, (f"Propose again with the slider at 50 %: at 100 % the beam is {off * 1000:.0f} mm off the "
                         "played hang (the table was made from the load measured where it hung, not at rest)")
    cog = BL.cog_world(BL.plan(sc).loads[d["load"]])
    assert cog[1] == pytest.approx(3.0, abs=0.05), f"after Propose again the beam ends at y = {cog[1]:.3f} m, not 3 m"


def test_a_crane_joint_the_lift_has_no_row_for_is_put_back_by_the_master_or_said():
    """A lift that only hoists (no slew rows): the user slews a crane by hand afterwards (a pose, a joint step, another
    lift on the same cranes). DESIGN §4.9: "the master's 0 % puts them there anyway". Then the master must put the
    slew back – or the lift must say that the cranes stand elsewhere: the load is drawn from its table, not from the
    hooks."""
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed("lift only")
    sc = d["sc"]
    it = _it(sc, d["it_name"])
    west = next(c for c in BL.plan(sc).cranes if c.name == "West")
    _set(sc, it, 50.0)
    planned = dict(BL.values(sc, west))
    _set(sc, it, 0.0)
    v = BL.values(sc, west)
    BL.set_values(sc, west, {"Slew": v["Slew"] + 5.0})
    _upd()
    it = _it(sc, d["it_name"])
    _set(sc, it, 0.0)
    _set(sc, it, 50.0)
    now = BL.values(sc, west)
    off_deg = abs(now["Slew"] - planned["Slew"])
    played = ML.core_lift(sc, it).moment(50.0)
    off_m = _box_off(sc, d["box"], d["rest"], played.poses[0])
    if off_deg > 1e-3 or off_m > 0.001:
        assert ML.touched(sc, it) or ML.problems(sc, it), \
            (f"West slewed 5° by hand: the master at 50 % leaves it {off_deg:.2f}° off the plan, the beam is drawn "
             f"{off_m * 1000:.0f} mm off the hang the hooks give (ropes {max(played.angle.values()):.1f}° off plumb) "
             f"and nothing says so (touched False, no problem)")


# ---------------------------------------------------------------------------------------------------------------------
# Delete: the button, the editor's Delete on the master

def test_delete_by_the_button_and_by_the_editor():
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc = d["sc"]
    it = _it(sc, d["it_name"])
    _set(sc, it, 55.0)
    assert bpy.ops.fresing.multi_remove(lift=it.name) == {"FINISHED"}
    _everything_gone(sc, d["uid"], d["box"], d["rest"], "fresing.multi_remove", d["it_name"])

    d = _proposed()
    sc = d["sc"]
    it = _it(sc, d["it_name"])
    _set(sc, it, 55.0)
    m = ML.master_of(sc, it)
    m.name = "Renamed by the user"
    s = sc.fresing
    s.lead_index = next(i for i, x in enumerate(s.lead_motions) if x.name == "Renamed by the user")
    assert bpy.ops.fresing.lead_remove() == {"FINISHED"}
    _everything_gone(sc, d["uid"], d["box"], d["rest"], "the editor's Delete on the (renamed) master",
                     d["it_name"])


# ---------------------------------------------------------------------------------------------------------------------
# scripts off and a Build

def test_only_simple_expression_drivers_and_a_build_keeps_the_load_on_the_hang():
    BL, RG, ML, LMA, joints, TB = _mods()
    from fresing_render.blender import animation
    d = _proposed()
    sc, rest = d["sc"], d["rest"]
    it = _it(sc, d["it_name"])
    slider = ML.slider_of(sc, it)
    mine = {o.name for o in TB.tagged(it)} | {d["box"]} | {o.name for objs in ML.body_objects(sc, it) for o in objs}
    if slider is not None and slider.motion is not None:
        mine.add(slider.motion.name)
    # any driver in the file that reads one of the lift's objects counts too
    bad, n = [], 0
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if ad is None:
            continue
        for fc in ad.drivers:
            reads = {t.id.name for v in fc.driver.variables for t in v.targets if t.id is not None}
            if ob.name in mine or reads & mine:
                n += 1
                if fc.driver.type == "SCRIPTED" and not fc.driver.is_simple_expression:
                    bad.append(f"{ob.name}.{fc.data_path}[{fc.array_index}]: {fc.driver.expression!r}")
    assert n >= 7, f"only {n} drivers carry the lift's load"
    assert not bad, f"drivers that need Python (scripts off breaks them): {bad}"

    lift = ML.core_lift(sc, it)
    master = _set(sc, it, 0.0)
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = sc.fresing.animations[sc.fresing.animations_index]
    a.fps = "25"
    b = LMA.add_step(sc, a, master, 0.0, 100.0, start=0.0, seconds=8.0, use_from=True)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    j = ML.slider_of(sc, it)
    f0, f1 = animation.frame_of(a, b.start), animation.frame_of(a, b.start + b.duration)
    worst, at = 0.0, None
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        p = joints.get_value(j) * 100.0
        off = _box_off(sc, d["box"], rest, lift.moment(p).poses[0])
        if off > worst:
            worst, at = off, (f, p)
    assert worst < 0.005, f"built frames: the beam is {worst * 1000:.2f} mm off the played hang (frame, %) {at}"
    animation.clear_keys(sc)


# ---------------------------------------------------------------------------------------------------------------------
# between the table's samples

@pytest.mark.parametrize("recipe", ["travel", "lift only"])
def test_the_load_within_1_mm_of_the_played_hang_at_quarter_percent_steps(recipe):
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed(recipe)
    sc, rest = d["sc"], d["rest"]
    it = _it(sc, d["it_name"])
    lift = ML.core_lift(sc, it)
    worst, at = 0.0, None
    for p in np.arange(0.0, 100.0001, 0.25):
        _set(sc, it, float(p))
        off = _box_off(sc, d["box"], rest, lift.moment(float(p)).poses[0])
        if off > worst:
            worst, at = off, float(p)
    assert worst < 0.001, (f"{recipe}: the beam (its corners) is {worst * 1000:.2f} mm off the played hang at "
                           f"{at} % of the slider")


# ---------------------------------------------------------------------------------------------------------------------
# Rigging's Hang on the hook

def test_rigging_hang_refuses_a_load_in_a_lift():
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc = d["sc"]
    it = _it(sc, d["it_name"])
    L = BL.plan(sc)
    ld = L.loads[d["load"]]
    crane = next(c for c in L.cranes if c.name == "West")
    with pytest.raises(ValueError) as e:
        RG.hang(sc, crane, ld)
    assert it.name in str(e.value), f"the refusal does not name the lift: {e.value}"
    L.load_index = next(i for i, x in enumerate(L.loads) if x.name == d["load"])
    L.crane_index = next(i for i, x in enumerate(L.cranes) if x.name == "West")
    assert not bpy.ops.fresing.lifting_hang.poll(), "Hang on the hook can be pressed for a load in a lift"
    assert ML.refusal(sc, ld) and it.name in ML.refusal(sc, ld)
    # nothing of a single hang came on the beam
    box = bpy.data.objects[d["box"]]
    assert all(c.name.startswith(TB.CON) for c in box.constraints if c.type == "CHILD_OF"), \
        [c.name for c in box.constraints]


# ---------------------------------------------------------------------------------------------------------------------
# two lifts, a second lift on one load, 4 cranes

def _beam_2(sc, at):
    BL, RG, *_ = _mods()
    from mathutils import Vector
    ld = BL.new_box(sc, (9.0, 0.6, 1.0), 12.0, location=at, name="Beam 2")
    _upd()
    box = ld.box
    RG.add_point(sc, ld, box, np.array(box.matrix_world @ Vector((-4.0, 0.0, 1.0))))
    RG.add_point(sc, ld, box, np.array(box.matrix_world @ Vector((4.0, 0.0, 1.0))))
    for p in ld.points:
        p.length = 5.0
    return ld


def test_two_lifts_in_one_project_a_second_lift_on_one_load_and_four_cranes_refused():
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc = d["sc"]
    L = BL.plan(sc)
    n0 = len(ML.lifts(sc))
    lift1 = ML.core_lift(sc, _it(sc, d["it_name"]))        # lift 1 as proposed (its table is this)

    # a second lift on the same load: refused in words, nothing added
    cr = [c for c in L.cranes if c.name in ("West", "East")]
    with pytest.raises(ValueError) as e:
        ML.add(sc, L.loads[d["load"]], cr)
    assert d["it_name"] in str(e.value), f"the refusal does not name the lift the load is in: {e.value}"
    assert len(ML.lifts(sc)) == n0

    # a second load, its own lift on the same cranes
    ld2 = _beam_2(sc, (0.0, 4.0, 0.0))
    rest2 = np.array(ld2.box.matrix_world, float)
    box2 = ld2.box.name
    L = BL.plan(sc)
    it2 = ML.add(sc, L.loads["Beam 2"], [c for c in L.cranes if c.name in ("West", "East")], "Second beam")
    ML.hold(it2, ld2.points[0].name, "West")
    ML.hold(it2, ld2.points[1].name, "East")
    name2 = it2.name
    it2 = _it(sc, name2)
    lift2 = ML.core_lift(sc, it2, with_motions=False)
    pr2 = ML.propose(sc, it2, MM.tandem_poses(lift2, lift_by=1.0))
    assert not pr2.problems, pr2.problems
    it1, it2 = _it(sc, d["it_name"]), _it(sc, name2)
    assert it1.uid != it2.uid
    assert ML.master_of(sc, it1).name != ML.master_of(sc, it2).name
    assert ML.slider_of(sc, it1).name != ML.slider_of(sc, it2).name
    assert ML.hang_empty(sc, it1).name != ML.hang_empty(sc, it2).name
    # each slider moves its own load only (judged against each lift's played hang right after its Propose: the
    # shared cranes' joints a lift has no row for are the other fault, test_a_crane_joint_the_lift_has_no_row_for…)
    lift2 = ML.core_lift(sc, it2)
    _set(sc, it1, 0.0)
    _set(sc, it2, 100.0)
    assert _box_off(sc, box2, rest2, lift2.moment(100.0).poses[0]) < 0.001
    assert _box_off(sc, d["box"], d["rest"], lift1.moment(0.0).poses[0]) < 0.001, \
        "lift 2's slider moved lift 1's load"
    # deleting lift 1 leaves lift 2 whole
    ML.remove(sc, it1)
    _everything_gone(sc, d["uid"], d["box"], d["rest"], "Delete of lift 1 with lift 2 standing",
                     d["it_name"])
    it2 = _it(sc, name2)
    assert ML.master_of(sc, it2) is not None and ML.slider_of(sc, it2) is not None and \
        ML.hang_empty(sc, it2) is not None, "deleting lift 1 took parts of lift 2"
    _set(sc, it2, 50.0)
    assert _box_off(sc, box2, rest2, lift2.moment(50.0).poses[0]) < 0.001, "lift 2's table changed with lift 1's Delete"

    # four cranes: refused in words
    c3 = BL.place(bpy.context, os.path.join(T.DATA, "lifting", "AT-100"), (-6.0, 12.0, 0.0), math.pi, "North")
    c4 = BL.place(bpy.context, os.path.join(T.DATA, "lifting", "AT-100"), (6.0, 12.0, 0.0), math.pi, "South")
    del c3, c4
    ld3 = BL.new_box(sc, (2.0, 2.0, 2.0), 4.0, location=(20.0, 0.0, 0.0), name="Block")
    L = BL.plan(sc)
    n = len(ML.lifts(sc))
    with pytest.raises(ValueError) as e:
        ML.add(sc, L.loads[ld3.name], list(L.cranes)[:4])
    assert str(e.value) == MM.refused_words(4), f"4 cranes refused with {e.value!r}"
    assert len(ML.lifts(sc)) == n


# ---------------------------------------------------------------------------------------------------------------------
# a model update (the hooks around it; the load's box moved at rest between them)

def test_a_model_update_takes_the_load_off_and_hangs_it_again_on_a_new_table():
    BL, RG, ML, LMA, joints, TB = _mods()
    d = _proposed()
    sc, rest = d["sc"], d["rest"]
    it = _it(sc, d["it_name"])
    _set(sc, it, 50.0)
    box = bpy.data.objects[d["box"]]
    ML.before_model_update(sc)
    _upd()
    off = float(np.max(np.abs(np.array(box.matrix_world, float) - rest)))
    assert off < 1e-5, f"before a model update the load is not at rest (off {off:.4f} m)"

    # nothing moved: after the update the load hangs as before
    ML.after_model_update(sc)
    _upd()
    it = _it(sc, d["it_name"])
    lift = ML.core_lift(sc, it)
    off = _box_off(sc, d["box"], rest, lift.moment(50.0).poses[0])
    assert off < 0.001, (f"before + after a model update (nothing moved): the beam is {off * 1000:.0f} mm off the "
                         "played hang at 50 % (the new table was made from the load measured where it hangs)")

    # the part came 0.2 m further along x in the new revision
    ML.before_model_update(sc)
    _upd()
    box.location.x += 0.2
    _upd()
    rest2 = np.array(box.matrix_world, float)
    ML.after_model_update(sc)
    _upd()
    it = _it(sc, d["it_name"])
    lift2 = ML.core_lift(sc, it)
    worst, at = 0.0, None
    for p in (0.0, 10.0, 37.5, 50.0, 82.25, 100.0):
        _set(sc, it, p)
        o = _box_off(sc, d["box"], rest2, lift2.moment(p).poses[0])
        if o > worst:
            worst, at = o, p
    assert worst < 0.001, f"after a model update the beam is {worst * 1000:.2f} mm off the new hang at {at} %"


# ---------------------------------------------------------------------------------------------------------------------
# the share bars

class _Layout:
    """A stand-in for a UILayout: every call is written down and gives another stand-in."""

    def __init__(self, log):
        object.__setattr__(self, "log", log)

    def __getattr__(self, name):
        def call(*_a, **_k):
            self.log.append(name)
            return _Layout(self.log)
        return call

    def __setattr__(self, name, value):
        self.log.append("=" + name)


def test_the_share_bars():
    BL, RG, ML, LMA, joints, TB = _mods()
    from fresing_render.blender import ui_lifting_multi as U
    d = _proposed()
    sc = d["sc"]
    it = _it(sc, d["it_name"])

    # a lead motion of the user's own: nothing drawn
    own = LMA.add(sc, "Boom up by hand")
    log = []
    assert not U.draw_shares(_Layout(log), sc, own), "share bars drawn under a lead motion that is no lift"
    assert not log, f"the layout was touched for a lead motion that is no lift: {log}"
    for m in ML.generated(sc, it):
        if m.name != ML.master_of(sc, it).name:
            log = []
            assert not U.draw_shares(_Layout(log), sc, m), f"share bars drawn under the crane motion {m.name}"

    # the master: drawn, read-only (no buttons), fast
    it = _it(sc, d["it_name"])
    master = ML.master_of(sc, it)
    for p in (0.0, 12.3, 50.0, 99.9):
        master.position = p
        log = []
        assert U.draw_shares(_Layout(log), sc, master), f"no share bars under the master at {p} %"
        assert "operator" not in log, "the share bars draw a button (they must be read-only for the Client view)"
        assert U.TIMING["last_ms"] < 1.0, f"a draw of the share bars took {U.TIMING['last_ms']:.2f} ms"
    t0 = time.perf_counter()
    for _ in range(200):
        U.draw_shares(_Layout([]), sc, master)
    per = (time.perf_counter() - t0) * 1000.0 / 200
    assert per < 1.0, f"a draw of the share bars takes {per:.3f} ms"

    # rows: shares add to 1; readout fast and the same crane names
    for p in (0.0, 0.5, 1.0, 33.3, 50.0, 87.6, 100.0):
        rs = U.rows(sc, it, p)
        assert rs, f"no rows at {p} %"
        assert sum(r[2] for r in rs) == pytest.approx(1.0, abs=1e-9), f"shares at {p} % add to {sum(r[2] for r in rs)}"
        assert {r[0] for r in rs} == {"West", "East"}
    t0 = time.perf_counter()
    for i in range(1000):
        ML.readout(sc, it, (i * 0.137) % 100.0)
    per = (time.perf_counter() - t0) * 1000.0 / 1000
    assert per < 1.0, f"readout takes {per:.3f} ms a call"
    # readout follows the played shares (kg) at sample and off-sample values
    lift = ML.core_lift(sc, it)
    for p in (25.0, 50.0, 62.37):
        sh = lift.moment(p).share
        for k, kg, *_ in ML.readout(sc, it, p):
            assert abs(kg - sh[k]) / MASS * 100.0 <= 0.5, f"bar of {k} at {p} %: {kg:.0f} kg, played {sh[k]:.0f} kg"
