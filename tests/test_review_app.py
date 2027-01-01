"""Task 0779 (review RV3): the review in the app on the test tour's own crane and gantry – the list, the card, the test
move, a try from the card, marks that fall off and say why, the Client view that only looks. Blender as a module; the
clicks and keys are ``tools/ui_test_review.py``'s."""
import math
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, joints, lock, ops_review, part_show, tour, workspaces  # noqa: E402
from fresing_render.blender import review_marks as M  # noqa: E402
from fresing_render.blender import review_motions as RM  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.blender import review_try as RT  # noqa: E402

rad = math.radians


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def crane(tmp_path):
    return make("crane", tmp_path)


def make(set_id, folder, save=True):
    ts = tour.SETS[set_id]
    scene = tour._fresh(ts.models, str(folder), ts.quality)
    ts.build(tour.Build(scene, str(folder), "0779"))
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    R.REMEMBER.clear()
    R._WHO.clear()
    R._WHO.update(id="w-0779abcd", name="Reviewer")
    if save:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(str(folder), "crane.blend"))
    scene = bpy.context.scene
    M._clean()
    M.refresh(scene)
    return scene


def row(name, kind=""):
    """The motion of that name (a step may carry its joint's name: the joint comes first in the list)."""
    return next(r for r in M.S["rows"] if r["name"] == name and (not kind or r["kind"] == kind))


def is_in(flt, name) -> bool:
    return row(name)["key"] in [r["key"] for r in M.shown(flt)]


def open_(name, kind=""):
    assert bpy.ops.fresing.review_go(key=row(name, kind)["key"]) == {"FINISHED"}
    return M.current()


def places(scene):
    bpy.context.view_layer.update()
    return {o.name: [round(x, 6) for r in o.matrix_world for x in r] for o in scene.objects}


def test_the_list_and_the_card(crane):
    names = [r["name"] for r in M.S["rows"]]
    assert names == [st["name"] for st in RM.steps(crane)] and names.index("Boom") < names.index("Trolley")
    r = open_("Boom")
    assert M.S["on"] and crane.fresing.joints[crane.fresing.joints_index].name == "Boom"        # the right panel follows
    assert part_show._S["names"][0]                                                             # its parts light up
    c = M.model(crane)
    assert c["title"] == "Boom" and "turns about Y" in c["sub"] and "part" in c["sub"], c["sub"]
    assert {f["field"] for f in c["fields"]} >= {"value", "use_limits", "rot_min", "rot_max", "flip"}
    assert c["slider"]["hi"] == "75°" or c["slider"]["hi"].endswith("°")
    assert not r["mark"] and c["state"] == "not checked yet"
    bpy.ops.fresing.review_go(way="NEXT")
    assert M.current()["key"] == M.S["rows"][names.index("Boom") + 1]["key"]
    bpy.ops.fresing.review_go(way="BACK")
    assert M.current()["name"] == "Boom"
    for r in list(M.S["rows"]):                                   # every kind of motion has a card, nothing refuses it
        assert bpy.ops.fresing.review_go(key=r["key"]) == {"FINISHED"}
        c = M.model(crane)
        assert c is not None and (c["slider"] is not None or len(c["no_move"]) > 15), r["name"]
    bpy.ops.fresing.review_close()
    assert not M.S["on"] and M.model(crane) is None


def test_a_test_move_puts_everything_back(crane):
    crane.fresing.joints["Boom"].motion          # noqa: B018
    joints.set_value(crane.fresing.joints["Boom"], rad(12))
    before = places(crane)
    leads = [(lm.name, lm.position) for lm in crane.fresing.lead_motions]
    last = crane.fresing.lead_last
    moved = 0
    for r in list(M.S["rows"]):
        bpy.ops.fresing.review_go(key=r["key"])
        if "why" in M.S["card"]["mover"]:
            continue
        assert not M.start_move(crane)
        mv = M.S["move"]
        seen = set()
        for k in range(9):
            mv.at_time(k / 8 * M.SECONDS)
            seen.add(round(mv.value, 6))
        assert min(seen) == pytest.approx(mv.m["lo"], abs=1e-3 * (mv.m["hi"] - mv.m["lo"]) + 1e-6) or len(seen) > 3
        mv.to(mv.m["hi"])
        moved += places(crane) != before
        M.stop_move()
        assert places(crane) == before, r["name"]
        assert bpy.ops.fresing.review_move() == {"FINISHED"}
    assert moved >= 3
    assert leads == [(lm.name, lm.position) for lm in crane.fresing.lead_motions] and crane.fresing.lead_last == last


