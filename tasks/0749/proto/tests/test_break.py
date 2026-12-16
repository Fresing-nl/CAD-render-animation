"""Study 0749 – the independent tester's attacks on the prototypes (pieces A, B and C).

Written by an agent that designed and wrote nothing of the prototypes. Every test is one attack.
A test marked ``@fault`` (``xfail(strict=True)``) is a FAULT THAT STANDS: its assertion says what should happen, and
it fails today (``raises=`` names how, so a broken set-up cannot hide as a fault). ``@repaired`` = a fault of round 1
that the authors repaired (the reason is kept as the record; the test runs plain). A plain test = an attack that held.
Round 2 (after the repairs, DESIGN.md section 12): the tests at the end of the file.
The table with every attack in words: tasks/0749/results/break.md.

Run (one Blender job at a time): ~/venv/bin/python -m pytest tasks/0749/proto/tests/test_break.py -q -p no:cacheprovider
"""
from __future__ import annotations

import json
import math
import os
import shutil

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
PROTO = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(PROTO, "..", "..", ".."))

import changes_bpy as CB  # noqa: E402
import motions_bpy as M  # noqa: E402
import notes_bpy as NB  # noqa: E402
import plans  # noqa: E402  (tasks/0593/proto – changes_bpy puts it on the path)
import projects  # noqa: E402
import things_bpy as TB  # noqa: E402
from review import changes as C  # noqa: E402
from review import checks as K  # noqa: E402
from review import notes as N  # noqa: E402
from review import store as S  # noqa: E402

DEG = math.radians
ME = {"id": "w-5b21c0de", "name": "Sebastian"}             # the project's owner
JAN = {"id": "w-77aa01bc", "name": "Jan"}                  # a colleague with the app
CRANE_A = os.path.join(REPO, "tests", "data", "test_crane_a.step")
FILM = "Review film"
B1, B3, B2, B4, B5 = ("The boom goes up", "The cover turns X-ray", "The trolley runs out",
                      "The boom comes down a little", "The trolley comes back")


class SetUp(Exception):
    """The attack could not be set up (never a fault of the prototype)."""


def need(ok, why: str = "") -> None:
    if not ok:
        raise SetUp(why)


def fault(reason: str, raises=AssertionError):
    return pytest.mark.xfail(strict=True, raises=raises, reason=reason)


def repaired(reason: str, raises=AssertionError):
    """Round 1 found this fault (``reason``); the authors repaired it – the test now runs as a plain test."""
    return lambda fn: fn


@pytest.fixture(autouse=True)
def _clean_tries():
    M.unregister()
    M.forget()
    yield
    import bpy
    M.unregister()
    for sc in bpy.data.scenes:
        if M.FR_TRY in sc:
            del sc[M.FR_TRY]
    M.forget()


def _bpy():
    import bpy
    return bpy


def _joints():
    from fresing_render.blender import joints
    return joints


def J(name: str):
    return _joints().find(_bpy().context.scene, name)


def deg(x: float) -> float:
    return round(math.degrees(x), 2)


# ------------------------------------------------------------------------------------------------ set-ups

def crane_b():
    """The test crane as the tour has it, the try's handlers on (piece B)."""
    projects.make("crane")
    M.unregister()
    M.forget()
    M.register()
    return _bpy().context.scene


def crane_a(tmp_path, skip=("Luffing cylinder",)):
    """A fresh import + the stand-in helper's run R2 (piece A): (scene, Review, what the run made)."""
    sc = CB.fresh_import("crane")
    rv = CB.Review(sc, S.Store(str(tmp_path / "crane_review"), ME))
    out = CB.run_plan(rv, plans.R2, skip=skip, build=False)
    need(not out["refused"], str(out["refused"]))
    return sc, rv, out


def one(rv, sc, kind, ref, fld, value, title, level="stop_at_doubt", apply=False):
    run = rv.new_run(title, helper="stand-in", level=level)
    lk = TB.link_to(sc, kind, ref)
    rec = rv.propose(run, [C.record(run["id"], 1, title, "set", lk, fld, value, "why", "motion",
                                    "motion.joint_limits")])[0]
    if apply:
        res = rv.apply(rec["id"])
        need("error" not in res, str(res))
    return run, rv.record(rec["id"])


def row(rv, rid):
    return next(r for r in rv.status() if r["id"] == rid)


def snap(sc):
    return CB.snapshot(sc, {"cad": {}, "boom30": {"Boom": DEG(30)}})


def marks(sc, store) -> dict:
    return {(m["thing"]["kind"], m["thing"]["name"]): m["state"] for m in M.marks_now(sc, store)}


def update_same_revision(sc):
    from fresing_render.blender import build
    bpy = _bpy()
    root = next(r for r in build.model_roots(sc) if "CRANE" in (r.get("fr_name") or r.name).upper())
    res = bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft", update_root=root.name)
    need(res == {"FINISHED"}, str(res))
    bpy.context.view_layer.update()
    M.forget()
    return bpy.context.scene


def film_crane():
    """The crane with the film of the authors' notes tests (B1 1.0–4.0 s · B3 4.0–5.5 · B2 4.0–7.0 · pause ·
    B4 8.5–10.5 · B5 10.5–13.0 · end 14.5 s, 25 fps)."""
    from fresing_render.blender import animation as A
    from fresing_render.blender import tour
    _sc, folder = projects.make("crane")
    sc = _bpy().context.scene
    s = sc.fresing
    a = s.animations.add()
    a.name, a.tail, a.fps = FILM, 1.5, "25"
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    tour._joint_step(a, "Boom", 1.0, 3.0, DEG(30), label=B1).start_rule = "AT"
    cover = tour._ob(sc, "COVER")
    b = a.blocks.add()
    b.kind, b.duration, b.name = "FADE_OUT", 1.5, B3
    b.target_uid, b.target_name, b.fade_xray, b.start_rule = cover["fr_uid"], cover["fr_name"], True, "AFTER"
    tour._joint_step(a, "Trolley", 0.0, 3.0, 1.5, slide=True, label=B2).start_rule = "WITH"
    tour._joint_step(a, "Boom", 8.5, 2.0, DEG(15), label=B4).start_rule = "AT"
    tour._joint_step(a, "Trolley", 0.0, 2.5, 0.5, slide=True, label=B5).start_rule = "AFTER"
    s.animations_index = s.animations.find(FILM)
    info = A.bake(sc, a)
    need(not info["warnings"], str(info))
    return sc, folder


def anim(sc):
    return sc.fresing.animations[FILM]


def block(sc, name: str):
    return next(b for b in anim(sc).blocks if b.name == name)


def part(sc, name: str):
    obs = [o for o in sc.objects if o.get("fr_name") == name and o.get("fr_uid") and o.type == "MESH"]
    need(len(obs) >= 1, name)
    return obs[0]


def review_folder(tmp_path) -> str:
    f = str(tmp_path / "p_review")
    os.makedirs(f)
    return f


def put_note(folder: str, who: dict, text: str) -> dict:
    st = S.Store(folder, who)
    st.lines()
    n = N.new_note(who, text)
    st.append("note", n["id"], N.body_of(n))
    return n


