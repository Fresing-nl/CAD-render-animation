"""Task 0780: the helper's tools on the open project – study 0750's 30 recorded requests (tests/data/helper/asks.json)
replayed against the real app on the test crane and gantry, every card accepted as the user would; then the cards
themselves: one undo step each, Skip, Accept all, the run's levels, the Client view, an unsaved project.

Blender as a module keeps no undo history: the undo steps are counted here (``ops_panels.undo_step``) and pressed for
real in ``tools/ui_test_review.py``.
"""
from __future__ import annotations

import json
import math
import os
import shutil
import sys

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import helper_fake as HF  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, helper, joints, logic, ops_panels, review_marks, search_window,  # noqa: E402
                                    tour, workspaces)
from fresing_render.blender import review_proposals as P  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.blender import review_try as RT  # noqa: E402
from fresing_render.core import helper_tools as H  # noqa: E402
from fresing_render.core import review_checks as C  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASKS = HF.load("asks.json")
STEPS: list = []


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    # a checkout ships no guide inside the package: built once here (the installed app has it)
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    import build_guide
    folder = str(tmp_path_factory.mktemp("guide"))
    build_guide.build(os.path.join(folder, "user_guide.html"))
    was, search_window.guide_folder = search_window.guide_folder, lambda: folder
    search_window._IDX["idx"] = None
    step, ops_panels.undo_step = ops_panels.undo_step, STEPS.append
    yield
    ops_panels.undo_step = step
    search_window.guide_folder, search_window._IDX["idx"] = was, None
    fresing_render.unregister()


@pytest.fixture(scope="module")
def models(tmp_path_factory):
    """One imported, saved project per model; each test opens its own copy."""
    made = {}

    def get(name: str, folder) -> object:
        if name not in made:
            path = next(m for m in tour.SETS[name].models if m.lower().endswith((".step", ".stp")))
            bpy.ops.wm.read_homefile(use_empty=True, load_ui=False)
            assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
            workspaces.use_all(bpy.context.scene)
            made[name] = str(tmp_path_factory.mktemp("models") / f"{name}.blend")
            bpy.ops.wm.save_as_mainfile(filepath=made[name])
        mine = shutil.copy(made[name], os.path.join(str(folder), f"{name}.blend"))
        bpy.ops.wm.open_mainfile(filepath=mine)
        R.REMEMBER.clear()
        R._WHO.clear()
        R._WHO.update(id="w-0780abcd", name="Reviewer")
        STEPS.clear()
        return bpy.context.scene
    return get


def session(scene, **kw) -> H.Session:
    run = H.Run(kw.pop("ask", "test"), helper="mcp:claude-desktop", level=kw.pop("level", H.EVERY_STEP))
    return helper.session(scene, run, **kw)


def accept_all(ses, out) -> None:
    if out.get("state") == P.WAITING:
        P.accept(bpy.context.scene, out["card"])


def call(ses, tool, **args) -> dict:
    """A call whose card is accepted at once."""
    out = helper.call(ses, tool, args)
    assert "refused" not in out, out
    accept_all(ses, out)
    return out


def boom(ses, **more) -> dict:
    return helper.call(ses, "add_joint", {"name": "Boom", "kind": "ROTATE", "parts": ["BOOM.ASM"],
                                          "axis": "pin:BOOM.PIN", "plus": "up", **more})


def places(scene) -> dict:
    bpy.context.view_layer.update()
    return {o.name: [round(x, 5) for r in o.matrix_world for x in r] for o in scene.objects}


# ------------------------------------------------------------------------------------------------ the 30 requests

