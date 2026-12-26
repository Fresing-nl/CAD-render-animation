"""Task 0624b: the Workshop tab's page for 0624a's parts (``blender/ui_maker_mezz.py``, ``ui_maker_workshop.py``) – the
saw-tooth and roof-steel rows of 3 Rooms, step 7 Mezzanines (Add along a wall, the picked deck's fields, its stairs),
step 8 Floor markings (kind, widths, colour, Remove), each field written into the workshop's text through 0624a's change
calls with one undo step each, a refusal said on the item's line (always drawn), and roof steel in a NEW workshop
(the owner's Q2). Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_ui_maker_mezz.py
"""

from __future__ import annotations

import json

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

from test_ui_maker_workshop import Recorder  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _mods():
    from fresing_render.blender import maker_workshop, ui_maker_mezz, ui_maker_workshop
    return maker_workshop, ui_maker_mezz, ui_maker_workshop


def _scene(ws=None, build=True):
    from fresing_render.blender import ui, workspaces
    MW, M, P = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MW.forget()
    M.forget()
    P.forget()
    ui.FOLDS.clear()
    sc.fresing.maker.mode = "MORE"
    ws = ws if ws is not None else W.rectangle(30.0, 18.0, eaves=8.0, name="Workshop", doors=False)
    if build:
        MW.new_from(sc, ws)
    else:
        MW.put(sc, ws)
    return sc


def _stored(sc):
    MW, _, _ = _mods()
    return json.loads(MW.state(sc).workshop)


def _draw(sc):
    _, _, P = _mods()
    errors = []
    lay = Recorder(errors)
    P.one_open(sc)
    P.draw(lay, bpy.context)
    assert not errors, errors
    return lay.seen


def _open(key):
    from fresing_render.blender import ui
    _, _, P = _mods()
    P.one_open(bpy.context.scene)                     # the step open now is known: the one opened next wins
    ui.fold_set(P.FOLD + key, True)


def _undo(sc):
    MW, M, _ = _mods()
    bpy.ops.ed.undo()
    MW.forget()
    M.forget()
    return bpy.context.scene


# ------------------------------------------------------------------------------------------------------ 3 Rooms

def test_sawtooth_and_roof_steel_rows_write_the_room():
    MW, M, _ = _mods()
    sc = _scene()
    mk = sc.fresing.maker
    rid = MW.get(sc).rooms[0].id
    mk.pick = f"room {rid}"
    seen = _draw(sc)
    assert {"room_teeth", "room_glazing", "room_saw_flip", "room_steel"} <= set(seen["props"])
    mk.room_pitch = 6.0
    mk.room_roof = "SAWTOOTH"
    assert MW.get(sc).room(rid).roof == "sawtooth" and mk.room_roof == "SAWTOOTH"
    assert MW.get(sc).room(rid).pitch == pytest.approx(10.0)    # a saw-tooth takes 10–35°: brought into range
    assert not [p for p in MW.checked(sc) if p.code == "roof_angle"]
    mk.room_teeth = 3
    mk.room_glazing = 75.0
    mk.room_saw_flip = True
    mk.room_steel = "TRUSSES"
    r = MW.get(sc).room(rid)
    assert (r.teeth, r.glazing, r.saw_flip, r.steel) == (3, pytest.approx(75.0), True, "trusses")
    assert (mk.room_teeth, mk.room_saw_flip, mk.room_steel) == (3, True, "TRUSSES")
    assert mk.room_glazing == pytest.approx(75.0)
    assert f"steel {rid}" in MW.objects(sc)                  # made, Full detail
    _draw(sc)                                                 # every roof kind draws (the rows greyed, still there)
    for roof in ("FLAT", "PITCHED", "MONO", "OPEN", "SAWTOOTH"):
        mk.room_roof = roof
        assert {"room_teeth", "room_steel"} <= set(_draw(sc)["props"])


def test_a_problems_angle_is_said_in_degrees():
    """A Problem's angles are degrees; the page's sentence said a 6° saw-tooth was "343.8°" (task 0624b)."""
    MW, _, _ = _mods()
    sc = _scene()
    rid = MW.get(sc).rooms[0].id
    MW.set_room(sc, rid, roof="sawtooth", pitch=6.0)
    line = [p for p in MW.problems(sc) if "roof angle" in p][0]
    assert "6" in line and "343" not in line and "10" in line and "35" in line, line


