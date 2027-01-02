"""1040b · Independent attempts to send a change to the wrong thing or lose a later edit.

A fresh copy of the tour crane each time. The undo test emulates what Blender's memfile
restores, as in 0777. The record in the separate review folder survives the undo.
"""
import math

import pytest

bpy = pytest.importorskip("bpy")
from test_review_notes_0835h import addon, base, me, new, session  # noqa: E402,F401
from test_review_things import _update_same  # noqa: E402

from fresing_render.blender import review_proposals as P  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.blender import review_try as RT  # noqa: E402
from fresing_render.core import helper_tools as H  # noqa: E402
from fresing_render.core import review_store as S  # noqa: E402

rad = math.radians


@pytest.fixture
def crane(base, tmp_path):
    return new(base, tmp_path / "crane.blend")


def _limit(sc, angle):
    RT.open_try(sc, "joint", sc.fresing.joints["Boom"], "rot_max", rad(angle), show=False)
    rec = RT.apply_try(sc)
    assert rec["id"] and rec["written"] == pytest.approx(rad(angle)), rec
    return rec["id"]


def test_a_waiting_card_never_changes_the_other_motion_with_the_same_name_and_value(crane):
    leads = crane.fresing.lead_motions
    leads.add().name = "Twin"
    first = leads[0].name
    leads["Twin"].seconds = leads[first].seconds = 4.0
    R.give_all(crane, ("lead",))
    cid = P.Sink(crane).propose(session(crane).run, [H.proposal("Slower", first, "seconds", 7.0, "")])
    leads[first].name = "Moved"
    leads["Twin"].name = first
    try:
        P.accept(crane, cid)
    except P.No:
        assert leads["Moved"].seconds == 4.0
    else:
        assert leads["Moved"].seconds == 7.0
    assert leads[first].seconds == 4.0


def _made_boom(crane):
    store = R.store(crane)
    link = R.link_to(crane, "joint", crane.fresing.joints["Boom"])
    run, rid = S.new_id("r"), S.new_id("c")
    store.append("run", run, S.run_body("Find joints", "app:find_joints"))
    store.append("record", rid, S.record_body(run, 1, "Boom", link, "make", state="applied"))
    return rid


def test_try_locks_make_even_if_it_started_after_the_question(crane):
    from fresing_render.blender import review_changes as C

    rid = _made_boom(crane)
    old = crane.fresing.joints["Boom"].rot_max
    plan = C.plan(crane, [rid])
    RT.open_try(crane, "joint", crane.fresing.joints["Boom"], "rot_max", rad(80))
    with pytest.raises(C.Refused):
        C.apply(crane, plan)
    assert RT.read_try(crane) and crane.fresing.joints["Boom"].rot_max == pytest.approx(rad(80))
    RT.reset_try(crane)
    assert crane.fresing.joints["Boom"].rot_max == pytest.approx(old)


def test_undo_of_apply_shows_the_try_then_the_old_value(crane):
    from fresing_render.blender import review_changes as C

    old = crane.fresing.joints["Boom"].rot_max
    RT.open_try(crane, "joint", crane.fresing.joints["Boom"], "rot_max", rad(80), show=False)
    stamp = crane[RT.STAMP]
    rid = RT.apply_try(crane)["id"]
    assert rid

    def status():
        return next(r for r in C.rows(crane) if r["id"] == rid)["status"].lower()

    crane[RT.STAMP] = stamp                      # Ctrl+Z returns to the try with the value still at 80°
    assert "being tried" in status() and "yours" not in status()
    RT.reset_try(crane)
    assert crane.fresing.joints["Boom"].rot_max == pytest.approx(old)
    assert "taken back" in status()
    assert any(x["id"] == rid and x.get("state") == "applied" for x in R.store(crane).lines())


def test_older_change_has_to_wait_until_the_newer_one_is_back(crane):
    from fresing_render.blender import review_changes as C

    old = crane.fresing.joints["Boom"].rot_max
    earlier, later = _limit(crane, 57), _limit(crane, 66)
    with pytest.raises(C.Refused):
        C.apply(crane, C.plan(crane, [earlier]))
    assert crane.fresing.joints["Boom"].rot_max == pytest.approx(rad(66))
    C.apply(crane, C.plan(crane, [later]))
    assert crane.fresing.joints["Boom"].rot_max == pytest.approx(rad(57))
    C.apply(crane, C.plan(crane, [earlier]))
    assert crane.fresing.joints["Boom"].rot_max == pytest.approx(old)


def test_a_hand_edit_after_the_question_needs_a_new_answer(crane):
    from fresing_render.blender import review_changes as C

    rid = _limit(crane, 64)
    plan = C.plan(crane, [rid])
    crane.fresing.joints["Boom"].rot_max = rad(48)
    with pytest.raises(C.Refused):
        C.apply(crane, plan)
    assert crane.fresing.joints["Boom"].rot_max == pytest.approx(rad(48))