@pytest.mark.parametrize("req", ASKS["requests"], ids=lambda r: f"ask{r['id']:02d}")
def test_recorded_request(req, models, tmp_path):
    scene = models(req["model"], tmp_path)
    if req.get("with_joints"):                       # the crane as its lesson leaves it
        from fresing_render.blender import lesson, lessons  # noqa: F401
        lesson.run(scene, "crane")
        animation.clear_keys(scene)
        t = joints.find(scene, "Trolley")
        t.use_limits, t.slide_min, t.slide_max = True, 0.0, 1.75
    if req.get("client_view"):
        workspaces.switch(scene, "client")
        assert workspaces.locked(scene)
    ses = session(scene, ask=req["ask"])
    problems = []
    for i, (tool, args, expect) in enumerate(HF.expand(req["calls"], ASKS["sequences"]), 1):
        out = helper.call(ses, tool, args)
        said = json.dumps(out, ensure_ascii=False)
        want = expect.partition(":")[2].lower()
        ok = {"ok": "refused" not in out and "card" not in out, "card": out.get("state") == P.WAITING,
              "refused": want in out.get("refused", "\0").lower() if want else False,
              "said": "refused" not in out and want in said.lower()}[expect.partition(":")[0]]
        if not ok:
            problems.append(f"call {i} {tool} {args}: expected {expect!r}, got {said[:600]}")
        try:
            accept_all(ses, out)
        except P.No as exc:
            problems.append(f"call {i} {tool}: Accept: {exc}")
        except Exception as exc:  # noqa: BLE001
            raise AssertionError(f"call {i} {tool} {args}: {type(exc).__name__}: {exc}") from exc
    assert not problems, "\n".join(problems)
    cards = [P.S["cards"][c] for c in P.S["order"]]
    got = [[r["p"]["thing"], r["p"]["field"]] for c in cards for r in c["records"]]
    assert got == req["proposals"]
    assert all(c["state"] == P.DONE for c in cards)
    assert len(STEPS) == len(cards), STEPS                       # one undo step per accepted card
    assert not P.S["held"], P.S["folder"]
    lines = R.store(scene, make=False).lines() if cards else []
    sets = {ln["id"]: ln for ln in lines if ln["e"] == "record.set"}
    records = [ln for ln in lines if ln["e"] == "record"]
    assert len(records) == len(got) and all(sets[r["id"]]["state"] == "applied" for r in records)
    assert not P.S["held"]


# ------------------------------------------------------------------------------------------------ the cards

@pytest.fixture
def crane(models, tmp_path):
    return models("crane", tmp_path)


def test_a_card_says_what_stands_and_what_stays_behind_and_nothing_is_changed_yet(crane):
    ses = session(crane, ask="make the boom turn")
    was, n = places(crane), len(crane.objects)
    keys = {o.name: sorted(o.keys()) for o in crane.objects}
    out = boom(ses, low=-2, high=37)
    assert places(crane) == was and len(crane.objects) == n and not len(crane.fresing.joints) and not STEPS
    assert {o.name: sorted(o.keys()) for o in crane.objects} == keys          # no id is given before Accept
    assert out["state"] == P.WAITING and "Left behind" in " ".join(out["checks"])
    assert "HYDRAULIC CYLINDER.ROD" in " ".join(out["checks"]) and "TROLLEY.ASM" in " ".join(out["checks"])
    card = P.S["cards"][out["card"]]
    assert len(card["records"]) == 3                                          # the joint and its limits: one card
    lines = [ln for ln in R.store(crane, make=False).lines() if ln["e"] == "record"]
    assert [ln["state"] for ln in lines] == ["proposed"] * 3 and lines[0]["op"] == "make"
    assert lines[1]["needs"] == [lines[0]["id"]] and lines[1]["unit"] == "deg" and lines[0]["parts"]["n"] == 1
    # after Accept the value read back is in the record, and in the answer to the helper
    P.accept(crane, out["card"])
    assert STEPS == ["Accept: " + card["title"][:52]]
    got = ses.call("card_state", {"card": out["card"]})
    assert got["state"] == "accepted" and [r["written"] for r in got["result"]] == ["'Boom' made", "-2°", "37°"]
    assert any("Left behind" in c for c in got["checks"])                     # looked at again, on the real joint
    sets = [ln for ln in R.store(crane, make=False).lines() if ln["e"] == "record.set"]
    assert abs(sets[1]["written"] - math.radians(-2)) < 1e-6 and sets[1]["written_by"] == "mcp:claude-desktop"


def test_skip_leaves_no_trace_but_its_record(crane):
    ses = session(crane)
    out = helper.call(ses, "hide_parts", {"parts": ["COVER"]})
    was = {o.name: (o.hide_render, sorted(o.keys())) for o in crane.objects}
    P.skip(crane, out["card"])
    assert {o.name: (o.hide_render, sorted(o.keys())) for o in crane.objects} == was and not STEPS
    assert ses.call("card_state", {"card": out["card"]})["state"] == "skipped" and P.ACCEPTED not in crane
    ln = [x for x in R.store(crane, make=False).lines() if x["e"] == "record.set"]
    assert [x["state"] for x in ln] == ["skipped"]
    with pytest.raises(P.No, match="skipped already"):
        P.accept(crane, out["card"])


