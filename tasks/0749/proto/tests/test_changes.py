"""Study 0749, part A – the change list proved on real projects (bpy module, the app's own functions).

One part taken back with everything else unchanged · a user's value survives a second helper run · where "whose
value is it?" fails · which lasting ids survive what · sizes · two candidates and two levels · what leaves with the
project · time on the stress model. Numbers go to ``tasks/0749/results/a_*.json`` (4-core web machine, bpy module).
"""
import json
import math
import os
import time

import pytest

import changes_bpy as CB
import plans                      # study 0593's stand-in requests (tasks/0593/proto)
import projects
import things_bpy as TB
from review import changes as C
from review import store as S
from review import things as T

RESULTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "results"))
STRESS = os.environ.get("FR0749_STRESS", "/tmp/claude-0/s/651005441015/scratchpad/stress")
WHO = {"id": "w-5b21c0de", "name": "Sebastian"}
DEG = math.radians


def save_result(name: str, data) -> None:
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, name), "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False, default=str)
        fh.write("\n")


def review(scene, tmp_path, name="p") -> CB.Review:
    return CB.Review(scene, S.Store(str(tmp_path / f"{name}_review"), WHO))


def J(name):
    import bpy
    from fresing_render.blender import joints
    return joints.find(bpy.context.scene, name)


def keyed(v):
    """Lists of named things as {name: thing}, so 'the trolley is gone' is one missing key and not a shifted list."""
    if isinstance(v, dict):
        return {k: keyed(x) for k, x in v.items()}
    if isinstance(v, list):
        names = [x.get("name") if isinstance(x, dict) else None for x in v]
        if v and all(isinstance(n, str) and n for n in names) and len(set(names)) == len(names):
            return {f"<{n}>": keyed(x) for n, x in zip(names, v)}
        return [keyed(x) for x in v]
    return v


def subtree(scene, top_names) -> set:
    """Names of the objects ``top_names`` and everything under them."""
    kids = CB._children(scene)
    out, todo = set(), [scene.objects[n] for n in top_names]
    while todo:
        o = todo.pop()
        if o.name not in out:
            out.add(o.name)
            todo += kids.get(o.name, [])
    return out


def moved_by(scene, joint: str) -> set:
    """Names of every object the joint moves (its own helpers and what rides on it included)."""
    from fresing_render.blender import joints
    j = joints.find(scene, joint)
    return subtree(scene, [o.name for o in joints.moved_objects(scene, j)] + [j.motion.name])


def same_places(a: dict, b: dict, skip=(), tol=2e-6) -> list:
    """Objects (in both) whose world matrix differs between two ``places`` dicts."""
    bad = []
    for name in a:
        if name in b and name not in skip and CB.differences(a[name], b[name], tol):
            bad.append(name)
    return bad


CRANE_POSES = {"cad": {}, "boom30": {"Boom": DEG(30)}}
GANTRY_POSES = {"cad": {}, "z_car": {"Z": -0.1, "Carousel": DEG(45)},
                "y_z_car": {"Y": -0.4, "Z": -0.1, "Carousel": DEG(45)}}


def crane_run(tmp_path, name="crane", skip=(), build=False, req=None):
    sc = CB.fresh_import("crane")
    rv = review(sc, tmp_path, name)
    out = CB.run_plan(rv, req or plans.R2, skip=skip, build=build)
    assert not out["refused"], out["refused"]
    return sc, rv, out


# ================================================================================================ 1. take back one part
def test_crane_the_trolley_is_taken_back_and_everything_else_is_unchanged(tmp_path):
    """Brief A3 / Done when: take back the trolley, the boom stays right – every other value compared."""
    sc, rv, out = crane_run(tmp_path)
    s = sc.fresing
    assert [j.name for j in s.joints] == ["Boom", "Trolley"] and len(s.cylinders) == 1
    rid = out["made"]["Trolley"]
    trolley_parts = moved_by(sc, "Trolley")
    before = CB.snapshot(sc, CRANE_POSES)

    # what hangs on it is listed FIRST, and nothing has changed yet
    first = rv.list_first(rid)
    assert first["says"] == "also goes: 1 animation step"
    assert [h["thing"]["name"] for h in first["hangs"] if h["does"] == "goes" and not h.get("silent")] == \
        ["The trolley runs out 1.5 m"]
    assert CB.differences(before, CB.snapshot(sc, CRANE_POSES)) == []

    took = rv.take_back(rid)
    assert took["says"] == first["says"] and not took["asks"]
    assert len(took["took_back"]) == 5            # the step, the trolley's three limit values, the joint itself
    assert [w for w, _t in rv.log] == ["removed", "removed"]
    after = CB.snapshot(sc, CRANE_POSES)

    # 1. the app's own plain description of every other joint and of the cylinder: the same
    assert set(before["specs"]) - set(after["specs"]) == {"Trolley"}
    for name in after["specs"]:
        assert CB.differences(before["specs"][name], after["specs"][name]) == [], name
    assert CB.differences(before["cylinders"], after["cylinders"]) == []
    # 2. every setting of the project (all of scene.fresing): only the trolley and its step are gone
    diff = CB.differences(keyed(before["settings"]), keyed(after["settings"]))
    assert sorted(d.split(":")[0] for d in diff) == [
        "animations.<Boom and trolley>.blocks.<The trolley runs out 1.5 m>", "joints.<Trolley>"], diff
    # 3. every object's place, at the CAD pose and with the boom at 30°
    gone = set(before["objects"]) - set(after["objects"])
    assert gone == {"Joint Trolley", "Joint Trolley (motion)"}
    assert same_places(before["places"]["cad"], after["places"]["cad"]) == []
    moved = same_places(before["places"]["boom30"], after["places"]["boom30"])
    assert moved and set(moved) <= trolley_parts          # only the trolley's own parts: they no longer ride along
    # 4. parents, local matrices and the app's tags of every other object
    for name, ob in after["objects"].items():
        if name not in trolley_parts:
            assert CB.differences(before["objects"][name], ob) == [], name
    # the list says so
    st = {r["title"]: r for r in rv.status()}
    assert st["New sliding joint 'Trolley' on TROLLEY.ASM"]["says"] == "taken back – removed again"
    assert st["Trolley: furthest position 1750 mm"]["says"] == "taken back with its joint"
    assert st["New turning joint 'Boom' on BOOM.ASM"]["says"] == "made"
    assert st["Boom: highest angle 37.6° (the rod fully out)"]["whose"] == C.STANDS


def test_crane_after_the_take_back_the_project_is_as_if_the_trolley_was_never_made(tmp_path):
    """Stronger: the same request with the trolley's records skipped gives the same project, value for value."""
    sc, rv, out = crane_run(tmp_path, "with")
    rv.take_back(out["made"]["Trolley"])
    got = CB.snapshot(sc, CRANE_POSES)
    sc2, rv2, out2 = crane_run(tmp_path, "without", skip=("Trolley",))
    assert [r["state"] for r in rv2.records() if "Trolley" in r["title"]] == ["skipped"] * 2    # the joint, its step
    ref = CB.snapshot(sc2, CRANE_POSES)
    assert CB.differences(keyed(ref["settings"]), keyed(got["settings"])) == []
    assert CB.differences(ref["specs"], got["specs"]) == []
    assert CB.differences(ref["cylinders"], got["cylinders"]) == []
    assert CB.differences(ref["places"], got["places"]) == []
    assert CB.differences(ref["objects"], got["objects"]) == []


def test_crane_put_back_after_a_take_back_gives_the_first_project_again(tmp_path):
    """Apply again after a take-back: the joint is made again from its stored description, with the same id."""
    sc, rv, out = crane_run(tmp_path)
    poses = dict(CRANE_POSES, both={"Boom": DEG(20), "Trolley": 1.0})
    before = CB.snapshot(sc, poses)
    jid = J("Trolley").motion[TB.JOINT_ID]
    took = rv.take_back(out["made"]["Trolley"])
    assert J("Trolley") is None
    done = rv.put_back_all(took)
    # repair round (A9): the joint and its step are put back; the joint's own three values (limits on, shortest,
    # furthest) come back WITH it – its description kept them – so they are not written a second time
    assert len(done) == 2 and J("Trolley").motion[TB.JOINT_ID] == jid
    after = CB.snapshot(sc, poses)
    assert CB.differences(keyed(before["settings"]), keyed(after["settings"])) == []
    assert CB.differences(before["specs"], after["specs"]) == []
    assert CB.differences(before["places"], after["places"]) == []
    assert all(r["whose"] == C.STANDS for r in rv.status() if "Trolley" in r["title"])


