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
    assert len(done) == 5 and J("Trolley").motion[TB.JOINT_ID] == jid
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
