"""1040b – review the changes on real helper cards, the crane and its review folder."""
import json
import math
import time

import pytest

bpy = pytest.importorskip("bpy")
from test_helper_bpy import addon, models, crane, session, boom, call  # noqa: E402,F401
from fresing_render.blender import review_proposals as P, review_try as T, review_things as R
from fresing_render.core import helper_tools as H, review_store as S


def made(scene):
    ses = session(scene)
    cid = boom(ses, low=-2, high=37)["card"]
    return P.accept(scene, cid)["records"]


def test_accept_remembers_actual_target_and_value(crane):
    records = made(crane)
    j = crane.fresing.joints["Boom"]
    lines = [x for x in R.store(crane).lines() if x["e"] == "record.set"]
    assert all(x.get("thing", {}).get("id") == R.id_of("joint", j) for x in lines)
    assert isinstance(lines[2]["before"], float) and lines[2]["before"] != records[2]["written"]


def test_make_step_lead_and_pose_survive_round_trip(crane):
    from fresing_render.blender import review_changes as C
    records = made(crane)
    s = crane.fresing
    a = s.animations.add()
    a.name = "Lift"
    b = a.blocks.add()
    b.kind, b.joint, b.duration = "JOINT", "Boom", 4
    lm = s.lead_motions.add()
    lm.name = "All"
    lm.rows.add().joint = "Boom"
    s.poses.add().name = "Up"
    s.poses["Up"].joints.add().joint = "Boom"
    rid = records[0]["id"]
    ask = C.plan(crane, [rid])
    assert "Lift" in str(ask["notes"]) and "All" in str(ask["notes"]) and "Up" in str(ask["notes"])
    C.apply(crane, ask)
    assert "Boom" not in s.joints and not a.blocks and not lm.rows and not s.poses["Up"].joints
    path = bpy.data.filepath
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    C.apply(scene, C.plan(scene, [rid], put=True))
    s = scene.fresing
    assert s.animations["Lift"].blocks[0].duration == 4
    assert s.lead_motions["All"].rows[0].joint == s.poses["Up"].joints[0].joint == "Boom"
    assert s.joints["Boom"].rot_max == pytest.approx(math.radians(37))
    assert all(r["status"] == "stands" for r in C.rows(scene))


def test_preview_and_duplicate_step_gate(crane):
    from fresing_render.blender import review_changes as C
    rec = made(crane)[2]
    j = crane.fresing.joints["Boom"]
    C.preview(crane, rec["id"])
    assert j.rot_max == pytest.approx(rec["actual"])
    assert "being tried" in C.rows(crane)[-1]["status"]
    T.reset_try(crane)
    assert j.rot_max == pytest.approx(math.radians(37))
    a = crane.fresing.animations.add()
    crane.fresing.animations_index = len(crane.fresing.animations) - 1
    b = a.blocks.add()
    b.kind, b.joint = "JOINT", "Boom"
    T.open_try(crane, "step", b, "to", 0.3, a)
    assert bpy.ops.fresing.block_duplicate() == {"CANCELLED"}
    T.reset_try(crane)
    assert len(a.blocks) == 1


def test_repeated_page_and_blank_lines_do_not_double_lost_links(tmp_path):
    from fresing_render.core import review_changes as C
    first = dict(e="note", stamp="original", text="look", links=["joint"])
    assert len(C.notes([first, dict(first, id="second save"), dict(first, stamp="new")])) == 2
    old = dict(e="note", text="look", anchor=2, links=["joint"])
    path = tmp_path / "page.frreview"
    line = json.dumps(dict(old, id="first", n=1, w="page")) + "\n"
    path.write_text(line)
    original = S.read_lines(path)
    path.write_text("\n\n" + line.replace("first", "sent again"))
    returned = S.read_lines(path)
    assert len(original) == len(returned) == 1
    assert len(C.notes(original + returned + [dict(old, anchor=3)])) == 2


def test_two_changes_leave_a_third_untouched(crane):
    from fresing_render.blender import review_changes as C
    recs = made(crane)
    ids = [r["id"] for r in recs[1:]]
    j = crane.fresing.joints["Boom"]
    other = j.slide_max
    C.apply(crane, C.plan(crane, ids))
    assert (j.rot_min, j.rot_max) == pytest.approx(tuple(r["actual"] for r in recs[1:]))
    C.apply(crane, C.plan(crane, ids, put=True))
    assert (j.rot_min, j.rot_max) == pytest.approx(tuple(r["written"] for r in recs[1:]))
    assert j.slide_max == other


def test_all_of_a_run(crane):
    from fresing_render.blender import review_changes as C, helper
    ses = session(crane)
    call(ses, "hide_parts", parts=["COVER"])
    call(ses, "add_label", part="BASE", text="The base")
    ids = [r["id"] for r in C.rows(crane)]
    C.apply(crane, C.plan(crane, ids))
    assert not crane.fresing.callouts and not helper.objects(crane, "COVER")[0].hide_render
    C.apply(crane, C.plan(crane, ids, put=True))
    assert crane.fresing.callouts[0].text == "The base" and helper.objects(crane, "COVER")[0].hide_render


def test_2000_rows_from_disk(crane):
    from fresing_render.blender import review_changes as C
    from fresing_render.core import review_changes as core
    made(crane)
    store = R.store(crane)
    link = R.link_to(crane, "joint", crane.fresing.joints["Boom"])
    for i in range(2000):
        rid = S.new_id("c")
        store.append("record", rid, S.record_body("limits", i, "Limit", link, field="rot_max",
                                                  proposed=1.0, before=0.3, state="applied"))
        store.append("record.set", rid, S.set_body(1.0, "Reviewer", "applied"))
    start = time.perf_counter()
    C.prepare(crane)
    print("Index at load, ms", round((time.perf_counter()-start)*1000, 1))
    start = time.perf_counter()
    first = core.groups(C.rows(crane))
    print("2003 changes and groups on opening, ms", round((time.perf_counter()-start)*1000, 1))
    assert len(first[0][2]) == 2000 and first[0][2][0]["status"] == "replaced by a later change"