def test_undo_takes_the_card_back_and_redo_accepts_it_again(crane):
    """The scene's stamp goes with Blender's undo; the handler puts the card where the project is."""
    ses = session(crane)
    out = call(ses, "hide_parts", parts=["COVER"])
    stamp = crane[P.ACCEPTED]
    del crane[P.ACCEPTED]                                                     # what Ctrl+Z does to the scene
    P._on_undo()
    card = P.S["cards"][out["card"]]
    assert card["state"] == P.WAITING and "Ctrl+Z" in card["said"]
    crane[P.ACCEPTED] = stamp                                                 # … and a redo
    P._on_undo()
    assert card["state"] == P.DONE
    states = [x["state"] for x in R.store(crane, make=False).lines() if x["e"] == "record.set"]
    assert states == ["applied", "proposed", "applied"]


def test_a_value_changed_meanwhile_is_said_and_not_written(crane):
    ses = session(crane)
    call(ses, "add_joint", name="Trolley", kind="SLIDE", parts=["TROLLEY.ASM"], axis="along:BOOM",
         plus="away:BOOM.PIN", low=0, high=1000)
    out = P.Sink(crane).propose(ses.run, [H.proposal("furthest 1.5 m", "Trolley", "slide_max", 1.5, "asked")])
    j = joints.find(crane, "Trolley")
    j.slide_max = 1.2                                                          # the user types one of their own
    n = len(STEPS)
    with pytest.raises(P.No, match="was 1000 mm and is 1200 mm now"):
        P.accept(crane, out)
    assert abs(j.slide_max - 1.2) < 1e-6 and len(STEPS) == n
    P.accept(crane, out)                                                      # pressed again: now it is meant
    assert abs(joints.find(crane, "Trolley").slide_max - 1.5) < 1e-6


def test_a_card_is_done_whole_or_not_at_all(crane, monkeypatch):
    ses = session(crane)
    out = boom(ses, low=-2, high=37)
    was = places(crane)
    real = P._set

    def broken(scene, rec, notes, undo):
        if rec["p"]["field"] == "rot_max":
            raise P.No("the app kept another value")
        real(scene, rec, notes, undo)
    monkeypatch.setattr(P, "_set", broken)
    with pytest.raises(P.No, match="Nothing was changed"):
        P.accept(crane, out["card"])
    now = places(crane)
    assert not len(crane.fresing.joints) and {k: now[k] for k in was} == was and not STEPS
    assert P.S["cards"][out["card"]]["state"] == P.WAITING
    monkeypatch.undo()
    P.accept(crane, out["card"])
    assert len(crane.fresing.joints) == 1


def test_accept_all_goes_in_order_and_stops_at_a_problem(crane):
    ses = session(crane, ask="three things")
    a = helper.call(ses, "hide_parts", {"parts": ["COVER"]})
    b = helper.call(ses, "add_label", {"part": "BASE", "text": "Base"})
    c = boom(ses)                                                              # leaves the trolley and the rod behind
    d = helper.call(ses, "add_label", {"part": "BOOM", "text": "Boom"})
    said = P.accept_all(crane, ses.run.id)
    assert "2 cards accepted" in said and "Left behind" in said, said
    states = [P.S["cards"][x["card"]]["state"] for x in (a, b, c, d)]
    assert states == [P.DONE, P.DONE, P.WAITING, P.WAITING] and P.S["open"] == c["card"] and len(STEPS) == 2
    P.skip(crane, c["card"])
    assert "1 card accepted" in P.accept_all(crane, ses.run.id)
    assert P.accept_all(crane, ses.run.id) == "No card waits"


def test_the_run_level_applies_what_is_fine_and_stops_in_doubt(crane):
    ses = session(crane, level=H.STOPS_IN_DOUBT)
    out = helper.call(ses, "add_label", {"part": "BASE", "text": "Base"})
    assert out["state"] == "accepted" and out["result"][0]["written"] and len(crane.fresing.callouts) == 1
    assert len(STEPS) == 1
    out = boom(ses)                                                            # a joint always asks
    assert out["state"] == P.WAITING and "always asks" in out["why"] and not len(crane.fresing.joints)
    later = helper.call(ses, "add_label", {"part": "BOOM", "text": "Boom"})
    assert later["state"] == P.WAITING and "the run waits at" in later["why"]
    P.accept(crane, later["card"])
    P.skip(crane, out["card"])                                                 # nothing in doubt any more
    assert helper.call(ses, "add_label", {"part": "COVER", "text": "Cover"})["state"] == "accepted"
    # a value of the user's own is asked about; the helper's own is not
    crane.fresing.sun_elevation = math.radians(12) if crane.fresing.sun_elevation < 3 else 12.0
    out = helper.call(ses, "surroundings", {"where": "SKY", "sun_height": 30})
    assert out["state"] == P.WAITING and "the user's own" in out["why"]


