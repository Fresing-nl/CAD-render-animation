"""1041e – the three Review tabs in the same project."""

SECS = 62      # until a run has recorded it (task 1022)
from types import SimpleNamespace

import pytest

bpy = pytest.importorskip("bpy")
from test_helper_bpy import addon, models, crane, session, boom  # noqa: E402,F401
from test_blender import FakeLayout
from fresing_render.blender import (animation, helper, review_changes as C, review_marks as M,
                                    review_notes as N, review_proposals as P, ui_review as UI)
from fresing_render.core import helper_tools as H


def test_review_header_and_tabs(crane, monkeypatch):
    errors = []
    ctx = bpy.context
    panel = SimpleNamespace(layout=FakeLayout(errors))
    monkeypatch.setitem(M.S, "scene", crane.name)
    monkeypatch.setitem(M.S, "rows", [])
    UI.FRESING_PT_review.draw_header_preset(panel, ctx)
    for tab in ("FILM", "CHANGES", "MOTIONS"):
        ctx.window_manager.fresing_film_tab = tab
        assert ctx.window_manager.fresing_film_tab == tab
        if tab == "MOTIONS":
            monkeypatch.setitem(M.S, "rows", None)
        UI.FRESING_PT_review.draw(panel, ctx)
    assert not errors


def test_note_fix_is_linked_and_survives_save_as(crane, tmp_path):
    N.add(crane, "Check how far the boom can turn")
    crane.frame_set(2)
    key = N.add(crane, "Check how far the boom can turn")
    N.change(crane, key, "fix", who="me")
    N.change(crane, key, "start")
    ses = helper.session(crane, H.Run("Correct the limit", helper="note:" + key, level=H.EVERY_STEP))
    card = boom(ses, low=-2, high=37)["card"]
    assert next(n for n in N.read(crane) if n["id"] == key)["state"] == "being fixed"
    P.accept(crane, card)
    assert next(n for n in N.read(crane) if n["id"] == key)["state"] == "look again"
    assert C.rows(crane)[0]["note"] == "Check how far the boom can turn"
    path = str(tmp_path / "Another name.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert next(n for n in N.read(sc) if n["id"] == key)["state"] == "look again"
    assert C.rows(sc)[0]["note"] == "Check how far the boom can turn"


def test_take_run_back_then_rebuild_matches_first_build(crane):
    from test_build_many_parts import snapshot
    from test_flex import steps
    from fresing_render.blender import review_motions

    P.accept(crane, boom(session(crane), low=-2, high=37)["card"])
    film = steps(crane, [("Boom", 0, 1, .4)])
    crane.fresing.animations_index = 0
    animation.bake(crane, film)
    original = snapshot(crane)
    name = review_motions._step_words(crane, film.blocks[0])
    run = session(crane).run
    for field, value in (("duration", 2.), ("to", .2)):
        cid = P.Sink(crane).propose(run, [H.proposal("Change " + field, name, field, value, "asked")])
        P.accept(crane, cid)
    animation.bake(crane, film)
    assert snapshot(crane) != original
    animation.bake(crane, film)
    ids = [r["id"] for r in C.rows(crane) if r["run"] == run.id]
    assert len(ids) == 2
    C.apply(crane, C.plan(crane, ids))
    animation.bake(crane, film)
    assert snapshot(crane) == original


def test_fix_card_and_undo_follow_the_value(crane):
    ses = session(crane)
    P.accept(crane, boom(ses, low=-2, high=37)["card"])
    key = N.add(crane, "A little less travel")
    answer = helper.call(ses, "answer_note", dict(note=key, what="fix", who="me"))
    P.accept(crane, answer["card"])
    assert N.read(crane)[0]["state"] == "to fix"
    args = dict(note=key, records=[dict(thing="Boom", field="rot_max", value=32, unit="deg", why="Clearance")])
    fix = helper.call(ses, "propose_fix", args)
    assert fix["state"] == P.WAITING
    P.skip(crane, fix["card"])
    assert N.read(crane)[0]["state"] == "to fix"
    fix = helper.call(ses, "propose_fix", args)
    bpy.ops.ed.undo_push(message="Before accepting a note fix")
    card = P.accept(crane, fix["card"])
    bpy.ops.ed.undo_push(message="Accept a note fix")
    rid = card["records"][0]["id"]
    assert helper.call(ses, "note", dict(id=key))["state"] == "fixed"
    assert N.read(crane)[0]["state"] == "look again"
    assert bpy.ops.ed.undo() == {"FINISHED"}
    assert N.read(bpy.context.scene)[0]["state"] == "being fixed"
    assert bpy.ops.ed.redo() == {"FINISHED"}
    crane = bpy.context.scene
    assert N.read(crane)[0]["state"] == "look again"
    C.apply(crane, C.plan(crane, [rid]))
    assert N.read(crane)[0]["state"] == "being fixed"
    C.apply(crane, C.plan(crane, [rid], put=True))
    assert N.read(crane)[0]["state"] == "look again"


def test_tour_replaces_only_its_own_example_cards(crane):
    from test_helper_bpy import call
    ses = session(crane, ask=P.EXAMPLE + "1.5 metres")
    call(ses, "add_joint", name="Trolley", kind="SLIDE", parts=["TROLLEY.ASM"], axis="along:BOOM",
         plus="away:BOOM.PIN", low=0, high=1000)
    mine = boom(ses, low=-2, high=37)["card"]
    previous = P.example(crane)
    current = P.example(crane, limit=1.8)
    assert not P.waiting(previous) and len(P.waiting(current)) == 3
    assert P.S["cards"][mine]["state"] == P.WAITING