@pytest.mark.parametrize("axis", ["X", "Carousel"])
def test_gantry_one_axis_is_taken_back_and_the_others_stay_right(tmp_path, axis):
    sc = CB.fresh_import("gantry")
    rv = review(sc, tmp_path)
    out = CB.run_plan(rv, plans.R3, build=False)
    assert not out["refused"] and [j.name for j in sc.fresing.joints] == ["Y", "X", "Z", "Carousel"]
    own = moved_by(sc, axis)
    before = CB.snapshot(sc, GANTRY_POSES)
    first = rv.list_first(out["made"][axis])
    # X's step is the second of four: the steps under it start earlier – said before anything is done
    assert first["says"] == ("also goes: 1 animation step · stays, but changes: 1 animation" if axis == "X"
                             else "also goes: 1 animation step")
    took = rv.take_back(out["made"][axis])
    assert [j.name for j in sc.fresing.joints] == [n for n in ("Y", "X", "Z", "Carousel") if n != axis]
    after = CB.snapshot(sc, GANTRY_POSES)
    for name in after["specs"]:
        assert CB.differences(before["specs"][name], after["specs"][name]) == [], name
    was, now = keyed(before["settings"]), keyed(after["settings"])
    steps_was = was["animations"]["<Every axis>"]["blocks"]
    step = next(k for k in steps_was if k.startswith(f"<{axis}:"))
    assert step not in now["animations"]["<Every axis>"]["blocks"] and f"<{axis}>" not in now["joints"]
    del steps_was[step], was["joints"][f"<{axis}>"]
    diff = CB.differences(was, now)
    if axis == "X":      # every OTHER setting is the same – but the two steps "after the one above" start 3 s earlier
        blocks = now["animations"]["<Every axis>"]["blocks"]
        assert len(diff) == 2 and all(d.endswith(">.start: 6.0 -> 3.0") or d.endswith(">.start: 9.0 -> 6.0")
                                      for d in diff), diff
        assert [round(b["start"], 3) for b in blocks.values()] == [0.0, 3.0, 6.0]
    else:
        assert diff == []
    assert set(before["objects"]) - set(after["objects"]) == {f"Joint {axis}", f"Joint {axis} (motion)"}
    # with the axis below it standing still, EVERY object is where it was – also what the taken-back axis moved
    assert same_places(before["places"]["cad"], after["places"]["cad"]) == []
    moved = same_places(before["places"]["z_car"], after["places"]["z_car"])
    if axis == "X":          # Z rode on X: it still slides the same way, and the carousel still turns
        assert moved == []
    else:                    # the carousel no longer turns: only ITS parts are elsewhere at "Carousel 45°"
        assert moved and set(moved) <= own
    # with Y moved: everything that the taken-back axis did not carry is where it was
    moved = same_places(before["places"]["y_z_car"], after["places"]["y_z_car"])
    assert set(moved) <= own, sorted(set(moved) - own)
    for name, ob in after["objects"].items():
        if name not in own:
            assert CB.differences(before["objects"][name], ob) == [], name
    assert len(took["took_back"]) == (5 if axis == "X" else 2)     # step + 3 limit values + joint; the carousel has none


def test_a_limit_is_taken_back_and_only_the_newest_record_of_a_value_can_be(tmp_path):
    """A ``set`` record taken back: the value from before is written with the joint's own property; nothing else
    changes. The helper wrote the boom's limits twice (37°, then 37.6° with the cylinder): the older one was replaced."""
    sc, rv, out = crane_run(tmp_path)
    st = {r["title"]: r for r in rv.status()}
    old, new = st["Boom: highest angle 37°"], st["Boom: highest angle 37.6° (the rod fully out)"]
    assert old["whose"] == C.REPLACED and old["says"] == "replaced by a later change – now 37.6°"
    assert new["whose"] == C.STANDS
    refused = rv.take_back(old["id"])
    assert refused["took_back"] == [] and "take that one back first" in refused["says"]
    before = CB.snapshot(sc, CRANE_POSES)
    took = rv.take_back(new["id"])
    assert took["took_back"] == [new["id"]] and took["hangs"] == []
    after = CB.snapshot(sc, CRANE_POSES)
    diff = CB.differences(keyed(before["settings"]), keyed(after["settings"]))
    assert [d.split(":")[0] for d in diff] == ["joints.<Boom>.rot_max"], diff
    assert abs(J("Boom").rot_max - DEG(37)) < 1e-6
    assert CB.differences(before["places"], after["places"]) == []
    st = {r["title"]: r for r in rv.status()}
    assert st["Boom: highest angle 37°"]["whose"] == C.STANDS            # the helper's first value stands again
    assert st["Boom: highest angle 37.6° (the rod fully out)"]["says"] == "taken back – 37° again"


def test_what_the_user_built_by_hand_on_the_helpers_joint_is_listed_and_goes_with_it(tmp_path):
    """He added a step on the helper's trolley and saved a pose: no record knows them – the project is asked."""
    import bpy
    from fresing_render.blender import states
    sc, rv, out = crane_run(tmp_path)
    s = sc.fresing
    s.animations_index, s.joints_index = 0, 1
    assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}       # the + button of 6 Animation
    b = s.animations[0].blocks[2]
    b.joint, b.to_dist, b.name = "Trolley", 0.25, "My own: trolley back in"
    states.save_pose(sc, "Work")
    first = rv.list_first(out["made"]["Trolley"])
    assert first["says"] == ("also goes: 2 animation steps (1 of them you made yourself) · "
                             "stays, but changes: 1 pose")
    mine = [h for h in first["hangs"] if h.get("yours")]
    assert [h["thing"]["name"] for h in mine] == ["My own: trolley back in"] and mine[0]["from"] == "project"
    before = CB.snapshot(sc, CRANE_POSES)
    took = rv.take_back(out["made"]["Trolley"])
    assert [b.name for b in s.animations[0].blocks] == ["The boom goes up 30°"]
    assert len(took["removed_yours"]) == 1
    kept = rv.record(took["removed_yours"][0])
    assert kept["op"] == "remove" and kept["spec"]["name"] == "My own: trolley back in" \
        and abs(kept["spec"]["to_dist"] - 0.25) < 1e-6          # his step is kept as a description: it can come back
    rv.put_back_all(took)
    assert [b.name for b in s.animations[0].blocks] == ["The boom goes up 30°", "The trolley runs out 1.5 m",
                                                        "My own: trolley back in"]
    after = CB.snapshot(sc, CRANE_POSES)
    assert CB.differences(keyed(before["settings"]), keyed(after["settings"])) == []


def test_a_take_back_under_a_built_animation_says_first_that_the_build_goes(tmp_path):
    import bpy
    from fresing_render.blender import animation
    sc, rv, out = crane_run(tmp_path, build=True)
    assert animation.has_keys(sc) and sc.fresing.anim_baked == "Boom and trolley"
    first = rv.list_first(out["made"]["Trolley"])
    assert first["says"] == "also goes: 1 animation step · stays, but changes: 1 built animation"
    rv.take_back(out["made"]["Trolley"])
    assert not animation.has_keys(sc) and sc.fresing.anim_baked == ""
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}          # what is left builds, and the boom still goes up
    sc.frame_set(sc.frame_end)
    assert abs(math.degrees(CB.read_field(sc, "joint", J("Boom"), "value")) - 30.0) < 0.01
    animation.clear_keys(sc)


# ================================================================================================ 2. whose value is it
def one_value(rv, sc, kind, ref, fld, value, title, ask="", inside=None, level="stop_at_doubt", run=None, step=1,
              apply=False):
    """A run of one ``set`` record, proposed (and applied when asked)."""
    run = run or rv.new_run(ask or title, helper="stand-in:0593", level=level)
    lk = TB.link_to(sc, kind, ref, inside)
    rec = rv.propose(run, [C.record(run["id"], step, title, "set", lk, fld, value,
                                    "the stand-in helper's reason", "motion", "motion.joint_limits")])[0]
    if apply:
        res = rv.apply(rec["id"])
        assert "error" not in res, res
    return run, rv.record(rec["id"])


def row(rv, rid):
    return next(r for r in rv.status() if r["id"] == rid)