def test_set_look_reaches_the_parts_and_reads_back(crane):
    ses = session(crane)
    out = call(ses, "set_look", parts=["BOOM"], material="paint_gloss", colour="RAL 1003", wear=0.3)
    ob = helper.objects(crane, "BOOM")[0]
    g = crane.fresing.groups[ob["fr_group"]]
    assert (g.material, g.color) == ("paint_gloss", "RAL 1003") and abs(g.wear - 0.3) < 1e-6
    logic.apply_rules(crane)                                                   # a re-sort keeps it
    assert ob["fr_group"] == g.name
    assert "paint gloss RAL 1003" in ses.call("card_state", {"card": out["card"]})["result"][0]["written"]


def test_what_is_not_possible_is_refused_before_a_card_comes(crane):
    ses = session(crane)
    sink = P.Sink(crane)
    for thing, field, value in (("Nobody", "rot_max", 1.0), ("scene", "gravity", 1), ("BOOM", "colour_of_the_sky", 1)):
        with pytest.raises(H.Refused):
            sink.propose(ses.run, [H.proposal("x", thing, field, value, "")])
    assert not P.S["cards"] and not (R.state(crane)["exists"] and R.store(crane, make=False).lines())


def test_a_try_or_a_built_film_in_the_way(crane):
    ses = session(crane)
    call(ses, "add_joint", name="Trolley", kind="SLIDE", parts=["TROLLEY.ASM"], axis="along:BOOM",
         plus="away:BOOM.PIN", low=0, high=1000)
    out = helper.call(ses, "hide_parts", {"parts": ["COVER"]})
    RT.open_try(crane, "joint", joints.find(crane, "Trolley"), "slide_max", 0.8)
    with pytest.raises(P.No, match="try is open"):
        P.accept(crane, out["card"])
    assert "try is open" in helper.call(ses, "set_joint", {"joint": "Trolley", "value": 100})["refused"]
    RT.reset_try(crane)
    P.accept(crane, out["card"])
    call(ses, "new_animation", name="Out")
    call(ses, "add_joint_step", animation="Out", joint="Trolley", to=900, seconds=1)
    call(ses, "build_animation", animation="Out")
    assert animation.has_keys(crane)
    assert "is built and holds the model" in helper.call(ses, "set_joint", {"joint": "Trolley", "value": 100})["refused"]
    out = call(ses, "hide_parts", parts=["BASE"])                    # task 0835k: the card says what Stop does
    assert any("Stop shows the hidden parts again" in x for x in ses.call("card_state", {"card": out["card"]})["app_notes"])
    out = call(ses, "add_parts_to_joint", joint="Trolley", parts=["COVER"])
    assert not animation.has_keys(crane)
    assert any("Build it again" in x for x in ses.call("card_state", {"card": out["card"]})["app_notes"])


def test_the_client_view_and_no_ai_refuse(crane):
    ses = session(crane)
    out = helper.call(ses, "hide_parts", {"parts": ["COVER"]})
    workspaces.switch(crane, "client")                                         # locked while a card waits
    with pytest.raises(P.No, match="Client view"):
        P.accept(crane, out["card"])
    with pytest.raises(P.No, match="Client view"):
        P.skip(crane, out["card"])
    assert "Client view" in helper.call(ses, "hide_parts", {"parts": ["BASE"]})["refused"]      # read at every call
    assert "parts" in helper.call(ses, "model_summary")
    assert "No AI" in helper.call(session(crane, ai_level=H.NO_AI), "model_summary")["refused"]


def test_an_unsaved_project_keeps_the_records_until_it_is_saved(models, tmp_path):
    models("crane", tmp_path)
    scene = bpy.context.scene
    ses = session(scene)
    path = R.folder
    try:
        R.folder = lambda: ""
        out = call(ses, "hide_parts", parts=["COVER"])
        assert P.S["held"] and "Save the project first" in P.S["folder"]
        assert P.S["cards"][out["card"]]["state"] == P.DONE                   # the work itself does not wait for it
    finally:
        R.folder = path
    bpy.ops.wm.save_mainfile()
    assert not P.S["held"] and [x["e"] for x in R.store(scene, make=False).lines()] == ["run", "record", "record.set"]