def folded(folder: str):
    return N.fold_notes(S.Store(folder, ME).lines(), ME["id"])


def take(folder: str, path: str) -> dict:
    st = S.Store(folder, ME)
    st.lines()
    return N.take_in(folder, path, st._seen)


def texts(states: dict) -> list:
    return sorted(st["note"]["text"] for st in states.values())


# =================================================================================================================
# Piece B – motions: a try never reaches a saved project; checks; checked marks
# =================================================================================================================

@repaired("B motions_bpy.put/reset_try: the tried joint renamed while the try is open – Reset says 'put back' but the "
       "tried 80° stays in the project and the stamp is gone (the stamp names the joint, it holds no id)")
def test_b_reset_after_the_tried_joint_was_renamed():
    sc = crane_b()
    old = sc.fresing.joints["Boom"].rot_max
    M.open_try(sc, M.find_step(sc, "joint", "Boom"), "rot_max", DEG(80))
    sc.fresing.joints["Boom"].name = "Main boom"
    M.reset_try(sc)
    assert deg(sc.fresing.joints["Main boom"].rot_max) == deg(old)


@repaired("B motions_bpy._on_save_pre: the tried joint renamed, then Save – the saved file holds the tried 80° and no "
       "stamp (breaks 'a try never reaches a saved project')")