def test_a_users_value_survives_a_second_helper_run(tmp_path):
    """Done when: the helper wrote 75°, the user made it 80° in the panel, a second run wants 70° – 80° stays."""
    sc, rv, out = crane_run(tmp_path, skip=("Luffing cylinder",))
    run1, r75 = one_value(rv, sc, "joint", J("Boom"), "rot_max", DEG(75), "Boom: highest angle 75°")
    assert r75["state"] == "proposed" and abs(r75["before"] - DEG(37)) < 1e-6
    done = rv.accept(run1)                                   # level "stop_at_doubt": nothing to doubt, it is applied
    assert done == {"applied": [r75["id"]], "stopped_at": "", "why": ""}
    assert row(rv, r75["id"])["says"] == "75°" and abs(J("Boom").rot_max - DEG(75)) < 1e-6

    J("Boom").rot_max = DEG(80)                              # the user: the panel's own field (the property)
    assert row(rv, r75["id"])["says"] == "yours: 80° (the helper wrote 75°)"

    run2 = rv.new_run("the boom may not go above 70°, the trolley not past 1.6 m", "stand-in:0593", "stop_at_doubt")
    _r, r70 = one_value(rv, sc, "joint", J("Boom"), "rot_max", DEG(70), "Boom: highest angle 70°", run=run2)
    _r, r16 = one_value(rv, sc, "joint", J("Trolley"), "slide_max", 1.6, "Trolley: furthest position 1600 mm",
                        run=run2, step=2)
    assert r70["state"] == "choose" and r70["meets"] == r75["id"]
    assert [(c["label"], round(math.degrees(c["value"]), 3)) for c in r70["candidates"]] == [("yours", 80.0),
                                                                                           ("proposed", 70.0)]
    assert row(rv, r70["id"])["says"] == "yours 80° · proposed 70°"
    stop = rv.accept(run2)                                   # "stop at doubt" stops AT it …
    assert stop == {"applied": [], "stopped_at": r70["id"], "why": "two values to choose from"}
    rest = rv.accept_rest(run2)                              # … and "accept all that passed their checks" goes past it
    assert rest["applied"] == [r16["id"]] and [x["record"] for x in rest["left"]] == [r70["id"]]
    assert abs(J("Boom").rot_max - DEG(80)) < 1e-6           # the user's 80° is still in the project
    assert abs(J("Trolley").slide_max - 1.6) < 1e-6
    assert rv.record(r70["id"])["state"] == "choose"
    # he keeps his own: the record says who chose what, the helper's 70° stays readable
    rv.apply(r70["id"], candidate="yours", by="Sebastian")
    got = rv.record(r70["id"])
    assert got["state"] == "changed" and got["chose"] == "yours" and abs(got["written"] - DEG(80)) < 1e-6
    assert abs(got["proposed"] - DEG(70)) < 1e-12 and abs(J("Boom").rot_max - DEG(80)) < 1e-6
    assert row(rv, r75["id"])["says"] == "replaced by a later change – now 80°"


def test_the_other_rows_of_the_whose_table(tmp_path):
    """stands · taken back outside the review · the thing is gone · a value no record knows."""
    from fresing_render.blender import joints
    sc, rv, out = crane_run(tmp_path, skip=("Luffing cylinder",))
    run1, r75 = one_value(rv, sc, "joint", J("Boom"), "rot_max", DEG(75), "Boom: highest angle 75°", apply=True)
    # stands: a second run's proposal is an ordinary one and may be applied by "stop at doubt"
    run2, r70 = one_value(rv, sc, "joint", J("Boom"), "rot_max", DEG(70), "Boom: highest angle 70°")
    assert r70["state"] == "proposed" and "candidates" not in r70 and not r70.get("asks")
    assert abs(r70["before"] - DEG(75)) < 1e-6 and rv.accept(run2)["applied"] == [r70["id"]]
    assert row(rv, r70["id"])["says"] == "70°"
    assert row(rv, r75["id"])["says"] == "replaced by a later change – now 70°"
    # taken back outside the review: he typed the old value again
    J("Boom").rot_max = DEG(75)
    assert row(rv, r70["id"])["says"] == "taken back – 75° again"
    run3, r60 = one_value(rv, sc, "joint", J("Boom"), "rot_max", DEG(60), "Boom: highest angle 60°")
    assert r60["asks"] == "you took the helper's 70° back to 75° yourself"
    assert rv.accept(run3) == {"applied": [], "stopped_at": r60["id"], "why": r60["asks"]}
    assert abs(J("Boom").rot_max - DEG(75)) < 1e-6
    # the thing is gone: he removed the trolley himself (the app's own remove)
    t_max = next(r for r in rv.records() if r["title"] == "Trolley: furthest position 1750 mm")
    link = dict(t_max["thing"])
    joints.remove(sc, J("Trolley"))
    assert row(rv, t_max["id"])["whose"] == C.GONE
    assert row(rv, t_max["id"])["says"] == 'The joint "Trolley" is no longer in the project'
    run4 = rv.new_run("trolley to 1.2 m", "stand-in:0593", "stop_at_doubt")
    gone = rv.propose(run4, [C.record(run4["id"], 1, "Trolley: furthest position 1200 mm", "set", link, "slide_max",
                                      1.2, "…")])[0]
    assert gone["state"] == "skipped" and rv.accept(run4)["applied"] == []
    # a value no record knows: he made a joint by hand and gave it a limit before any helper came
    h = CB._helper(sc)
    h.call("add_joint", {"name": "Trolley 2", "kind": "SLIDE", "parts": ["TROLLEY.ASM"], "axis": "along:BOOM",
                         "plus": "out", "low": 0, "high": 900})
    run5, r5 = one_value(rv, sc, "joint", J("Trolley 2"), "slide_max", 1.2, "Trolley 2: furthest position 1200 mm")
    assert r5["state"] == "proposed" and r5["asks"] == "you set this yourself: 900 mm"
    assert rv.accept(run5)["why"] == "you set this yourself: 900 mm" and abs(J("Trolley 2").slide_max - 0.9) < 1e-6
    rv.apply(r5["id"])                                       # his click: a shown change with its "before"
    assert abs(rv.record(r5["id"])["before"] - 0.9) < 1e-6 and abs(J("Trolley 2").slide_max - 1.2) < 1e-6


def test_a_value_changed_in_review_keeps_the_first_proposal(tmp_path):
    """A4: Apply with another value, back to the proposal, take back – and nothing is ever rewritten."""
    sc, rv, out = crane_run(tmp_path, skip=("Luffing cylinder",))
    run, rec = one_value(rv, sc, "joint", J("Boom"), "rot_max", DEG(75), "Boom: highest angle 75°")
    rid = rec["id"]
    got = rv.apply(rid, value=DEG(72), by="Sebastian")
    assert got["state"] == "changed" and abs(got["written"] - DEG(72)) < 1e-6 and got["by_who"] == "Sebastian"
    assert abs(got["proposed"] - DEG(75)) < 1e-12 and abs(J("Boom").rot_max - DEG(72)) < 1e-6
    assert row(rv, rid)["says"] == "72°"
    got = rv.back_to_proposal(rid, by="Sebastian")
    assert got["state"] == "applied" and abs(J("Boom").rot_max - DEG(75)) < 1e-6
    assert abs(got["before"] - DEG(37)) < 1e-6               # "before" is the value before the FIRST write
    J("Boom").rot_max = DEG(80)                              # now his own value in the panel
    asked = rv.take_back(rid)
    assert asked["took_back"] == [] and asked["asks"] == "You changed this since (80°) – take back to 37° anyway?"
    assert abs(J("Boom").rot_max - DEG(80)) < 1e-6
    took = rv.take_back(rid, force=True, by="Sebastian")
    assert took["took_back"] == [rid] and abs(J("Boom").rot_max - DEG(37)) < 1e-6
    hist = rv.record(rid)["history"]
    assert [h.get("state") for h in hist] == ["proposed", "changed", "applied", "taken_back"]
    assert [round(math.degrees(h["written"]), 2) for h in hist if "written" in h] == [72.0, 75.0]
    assert hist[-1]["was_yours"] is True and rv.record(rid)["proposed"] == rec["proposed"]
    # the file itself: four lines about this record, none rewritten
    lines = [ln for ln in rv.store.lines() if ln["id"] == rid]
    assert [ln["e"] for ln in lines] == ["record", "record.set", "record.set", "record.set"]


# ================================================================================================ 6. A5 and A6
def test_two_candidates_wait_in_one_record_without_a_copy_of_the_project(tmp_path):
    """A5: the record holds both values and each one's checks; the project keeps ``before`` until one is chosen."""
    sc, rv, out = crane_run(tmp_path)
    before = CB.snapshot(sc, CRANE_POSES)
    run, rec = one_value(rv, sc, "joint", J("Trolley"), "slide_max", 1.5, "Trolley: furthest position")
    rid = rec["id"]
    rv._set(rid, C.candidates(rec, [
        {"label": "A", "value": 1.5, "says": "1500 mm: stops 250 mm before the boom's tip",
         "checks": [{"id": "reach", "level": "fine", "says": "The trolley stays on the boom"}]},
        {"label": "B", "value": 1.9, "says": "1900 mm: to the very tip",
         "checks": [{"id": "reach", "level": "look", "says": "150 mm past the end of the rail"}]}]))
    assert rv.record(rid)["state"] == "choose" and row(rv, rid)["says"] == "A 1500 mm · B 1900 mm"
    assert CB.differences(before, CB.snapshot(sc, CRANE_POSES)) == []        # nothing in the project changed
    assert sorted(os.listdir(rv.store.folder)) == ["in", "pictures", "project.json", "w-5b21c0de.frreview"]
    assert rv.accept(run) == {"applied": [], "stopped_at": rid, "why": "two values to choose from"}
    got = rv.apply(rid, candidate="A", by="Sebastian")
    assert got["chose"] == "A" and abs(J("Trolley").slide_max - 1.5) < 1e-6
    assert [c["label"] for c in got["candidates"]] == ["A", "B"]             # the other one stays readable
    assert row(rv, rid)["says"] == "1500 mm"
    size = len(json.dumps({k: v for k, v in got.items() if k != "history"}))
    save_result("a_candidates.json", {"where": "4-core web machine, bpy module (tour crane)",
                                      "record_with_two_candidates_bytes": size, "copies_of_the_project": 0,
                                      "files_in_the_review_folder": sorted(os.listdir(rv.store.folder))})