def test_the_room_fields_are_one_undo_step_each():
    MW, _, _ = _mods()
    sc = _scene()
    rid = MW.get(sc).rooms[0].id
    sc.fresing.maker.pick = f"room {rid}"
    bpy.ops.ed.undo_push(message="made")
    sc.fresing.maker.room_roof = "SAWTOOTH"
    bpy.ops.ed.undo_push(message="roof")
    sc.fresing.maker.room_steel = "TRUSSES"
    bpy.ops.ed.undo_push(message="steel")
    assert MW.get(sc).room(rid).steel == "trusses"
    sc = _undo(sc)
    r = MW.get(sc).room(rid)
    assert r.roof == "sawtooth" and r.steel == "none"
    sc = _undo(sc)
    assert MW.get(sc).room(rid).roof == "pitched"


# --------------------------------------------------------------------------------------- roof steel in a new workshop

def test_a_new_workshop_starts_with_its_roof_steel():
    """Q2: rafters under a sloped roof, trusses under a flat roof wider than 15 m – a NEW workshop only."""
    MW, M, _ = _mods()
    from fresing_render.blender import maker_simple
    sc = _scene(build=False)
    maker_simple.make(sc, 30.0, 20.0, 8.0, roof="pitched")
    assert {r.steel for r in MW.get(sc).rooms} == {"rafters"}
    maker_simple.make(sc, 30.0, 20.0, 8.0, roof="flat")
    assert {r.steel for r in MW.get(sc).rooms} == {"trusses"}
    maker_simple.make(sc, 12.0, 10.0, 6.0, roof="flat")      # a narrow flat roof: none
    assert {r.steel for r in MW.get(sc).rooms} == {"none"}
    # a workshop that exists keeps its look: a new room drawn into it gets steel, the old ones do not change
    ws = W.rectangle(30.0, 18.0, eaves=8.0, name="Workshop", doors=False)
    assert M.new_steel(ws, [r.id for r in ws.rooms]) is ws and {r.steel for r in ws.rooms} == {"none"}
    M.new_steel(ws)
    assert {r.steel for r in ws.rooms} == {"rafters"}
    ws.rooms[0].steel = "none"
    ws.rooms[0].roof = "flat"
    M.new_steel(ws, [ws.rooms[0].id])
    assert ws.rooms[0].steel == "none"


def test_walls_drawn_into_an_empty_project_start_with_steel():
    MW, _, _ = _mods()
    from fresing_render.core import workshop_draw as D
    sc = _scene(build=False)
    MW.state(sc).workshop = ""
    MW.forget()
    ch = D.Chain(W.Workshop())
    for p in ((0, 0), (30, 0), (30, 20), (0, 20), (0, 0)):
        ch.click(p, 0.2)
    MW.apply_chain(sc, ch)
    ws = MW.get(sc)
    assert ws.rooms and ws.rooms[0].roof == "flat"            # a drawn room starts flat: 20 m wide gets trusses
    assert {r.steel for r in ws.rooms} == {"trusses"}
    assert f"steel {ws.rooms[0].id}" in MW.objects(sc)


# ------------------------------------------------------------------------------------------------- 7 Mezzanines

def test_add_along_a_wall_and_its_fields():
    MW, M, P = _mods()
    sc = _scene()
    mk = sc.fresing.maker
    _open("mezz")
    seen = _draw(sc)
    assert "fresing.ws_mezz_add" in [i for i, _t, _e in seen["ops"]]
    assert {"mezz_add_room", "mezz_add_side"} <= set(seen["props"])
    mk.mezz_add_side = "FRONT"
    assert bpy.ops.fresing.ws_mezz_add() == {"FINISHED"}
    assert mk.pick == "mezzanine m1"
    d = _stored(sc)["mezzanines"][0]
    assert d["id"] == "m1" and len(d["stairs"]) == 1
    assert "mezzanine m1" in MW.objects(sc)
    seen = _draw(sc)
    assert P.open_steps(sc)["mezz"]                            # the pick keeps its step open
    assert {"mezz_length", "mezz_depth", "mezz_deck", "mezz_turn", "mezz_turn_auto", "mezz_rails", "stair_edge",
            "stair_at", "stair_width", "stair_run"} <= set(seen["props"])
    mk.mezz_length = 10.0
    mk.mezz_depth = 4.0
    mk.mezz_deck = 3.0
    mk.mezz_rails = "ALL"
    d = _stored(sc)["mezzanines"][0]
    assert (d["length"], d["depth"], d["deck"], d["rails"]) == (10.0, 4.0, 3.0, "all")
    assert (mk.mezz_length, mk.mezz_depth, mk.mezz_rails) == (pytest.approx(10.0), pytest.approx(4.0), "ALL")
    # the turn follows the room until it is typed
    assert mk.mezz_turn_auto and d["turn"] is None
    shown = mk.mezz_turn
    mk.mezz_turn_auto = False
    assert _stored(sc)["mezzanines"][0]["turn"] == pytest.approx(shown, abs=1e-3)
    mk.mezz_turn = 5.0
    assert _stored(sc)["mezzanines"][0]["turn"] == pytest.approx(5.0) and not mk.mezz_turn_auto
    mk.mezz_turn_auto = True
    assert _stored(sc)["mezzanines"][0]["turn"] is None
    x = mk.mezz_x
    mk.mezz_x = x + 1.0
    assert _stored(sc)["mezzanines"][0]["x"] == pytest.approx(x + 1.0, abs=1e-4)
    assert "Mezzanine m1" in " ".join(t for _i, t, _e in _draw(sc)["ops"])