def test_an_answer_to_a_note_is_only_proposed(crane):
    from fresing_render.core import review_store as RS
    nid = RS.new_id("n")
    R.store(crane).append("note", nid, {"text": "The boom stops too early"})
    ses = session(crane)
    assert helper.call(ses, "list_notes", {"state": "open"})["notes"][0]["id"] == nid
    out = helper.call(ses, "answer_note", {"note": nid, "what": "ignore", "reason": "the customer wants it so"})
    assert out["state"] == P.WAITING and not [x for x in R.store(crane, make=False).lines() if x["e"] == "answer"]
    P.accept(crane, out["card"])
    got = [x for x in R.store(crane, make=False).lines() if x["e"] == "answer"]
    assert got[0]["id"] == nid and got[0]["what"] == "ignore" and not STEPS    # nothing in the project to undo


def test_the_card_over_the_view_and_the_list(crane):
    from fresing_render.core import review_bar as B
    ses = session(crane, ask="make the boom turn")
    out = boom(ses, low=-2, high=37)
    assert bpy.ops.fresing.proposal_open(card=out["card"]) == {"FINISHED"}
    m = P.model()
    assert m["by"] == "by Claude Desktop" and m["waits"] and len(m["lines"]) == 3 and m["lines"][1]["was"] == "now none yet"
    lay = B.proposal_layout(m, 700.0, 1.0, lambda t, size: 0.55 * size * len(t))
    assert {i["id"] for i in lay["items"]} >= {"p_accept", "p_skip", "p_all", "p_close"}
    assert bpy.ops.fresing.proposal_accept(card=out["card"]) == {"FINISHED"}
    assert P.S["open"] == out["card"] and P.model()["state"] == "✓ accepted"   # a remark: the card stays to be read
    review_marks.refresh(crane)
    assert bpy.ops.fresing.review_go(key=review_marks.S["rows"][0]["key"]) == {"FINISHED"}
    assert not P.S["open"]                                                     # one card over the view at a time
    assert C.says_something(P.S["cards"][out["card"]]["checks"])


def test_a_joint_on_a_part_that_a_cylinder_moves_already_is_refused_in_words(crane):
    ses = session(crane)
    boom(ses)
    P.accept(crane, P.waiting()[0]["id"])
    call(ses, "add_cylinder", name="Luffing cylinder", barrel="HYDRAULIC CYLINDER.BARREL", rod="HYDRAULIC CYLINDER.ROD",
         barrel_pin="PEDESTAL.LUFF.PIN", rod_pin="BOOM.LUFF.PIN")
    was = places(crane)
    out = helper.call(ses, "add_joint", {"name": "Barrel", "kind": "ROTATE", "parts": ["HYDRAULIC CYLINDER.BARREL"],
                                         "axis": "pin:PEDESTAL.LUFF.PIN", "plus": "up"})
    assert len(crane.fresing.cylinders) == 1, P.S["cards"]
    assert "refused" in out and "Luffing cylinder" in out["refused"]
    assert places(crane) == was


def test_the_checks_of_a_limit_are_said_once(crane):
    ses = session(crane)
    boom(ses, low=-2, high=37)
    P.accept(crane, P.waiting()[0]["id"])
    call(ses, "new_animation", name="Up")
    for k in range(4):
        call(ses, "add_joint_step", animation="Up", joint="Boom", to=30 + k, seconds=1)
    cid = P.Sink(crane).propose(ses.run, [H.proposal("low", "Boom", "rot_min", math.radians(-1), "asked"),
                                          H.proposal("high", "Boom", "rot_max", math.radians(20), "asked")])
    checks = P.S["cards"][cid]["checks"]
    assert checks[0]["level"] == C.PROBLEM and [c["id"] for c in checks].count("left_behind") == 1, checks
    limit = [c["says"] for c in checks if c["id"] == "limits" and c["level"] == C.PROBLEM]
    assert limit and max(x.count("like it") for x in limit) == 1, checks
    assert abs(joints.find(crane, "Boom").rot_max - math.radians(37)) < 1e-6 and not RT.blocked(crane)