def as_proposed(rec: dict) -> dict:
    """A record as it stood before anyone answered it (state of its first line, the checks it ended with)."""
    first = rec["history"][0]
    return dict(rec, state=first.get("state", "proposed"))


def test_the_two_levels_on_the_stand_in_runs(tmp_path):
    """A6 in numbers: per run and level, how many records apply by themselves, where it stops, the clicks."""
    import copy
    no_cyl = copy.deepcopy(plans.R2)             # a variant of mine: 0593's request 2 with the cylinder call left out
    no_cyl["turns"] = [dict(t, calls=[c for c in t.get("calls", []) if c[0] != "add_cylinder"])
                       for t in no_cyl["turns"]]
    rows = []
    for label, model, req in (("0593 request 1", "crane", plans.R1), ("0593 request 2", "crane", plans.R2),
                              ("0593 request 3", "gantry", plans.R3),
                              ("request 2 without its cylinder (my variant)", "crane", no_cyl)):
        sc = CB.fresh_import(model)
        rv = review(sc, tmp_path, label.replace(" ", "_"))
        out = CB.run_plan(rv, req, build=False)
        recs = [as_proposed(r) for r in rv.records(out["run"]["id"])]
        steps_n = len({r["step"] for r in recs})
        each, doubt = C.plan_level(recs, "each_step"), C.plan_level(recs, "stop_at_doubt")
        rows.append({"run": label, "records": len(recs), "helper_steps_with_records": steps_n,
                     "tries": out["tries"], "calls_without_a_record": out["not_recorded"],
                     "each_step": {"apply_by_themselves": each["apply_by_themselves"], "clicks_per_record": each["clicks"],
                                   "clicks_per_step": steps_n},
                     "stop_at_doubt": {"apply_by_themselves": doubt["apply_by_themselves"], "clicks": doubt["clicks"],
                                       "stops": [{"title": s["title"], "why": s["why"]} for s in doubt["stops"]]}})
    by = {r["run"]: r for r in rows}
    assert by["0593 request 2"]["records"] == 15 and by["0593 request 2"]["helper_steps_with_records"] == 7
    assert by["0593 request 2"]["stop_at_doubt"] == {"apply_by_themselves": 15, "clicks": 0, "stops": []}
    assert by["0593 request 2"]["each_step"]["clicks_per_record"] == 15
    assert by["0593 request 3"]["records"] == 19 and by["0593 request 3"]["stop_at_doubt"]["clicks"] == 0
    assert by["0593 request 1"]["records"] == 13
    stops = by["request 2 without its cylinder (my variant)"]["stop_at_doubt"]["stops"]
    assert len(stops) == 1 and stops[0]["title"] == "New turning joint 'Boom' on BOOM.ASM"
    assert stops[0]["why"].startswith("Left behind: ") and "HYDRAULIC CYLINDER.ROD" in stops[0]["why"]
    save_result("a_levels.json", {
        "where": "4-core web machine, bpy module; study 0593's stand-in requests run through the change list",
        "note": "The owner's outside report with 'four levels' is not in the repository (only the brief's one-line "
                "summary), so only the brief's two levels are counted here.",
        "runs": rows})


# ================================================================================================ 3. where A2 fails
def tour_crane(tmp_path):
    """The tour's crane project (joints Boom + Trolley, a cylinder, lead motions, animations, scenes, labels)."""
    import bpy
    projects.register()
    sc, folder = projects.make("crane")
    rv = CB.Review(sc, S.Store(os.path.join(str(tmp_path), "crane_review"), WHO))
    return bpy, sc, rv


def top(diff_line: str) -> str:
    """'cylinders[0].stroke: 1 -> 2' -> 'cylinders.stroke'; 'anim_restore_pose.joints[0].value: …' ->
    'anim_restore_pose' (the setting of the project a difference belongs to)."""
    path = diff_line.split(":")[0]
    first = path.split(".")[0].split("[")[0]
    if first in ("cylinders", "lead_motions", "joints", "animations"):
        return first + "." + path.split(".")[-1].split("[")[0]
    return first