def test_stairs_add_pick_change_remove():
    MW, M, _ = _mods()
    sc = _scene()
    mk = sc.fresing.maker
    bpy.ops.fresing.ws_mezz_add()
    st0 = _stored(sc)["mezzanines"][0]["stairs"][0]
    assert mk.stair_edge == st0["edge"].upper() and mk.stair_width == pytest.approx(st0["width"])
    assert bpy.ops.fresing.ws_stair_add() == {"FINISHED"}
    stairs = _stored(sc)["mezzanines"][0]["stairs"]
    assert len(stairs) == 2 and M.stair_index(sc) == 1
    mk.stair_width = 1.2
    mk.stair_run = "LEFT"
    stairs = _stored(sc)["mezzanines"][0]["stairs"]
    assert stairs[1]["width"] == pytest.approx(1.2) and stairs[1]["run"] == "left"
    assert stairs[0] == st0                                     # the other stair is left alone
    bpy.ops.fresing.ws_stair_show(index=0)
    assert M.stair_index(sc) == 0 and mk.stair_run == st0["run"].upper()
    bpy.ops.fresing.ws_stair_show(index=1)
    assert bpy.ops.fresing.ws_stair_remove() == {"FINISHED"}
    assert _stored(sc)["mezzanines"][0]["stairs"] == [st0]
    assert bpy.ops.fresing.ws_stair_remove() == {"FINISHED"}
    assert _stored(sc)["mezzanines"][0]["stairs"] == []
    seen = _draw(sc)                                            # no stair: the rows still drawn (greyed)
    assert {"stair_edge", "stair_width"} <= set(seen["props"])
    assert not bpy.ops.fresing.ws_stair_remove.poll()
    assert "has no stair" in M.item_line(sc, "mezzanine", "m1")[0]


def test_a_refused_value_is_said_on_the_line_and_nothing_changes():
    MW, M, _ = _mods()
    sc = _scene()
    mk = sc.fresing.maker
    bpy.ops.fresing.ws_mezz_add()
    before = MW.state(sc).workshop
    assert M.set_value(sc, "mezzanine", rails="sideways") is False
    assert MW.state(sc).workshop == before
    text, stops, _icon = M.item_line(sc, "mezzanine", "m1")
    assert stops and "rails" in text
    mk.mezz_length = 12.0                                       # the next change clears it
    assert not M.item_line(sc, "mezzanine", "m1")[1] or "rails" not in M.item_line(sc, "mezzanine", "m1")[0]


def test_remove_the_mezzanine():
    MW, _, _ = _mods()
    sc = _scene()
    bpy.ops.fresing.ws_mezz_add()
    assert bpy.ops.fresing.ws_mezz_remove() == {"FINISHED"}
    assert _stored(sc)["mezzanines"] == [] and sc.fresing.maker.pick == ""
    assert "mezzanine m1" not in MW.objects(sc)


def test_mezzanine_rows_are_one_undo_step_each():
    MW, _, _ = _mods()
    sc = _scene()
    bpy.ops.ed.undo_push(message="made")
    bpy.ops.fresing.ws_mezz_add("EXEC_DEFAULT", True)            # pushes its own step (UNDO)
    sc = bpy.context.scene
    sc.fresing.maker.mezz_deck = 2.8
    bpy.ops.ed.undo_push(message="deck")
    bpy.ops.fresing.ws_stair_add("EXEC_DEFAULT", True)
    sc = _undo(bpy.context.scene)
    d = _stored(sc)["mezzanines"][0]
    assert len(d["stairs"]) == 1 and d["deck"] == pytest.approx(2.8)
    sc = _undo(sc)
    assert _stored(sc)["mezzanines"][0]["deck"] != pytest.approx(2.8)
    sc = _undo(sc)
    assert _stored(sc)["mezzanines"] == []
    assert "mezzanine m1" not in MW.objects(sc)