def test_a_save_in_the_middle_of_a_test_move_holds_the_model_as_it_stood(crane, tmp_path):
    open_("Boom")
    v = joints.get_value(crane.fresing.joints["Boom"])
    M.start_move(crane)
    M.S["move"].to(M.S["move"].m["hi"])
    assert joints.get_value(crane.fresing.joints["Boom"]) != pytest.approx(v)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "mid.blend"), copy=True)
    assert M.S["move"] is None and joints.get_value(crane.fresing.joints["Boom"]) == pytest.approx(v)


def test_a_built_film_holds_the_model(crane):
    animation.bake(crane, crane.fresing.animations[0])
    M.refresh(crane)
    open_("Boom")
    c = M.model(crane)
    assert c["slider"] is None and "is built" in c["no_move"] and not c["fields"] and "is built" in c["no_try"]
    assert bpy.ops.fresing.review_move() == {"CANCELLED"}
    animation.clear_keys(crane)


def test_a_mark_stands_falls_and_comes_back(crane):
    open_("Boom")
    assert bpy.ops.fresing.review_mark() == {"FINISHED"}
    assert row("Boom")["mark"] == "stands" and M.current()["name"] != "Boom"           # it went on to the next
    assert M.tally()[0] == 1 and not is_in("OPEN", "Boom")
    joints.set_value(crane.fresing.joints["Boom"], rad(20))                             # a pose changes no motion
    M.refresh(crane)
    assert row("Boom")["mark"] == "stands"
    j = crane.fresing.joints["Boom"]
    old = j.rot_max
    j.rot_max = rad(33)
    M.refresh(crane)
    r = row("Boom")
    assert r["mark"] == "fell" and r["why"].startswith("Its limits changed since it was checked"), r["why"]
    assert "'Boom' is no longer checked: its limits changed" in M.S["said"]              # said when it falls …
    assert M.state_words(r) == "changed" and is_in("OPEN", "Boom")
    open_("Boom")
    assert M.model(crane)["state"] == "changed since it was checked" and "limits" in M.model(crane)["said"]
    crane.fresing.joints["Boom"].rot_max = old                                          # exactly as checked again
    M.refresh(crane)
    assert row("Boom")["mark"] == "stands"


def test_the_mark_falls_for_every_change_of_the_motion(crane):
    def fallen_after(name, change, words):
        bpy.ops.fresing.review_go(key=row(name)["key"])
        assert bpy.ops.fresing.review_mark() == {"FINISHED"}
        assert row(name)["mark"] == "stands"
        change()
        bpy.context.view_layer.update()
        M.refresh(crane)
        assert row(name)["mark"] == "fell" and words in row(name)["why"], (name, row(name)["why"])
    s = crane.fresing
    fallen_after("Trolley", lambda: joints.flip(crane, s.joints["Trolley"]), "axis")
    fallen_after("Trolley", lambda: joints.flip(crane, s.joints["Boom"]), "sits on")
    lead = s.lead_motions[0].name

    def slower():
        s.lead_motions[0].seconds += 1
    fallen_after(lead, slower, "values")
    st = next(r for r in M.S["rows"] if r["kind"] == "step")
    bpy.ops.fresing.review_go(key=st["key"])
    bpy.ops.fresing.review_mark()
    s.animations[st["step"]["anim"]].blocks[st["step"]["index"]].duration += 0.5
    M.refresh(crane)
    assert M.find(st["key"])["mark"] == "fell"


def test_marks_are_there_after_saving_and_opening(crane, tmp_path):
    open_("Boom")
    bpy.ops.fresing.review_mark()
    path = bpy.data.filepath
    bpy.ops.wm.save_mainfile()
    bpy.ops.wm.open_mainfile(filepath=path)
    assert M.S["rows"] is None and not M.S["on"]                    # another project: nothing of the old session
    M.refresh(bpy.context.scene)
    assert row("Boom")["mark"] == "stands" and row("Boom")["day"]


def test_a_project_without_a_folder(tmp_path):
    scene = make("crane", tmp_path, save=False)
    assert "Save the project" in M.S["no_store"]
    open_("Boom")
    assert bpy.ops.fresing.review_mark() == {"CANCELLED"}
    assert "Save the project" in M.S["said"] and row("Boom")["mark"] == ""
    assert bpy.ops.fresing.review_check(only=M.S["key"]) == {"FINISHED"}                 # the check itself works
    assert row("Boom")["deep"] and "not kept" in M.S["said"], M.S["said"]
    assert scene is not None