def test_where_whose_value_is_right_and_where_it_is_wrong(tmp_path):
    """Every case is run on the real project; the table says what "whose" answers and whether that is right.
    A row with right = False is a FINDING (the rule of DESIGN A2 is wrong there), asserted as it is."""
    from fresing_render.blender import animation, build, cylinders, joints, states, tour
    bpy, sc, rv = tour_crane(tmp_path)
    s = sc.fresing
    run = rv.new_run("the A2 cases", "stand-in:0593")
    table = []

    def rec(kind, ref, fld, val, title, inside=None):
        _r, r = one_value(rv, bpy.context.scene, kind, ref, fld, val, title, run=run, inside=inside, apply=True)
        return r

    def case(name, did, rid, expect, right, why, **more):
        r = row(rv, rid)
        table.append(dict(case=name, did=did, whose=r["whose"], shown=r["says"], right=right, why=why, **more))
        assert r["whose"] == expect, (name, r["whose"], r["says"])
        return dict(r, shown=r["says"])

    # ---- a. a typed value that rounds
    p = DEG(30.0)
    lim = rec("joint", J("Boom"), "rot_max", p, "Boom: highest angle 30°")
    back = lim["written"]
    assert back != p and abs(back - p) < 1e-7                     # 32-bit storage: not the number proposed
    exact = C.whose(back, lim["before"], p, C.ANGLE, tol=0.0)
    case("the helper's 30° is stored as a 32-bit number", "nothing", lim["id"], C.STANDS, True,
         "'written' is the value read back, so rounding is already in it", proposed=p, read_back=back,
         compared_exactly_with_the_proposal=exact)
    assert exact == C.YOURS                                       # … which is why "read back" is needed at all
    J("Boom").rot_max = DEG(30.0)
    case("he types 30 again in the field", "typed 30", lim["id"], C.STANDS, True, "same number, same rounding")
    J("Boom").rot_max = DEG(30.04)
    r = case("he types 30.04", "typed 30.04", lim["id"], C.YOURS, True, "a real change, shown with enough digits")
    assert r["shown"] == "yours: 30.04° (the helper wrote 30°)"
    J("Boom").rot_max = back

    # ---- b. a limit that clamps the joint's value
    joints.set_value(J("Boom"), DEG(25))
    pose = rec("joint", J("Boom"), "value", DEG(25), "Boom at 25° (a pose claimed by a record – DESIGN says never)")
    lim20 = rec("joint", J("Boom"), "rot_max", DEG(20), "Boom: highest angle 20°")
    assert [(a["field"], a["sort"]) for a in lim20["also"]] == [("value", C.POSE)]
    assert abs(math.degrees(joints.get_value(J("Boom"))) - 20.0) < 1e-3
    case("a new limit (20°) clamps the joint (it stood at 25°)", "applied the limit record", lim20["id"], C.STANDS, True,
         "the limit is a setting; the clamp is recorded as its side effect ('also')")
    case("… the POSE record of that joint", "applied the limit record", pose["id"], C.YOURS, False,
         "the app's own clamp moved the joint – nobody's choice. A pose must not be a record")
    rv.take_back(lim20["id"])
    assert abs(math.degrees(J("Boom").rot_max) - 30.0) < 1e-3 and abs(math.degrees(joints.get_value(J("Boom"))) - 20) < 1e-3
    table.append(dict(case="take back of the clamping limit", did="take_back", whose="-", right=True,
                      shown="the limit is 30° again; the joint stays at 20°",
                      why="a take-back restores the setting, never a pose (a try's Reset does that)"))

    # ---- c. Build animation / Stop
    joints.set_value(J("Boom"), 0.0)
    pose10 = rec("joint", J("Boom"), "value", DEG(10), "Boom at 10° (a pose record)")
    a = s.animations["Boom and trolley"]
    s.animations_index = list(s.animations).index(a)
    dur = rec("step", a.blocks[0], "duration", 6.0, "The boom's step lasts 6 s", a)
    s1 = CB.snapshot(sc)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    case("Build animation: a limit record", "Build", lim["id"], C.STANDS, True, "Build writes no setting")
    case("Build animation: a step's seconds", "Build", dur["id"], C.STANDS, True, "Build writes no setting")
    case("Build animation: the pose record", "Build", pose10["id"], C.TAKEN_BACK, False,
         "Build put the joint at the animation's first frame (0°): 'taken back' is wrong")
    built = CB.differences(s1["settings"], CB.snapshot(sc)["settings"])
    animation.clear_keys(sc)
    stopped = CB.differences(s1["settings"], CB.snapshot(sc)["settings"])
    names = sorted({top(d) for d in built + stopped})
    assert set(names) <= {"anim_baked", "anim_restore_pose", "anim_restore_saved", "cylinders.stroke"}, \
        (names, built, stopped)
    table.append(dict(case="Build / Stop: which stored values of the project change", did="Build, then Stop",
                      whose="-", shown=", ".join(names), right=True,
                      why="only the app's own bookkeeping of the Build and a cylinder's stroke read-out (a pose)"))
    case("Stop: a limit record", "Stop", lim["id"], C.STANDS, True, "Stop writes no setting")

    # ---- d. a pose applied · e. a lead motion's slider
    states.save_pose(sc, "P1")
    joints.set_value(J("Boom"), DEG(15))
    states.save_pose(sc, "P2")
    s4 = CB.snapshot(sc)
    states.apply_pose(sc, "P1")
    assert CB.differences(s4["settings"], CB.snapshot(sc)["settings"], skip=("stroke",)) == []
    case("a pose applied: a limit record", "Go to pose", lim["id"], C.STANDS, True, "a pose writes joint values only")
    lm = s.lead_motions[0]
    s6 = CB.snapshot(sc)
    lm.position = 50.0
    bpy.context.view_layer.update()
    lead = sorted({top(d) for d in CB.differences(s6["settings"], CB.snapshot(sc)["settings"])})
    assert set(lead) <= {"lead_motions.position", "lead_last", "cylinders.stroke"}, lead
    case("a lead motion's slider: a limit record", "slider to 50 %", lim["id"], C.STANDS, True,
         "the slider writes joint values, its own position and the app's 'moved by' note")
    case("a lead motion's slider: the pose record", "slider to 50 %", pose10["id"], C.YOURS, False,
         "the slider moved the joint: a pose, not his setting")
    lm.position = 0.0

    # ---- f. a rename of the thing a value names
    sj = rec("step", a.blocks[1], "joint", {"link": TB.link_to(sc, "joint", J("Boom"))},
             "The trolley's step moves the Boom instead", a)
    J("Boom").name = "Jib"
    assert a.blocks[1].joint == "Jib"                              # the app renames the step's reference itself
    case("the joint a step names is renamed (Boom -> Jib)", "rename", sj["id"], C.STANDS, True,
         "the value is stored as a LINK (id + name), not as the name")
    as_text = C.whose(a.blocks[1].joint, "Trolley", "Boom", C.TEXT)
    table.append(dict(case="… the same value stored as plain text", did="rename", whose=as_text,
                      shown='yours: "Jib" (the helper wrote "Boom")', right=False,
                      why="a value that names a thing must be a link in the record (DESIGN v1 stores the app's name)"))
    assert as_text == C.YOURS
    r = case("the renamed joint's own limit record", "rename", lim["id"], C.STANDS, True, "found by its id")
    assert r["name_now"] == "Jib" and r["was"] == "Boom"
    J("Jib").name = "Boom"

    # ---- changed and changed back · undo (emulated) · limits switched off
    J("Boom").rot_max = DEG(12)
    J("Boom").rot_max = back
    case("changed to 12° and back to 30°", "two edits", lim["id"], C.STANDS, True,
         "cannot be known from the value – and nothing is lost by not knowing")
    J("Boom").rot_max = lim["before"]
    r = case("Ctrl+Z of the Apply – EMULATED: the value set back to 'before' (the bpy module has no undo stack)",
             "value = before", lim["id"], C.TAKEN_BACK, True, "what the table promises", emulated=True)
    assert r["shown"].startswith("taken back – ") and r["shown"].endswith("° again")
    J("Boom").rot_max = back
    J("Boom").use_limits = False
    case("the joint's limits are switched off", "use_limits off", lim["id"], C.STANDS, False,
         "the 30° still stands but does nothing: the line should add 'limits are off' (a value that needs another)")
    J("Boom").use_limits = True

    # ---- a value the app works out from another one
    msg = cylinders.set_mode(sc, s.cylinders[0], "DRIVE")
    r = case("the cylinder is set to 'drives the arm': the app rewrites the joint's limits", "cylinder mode",
             lim["id"], C.TAKEN_BACK if abs(J("Boom").rot_max - lim["before"]) < 1e-6 else C.YOURS, False,
             "derived by the app from the cylinder's stroke – neither his nor a take-back", app_said=str(msg))
    c = s.cylinders[0]
    c.full_stroke = c.full_stroke * 0.9
    case("… then the cylinder's full stroke is made 10 % shorter", "full_stroke", lim["id"], C.YOURS, False,
         "the joint's limit followed the cylinder: derived, not typed by him")
    cylinders.set_mode(sc, s.cylinders[0], "FOLLOW")
    J("Boom").rot_max = back
    rule_was = a.blocks[1].start_rule
    a.blocks[1].start_rule = "AFTER"                              # "After the one above" (what a new step has)
    ends = a.blocks[0].start + a.blocks[0].duration
    st = rec("step", a.blocks[1], "start", ends, "The trolley's step starts when the boom's ends", a)
    case("a step's start under 'After the one above'", "applied", st["id"], C.STANDS, True,
         "the helper wrote the very value the rule gives", rule_before_the_case=rule_was, written=st["written"])
    a.blocks[0].duration = a.blocks[0].duration + 2.0
    r = case("… then the step above is made 2 s longer", "duration of the step above", st["id"], C.YOURS, False,
             "the start is worked out by the rule: derived by the app, not typed by him")
    assert abs(a.blocks[1].start - (ends + 2.0)) < 1e-6
    a.blocks[0].duration = a.blocks[0].duration - 2.0

    # ---- flip
    ax = rec("joint", J("Trolley"), "axis", CB.read_field(sc, "joint", J("Trolley"), "axis"), "Trolley: its axis")
    joints.flip(sc, J("Trolley"))
    case("he flips the joint's direction", "Flip", ax["id"], C.YOURS, True, "his change of a setting")
    joints.flip(sc, J("Trolley"))
    case("… and flips it back", "Flip", ax["id"], C.STANDS, True, "the same axis again")

    # ---- g. removed parts
    tmax = rec("joint", J("Trolley"), "slide_max", 1.2, "Trolley: furthest position 1200 mm")
    n0 = tmax["parts"]["n"]
    kids = [o for o in sc.objects if o.parent in joints.members(J("Trolley")) and o.type == "MESH"]
    bpy.data.objects.remove(kids[0], do_unlink=True)
    n1 = CB.parts_of(sc, "joint", J("Trolley"))["n"]
    case("one of the joint's parts is deleted", "delete a part", tmax["id"], C.STANDS, True,
         "the value still stands – but the record's stored part count is stale", parts_in_record=n0, parts_now=n1)
    assert n1 == n0 - 1

    def rm_tree(o):
        for ch in list(o.children):
            rm_tree(ch)
        bpy.data.objects.remove(o, do_unlink=True)
    rm_tree(joints.members(J("Trolley"))[0])
    case("everything the joint moves is deleted", "delete the sub-assembly", tmax["id"], C.STANDS, False,
         "the joint is still in the list and moves nothing: the line should say so",
         joint_valid=bool(joints.is_valid(J("Trolley"))), members=len(joints.members(J("Trolley"))))

    wrong = [t["case"] for t in table if t["right"] is False]
    assert len(wrong) == 9, wrong
    save_result("a_whose.json", {"where": "4-core web machine, bpy module; the tour's crane project",
                                 "rows": table, "wrong": wrong})