# ---------------------------------------------------------------------------------------------- 8 Floor markings

def _with_markings():
    MW, _, _ = _mods()
    sc = _scene()
    MW.add_marking(sc, "walkway", [[2, 3], [20, 3]], width=1.2)
    MW.add_marking(sc, "hatch", [[5, 6], [9, 6], [9, 9], [5, 9]])
    return sc


def test_markings_listed_picked_and_changed():
    MW, M, P = _mods()
    sc = _with_markings()
    mk = sc.fresing.maker
    _open("marks")
    seen = _draw(sc)
    rows = [w for i, w, _e in seen["ops"] if i == "fresing.ws_show"]
    assert rows == ["Walkway mk1", "Hatched area mk2"]
    assert P.state_of(sc, MW.get(sc), "marks") == "2 markings"
    bpy.ops.fresing.ws_show(what="marking mk1")
    seen = _draw(sc)
    assert P.open_steps(sc)["marks"]
    assert {"mark_kind", "mark_width", "mark_line", "mark_look"} <= set(seen["props"])
    assert (mk.mark_kind, mk.mark_look) == ("WALKWAY", "YELLOW")
    mk.mark_width = 2.0
    mk.mark_line = 0.15
    mk.mark_look = "WHITE"
    mk.mark_kind = "LINE"
    d = _stored(sc)["markings"][0]
    assert (d["width"], d["line"], d["look"], d["kind"]) == (2.0, 0.15, "marking_white", "line")
    # a line of two points cannot be a zone: refused in words, nothing changes
    before = MW.state(sc).workshop
    mk.mark_kind = "ZONE"
    assert MW.state(sc).workshop == before and mk.mark_kind == "LINE"
    text, stops, _ = M.item_line(sc, "marking", "mk1")
    assert stops and "points" in text
    assert bpy.ops.fresing.ws_mark_remove() == {"FINISHED"}
    assert [d["id"] for d in _stored(sc)["markings"]] == ["mk2"] and mk.pick == ""


def test_marking_rows_are_one_undo_step_each():
    MW, _, _ = _mods()
    sc = _with_markings()
    sc.fresing.maker.pick = "marking mk2"
    bpy.ops.ed.undo_push(message="made")
    sc.fresing.maker.mark_look = "WHITE"
    bpy.ops.ed.undo_push(message="look")
    bpy.ops.fresing.ws_mark_remove("EXEC_DEFAULT", True)
    sc = _undo(bpy.context.scene)
    assert [d["id"] for d in _stored(sc)["markings"]] == ["mk1", "mk2"]
    assert _stored(sc)["markings"][1]["look"] == "marking_white"
    sc = _undo(sc)
    assert _stored(sc)["markings"][1].get("look", "") in ("", "marking_yellow")


# ----------------------------------------------------------------------------------------------------- the page

def test_every_new_step_draws_with_and_without_a_workshop():
    MW, M, P = _mods()
    sc = _scene(build=False)
    MW.state(sc).workshop = ""
    MW.forget()
    for key in ("mezz", "marks"):
        _open(key)
        _draw(sc)
    sc = _with_markings()
    bpy.ops.fresing.ws_mezz_add()
    for pick in ("", "mezzanine m1", "marking mk1", "marking mk2", "mezzanine nonsense"):
        sc.fresing.maker.pick = pick
        for key in ("mezz", "marks"):
            _open(key)
            _draw(sc)
    # the tools row: 0624c's buttons, or greyed ones until they are registered
    _open("mezz")
    ops = [(i, t) for i, t, _e in _draw(sc)["ops"]]
    texts = [t for _i, t in ops]
    assert "Draw mezzanine" in texts and "Add stair" in texts
    assert P.state_of(sc, MW.get(sc), "mezz") == "1 mezzanine"


def test_the_page_changes_nothing_under_the_client_views_lock(monkeypatch):
    MW, M, _ = _mods()
    sc = _scene()
    bpy.ops.fresing.ws_mezz_add()
    before = MW.state(sc).workshop
    monkeypatch.setattr(MW, "locked", lambda scene: True)
    sc.fresing.maker.mezz_deck = 2.5
    sc.fresing.maker.stair_width = 1.5
    assert MW.state(sc).workshop == before