def test_a_try_from_the_card(crane):
    open_("Boom")
    j = lambda: crane.fresing.joints["Boom"]                         # noqa: E731
    old = j().rot_max
    f = next(c["id"] for c in M.S["card"]["fields"] if c["field"] == "rot_max")
    assert bpy.ops.fresing.review_card_try(field=f, text="nonsense") == {"CANCELLED"} and "number" in M.S["said"]
    assert bpy.ops.fresing.review_card_try(field=f, text="80") == {"FINISHED"}
    assert RT.STAMP in crane and j().rot_max == pytest.approx(rad(80))
    c = M.model(crane)
    assert "80°" in c["try"] and c["slider"]["hi"] == "80°"
    assert bpy.ops.fresing.review_mark() == {"CANCELLED"} and row("Boom")["mark"] == ""     # never a mark on a try
    assert bpy.ops.fresing.review_check(only="") == {"CANCELLED"}
    assert bpy.ops.fresing.review_move() == {"FINISHED"} and j().rot_max == pytest.approx(rad(80))
    bpy.ops.fresing.review_go(way="NEXT")                                                   # leaving = Reset, said
    assert RT.STAMP not in crane and j().rot_max == pytest.approx(old) and "ut back" in M.S["said"], M.S["said"]
    open_("Boom")
    bpy.ops.fresing.review_card_try(field=f, text="70°")
    assert bpy.ops.fresing.review_card_end(keep=True) == {"FINISHED"}
    assert RT.STAMP not in crane and j().rot_max == pytest.approx(rad(70)) and "Applied" in M.S["said"]
    sw = next(c["id"] for c in M.S["card"]["fields"] if c["field"] == "flip")
    before = joints.axis_world(j())[1].copy()
    assert bpy.ops.fresing.review_card_try(field=sw) == {"FINISHED"}
    bpy.context.view_layer.update()
    assert joints.axis_world(j())[1].dot(before) < -0.99
    assert bpy.ops.fresing.review_card_end(keep=False) == {"FINISHED"}
    bpy.context.view_layer.update()
    assert joints.axis_world(j())[1].dot(before) > 0.99
    assert bpy.ops.fresing.review_card_end(keep=True) == {"CANCELLED"}                      # nothing is tried


def test_a_try_takes_no_mark_off(crane):
    """A tried value counts for nothing yet: every mark stays as it is; Apply is a change, and then they fall."""
    trolley = row("Trolley")["key"]
    for name in ("Trolley", "Boom"):
        open_(name)
        bpy.ops.fresing.review_mark()
    open_("Boom")
    f = next(c["id"] for c in M.S["card"]["fields"] if c["field"] == "rot_max")
    bpy.ops.fresing.review_card_try(field=f, text="80")
    M.refresh(crane)
    assert row("Boom")["mark"] == M.find(trolley)["mark"] == "stands" and M.model(crane)["state"] == "trying a value"
    bpy.ops.fresing.review_card_end(keep=False)
    M.refresh(crane)
    assert row("Boom")["mark"] == M.find(trolley)["mark"] == "stands"
    bpy.ops.fresing.review_card_try(field=f, text="80")
    bpy.ops.fresing.review_card_end(keep=True)
    M.refresh(crane)
    assert row("Boom")["mark"] == "fell"


def test_a_lead_motions_rows_can_be_tried(crane):
    lm = next(r for r in M.S["rows"] if r["kind"] == "lead")
    bpy.ops.fresing.review_go(key=lm["key"])
    f = next(c for c in M.S["card"]["fields"] if c["row"] >= 0 and c["field"] == "v1")
    assert "value at 100 %" in f["words"]
    row_ = crane.fresing.lead_motions[lm["name"]].rows[f["row"]]
    old = row_.v1
    assert bpy.ops.fresing.review_card_try(field=f["id"], text="21") == {"FINISHED"}
    assert crane.fresing.lead_motions[lm["name"]].rows[f["row"]].v1 != pytest.approx(old)
    bpy.ops.fresing.review_close()                                                         # closing puts it back too
    assert crane.fresing.lead_motions[lm["name"]].rows[f["row"]].v1 == pytest.approx(old) and RT.STAMP not in crane