def test_whose_value_after_a_real_model_update(tmp_path):
    """A model update (crane A -> B, the app's own Update): do the records still say the right thing? Measured TWICE:
    as the app is today (the update makes the joints' and cylinders' lists again: their ids are lost) and with the ids
    carried through the update (``things_bpy.install_carry`` – the emulation of the proposed app change)."""
    from fresing_render.blender import build, tour

    def measure(carried: bool) -> dict:
        (TB.install_carry if carried else TB.remove_carry)()
        bpy, sc, rv = tour_crane(tmp_path / ("carried" if carried else "today"))
        s = sc.fresing
        run = rv.new_run("before the update", "stand-in:0593")
        a = s.animations["Boom and trolley"]

        def rec(kind, ref, fld, val, title, inside=None):
            return one_value(rv, sc, kind, ref, fld, val, title, run=run, inside=inside, apply=True)[1]["id"]
        ids = {"a joint's limit": rec("joint", J("Boom"), "rot_max", DEG(30), "Boom: highest angle 30°"),
               "a slide limit": rec("joint", J("Trolley"), "slide_max", 1.2345678, "Trolley: furthest position"),
               "a joint's axis": rec("joint", J("Trolley"), "axis", CB.read_field(sc, "joint", J("Trolley"), "axis"),
                                     "Trolley: its axis"),
               "a cylinder's full stroke": rec("cylinder", s.cylinders[0], "full_stroke", 0.7, "Full stroke 700 mm"),
               "a step's seconds": rec("step", a.blocks[0], "duration", 6.0, "The boom's step lasts 6 s", a),
               "the joint a step names": rec("step", a.blocks[1], "joint",
                                             CB.read_field(sc, "step", a.blocks[1], "joint", give=True), "step joint",
                                             a)}
        assert all(row(rv, i)["whose"] == C.STANDS for i in ids.values())
        jid, cid = J("Boom").motion.get(TB.JOINT_ID), s.cylinders[0].get(TB.FR_ID)
        assert jid and cid
        first = CB.read_field(sc, "joint", J("Boom"), "rot_max")
        root = build.model_roots(sc)[0]
        t0 = time.perf_counter()
        assert bpy.ops.fresing.import_step(filepath=os.path.join(tour.DATA, "test_crane_b.step"), quality="draft",
                                           update_root=root.name) == {"FINISHED"}
        secs = time.perf_counter() - t0
        said = s.last_message
        lost = {"joint": J("Boom").motion.get(TB.JOINT_ID) != jid, "cylinder": s.cylinders[0].get(TB.FR_ID) != cid}
        rows = {k: row(rv, i) for k, i in ids.items()}
        assert all(r["whose"] == C.STANDS for r in rows.values()), {k: r["says"] for k, r in rows.items()}
        by_name = sorted(k for k, r in rows.items() if r.get("by_name"))
        id_after_showing = J("Boom").motion.get(TB.JOINT_ID)          # showing the list writes nothing
        # acting on a record: rule L2b – a thing found by its name only is never written through without a question
        asked = rv.take_back(ids["a joint's limit"])
        value_after_ask = CB.read_field(sc, "joint", J("Boom"), "rot_max")
        took = asked if asked["took_back"] else rv.take_back(ids["a joint's limit"], confirm_link=True)
        # then a rename, before anything else looked the other joint up
        J("Trolley").name = "Cat"
        hole = row(rv, ids["a slide limit"])
        return {"update_seconds": round(secs, 2), "app_said": said, "lost": lost, "by_name": by_name,
                "id_after_showing": id_after_showing, "jid": jid, "asked": asked, "took": took,
                "value_after_ask": value_after_ask, "first": first, "hole": hole,
                "id_after_take_back": J("Boom").motion.get(TB.JOINT_ID),
                "records": {k: {"whose": r["whose"], "shown": r["says"]} for k, r in rows.items()}}

    try:
        today = measure(False)
        carried = measure(True)
    finally:
        TB.install_carry()                                            # the shared prototype's standing state
    # ---- as the app is today. FINDING: the update drops the joint's and the cylinder's lasting id
    assert today["lost"] == {"joint": True, "cylinder": True}
    assert today["id_after_showing"] is None
    # the list says of every record on a joint or cylinder that it was found by its name only (steps keep their id)
    assert today["by_name"] == sorted(["a joint's limit", "a slide limit", "a joint's axis",
                                       "a cylinder's full stroke"])
    assert not today["asked"]["took_back"] and today["asked"]["asks"] == CB.name_only({"kind": "joint"})
    assert C.equal(today["value_after_ask"], DEG(30), C.ANGLE)        # the question wrote nothing
    assert today["took"]["took_back"] and today["id_after_take_back"] == today["jid"]     # "yes" -> the id is back
    # THE HOLE: update, then a rename before anything looked the thing up -> the link has neither id nor name
    assert today["hole"]["whose"] == C.GONE
    assert today["hole"]["says"] == 'The joint "Trolley" is no longer in the project'
    # ---- with the ids carried through the update: no question, no hole
    assert carried["lost"] == {"joint": False, "cylinder": False} and carried["by_name"] == []
    assert carried["asked"]["took_back"] and not carried["asked"]["asks"]
    assert carried["hole"]["whose"] == C.STANDS and "no longer" not in carried["hole"]["says"]

    def out(m, right_hole, why):
        return {"update_seconds": m["update_seconds"], "app_said": m["app_said"],
                "ids_lost_by_the_update": [k for k, v in m["lost"].items() if v],
                "records_after_the_update": m["records"], "records_found_by_name_only": m["by_name"],
                "take_back_right_after_the_update": {"asked_first": m["asked"]["asks"],
                                                     "took_back_without_a_question": bool(m["asked"]["took_back"])},
                "after_update_then_rename": {"whose": m["hole"]["whose"], "shown": m["hole"]["says"],
                                             "right": right_hole, "why": why}}
    save_result("a_update.json", {
        "where": "4-core web machine, bpy module; tour crane, test_crane_a.step -> test_crane_b.step",
        "today": out(today, False, "the update dropped fr_joint_id, the rename changed the name: the joint IS in the "
                                   "project. The id must survive the update (app change), or every link must be "
                                   "resolved right after an update"),
        "ids_carried_through_the_update": out(carried, True, "found by its id under its new name"),
        "carried_is": "emulated from outside (things_bpy.install_carry wraps reimport.update_model); the app change "
                      "itself – the joint's and the cylinder's spec carry their id – is not built"})


# ================================================================================================ repair round
def test_a_take_back_waits_while_a_try_is_open_on_the_same_value(tmp_path):
    """Repair round X1 / X2 (the independent tester): piece B's try holds a value for a moment. While it is open the
    change list neither takes that value back nor applies another record on it – also not with ``force`` –, it says
    why; after Reset (or Apply) of the try it does. Nothing is written by the refusal."""
    import motions_bpy as M
    sc, rv, _out = crane_run(tmp_path, skip=("Luffing cylinder",))
    M.unregister()
    M.forget()
    M.register()
    try:
        first = J("Boom").rot_max
        _run, r60 = one_value(rv, sc, "joint", J("Boom"), "rot_max", DEG(60), "Boom: highest angle 60°", apply=True)
        _run, r50 = one_value(rv, sc, "joint", J("Boom"), "rot_max", DEG(50), "Boom: highest angle 50°")
        M.open_try(sc, M.find_step(sc, "joint", "Boom"), "rot_max", DEG(80))
        lines = len(rv.store.lines())
        took = rv.take_back(r60["id"], force=True)
        assert took["took_back"] == [] and took["says"] == "A try is open on this value – Apply or Reset it first"
        res = rv.apply(r50["id"])
        assert res.get("error") == "A try is open on this value – Apply or Reset it first"
        assert len(rv.store.lines()) == lines                          # the two refusals wrote nothing
        assert rv.record(r60["id"])["state"] == "applied" and rv.record(r50["id"])["state"] == "proposed"
        M.reset_try(sc)
        assert C.equal(J("Boom").rot_max, DEG(60), C.ANGLE)             # the try is gone, the record's value stands
        assert row(rv, r60["id"])["whose"] == C.STANDS
        took = rv.take_back(r60["id"])
        assert took["took_back"] == [r60["id"]] and C.equal(J("Boom").rot_max, first, C.ANGLE)
    finally:
        M.unregister()
        M.forget()


# ================================================================================================ 4. lasting ids
ID_KINDS = ["joint", "step", "part", "assembly", "cylinder", "lead", "animation", "scene", "pose", "group", "label",
            "camera"]


def holders(sc, kind):
    if kind == "step":
        return [b for a in sc.fresing.animations for b in a.blocks]
    if kind == "joint":
        return list(sc.fresing.joints)
    if kind in ("part", "assembly"):
        return [o for o in sc.objects if o.get("fr_uid") and ((o.type == "MESH") == (kind == "part"))]
    if kind == "camera":
        return [o for o in sc.objects if o.type == "CAMERA"]
    return list(getattr(sc.fresing, TB.LISTS[kind]))