def test_keep_a_hand_edit_then_a_new_proposal(crane):
    from fresing_render.blender import review_changes as C
    made(crane)
    j = crane.fresing.joints["Boom"]
    j.rot_max = 0.9
    ses = session(crane)
    p = H.proposal("Change the limit", "Boom", "rot_max", 0.8, "asked")
    cid = P.Sink(crane).propose(ses.run, [p])
    assert "Choose" in P.accept_all(crane, ses.run.id)
    C.keep(crane, cid)
    assert j.rot_max == pytest.approx(0.9)
    cid = P.Sink(crane).propose(ses.run, [p])
    assert P.S["cards"][cid]["records"][0]["users"]
    P.accept(crane, cid)
    rid = P.S["cards"][cid]["records"][0]["id"]
    C.apply(crane, C.plan(crane, [rid]))
    assert j.rot_max == pytest.approx(0.9)


def test_changes_buttons(crane):
    from fresing_render.blender import ui_review_changes as ui
    rid = made(crane)[2]["id"]
    op = bpy.ops.fresing.review_changes
    assert op() == {"FINISHED"}
    assert op(action="group", key="0") == {"FINISHED"}
    assert op(action="tick", key=rid) == {"FINISHED"}
    assert op(action="take") == {"FINISHED"}
    assert ui.S["ask"] and op(action="yes") == {"FINISHED"}
    assert ui.S["items"][rid]["status"] == "taken back"
    assert op(action="put", key=rid) == {"FINISHED"}
    assert op(action="yes") == {"FINISHED"}
    assert ui.S["items"][rid]["status"] == "stands"
    assert op(action="motions") == {"FINISHED"}


def test_saved_scene_and_camera_round_trip(crane):
    from fresing_render.blender import review_changes as C
    ses = session(crane)
    call(ses, "add_camera", view="ISO")
    call(ses, "save_scene", name="From here")
    cam = crane.camera.name
    ids = [r["id"] for r in C.rows(crane)]
    C.apply(crane, C.plan(crane, ids))
    assert cam not in crane.objects and "From here" not in crane.fresing.shots
    C.apply(crane, C.plan(crane, ids, put=True))
    assert crane.fresing.shots["From here"].camera.name == cam


def test_find_joints_one_then_both(crane):
    from fresing_render.blender import auto_joints as A, review_changes as C
    A.look(crane)
    try:
        assert not A.make(crane)["record"]
    finally:
        A.forget()
    rows = C.rows(crane)
    assert len(rows) == 2 and all(r["who"] == "the app" for r in rows)
    first, second = sorted(rows, key=lambda r: r["kind"])
    assert (first["kind"], second["kind"]) == ("cylinder", "joint")
    C.apply(crane, C.plan(crane, [first["id"]]))
    assert next(r for r in C.rows(crane) if r["id"] == second["id"])["status"] == "stands"
    C.apply(crane, C.plan(crane, [first["id"]], put=True))
    ids = [first["id"], second["id"]]
    C.apply(crane, C.plan(crane, ids))
    assert not crane.fresing.joints
    C.apply(crane, C.plan(crane, ids, put=True))
    assert all(r["status"] == "stands" for r in C.rows(crane))


def test_damaged_side_change_and_unrelated_writer(crane):
    from fresing_render.blender import review_changes as C
    made(crane)
    j = crane.fresing.joints["Boom"]
    link = R.link_to(crane, "joint", j)
    rid = S.new_id("c")
    store = R.store(crane)
    store.append("record", rid, S.record_body("", 1, "Limit", link, field="rot_max", state="applied",
                                              before=0.1, proposed=j.rot_max))
    store.append("record.set", rid, S.set_body(j.rot_max, "you", "applied", also=[{"at": "bad"}]))
    other = S.Store(R.folder(), S.new_writer())
    other.append("record.set", rid, dict(S.set_body(2, "you", "changed"), before=3))
    assert C.rows(crane)[-1]["before"] == 0.1
    with pytest.raises(C.Refused):
        C.plan(crane, [rid])
    assert j.rot_max == pytest.approx(math.radians(37))


def test_choose_one_of_two_after_reopen(crane):
    from fresing_render.blender import review_changes as C
    made(crane)
    j = crane.fresing.joints["Boom"]
    j.rot_max = 0.9
    ses = session(crane)
    p = H.proposal("Change the limit", "Boom", "rot_max", 0.8, "asked")
    cid = P.Sink(crane).propose(ses.run, [p])
    rid = P.S["cards"][cid]["records"][0]["id"]
    path = bpy.data.filepath
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    j = scene.fresing.joints["Boom"]
    C.choose(scene, rid, 1, try_only=True)
    assert j.rot_max == pytest.approx(0.8)
    T.reset_try(scene)
    assert j.rot_max == pytest.approx(0.9)
    C.choose(scene, rid, 1)
    row = next(r for r in C.rows(scene) if r["id"] == rid)
    assert row["status"] == "stands" and len(row["candidates"]) == 2
    assert j.rot_max == pytest.approx(0.8)
    C.apply(scene, C.plan(scene, [rid]))
    assert j.rot_max == pytest.approx(0.9)