def test_take_back_after_swapping_names_and_updating_the_model(crane):
    from fresing_render.blender import review_changes as C

    old = crane.fresing.joints["Boom"].rot_max
    rid = _limit(crane, 57)
    joints = crane.fresing.joints
    target = R.id_of("joint", joints["Boom"])
    joints["Boom"].name = "Temporary"
    joints["Trolley"].name = "Boom"
    joints["Temporary"].name = "Trolley"
    sc = _update_same(crane, "test_crane_a.step")
    assert R.id_of("joint", sc.fresing.joints["Trolley"]) == target
    other = sc.fresing.joints["Boom"].rot_max
    assert sc.fresing.joints["Trolley"].rot_max == pytest.approx(rad(57))
    C.apply(sc, C.plan(sc, [rid]))
    assert sc.fresing.joints["Trolley"].rot_max == pytest.approx(old)
    C.apply(sc, C.plan(sc, [rid], put=True))
    assert sc.fresing.joints["Trolley"].rot_max == pytest.approx(rad(57))
    assert sc.fresing.joints["Boom"].rot_max == other


@pytest.mark.parametrize("attack", ["no id", "rename", "text for a number"])
def test_a_record_from_an_untrusted_writer_cannot_set_an_arbitrary_field(crane, attack):
    from fresing_render.blender import review_changes as C

    trusted = _limit(crane, 64)
    joint = crane.fresing.joints["Boom"]
    link = R.link_to(crane, "joint", joint)
    field, now, old = "rot_max", joint.rot_max, rad(5)
    if attack == "no id":
        link["id"] = ""
    if attack == "rename":
        field, now, old = "name", joint.name, "Someone else's joint"
    if attack == "text for a number":
        old = "0.75"
    store = S.Store(R.folder(), S.new_writer())
    rid = S.new_id("c")
    store.append("record", rid, S.record_body("", 0, "Take me back", link, field=field, state="applied",
                                              before=old, proposed=now))
    store.append("record.set", rid, S.set_body(now, "helper", "applied"))
    assert any(r["id"] == trusted for r in C.rows(crane))
    with pytest.raises(C.Refused):
        C.apply(crane, C.plan(crane, [rid]))
    assert crane.fresing.joints["Boom"].rot_max == pytest.approx(rad(64))


def test_putting_back_two_consecutive_changes_starts_with_the_first(crane):
    from fresing_render.blender import review_changes as C

    old = crane.fresing.joints["Boom"].rot_max
    earlier, later = _limit(crane, 57), _limit(crane, 66)
    C.apply(crane, C.plan(crane, [later, earlier]))
    assert crane.fresing.joints["Boom"].rot_max == pytest.approx(old)
    C.apply(crane, C.plan(crane, [earlier], put=True))
    assert crane.fresing.joints["Boom"].rot_max == pytest.approx(rad(57))
    C.apply(crane, C.plan(crane, [later], put=True))
    assert crane.fresing.joints["Boom"].rot_max == pytest.approx(rad(66))


def test_put_back_with_cylinder_rider_steps_and_lead_rows_after_reopen(crane):
    from fresing_render.blender import joints, review_changes as C
    from test_review_notes_0835h import open_

    def linked(sc):
        s = sc.fresing
        return (sorted((j.name, R.id_of("joint", j), j.rot_max, j.slide_max) for j in s.joints),
                [(c.name, R.id_of("cylinder", c), c.full_stroke) for c in s.cylinders],
                [(a.name, i, b.name, b.joint, b.duration, b.to_angle)
                 for a in s.animations for i, b in enumerate(a.blocks) if b.kind == "JOINT"],
                [(lm.name, i, b.joint, b.v1) for lm in s.lead_motions for i, b in enumerate(lm.rows)])

    # The lesson seats the trolley on the boom's assembly. Make it a direct rider instead.
    joints.set_base(crane, crane.fresing.joints["Trolley"], crane.fresing.joints["Boom"].motion)
    assert joints.rides_on(crane, crane.fresing.joints["Trolley"]).name == "Boom"
    rid = _made_boom(crane)
    before = linked(crane)
    C.apply(crane, C.plan(crane, [rid]))
    assert "Boom" not in crane.fresing.joints
    bpy.ops.wm.save_mainfile()
    sc = open_(bpy.data.filepath)
    C.apply(sc, C.plan(sc, [rid], put=True))
    assert linked(sc) == before
    assert joints.rides_on(sc, sc.fresing.joints["Trolley"]).name == "Boom"


def test_renamed_parent_after_take_back_does_not_leave_half_a_restore(crane):
    from fresing_render.blender import review_changes as C

    rid = _made_boom(crane)
    C.apply(crane, C.plan(crane, [rid]))
    crane.fresing.animations["Boom up"].name = "Boom up again"
    try:
        C.apply(crane, C.plan(crane, [rid], put=True))
    except C.Refused:
        assert "Boom" not in crane.fresing.joints
    else:
        assert any(b.joint == "Boom" for b in crane.fresing.animations["Boom up again"].blocks)