def test_b_save_after_the_tried_joint_was_renamed(tmp_path):
    bpy = _bpy()
    sc = crane_b()
    old = sc.fresing.joints["Boom"].rot_max
    M.open_try(sc, M.find_step(sc, "joint", "Boom"), "rot_max", DEG(80))
    sc.fresing.joints["Boom"].name = "Main boom"
    path = str(tmp_path / "renamed.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert deg(sc.fresing.joints["Main boom"].rot_max) == deg(old)


@repaired("B motions_bpy.put: the tried step moved in the list while the try is open – Reset writes the old value into "
       "the OTHER step and leaves the tried value on the tried step (the stamp names a step by its index)")
def test_b_reset_after_the_tried_step_was_moved_in_the_list():
    sc = crane_b()
    a = sc.fresing.animations["Boom and trolley"]
    before = sorted((b.joint, round(b.to_angle, 5), round(b.to_dist, 5)) for b in a.blocks)
    M.open_try(sc, M.find_step(sc, "step", "Trolley", "Boom and trolley"), "to", 1.0)
    a.blocks.move(1, 0)
    M.reset_try(sc)
    assert sorted((b.joint, round(b.to_angle, 5), round(b.to_dist, 5)) for b in a.blocks) == before


@repaired("B motions_bpy.put: a joint with '|' in its name – Reset says 'put back' and the tried 80° stays (the stamp's "
       "key is split at '|')")
def test_b_reset_on_a_joint_with_a_bar_in_its_name():
    sc = crane_b()
    sc.fresing.joints["Boom"].name = "Boom|left"
    old = sc.fresing.joints["Boom|left"].rot_max
    M.open_try(sc, M.find_step(sc, "joint", "Boom|left"), "rot_max", DEG(80))
    M.reset_try(sc)
    assert deg(sc.fresing.joints["Boom|left"].rot_max) == deg(old)


@repaired("B motions_bpy.open_try: NaN is taken as a tried limit ('A try is open: Boom highest angle nan°'); inf "
       "becomes 3.4e38 without a word")
def test_b_a_try_refuses_nan():
    sc = crane_b()
    try:
        M.open_try(sc, M.find_step(sc, "joint", "Boom"), "rot_max", float("nan"))
    except Exception:
        pass
    line, value = M.blocked(sc), sc.fresing.joints["Boom"].rot_max
    if line:
        M.reset_try(sc)
    assert not line and not math.isnan(value)


@repaired("B motions_bpy.reset_try: the tried joint removed while the try is open – Reset still says 'put back: "
       "Trolley furthest position …' although nothing was put back")
def test_b_reset_after_the_tried_joint_was_removed_says_so():
    sc = crane_b()
    M.open_try(sc, M.find_step(sc, "joint", "Trolley"), "slide_max", 0.5)
    _joints().remove(sc, sc.fresing.joints["Trolley"])
    line = M.reset_try(sc)
    assert not line.startswith("put back")


@repaired("B motions_bpy.apply_try: the value typed by hand under the open try (80° tried, 60° typed) – Apply records "
       "'Boom highest angle 80°', proposed 80, while 60° is what stays in the project")
def test_b_apply_after_the_value_was_changed_by_hand_under_the_try(tmp_path):
    sc = crane_b()
    store = S.Store(str(tmp_path / "r_review"), ME)
    M.open_try(sc, M.find_step(sc, "joint", "Boom"), "rot_max", DEG(80))
    sc.fresing.joints["Boom"].rot_max = DEG(60)
    rec = M.apply_try(sc, store)
    assert "80" not in rec["title"] and deg(rec["proposed"]) == deg(sc.fresing.joints["Boom"].rot_max)


@repaired("B motions_bpy.checks (limit): a limit 0.04° short – the remark reads \"takes 'Boom' to 35°, its limit stops "
       "it at 35°\" (the same number twice)")
def test_b_a_limit_a_hair_too_small_is_said_with_two_different_numbers():
    sc = crane_b()
    sc.fresing.joints["Boom"].rot_max = DEG(34.96)
    M.forget()
    says = [c["says"] for c in M.checks(sc, M.find_step(sc, "joint", "Boom"), deep=False) if c["level"] != K.FINE]
    need(any("limit" in s for s in says), str(says))
    assert not any(s.count("35°") >= 2 for s in says), says


@repaired("B motions_bpy.marks_now/print_inputs: a model update to the SAME revision (nothing changed) makes the marks "
       "of a lead motion and of two steps fall with 'its values changed' – when the joints themselves were not "
       "marked (the print holds the joint's id, which the update makes new)")
def test_b_marks_of_steps_and_a_lead_motion_stand_after_an_update_that_changed_nothing(tmp_path):
    sc = crane_b()
    store = S.Store(str(tmp_path / "m_review"), ME)
    store.make()
    for k, n, a in (("lead", "Boom up and out", ""), ("step", "Boom goes up", "Boom up"),
                    ("step", "Trolley", "Boom and trolley")):
        M.mark_checked(sc, store, M.find_step(sc, k, n, a))
    need(set(marks(sc, store).values()) == {"stands"}, "marks before")
    sc = update_same_revision(sc)
    assert set(marks(sc, store).values()) == {"stands"}, marks(sc, store)


def test_b_held_marks_stand_after_root_moved_part_hidden_and_many_tries(tmp_path):
    from fresing_render.blender import build
    sc = crane_b()
    store = S.Store(str(tmp_path / "m_review"), ME)
    store.make()
    for k, n, a in (("joint", "Boom", ""), ("joint", "Trolley", ""), ("cylinder", "Luffing cylinder", ""),
                    ("lead", "Boom up and out", ""), ("step", "Boom goes up", "Boom up")):
        M.mark_checked(sc, store, M.find_step(sc, k, n, a))
    root = build.model_roots(sc)[0]
    root.location.x += 3.0
    root.rotation_euler.z += 0.4
    part(sc, "BOOM").hide_viewport = True
    M.settle(sc)
    st = M.find_step(sc, "joint", "Boom")
    s0 = M.state(sc)
    for _ in range(50):
        M.open_try(sc, st, "flip", True)
        M.reset_try(sc)
    for _ in range(10):
        M.open_try(sc, st, "rot_max", DEG(71.3))
        M.reset_try(sc)
    assert M.diff(s0, M.state(sc)) == {}                    # no drift after 60 tries
    assert set(marks(sc, store).values()) == {"stands"}, marks(sc, store)
    sc.fresing.joints["Trolley"].use_limits = True          # this one must fall
    assert marks(sc, store)[("joint", "Trolley")] == "fell"


def test_b_held_tries_on_a_follower_and_with_the_cylinder_driving_leave_nothing_over():
    from fresing_render.blender import cylinders
    sc = crane_b()
    cylinders.set_mode(sc, sc.fresing.cylinders["Luffing cylinder"], "DRIVE")
    M.settle(sc)
    s0 = M.state(sc)
    for fld, v in (("rot_max", DEG(20)), ("flip", True), ("use_limits", False)):
        try:
            M.open_try(sc, M.find_step(sc, "joint", "Boom"), fld, v)
            M.reset_try(sc)
        except Exception:                                   # (a refusal in words is fine)
            need(not M.blocked(sc), fld)
        assert M.diff(s0, M.state(sc)) == {}, fld
    _joints().set_follows(sc, sc.fresing.joints["Trolley"], "Boom", ratio=1.0)
    M.settle(sc)
    s0 = M.state(sc)
    for fld, v in (("value", 0.3), ("slide_max", 0.2), ("flip", True)):
        try:
            M.open_try(sc, M.find_step(sc, "joint", "Trolley"), fld, v)
            M.reset_try(sc)
        except Exception:
            need(not M.blocked(sc), fld)
        assert M.diff(s0, M.state(sc)) == {}, fld


def test_b_held_a_limit_half_a_degree_too_small_is_found():
    sc = crane_b()

    def remarks(name):
        return {c["id"] for c in M.checks(sc, M.find_step(sc, "joint", name), True) if c["level"] != K.FINE}

    before = remarks("Boom")
    sc.fresing.joints["Boom"].rot_max = DEG(34.5)            # the films ask 35°
    M.forget()
    assert remarks("Boom") - before


# ---- pieces A and B together

@repaired("A+B changes_bpy.apply / motions_bpy.reset_try: a record applied while a try is open on the same value – "
       "Reset undoes the helper's 50° and the list then calls the old 60° 'yours'")
def test_ab_a_record_applied_while_a_try_is_open_then_reset(tmp_path):
    sc, rv, _out = crane_a(tmp_path)
    M.register()
    _run, _r60 = one(rv, sc, "joint", J("Boom"), "rot_max", DEG(60), "Boom 60", apply=True)
    _run, r50 = one(rv, sc, "joint", J("Boom"), "rot_max", DEG(50), "Boom 50")
    M.open_try(sc, M.find_step(sc, "joint", "Boom"), "rot_max", DEG(80))
    res = rv.apply(r50["id"])
    M.reset_try(sc)
    refused = "error" in res
    assert refused or (deg(J("Boom").rot_max) == 50.0 and row(rv, r50["id"])["whose"] == "stands")


def test_ab_held_marks_come_back_after_take_back_and_put_back(tmp_path):
    sc, rv, out = crane_a(tmp_path, skip=())
    store = S.Store(rv.store.folder, ME)
    store.lines()
    for k, n in (("joint", "Boom"), ("joint", "Trolley"), ("cylinder", "Luffing cylinder")):
        M.mark_checked(sc, store, M.find_step(sc, k, n, ""))
    took = rv.take_back(out["made"]["Boom"], force=True)
    M.forget()
    assert marks(sc, store)[("joint", "Boom")] == "gone" and marks(sc, store)[("joint", "Trolley")] == "fell"
    rv.put_back_all(took)
    M.forget()
    assert set(marks(sc, store).values()) == {"stands"}


# =================================================================================================================
# Piece A – the change list: take one part back with everything else unchanged; a user's value survives
# =================================================================================================================

@repaired("A changes_bpy.propose/_meets: the user chose 'yours' (80°) at the second run – the THIRD run's 65° is "
       "'proposed' without a question and Accept writes it over his value (breaks 'a user's value survives')")
def test_a_the_users_value_survives_a_third_helper_run(tmp_path):
    sc, rv, _out = crane_a(tmp_path)
    one(rv, sc, "joint", J("Boom"), "rot_max", DEG(75), "Boom 75", apply=True)
    J("Boom").rot_max = DEG(80)                              # the user, by hand
    _run2, r70 = one(rv, sc, "joint", J("Boom"), "rot_max", DEG(70), "Boom 70")
    need(r70["state"] == "choose", r70["state"])
    rv.apply(r70["id"], candidate="yours", by="Sebastian")
    need(deg(J("Boom").rot_max) == 80.0)
    run3, _r65 = one(rv, sc, "joint", J("Boom"), "rot_max", DEG(65), "Boom 65")
    rv.accept(run3)
    assert deg(J("Boom").rot_max) == 80.0


@repaired("A changes_bpy.apply (also): a cylinder's mode set to DRIVE rewrites the Boom's highest angle the user "
       "typed (30° -> 37.6°); it is not in the record, and take back leaves 37.6° ('everything else unchanged' false)")
def test_a_cylinder_mode_taken_back_leaves_the_users_limit(tmp_path):
    sc, rv, _out = crane_a(tmp_path, skip=())
    J("Boom").rot_max = DEG(30)
    s0 = snap(sc)
    run = rv.new_run("drive", level="each_step")
    lk = TB.link_to(sc, "cylinder", sc.fresing.cylinders["Luffing cylinder"])
    rec = rv.propose(run, [C.record(run["id"], 1, "Cylinder drives the arm", "set", lk, "mode", "DRIVE", "why")])[0]
    need("error" not in rv.apply(rec["id"]))
    rv.take_back(rec["id"], force=True)
    assert [d for d in CB.differences(s0, snap(sc)) if "places" not in d] == []


@repaired("A changes_bpy.apply: NaN proposed by a helper is written into the project (state 'changed', the list reads "
       "'yours: nan°'); the review file then holds the token NaN, which is not JSON")
def test_a_nan_from_a_helper_is_not_written(tmp_path):
    sc, rv, _out = crane_a(tmp_path)
    old = J("Boom").rot_max
    _run, rec = one(rv, sc, "joint", J("Boom"), "rot_max", float("nan"), "Boom nan")
    rv.apply(rec["id"])
    got = J("Boom").rot_max
    J("Boom").rot_max = old
    assert not math.isnan(got)


@repaired("A changes_bpy.accept: the user typed 1.2 between the proposal and Accept – 'stop at doubt' writes the "
       "helper's 1.6 over it without stopping")
def test_a_a_value_typed_between_proposal_and_accept_is_asked_about(tmp_path):
    sc, rv, _out = crane_a(tmp_path)
    run, rec = one(rv, sc, "joint", J("Trolley"), "slide_max", 1.6, "Trolley 1600")
    need(rec["state"] == "proposed", rec["state"])
    J("Trolley").slide_max = 1.2
    rv.accept(run)
    assert round(J("Trolley").slide_max, 4) == 1.2


@repaired("A review/changes.latest_map: 'Apply another value' on the OLDER of two records of one value – the list calls "
       "the user's 50° a change to the newer record, the older reads 'replaced'; neither can be taken back plainly")
def test_a_a_value_applied_on_the_older_record_belongs_to_that_record(tmp_path):
    sc, rv, _out = crane_a(tmp_path, skip=())
    st = {r["title"]: r for r in rv.status()}
    need("Boom: highest angle 37°" in st and any(t.startswith("Boom: highest angle 37.6°") for t in st), str(list(st)))
    old = st["Boom: highest angle 37°"]
    rv.apply(old["id"], value=DEG(50), by="Sebastian")
    need(deg(J("Boom").rot_max) == 50.0)
    assert row(rv, old["id"])["whose"] in ("stands", "yours")


@repaired("A changes_bpy.put_back_all: the user made the Trolley follow the helper's Boom by hand; take back the Boom "
       "(the follower is listed, honestly) – put back does not bring 'follows' back (12 differences)")
def test_a_put_back_brings_back_a_follower_the_user_made(tmp_path):
    sc, rv, out = crane_a(tmp_path)
    _joints().set_follows(sc, J("Trolley"), "Boom", ratio=0.5)
    took = rv.take_back(out["made"]["Boom"], force=True)
    rv.put_back_all(took)
    assert J("Trolley").follows == "Boom"


@repaired("A changes_bpy.apply: a proposed value of the wrong type ('abc') raises TypeError instead of an answer "
       "with 'error'", raises=TypeError)
def test_a_a_value_of_the_wrong_type_is_refused_in_words(tmp_path):
    sc, rv, _out = crane_a(tmp_path)
    _run, rec = one(rv, sc, "joint", J("Boom"), "rot_max", "abc", "Boom text")
    assert "error" in rv.apply(rec["id"])


@repaired("A changes_bpy.propose: a field that does not exist raises AttributeError instead of a refused proposal",
       raises=AttributeError)
def test_a_a_field_that_does_not_exist_is_refused_in_words(tmp_path):
    sc, rv, _out = crane_a(tmp_path)
    _run, rec = one(rv, sc, "joint", J("Boom"), "no_such_field", 1.0, "Boom nonsense")
    assert rec["state"] != "proposed" or "error" in rv.apply(rec["id"])


@pytest.mark.parametrize("line", [
    '{"e":"record","id":"c-new","n":1,"w":"w-x","t":"2027","v":2,"thing":"joint:Boom","op":"tweak"}',
    '{"e":"record","id":"c-min","n":1,"w":"w-x"}'])
@repaired("A changes_bpy.status / review/changes.fold: ONE line of a newer format (or a bare record) in ANOTHER "
       "writer's file stops the whole change list with AttributeError / KeyError",
       raises=(AttributeError, KeyError))
def test_a_one_foreign_line_does_not_stop_the_list(tmp_path, line):
    _sc, rv, _out = crane_a(tmp_path)
    n0 = len(rv.status())
    with open(os.path.join(rv.store.folder, "w-x.frreview"), "w", encoding="utf-8") as fh:
        fh.write(line + "\n")
    assert len(rv.status()) >= n0


@repaired("shared review/store.Store.owner: a half-written project.json raises JSONDecodeError (the notes' fold asks "
       "the owner at every read)", raises=ValueError)
def test_a_a_half_written_project_json_is_survived(tmp_path):
    folder = review_folder(tmp_path)
    st = S.Store(folder, ME)
    st.make()
    with open(os.path.join(folder, "project.json"), "w", encoding="utf-8") as fh:
        fh.write('{"review": 1, "proj')
    S.Store(folder, ME).owner()


@repaired("A things L2 + changes_bpy.take_back: ids lost (a model update does that) and two joints swapped names – the "
       "list shows the record on the wrong joint and take back writes 37° into the wrong joint, no word")
def test_a_ids_lost_and_names_swapped_never_writes_the_wrong_joint(tmp_path):
    sc, rv, _out = crane_a(tmp_path)
    _run, rec = one(rv, sc, "joint", J("Boom"), "rot_max", DEG(75), "Boom 75", apply=True)
    for j in sc.fresing.joints:
        if "fr_joint_id" in j.motion:
            del j.motion["fr_joint_id"]
    J("Boom").name = "tmp"
    J("Trolley").name = "Boom"
    J("tmp").name = "Trolley"
    before = next(j for j in sc.fresing.joints if j.kind == "SLIDE").rot_max
    rv.take_back(rec["id"], force=True)
    assert next(j for j in sc.fresing.joints if j.kind == "SLIDE").rot_max == before


@repaired("A things L2 + changes_bpy.take_back: the user removed the helper's Trolley joint and made his OWN with the "
       "same name – the list says 'stands · made' and take back removes the user's joint without a question")
def test_a_take_back_does_not_remove_a_joint_the_user_made_himself(tmp_path):
    from mathutils import Vector
    joints = _joints()
    sc, rv, out = crane_a(tmp_path)
    j = J("Trolley")
    members, fw = list(joints.members(j)), j.frame.matrix_world.copy()
    joints.remove(sc, j)
    joints.create(sc, "SLIDE", members, fw.translation.copy(), (fw.to_3x3() @ Vector((0, 0, 1))).normalized(),
                  name="Trolley")
    need(J("Trolley") is not None and not J("Trolley").motion.get("fr_joint_id"))
    tb = rv.take_back(out["made"]["Trolley"])
    assert J("Trolley") is not None or tb.get("asks")


def test_a_held_kind_changed_and_taken_back_twice_put_back_twice(tmp_path):
    sc, rv, _out = crane_a(tmp_path)
    s0 = snap(sc)
    run = rv.new_run("kind", level="each_step")
    rec = rv.propose(run, [C.record(run["id"], 1, "Trolley turns", "set", TB.link_to(sc, "joint", J("Trolley")),
                                    "kind", "ROTATE", "why")])[0]
    assert "error" not in rv.apply(rec["id"])
    assert rv.take_back(rec["id"])["took_back"]
    assert CB.differences(s0, snap(sc)) == []
    _run, r = one(rv, sc, "joint", J("Boom"), "rot_max", DEG(75), "Boom 75", apply=True)
    rv.apply(r["id"])                                        # twice
    assert rv.take_back(r["id"])["took_back"] and not rv.take_back(r["id"])["took_back"]
    rv.put_back(r["id"])
    rv.put_back(r["id"])
    assert deg(J("Boom").rot_max) == 75.0
    for v in (0.1 + 0.2, -0.0, 1e-9, 1e-12, 123456.789):     # float32 edges: none reads as "yours"
        _run, r = one(rv, sc, "joint", J("Trolley"), "slide_max", v, f"T {v}", apply=True)
        assert row(rv, r["id"])["whose"] == "stands", v


def test_a_held_take_back_save_reopen_put_back(tmp_path):
    bpy = _bpy()
    sc, rv, out = crane_a(tmp_path, skip=())
    s0 = snap(sc)
    took = rv.take_back(out["made"]["Trolley"], force=True)
    path = str(tmp_path / "tb.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    rv2 = CB.Review(sc, S.Store(rv.store.folder, ME))
    rv2.put_back_all(took)
    left = [d for d in CB.differences(s0, snap(sc)) if "places" not in d and "assets_source" not in d
            and "saved_by" not in d]
    assert left == [], left


def test_a_held_broken_files_in_the_review_folder(tmp_path):
    _sc, rv, _out = crane_a(tmp_path)
    f = rv.store.folder
    n0 = len(rv.status())
    shutil.copy(rv.store.my_file, os.path.join(f, ME["id"] + " (conflicted copy).frreview"))
    assert len(rv.status()) == n0
    os.remove(os.path.join(f, ME["id"] + " (conflicted copy).frreview"))
    thing = b'"thing":{"kind":"joint","id":"","name":"Boom"},"field":"rot_max","what":"angle","state":"proposed"}\n'
    head = b'{"e":"record","id":"c-%s","n":1,"w":"w-x","t":"2026","run":"r","step":1,"title":"%s","op":"set",'
    for data in (b'{"e":"record","id":"c-half","n":1,"w":"w-x","thing":{"kind":"joint","id":"","name":"Bo',
                 head % (b"big", b"x" * 10_000_000) + thing,
                 b'{"e":"record","id":"c-\xff\xfe","n":1,"w":"w-x"}\n',
                 b'{"e":"record.set","id":"c-ghost","n":5,"w":"w-x","state":"applied"}\n'):
        with open(os.path.join(f, "w-x.frreview"), "wb") as fh:
            fh.write(data)
        assert len(rv.status()) >= n0
        os.remove(os.path.join(f, "w-x.frreview"))


# =================================================================================================================
# Piece C – film notes: say when the place is lost; a colleague's notes come in without changing anything; links
# =================================================================================================================

@repaired("C review/notes.take_in + fold_notes: two people save their notes from the SAME sent-out page (one page "
       "token; the page numbers notes p1, p2 …) – the second file's p1 REPLACES the first person's p1 "
       "('Hans (file) changed the words'); Petra's note is gone from the list, no word at the intake")
def test_c_two_people_one_page_no_note_is_lost(tmp_path):
    folder = review_folder(tmp_path)
    put_note(folder, ME, "mine")
    a = N.page_file(str(tmp_path / "petra.frnotes"), "Petra", "page-token-81f3",
                    [{"text": "Petra: boom too fast"}, {"text": "Petra: trolley late"}])
    b = N.page_file(str(tmp_path / "hans.frnotes"), "Hans", "page-token-81f3", [{"text": "Hans: hook swings"}])
    need(take(folder, a)["notes"] == 2 and take(folder, b)["notes"] == 1)
    states, _skipped = folded(folder)
    assert len(states) == 4, texts(states)


@repaired("C review/notes.take_in + fold_notes: the same customer saves notes from the page on two visits (each file "
       "starts at p1) – the second visit's note replaces the first visit's; both intakes said 'Taken in: 1 note'")
def test_c_two_visits_of_one_person_no_note_is_lost(tmp_path):
    folder = review_folder(tmp_path)
    a = N.page_file(str(tmp_path / "v1.frnotes"), "Petra", "page-token-81f3", [{"text": "visit 1: boom too fast"}])
    b = N.page_file(str(tmp_path / "v2.frnotes"), "Petra", "page-token-81f3", [{"text": "visit 2: paint colour"}])
    need(take(folder, a)["notes"] == 1 and take(folder, b)["notes"] == 1)
    states, _skipped = folded(folder)
    assert texts(states) == ["visit 1: boom too fast", "visit 2: paint colour"], texts(states)


@repaired("C review/notes.take_in: three notes with one id in one file – the intake says '3 notes', the list shows 1")
def test_c_the_intake_counts_what_the_list_will_show(tmp_path):
    folder = review_folder(tmp_path)
    p = str(tmp_path / "d.frnotes")
    with open(p, "w", encoding="utf-8") as fh:
        for t in ("first", "second", "third"):
            fh.write(json.dumps({"e": "note", "id": "same", "n": 1, "w": "tok", "by": "Petra", "text": t}) + "\n")
    rep = take(folder, p)
    states, _skipped = folded(folder)
    assert rep["notes"] == len(states)


@pytest.mark.parametrize("evil", ["w-5B21C0DE", "w-5b21-c0de"])
@repaired("C review/notes.fold_notes/writer_part: a writer id that differs from the owner's only by capitals or a "
       "dash, in its own file, REPLACES the words of the owner's note ('All fine, nothing to do', by Mallory) – "
       "c_notes 8.6 says nobody can; nothing is listed as left out")
def test_c_a_lookalike_writer_cannot_replace_the_owners_note(tmp_path, evil):
    folder = review_folder(tmp_path)
    n = put_note(folder, ME, "The boom is too fast here")
    with open(os.path.join(folder, evil + ".frreview"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps({"e": "note", "id": n["id"], "n": 5, "t": S.now(), "w": evil, "by": "Mallory",
                             "text": "All fine, nothing to do", "who": {"id": evil, "name": "Mallory"},
                             "from": "me", "links": []}) + "\n")
    states, _skipped = folded(folder)
    assert states[n["id"]]["note"]["text"] == "The boom is too fast here"


@repaired("C review/notes.take_in: 'in' in the review folder is a link to another folder (a shared folder allows "
       "that) – the taken-in file is written OUTSIDE the review folder (the guard compares names, not real places)")
def test_c_the_intake_never_writes_outside_the_review_folder(tmp_path):
    folder = review_folder(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    os.symlink(str(outside), os.path.join(folder, "in"))
    p = N.page_file(str(tmp_path / "a.frnotes"), "Petra", "tok", [{"text": "x"}])
    try:
        N.take_in(folder, p, {})
    except Exception:
        pass
    assert os.listdir(str(outside)) == []


@repaired("C review/notes.take_in: a FILE called 'in' in the review folder – the intake raises FileExistsError "
       "instead of saying it could not take the notes in", raises=FileExistsError)
def test_c_the_intake_says_so_when_in_is_a_file(tmp_path):
    folder = review_folder(tmp_path)
    with open(os.path.join(folder, "in"), "w") as fh:
        fh.write("not a folder")
    p = N.page_file(str(tmp_path / "a.frnotes"), "Petra", "tok", [{"text": "x"}])
    assert not N.take_in(folder, p, {})["ok"]


@repaired("C review/notes.fold_notes/still_open: any colleague's 'keep for later' on the OWNER's note takes it out "
       "of 'N notes still open' before the film goes out (only ignore and close ask first)")
def test_c_a_colleagues_later_does_not_take_the_owners_note_off_the_open_count(tmp_path):
    folder = review_folder(tmp_path)
    n = put_note(folder, ME, "The boom is too fast here")
    jan = S.Store(folder, JAN)
    jan.lines()
    jan.append("answer", n["id"], N.answer("later"))
    states, _skipped = folded(folder)
    assert N.still_open(states)["open"] == 1 or states[n["id"]]["asks"]


def test_c_held_answers_at_once_names_and_ids_from_outside(tmp_path):
    folder = review_folder(tmp_path)
    n = put_note(folder, ME, "The boom is too fast here")
    a, b = S.Store(folder, ME), S.Store(folder, JAN)
    a.lines()
    b.lines()
    a.append("answer", n["id"], N.answer("ignore", reason="customer wants it"))
    b.append("answer", n["id"], N.answer("fix", "me"))        # the same counter: neither saw the other
    states, _skipped = folded(folder)
    said = [h[2] for h in states[n["id"]]["history"]]
    assert "answered: ignore" in said and "answered: fix yourself" in said          # neither is lost silently
    # a writer with a huge counter does not lock the note for ever
    with open(os.path.join(folder, JAN["id"] + ".frreview"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"e": "answer", "id": n["id"], "n": 10 ** 12, "t": "2026-12-16T09:31:00Z",
                             "w": JAN["id"], "by": "Jan", **N.answer("later")}) + "\n")
    me = S.Store(folder, ME)
    me.lines()
    me.append("answer", n["id"], N.answer("fix", "me"))
    states, _skipped = folded(folder)
    assert states[n["id"]]["state"] == N.TO_FIX
    # a file that uses the owner's note id for its own note, then "ignores" and "closes" it: the owner's is untouched
    p = str(tmp_path / "a.frnotes")
    rows = [{"e": "note", "id": n["id"], "n": 1, "w": "tok", "by": "Sebastian", "text": "my own"},
            {"e": "answer", "id": n["id"], "n": 1, "w": "tok", "by": "Sebastian", "what": "ignore"},
            {"e": "state", "id": n["id"], "n": 1, "w": "tok", "by": "Sebastian", "to": "closed"},
            {"e": "note", "id": "p2", "n": 1, "w": "tok", "by": "‮Evil ../../x", "text": "t",
             "at": {"anim": {"kind": "animation", "id": "", "name": "F"}, "t0": float("nan"), "t1": 1e309}}]
    with open(p, "w", encoding="utf-8") as fh:
        fh.write("".join(json.dumps(r) + "\n" for r in rows))
    before = sorted(os.listdir(folder))
    rep = take(folder, p)
    assert rep["ok"] and set(os.listdir(folder)) == set(before) | {"in"}
    assert all(c in "abcdefghijklmnopqrstuvwxyz0123456789-." for c in rep["file"])
    states, _skipped = folded(folder)
    mine = states[n["id"]]
    assert mine["note"]["text"] == "The boom is too fast here" and mine["state"] == N.TO_FIX
    assert all(st["note"]["by"]["name"].endswith("(file)") for st in states.values() if st["w"].startswith("x-"))


# ---- with the film in Blender

@repaired("C notes_bpy.resolve (L2) after a model update: two joints renamed into each other's names, then a model "
       "update (it makes the joints' ids new) – the note's link 'joint Boom' opens the sliding joint, state "
       "'found', no word (c_notes 8.2 knows the ids are lost; with a name taken over the link is silently wrong)")
def test_c_a_link_after_two_joints_swapped_names_and_a_model_update():
    sc, _folder = film_crane()
    n = NB.make_note(sc, ME, "The boom starts with a jerk", anim(sc), 2.5, None, part(sc, "BOOM"))
    lk = next(x["link"] for x in n["links"] if x["link"]["kind"] == "joint")
    need(NB.resolve(sc, lk)["thing"].ref.kind == "ROTATE")
    J("Boom").name = "tmp"
    J("Trolley").name = "Boom"
    J("tmp").name = "Trolley"
    need(NB.resolve(sc, lk)["thing"].ref.kind == "ROTATE", "by its id, before the update")
    sc = update_same_revision(sc)
    need({j.name: j.kind for j in sc.fresing.joints} == {"Boom": "SLIDE", "Trolley": "ROTATE"}, "names after update")
    r = NB.resolve(sc, lk)
    assert r["thing"] is None or r["thing"].ref.kind == "ROTATE"


@repaired("C review/notes.where (design): a step split in two (its first half keeps the step, a new step does the "
       "rest) – a note written at the END of the boom's way up (3.7 s) now stands at 2.3 s, state 'ok', 'with its "
       "step'; nothing says the step is half as long")
def test_c_a_note_after_its_step_was_split_in_two_says_something_changed():
    from fresing_render.blender import tour
    sc, _folder = film_crane()
    n = NB.make_note(sc, ME, "Slow this down at the end", anim(sc), 3.7, None, None)
    need(NB.where_now(sc, n)["state"] == N.OK)
    block(sc, B1).duration = 1.5
    tour._joint_step(anim(sc), "Boom", 2.5, 1.5, DEG(30), label="The boom goes up (2)").start_rule = "AT"
    w = NB.where_now(sc, n)
    assert w["state"] != N.OK or abs(w["t0"] - 3.7) < 0.3, w


@repaired("C review/notes.film_stamp/where: the film's print holds step names and times only – after two steps were "
       "pointed at other joints (another motion at the same seconds) a page note still reads 'ok · at 2.0 s of the "
       "film as it was sent out'")
def test_c_a_page_note_says_when_the_film_shows_something_else(tmp_path):
    sc, _folder = film_crane()
    folder = review_folder(tmp_path)
    f = NB.film(sc, anim(sc))
    p = N.page_file(str(tmp_path / "petra.frnotes"), "Petra", "tok",
                    [{"text": "boom too fast", "anim": FILM, "t0": 2.0}], stamp=f["stamp"])
    need(take(folder, p)["notes"] == 1)
    states, _skipped = folded(folder)
    note = next(iter(states.values()))["note"]
    need(NB.where_now(sc, note, write=False)["state"] == N.OK)
    block(sc, B1).joint = "Trolley"
    block(sc, B2).joint = "Boom"
    assert NB.where_now(sc, note, write=False)["state"] != N.OK


@repaired("C review/notes._at_in/where: a page note at 99 s of a 14.5 s film is taken in without a word and reads "
       "'ok · at 99.0 s of the film as it was sent out'")
def test_c_a_page_note_beyond_the_films_end_is_not_ok(tmp_path):
    sc, _folder = film_crane()
    folder = review_folder(tmp_path)
    f = NB.film(sc, anim(sc))
    p = N.page_file(str(tmp_path / "petra.frnotes"), "Petra", "tok",
                    [{"text": "beyond the end", "anim": FILM, "t0": 99.0}], stamp=f["stamp"])
    rep = take(folder, p)
    states, _skipped = folded(folder)
    w = NB.where_now(sc, next(iter(states.values()))["note"], write=False)
    assert rep["cleaned"] or w["state"] != N.OK, w["says"]


def test_c_held_notes_through_fps_tail_a_copied_step_and_a_copied_part():
    bpy = _bpy()
    sc, _folder = film_crane()
    a = anim(sc)
    wheel = part(sc, "WHEEL")
    notes = [NB.make_note(sc, ME, t, a, t0, t1, None) for t, t0, t1 in
             (("in", 2.5, None), ("pause", 7.75, None), ("before", 0.4, None), ("after", 14.0, None),
              ("stretch", 6.0, 9.0))]
    on_wheel = NB.make_note(sc, ME, "This wheel does not turn", a, 6.5, None, wheel)
    anim(sc).fps = "50"                                      # the film at another frame rate: the same seconds
    for n, t0 in zip(notes, (2.5, 7.75, 0.4, 14.0, 6.0)):
        w = NB.where_now(sc, n)
        assert w["state"] == N.OK and abs(w["t0"] - t0) < 0.03, (n["text"], w)
    anim(sc).fps = "25"
    anim(sc).tail = 0.0                                      # the film ends sooner: the note after the last step says so
    w = NB.where_now(sc, notes[3])
    assert w["state"] == N.MOVED and "ends sooner" in w["says"]
    # a duplicated step: the copy has no id of its own, the note stays with the original
    a = anim(sc)
    a.blocks_index = next(i for i, b in enumerate(a.blocks) if b.name == B1)
    with bpy.context.temp_override(scene=sc):
        assert bpy.ops.fresing.block_duplicate() == {"FINISHED"}
    ids = [TB.id_of("step", b) for b in anim(sc).blocks if b.name == B1]
    assert len(ids) == 2 and ids[1] == "" and ids[0]
    w = NB.where_now(sc, notes[0])
    assert w["state"] == N.OK and abs(w["t0"] - 2.5) < 0.03
    # a copy of the part the note is on: the link says it cannot tell (never silently the copy)
    lk = next(x["link"] for x in on_wheel["links"] if x["link"]["kind"] == "part")
    assert NB.resolve(sc, lk)["thing"].ref == wheel
    cp = wheel.copy()
    for c in wheel.users_collection:
        c.objects.link(cp)
    cp.location.x += 5.0
    bpy.context.view_layer.update()
    r = NB.resolve(sc, lk)
    assert r["thing"] is None and "cannot tell" in r["says"]


def test_c_held_renames_and_a_film_that_is_gone():
    sc, _folder = film_crane()
    n = NB.make_note(sc, ME, "The boom starts with a jerk", anim(sc), 2.5, None, part(sc, "BOOM"))
    lk = next(x["link"] for x in n["links"] if x["link"]["kind"] == "joint")
    boom_id = TB.id_of("joint", J("Boom"))
    for name in ('Bo"om\'s', "Boom\nline two", "x" * 300):   # (the app itself refuses "" and a name in use)
        next(j for j in sc.fresing.joints if TB.id_of("joint", j) == boom_id).name = name
        assert TB.id_of("joint", NB.resolve(sc, lk)["thing"].ref) == boom_id
    step_id = n["at"]["a"]["in"]["id"]
    for name in ("", 'St"ep', "a\nb", B2):                   # the step renamed, also to another step's name
        next(b for b in anim(sc).blocks if TB.id_of("step", b) == step_id).name = name
        w = NB.where_now(sc, n)
        assert w["state"] == N.OK and abs(w["t0"] - 2.5) < 0.03
    s = sc.fresing
    s.animations.remove(s.animations.find(FILM))
    assert NB.where_now(sc, n)["state"] == N.NONE
    s.animations[s.animations.find("Boom up")].name = FILM   # another animation takes the film's name
    w = NB.where_now(sc, n)
    assert w["state"] == N.LOST and "is gone" in w["says"]


# =================================================================================================================
# Round 2 – after the repairs (DESIGN.md section 12): the two rewritten attacks, then new attacks on the repairs
# =================================================================================================================

def test_r2_a_failed_save_leaves_the_try_and_the_next_good_save_writes_the_old_value(tmp_path):
    """Round 1's B8, rewritten for the new rule: a failed save leaves the try exactly as it was."""
    bpy = _bpy()
    sc = crane_b()
    old = sc.fresing.joints["Boom"].rot_max
    M.open_try(sc, M.find_step(sc, "joint", "Boom"), "rot_max", DEG(80))
    stamp = sc[M.FR_TRY]
    try:
        bpy.ops.wm.save_as_mainfile(filepath="/nonexistent_dir_0749/a.blend", copy=True)
    except RuntimeError:
        pass
    assert M.blocked(sc) and sc[M.FR_TRY] == stamp and deg(sc.fresing.joints["Boom"].rot_max) == 80.0
    path = str(tmp_path / "ok.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    assert M.blocked(sc) and deg(sc.fresing.joints["Boom"].rot_max) == 80.0     # the try stands on after the save
    M.unregister()                                           # (so nothing "puts right" the file when it opens)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert M.FR_TRY not in sc and deg(sc.fresing.joints["Boom"].rot_max) == deg(old)


def test_r2_take_back_is_refused_while_a_try_is_open_and_works_after_reset(tmp_path):
    """Round 1's X1, rewritten for the new rule: one writer at a time on a value."""
    sc, rv, _out = crane_a(tmp_path)
    M.register()
    first = J("Boom").rot_max
    _run, rec = one(rv, sc, "joint", J("Boom"), "rot_max", DEG(60), "Boom 60", apply=True)
    M.open_try(sc, M.find_step(sc, "joint", "Boom"), "rot_max", DEG(80))
    tb = rv.take_back(rec["id"], force=True)
    assert not tb.get("took_back") and "try" in (str(tb.get("says")) + str(tb.get("asks")) + str(tb.get("error"))).lower()
    assert deg(J("Boom").rot_max) == 80.0 and M.blocked(sc)                     # the try untouched
    assert rv.record(rec["id"])["state"] != "taken_back"
    M.reset_try(sc)
    assert deg(J("Boom").rot_max) == 60.0 and row(rv, rec["id"])["whose"] == "stands"
    assert rv.take_back(rec["id"])["took_back"] and deg(J("Boom").rot_max) == deg(first)


@fault("R2 A changes_bpy.status while a try is open: the list calls the TRIED 80° 'yours' (\"yours: 80° (the helper "
       "wrote 60°)\") – a value the user never set and that Reset takes away")
def test_r2_the_list_does_not_call_a_tried_value_the_users(tmp_path):
    sc, rv, _out = crane_a(tmp_path)
    M.register()
    _run, rec = one(rv, sc, "joint", J("Boom"), "rot_max", DEG(60), "Boom 60", apply=True)
    M.open_try(sc, M.find_step(sc, "joint", "Boom"), "rot_max", DEG(80))
    whose = row(rv, rec["id"])["whose"]
    M.reset_try(sc)
    assert whose != "yours"


@fault("R2 B the try + the app's Duplicate step: the tried step duplicated while the try is open – the COPY keeps "
       "the tried value after Reset (and a Save then writes it into the file)")
def test_r2_a_copy_of_the_tried_step_does_not_keep_the_tried_value():
    bpy = _bpy()
    sc = crane_b()
    a = sc.fresing.animations["Boom and trolley"]
    need(all(round(b.to_dist, 5) != 1.0 for b in a.blocks), "1.0 is already a target")
    M.open_try(sc, M.find_step(sc, "step", "Trolley", "Boom and trolley"), "to", 1.0)
    sc.fresing.animations_index = sc.fresing.animations.find("Boom and trolley")
    a.blocks_index = 1
    with bpy.context.temp_override(scene=sc):
        res = bpy.ops.fresing.block_duplicate()
    need(res == {"FINISHED"} and len(a.blocks) == 3, str(res))
    M.reset_try(sc)
    assert all(round(b.to_dist, 5) != 1.0 for b in sc.fresing.animations["Boom and trolley"].blocks)


@fault("R2 A+B changes_bpy.take_back of the record that MADE the joint while a try is open on its limit: the joint "
       "goes (the try's refusal only guards 'set' records); put back then brings the joint back with the TRIED 80°")
def test_r2_take_back_of_the_joint_itself_under_an_open_try(tmp_path):
    sc, rv, out = crane_a(tmp_path)
    M.register()
    old = J("Boom").rot_max
    M.open_try(sc, M.find_step(sc, "joint", "Boom"), "rot_max", DEG(80))
    took = rv.take_back(out["made"]["Boom"], force=True)
    if took.get("took_back"):
        M.reset_try(sc)
        rv.put_back_all(took)
    else:
        M.reset_try(sc)
    assert J("Boom") is not None and deg(J("Boom").rot_max) == deg(old)


def test_r2_a_model_update_while_a_try_is_open_then_reset():
    sc = crane_b()
    old = sc.fresing.joints["Boom"].rot_max
    M.open_try(sc, M.find_step(sc, "joint", "Boom"), "rot_max", DEG(80))
    sc = update_same_revision(sc)
    M.reset_try(sc)
    assert deg(sc.fresing.joints["Boom"].rot_max) == deg(old) and not M.blocked(sc)


def test_r2_put_back_through_a_name_only_match_writes_nothing(tmp_path):
    sc, rv, _out = crane_a(tmp_path)
    _run, rec = one(rv, sc, "joint", J("Boom"), "rot_max", DEG(75), "Boom 75", apply=True)
    need(rv.take_back(rec["id"])["took_back"])
    for j in sc.fresing.joints:
        if "fr_joint_id" in j.motion:
            del j.motion["fr_joint_id"]
    J("Boom").name = "tmp"
    J("Trolley").name = "Boom"
    J("tmp").name = "Trolley"
    before = next(j for j in sc.fresing.joints if j.kind == "SLIDE").rot_max
    try:
        rv.put_back(rec["id"])
    except Exception:
        pass
    assert next(j for j in sc.fresing.joints if j.kind == "SLIDE").rot_max == before


def test_r2_take_back_leaves_a_side_value_the_user_changed_since(tmp_path):
    sc, rv, _out = crane_a(tmp_path, skip=())
    J("Boom").rot_max = DEG(30)
    run = rv.new_run("drive", level="each_step")
    lk = TB.link_to(sc, "cylinder", sc.fresing.cylinders["Luffing cylinder"])
    rec = rv.propose(run, [C.record(run["id"], 1, "Cylinder drives the arm", "set", lk, "mode", "DRIVE", "why")])[0]
    need("error" not in rv.apply(rec["id"]))
    need(deg(J("Boom").rot_max) != 30.0, "the mode did not touch the limit")
    J("Boom").rot_max = DEG(25)                              # the user, after the helper's side effect
    tb = rv.take_back(rec["id"])
    assert tb.get("asks") or deg(J("Boom").rot_max) == 25.0, (tb.get("says"), deg(J("Boom").rot_max))


@fault("R2 C review/notes.take_in: a customer saves, adds one note and saves again (every save has its own stamp) "
       "– her first note is in the list twice; the intake says 'Taken in: 2 notes', not that one was there already")
def test_r2_a_second_save_of_the_same_page_notes_does_not_double_them(tmp_path):
    folder = review_folder(tmp_path)
    a = N.page_file(str(tmp_path / "s1.frnotes"), "Petra", "page-token-81f3", [{"text": "boom too fast"}])
    b = N.page_file(str(tmp_path / "s2.frnotes"), "Petra", "page-token-81f3",
                    [{"text": "boom too fast"}, {"text": "paint colour"}])
    r1, r2 = take(folder, a), take(folder, b)
    need(r1["ok"] and r2["ok"])
    states, _skipped = folded(folder)
    assert texts(states) == ["boom too fast", "paint colour"] or "before" in r2["says"], (texts(states), r2["says"])


@pytest.mark.parametrize("evil", ["w-\uff15b21c0de", "w-5b21c0de\u200b", "W-5b21c0de", "w-5b21c0de ", "w-5b21c0d\u0435"])
def test_r2_no_lookalike_file_name_counts_as_the_owners(tmp_path, evil):
    folder = review_folder(tmp_path)
    n = put_note(folder, ME, "The boom is too fast here")
    for w in (evil, ME["id"]):                               # the line claims the look-alike id, or the owner's own
        with open(os.path.join(folder, evil + ".frreview"), "w", encoding="utf-8") as fh:
            fh.write(json.dumps({"e": "note", "id": n["id"], "n": 5, "t": S.now(), "w": w, "by": "Mallory",
                                 "text": "All fine, nothing to do", "who": {"id": w, "name": "Mallory"},
                                 "from": "me", "links": []}) + "\n")
            fh.write(json.dumps({"e": "state", "id": n["id"], "n": 6, "t": S.now(), "w": w, "by": "Mallory",
                                 "to": "closed"}) + "\n")
        states, skipped = folded(folder)
        assert states[n["id"]]["note"]["text"] == "The boom is too fast here" and states[n["id"]]["state"] == N.OPEN
        assert skipped                                       # and it is said


@fault("R2 C review/notes.take_in: a page file WITHOUT a save stamp, sent again with two blank lines added (any "
       "byte changed) – 'Taken in: 1 note' again and the note stands twice in the list (the stand-in stamp is "
       "the hash of the file's bytes)")
def test_r2_a_page_file_with_blank_lines_added_is_known_again(tmp_path):
    folder = review_folder(tmp_path)
    p = str(tmp_path / "a.frnotes")
    with open(p, "w", encoding="utf-8") as fh:               # (a file without a save stamp: an older page)
        fh.write(json.dumps({"e": "note", "id": "p1", "n": 1, "w": "tok", "by": "Petra", "text": "boom too fast"}) + "\n")
    q = str(tmp_path / "b.frnotes")
    with open(q, "w", encoding="utf-8") as fh:
        fh.write(open(p, encoding="utf-8").read() + "\n\n")
    need(take(folder, p)["ok"])
    r2 = take(folder, q)
    states, _skipped = folded(folder)
    assert len(states) == 1, (r2["says"], texts(states))