def test_which_lasting_ids_survive_what(tmp_path):
    """DESIGN section 2's open question, on the tour's crane with the app's own functions. Per thing and event:
    kept · lost (no thing has the id any more; 'found by name' when rule L2 still finds it) · copied (two things)."""
    import bpy
    from fresing_render.blender import animation, build, cylinders, joints, lead_motions, states, tour
    projects.register()
    sc, folder = projects.make("crane")
    states.save_pose(sc, "Work")
    table, notes = {}, {}

    def event(name, fn):
        sc = bpy.context.scene
        links = {k: [TB.link_to(sc, k, t.ref, t.inside) for t in TB.things(sc, k)[:3]] for k in ID_KINDS}
        notes[name] = fn()
        sc = bpy.context.scene
        out = {}
        for k, lks in links.items():
            hs = holders(sc, k)
            res = set()
            for lk in lks:
                n = sum(1 for h in hs if TB.id_of(k, h) == lk["id"])
                found = TB.resolve(sc, dict(lk))["state"]            # rule L2 (writes the id back when found by name)
                res.add("kept" if n == 1 else "COPIED: two things, one id" if n > 1
                        else "LOST, found by name" if found != T.GONE else "LOST and not found")
            out[k] = " / ".join(sorted(res)) if res else "(none in this project)"
        table[name] = out
        return out

    def rename():
        sc = bpy.context.scene
        s = sc.fresing
        s.joints[0].name, s.animations[0].blocks[0].name, s.cylinders[0].name = "Jib", "Lift", "Luff"
        s.lead_motions[0].name, s.animations[0].name, s.shots[0].name = "LM renamed", "Anim renamed", "Shot renamed"
        s.poses[0].name, s.groups[0].name, s.callouts[0].text = "Pose renamed", "Group renamed", "Label renamed"
        next(o for o in sc.objects if o.type == "CAMERA").name = "Cam renamed"
        next(o for o in sc.objects if o.type == "MESH" and o.get("fr_uid"))["fr_name"] = "Part renamed"
    got = event("rename", rename)
    assert set(got.values()) == {"kept"}

    def dup_step():
        s = bpy.context.scene.fresing
        s.animations_index, s.animations[0].blocks_index = 0, 0
        assert bpy.ops.fresing.block_duplicate() == {"FINISHED"}
        ids = [b.get(TB.STEP_ID) for b in s.animations[0].blocks]
        return {"step ids in the animation after the copy": [bool(i) for i in ids]}
    got = event("duplicate a step (the app's own)", dup_step)
    assert got["step"] == "kept"                                    # the copy gets no id: nothing to mix up

    def dup_camera():
        sc = bpy.context.scene
        cam = next(o for o in sc.objects if o.type == "CAMERA")
        new = cam.copy()                                            # what Blender's Shift+D does to the object
        sc.collection.objects.link(new)
        return {"the copy carries the id": new.get(TB.FR_ID) == cam.get(TB.FR_ID)}
    got = event("duplicate a camera (Blender's own copy)", dup_camera)
    assert got["camera"].startswith("COPIED")

    def copy_paste():
        sc = bpy.context.scene
        root = build.model_roots(sc)[0]
        assert bpy.ops.fresing.copy(names=root.name) == {"FINISHED"}
        assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}
        s = sc.fresing
        return {"joints": [j.name for j in s.joints],
                "joint ids": [bool(j.motion.get(TB.JOINT_ID)) for j in s.joints],
                "cylinder ids": [bool(c.get(TB.FR_ID)) for c in s.cylinders],
                "label ids": [c.get(TB.FR_ID) for c in s.callouts]}
    got = event("copy + paste the model (the app's own)", copy_paste)
    assert got["joint"] == "kept" and got["cylinder"] == "kept" and got["part"] == "kept"
    assert got["label"].startswith("COPIED")                        # FINDING: the pasted labels carry the same fr_id

    def build_stop():
        sc = bpy.context.scene
        sc.fresing.animations_index = 1
        assert bpy.ops.fresing.anim_build() == {"FINISHED"}
        animation.clear_keys(sc)
    got = event("Build animation + Stop", build_stop)
    assert not [k for k, v in got.items() if "LOST" in v], got       # (the copies made above are still there)

    def save_open():
        path = os.path.join(str(tmp_path), "ids.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        bpy.ops.wm.open_mainfile(filepath=path)
    got = event("save + reopen", save_open)
    assert not [k for k, v in got.items() if "LOST" in v], got       # (the copies made above are still there)

    got = event("cylinders.rebuild (a cylinder's pins or lengths changed)",
                lambda: cylinders.rebuild(bpy.context.scene, bpy.context.scene.fresing.cylinders[0]) and None)
    assert got["cylinder"] == "LOST, found by name / kept"          # FINDING (kept: the pasted copy's, untouched)

    def updates():
        s = bpy.context.scene.fresing
        s.shots_index = s.poses_index = 0
        assert bpy.ops.fresing.shot_update() == {"FINISHED"} and bpy.ops.fresing.pose_update() == {"FINISHED"}
        lead_motions.rebuild(bpy.context.scene)
        j = s.joints[1]
        name = j.name
        joints.set_kind(bpy.context.scene, j, "ROTATE")
        joints.set_kind(bpy.context.scene, joints.find(bpy.context.scene, name), "SLIDE")
    got = event("Update a saved scene, a pose, lead motions' rows; a joint's kind there and back", updates)
    assert not [k for k, v in got.items() if "LOST" in v], got       # (the copies made above are still there)

    def update(to="test_crane_b.step"):
        sc = bpy.context.scene
        root = build.model_roots(sc)[0]
        assert bpy.ops.fresing.import_step(filepath=os.path.join(tour.DATA, to), quality="draft",
                                           update_root=root.name) == {"FINISHED"}
        return {"the app said": sc.fresing.last_message[:200]}
    try:
        TB.remove_carry()                                           # the app as it is today
        got = event("model update (crane A -> B), the app today", update)
        TB.install_carry()                                          # the proposed change, emulated from outside
        back = event("model update (crane B -> A), ids carried through it (emulated)",
                     lambda: update("test_crane_a.step"))
    finally:
        TB.install_carry()
    assert "LOST, found by name" in got["joint"] and "LOST, found by name" in got["cylinder"]     # FINDINGS
    assert got["step"] == "kept" and got["part"] == "kept" and got["animation"] == "kept"
    assert not [k for k, v in back.items() if "LOST" in v], back
    save_result("a_ids.json", {
        "where": "4-core web machine, bpy module; the tour's crane; events one after the other on one project",
        "ids": {"joint": "fr_joint_id on its motion helper", "step": "fr_step_id", "part / assembly": "fr_uid",
                "the others": "the new fr_id (given when first linked)"},
        "table": table, "notes": notes,
        "need_found_by_name_then_written_back": ["joint (after a model update, as the app is today)",
                                                 "cylinder (after a model update today, and after cylinders.rebuild "
                                                 "– the carry does not cover a rebuild)"],
        "with_ids_carried_through_the_update": "joint and cylinder kept (things_bpy.install_carry: emulated from "
                                               "outside, not built in the app)",
        "need_two_things_one_id_handled": ["camera (Blender's duplicate)", "label (the app's paste of a model)"],
        "not_tried": ["a paste from ANOTHER project (the same code path as copy + paste here: the clipboard file)",
                      "mechanism (the tour's crane has none)"]})


# ================================================================================================ 5. the record's size
def test_the_size_of_1000_and_10000_records(tmp_path):
    """A1: realistic records through ``Store`` – bytes, seconds to read + fold, seconds for the list's one pass."""
    import bpy
    projects.register()
    sc, _folder = projects.make("crane")
    s = sc.fresing
    a = s.animations["Boom and trolley"]
    boom, trolley = TB.link_to(sc, "joint", J("Boom")), TB.link_to(sc, "joint", J("Trolley"))
    step = TB.link_to(sc, "step", a.blocks[0], a)
    parts = CB.parts_of(sc, "joint", J("Boom"))
    why = ("The cylinder is at the end of its stroke at 37.6°, so the boom cannot go higher; the trolley stops 250 mm "
           "before the tip of the boom.")
    check = [{"id": "left_behind", "level": "fine", "says": "Nothing is left behind", "numbers": {"at": 30}}]
    pattern = [(boom, "rot_max", DEG(37.6), "Boom: highest angle 37.6° (the rod fully out)"),
               (boom, "rot_min", DEG(-1.5), "Boom: lowest angle -1.5° (the rod fully in)"),
               (boom, "use_limits", True, "Boom: limits on"),
               (trolley, "slide_max", 1.75, "Trolley: furthest position 1750 mm"),
               (trolley, "slide_min", 0.0, "Trolley: shortest position 0 mm"),
               (step, "duration", 4.0, "The boom goes up 30°: 4 s")]
    out = {"where": "4-core web machine, bpy module; records on the tour's crane (2 joints, 1 step), 15 a run",
           "sizes": []}
    for n in (1000, 10000):
        store = S.Store(os.path.join(str(tmp_path), f"size{n}_review"), WHO)
        rv = CB.Review(sc, store)
        t0 = time.perf_counter()
        run = None
        for i in range(n):
            if i % 15 == 0:
                run = rv.new_run("After the boom is up, the trolley must run out 1.5 metres along the boom. Put both "
                                 "in one clip with captions.", "model:stand-in", "stop_at_doubt")
            lk, fld, val, title = pattern[i % len(pattern)]
            r = C.record(run["id"], 1 + (i % 15) // 2, title, "set", lk, fld, val, why, "motion",
                         "motion.joint_limits", axis="about the boom pin, + lifts" if lk is boom else "")
            r.update(before=CB.read_field(sc, lk["kind"], CB.Finder(sc).resolve(lk)["thing"].ref, fld), parts=parts,
                     checks=check)
            store.append("record", r["id"], {k: v for k, v in r.items() if k != "id"})
            store.append("record.set", r["id"], {"by_who": "helper", "written": val, "wrote": True, "also": [],
                                                 "state": "applied", "ms": 0.4})
        wrote = time.perf_counter() - t0
        size = os.path.getsize(store.my_file)
        t0 = time.perf_counter()
        lines = S.Store(store.folder, WHO).lines()
        read = time.perf_counter() - t0
        t0 = time.perf_counter()
        _runs, recs = C.fold_records(lines)
        fold = time.perf_counter() - t0
        t0 = time.perf_counter()
        rows = rv.status()
        status = time.perf_counter() - t0
        assert len(recs) == n and len(rows) == n
        newest = sum(1 for r in rows if r["whose"] in (C.STANDS, C.YOURS, C.TAKEN_BACK))
        assert newest == len(pattern) and sum(1 for r in rows if r["whose"] == C.REPLACED) == n - len(pattern)
        out["sizes"].append({"records": n, "lines": len(lines), "bytes": size, "bytes_per_record": round(size / n),
                             "of_which_the_proposal_line": round(len(json.dumps(
                                 {k: v for k, v in r.items()}, separators=(",", ":"))) + 80),
                             "write_seconds": round(wrote, 2), "read_seconds": round(read, 3),
                             "fold_seconds": round(fold, 3), "status_seconds_incl_read_and_fold": round(status, 3)})
    one, ten = out["sizes"]
    assert 500 < one["bytes_per_record"] < 2500
    assert ten["status_seconds_incl_read_and_fold"] < 20.0          # a generous end: once per showing of the list
    save_result("a_sizes.json", out)


# ================================================================================================ 7. what leaves
def test_the_saved_project_holds_none_of_the_runs_words(tmp_path):
    """A7: after a run, a value changed by the user and a take-back, the .blend holds ids – and no word of the run."""
    import bpy
    sc, rv, out = crane_run(tmp_path)
    run = rv.new_run("QQASKQQ make the boom stop earlier please", "stand-in:0593")
    _r, rec = one_value(rv, sc, "joint", J("Boom"), "rot_max", DEG(33), "QQTITLEQQ Boom: highest angle 33°", run=run)
    rv._set(rec["id"], {"why": "QQWHYQQ the hook would touch the cabin"})
    rv.apply(rec["id"], by="QQNAMEQQ")
    J("Boom").rot_max = DEG(35)
    rv.take_back(out["made"]["Trolley"])
    folder_id = rv.store.head()["project"]
    sc["fr_review"] = folder_id                                    # DESIGN section 8's one stamp in the project
    path = os.path.join(str(tmp_path), "leaves.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=False)
    data = open(path, "rb").read()
    assert data[:7] == b"BLENDER"                                  # not compressed: the bytes can be searched
    words = ["QQASKQQ", "QQTITLEQQ", "QQWHYQQ", "QQNAMEQQ", "must run out 1.5 metres", "riding on it",
             "the rod fully out", "furthest position", "stand-in:0593", "Sebastian", "w-5b21c0de", ".frreview",
             "taken_back", rec["id"], run["id"]]
    found = [w for w in words if w.encode() in data or w.encode("utf-16-le") in data]
    assert found == []
    boom_id = J("Boom").motion[TB.JOINT_ID]
    assert boom_id.encode() in data and folder_id.encode() in data  # what IS there: the ids and the stamp
    review_bytes = sum(os.path.getsize(os.path.join(rv.store.folder, f)) for f in os.listdir(rv.store.folder)
                       if os.path.isfile(os.path.join(rv.store.folder, f)))
    file_text = open(rv.store.my_file, encoding="utf-8").read()
    assert all(w in file_text for w in ("QQASKQQ", "QQTITLEQQ", "QQWHYQQ", "QQNAMEQQ"))   # … they are in the folder
    save_result("a_leaves.json", {
        "where": "4-core web machine, bpy module; fresh crane + 0593's request 2 + one more run",
        "blend_bytes": len(data), "review_folder_bytes": review_bytes, "words_searched": len(words),
        "words_found_in_the_blend": found,
        "in_the_blend": {"fr_joint_id of the Boom": True, "fr_review (the folder's project id)": True},
        "ids_given_by_this_work": sorted({k for o in bpy.data.objects for k in o.keys()
                                          if k in (TB.FR_ID, TB.JOINT_ID)})})


# ================================================================================================ 8. the stress model
def test_times_on_the_stress_model(tmp_path):
    """The PC check's invented ~11,000-part topside with its 8 joints (a saved project the worker made; opened,
    never saved over). Seconds on the 4-core web machine, bpy module – a time, not a speed check (no limit set
    except a generous end)."""
    import bpy
    blend = os.path.join(STRESS, "stress.blend")
    if not (os.path.isfile(os.path.join(STRESS, "READY")) and os.path.isfile(blend)):
        pytest.skip("the stress project is not there: not measured")
    from fresing_render.blender import joints
    projects.register()
    stamp = (os.path.getmtime(blend), os.path.getsize(blend))
    t0 = time.perf_counter()
    bpy.ops.wm.open_mainfile(filepath=blend)
    opened = time.perf_counter() - t0
    sc = bpy.context.scene
    s = sc.fresing
    rv = review(sc, tmp_path, "stress")
    luff = next(j for j in s.joints if j.name.endswith("Boom luff"))
    slew = next(j.name for j in s.joints if j.name.endswith(": Slew"))
    davit = next(j.name for j in s.joints if j.name.endswith("Davit slew"))
    out = {"where": "4-core web machine, bpy module (no graphics card); the PC check's invented stress topside",
           "objects": len(sc.objects), "joints": len(s.joints), "open_seconds": round(opened, 2)}

    def timed(fn):
        t = time.perf_counter()
        res = fn()
        return res, round(time.perf_counter() - t, 4)

    # a record for a joint's limit: made, applied, taken back
    run = rv.new_run("the boom may not go above 60°", "stand-in:0593", "stop_at_doubt")
    lk = TB.link_to(sc, "joint", luff)
    recs, out["propose_limit_s"] = timed(lambda: rv.propose(run, [C.record(
        run["id"], 1, "Boom luff: highest angle 60°", "set", lk, "rot_max", DEG(60), "…", "motion",
        "motion.joint_limits")]))
    rid = recs[0]["id"]
    out["parts_the_joint_moves"] = recs[0]["parts"]["n"]
    got, out["apply_limit_s"] = timed(lambda: rv.apply(rid))
    assert got["state"] == "applied" and abs(J(luff.name).rot_max - DEG(60)) < 1e-6
    took, out["take_back_limit_s"] = timed(lambda: rv.take_back(rid))
    assert took["took_back"] == [rid] and abs(J(luff.name).rot_max - got["before"]) < 1e-6

    # what hangs on a joint (the crane's slew: the luff rides on it, the hoist on that)
    hangs, out["hangs_on_joint_s"] = timed(lambda: rv.hangs_on(TB.link_to(sc, "joint", J(slew))))
    out["hangs_on_says"] = C.also_goes(hangs)

    # one joint taken away and made again: a remove record (the app's own remove, its description kept) …
    link = TB.link_to(sc, "joint", J(davit))
    rr = rv.propose(run, [C.record(run["id"], 2, "Remove the davit's joint", "remove", link, why="…")])[0]
    got, out["remove_joint_s"] = timed(lambda: rv.apply(rr["id"]))
    assert "error" not in got and J(davit) is None
    spec = got["spec"]
    back, out["joint_made_again_from_its_description_s"] = timed(lambda: rv.take_back(rr["id"]))
    assert J(davit) is not None and J(davit).motion[TB.JOINT_ID] == link["id"]
    # … and a joint a helper made, with a step the user built on it, taken back
    rv.apply(rv.propose(run, [C.record(run["id"], 3, "Remove it once more", "remove", link, why="…")])[0]["id"])
    mk = rv.propose(run, [dict(C.record(run["id"], 4, "New turning joint for the davit", "make",
                                        T.link("joint", "", davit), why="…"), spec=spec)])[0]
    got, out["make_joint_s"] = timed(lambda: rv.apply(mk["id"]))
    assert "error" not in got and J(davit) is not None
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    s.joints_index = [j.name for j in s.joints].index(davit)
    assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
    s.animations[len(s.animations) - 1].blocks[0].joint = davit
    first, out["list_what_hangs_first_s"] = timed(lambda: rv.list_first(mk["id"]))
    assert first["says"] == "also goes: 1 animation step (1 of them you made yourself)"
    took, out["take_back_joint_with_its_step_s"] = timed(lambda: rv.take_back(mk["id"]))
    assert J(davit) is None and len(took["removed_yours"]) == 1

    # the list: 100 records against the scene
    names = [j.name for j in s.joints]
    run2 = rv.new_run("limits for every joint", "stand-in:0593")
    t = time.perf_counter()
    n = 0
    while n < 100:
        for name in names:
            j = J(name)
            fld = ("rot_max", "rot_min") if j.kind == "ROTATE" else ("slide_max", "slide_min")
            for f in fld:
                if n < 100:
                    one_value(rv, sc, "joint", J(name), f, getattr(J(name), f) * 0.99 - 0.001, f"{name}: {f}",
                              run=run2, step=n + 1, apply=True)
                    n += 1
    out["propose_and_apply_100_values_s"] = round(time.perf_counter() - t, 2)
    rows, out["status_100_records_s"] = timed(lambda: rv.status(run2["id"]))
    assert len(rows) == 100 and {r["whose"] for r in rows} <= {C.STANDS, C.REPLACED}
    _all, out["status_all_records_s"] = timed(lambda: rv.status())
    out["records_in_the_folder"] = len(_all)
    assert out["status_100_records_s"] < 30.0
    assert (os.path.getmtime(blend), os.path.getsize(blend)) == stamp          # the shared file was not written
    save_result("a_stress.json", out)