def test_check_all_and_a_motion_that_changed_since(crane):
    assert bpy.ops.fresing.review_check() == {"FINISHED"}
    assert all(r["deep"] for r in M.S["rows"])
    M._clean()                                                       # the app started again: what the folder kept
    M.refresh(crane)
    assert all(r["deep"] for r in M.S["rows"])
    crane.fresing.joints["Boom"].rot_max = rad(20)
    M.refresh(crane)
    assert not row("Boom")["deep"] and row("Boom")["level"] == "problem"        # the old answer is not shown as true
    assert is_in("SAYS", "Boom")


def test_stop_keeps_what_was_checked(crane):
    job = M.job_start(crane)
    job.step(0.0)
    bpy.ops.fresing.review_check_stop()
    assert not job.step(0.0) or job.done
    said = M.job_end(crane)
    assert "Stopped: 1 motion" in said and sum(r["deep"] for r in M.S["rows"]) == 1


def test_a_copied_scene_says_where_it_was_checked(crane):
    open_("Boom")
    bpy.ops.fresing.review_mark()
    first = crane.name
    bpy.ops.scene.new(type="FULL_COPY")
    other = bpy.context.scene
    assert other.name != first
    M.refresh(other)
    r = row("Boom")
    if r["mark"]:
        assert r["elsewhere"] == first and first in M.line(r)
    bpy.data.scenes.remove(other)


def test_looking_changes_nothing_in_the_project(crane):
    before = [(j.name, j.rot_max, j.get("fr_id")) for j in crane.fresing.joints]
    ids = {o.name: dict(o.items()).keys() for o in crane.objects}
    M.refresh(crane)
    for r in list(M.S["rows"]):
        bpy.ops.fresing.review_go(key=r["key"])
        bpy.ops.fresing.review_move()
    assert before == [(j.name, j.rot_max, j.get("fr_id")) for j in crane.fresing.joints]
    assert ids == {o.name: dict(o.items()).keys() for o in crane.objects}


CHANGES = ("review_card_try", "review_card_end", "review_mark", "review_check", "review_type", "review_next_open")
LOOKS = ("review_go", "review_close", "review_move", "review_press", "review_hover", "review_key")


def test_the_client_view_only_looks(crane):
    """List, card and test move work; every button that changes something is refused – by the lock (no
    ``fr_client_view``) and, called past it, by the button's own function."""
    for name in CHANGES:
        cls = getattr(ops_review, "FRESING_OT_" + name)
        assert not getattr(cls, "fr_client_view", ""), name
        assert cls.bl_idname not in lock.ALLOWED, name
    for name in LOOKS:
        assert getattr(ops_review, "FRESING_OT_" + name).bl_idname in lock.ALLOWED, name
    open_("Boom")
    f = next(c["id"] for c in M.S["card"]["fields"] if c["field"] == "rot_max")
    bpy.ops.fresing.review_mark()
    lines = len(R.store(crane).lines())
    old = crane.fresing.joints["Boom"].rot_max
    workspaces.switch(crane, "Client view")
    assert workspaces.locked(crane)
    M.refresh(crane)
    assert M.S["rows"] and all(not r["mark"] and not r["checks"] for r in M.S["rows"])
    M.go(bpy.context, row("Boom")["key"])
    c = M.model(crane)
    assert c["locked"] and not c["fields"] and c["slider"] is not None
    before = places(crane)
    why = M.start_move(crane)
    assert not why
    M.S["move"].to(M.S["move"].m["hi"])
    assert places(crane) != before
    M.stop_move()
    assert places(crane) == before
    for call in (lambda: M.try_value(crane, f, "80"), lambda: M.mark(crane), lambda: M.job_start(crane)):
        with pytest.raises(M.No, match="Client view"):
            call()
    assert crane.fresing.joints["Boom"].rot_max == old and len(R.store(crane).lines()) == lines


@pytest.mark.parametrize("set_id, kinds", [("gantry", {"joint", "step"}), ("linkage", {"mechanism"})])
def test_other_machines_have_a_card_for_every_motion(tmp_path, set_id, kinds):
    scene = make(set_id, tmp_path)
    assert kinds <= {r["kind"] for r in M.S["rows"]}
    before = places(scene)
    for r in list(M.S["rows"]):
        assert bpy.ops.fresing.review_go(key=r["key"]) == {"FINISHED"}
        bpy.ops.fresing.review_move()
        assert places(scene) == before, r["name"]
