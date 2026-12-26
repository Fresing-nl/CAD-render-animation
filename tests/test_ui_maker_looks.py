"""Task 0621f: the look rows of the Workshop tab (blender/ui_maker_looks.py) – what a row shows (the standard of its
place, the note of a choice that does not read), the choice strings a pick writes, a look change re-points faces only
(no mesh made again) unless the building itself changes (sheet ↔ brick: the corner flashings), Same for every wall,
the weather, the operators and the rows drawn in 0620's page. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_ui_maker_looks.py
"""

from __future__ import annotations

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_looks as WL  # noqa: E402

from test_ui_maker_workshop import Recorder  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    from fresing_render.blender import maker_looks
    maker_looks.hook()                 # 0620's own tests may have cleared the hooks in this process
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _MW():
    from fresing_render.blender import maker_workshop
    return maker_workshop


def _L():
    from fresing_render.blender import ui_maker_looks
    return ui_maker_looks


def _scene(build=True):
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    _MW().forget()
    sc = bpy.context.scene
    if build:
        _MW().new_from(sc, W.example())
    else:
        _MW().put(sc, W.example())
    return sc


def _faces(ob):
    mi = np.empty(len(ob.data.polygons), np.int32)
    ob.data.polygons.foreach_get("material_index", mi)
    return mi


def _keys(sc, name, kind):
    ob = _MW().objects(sc)[name]
    part = W.parts(_MW().get(sc), detail=_MW().detail(sc), only={name})[name]
    return {ob.data.materials[i]["fr_ws_key"] for i, k in zip(_faces(ob), part.K) if k == kind}


def _pick(sc, what):
    sc.fresing.maker.pick = what


# ------------------------------------------------------------------------------------------------- what a row shows

def test_a_row_shows_the_standard_of_its_place():
    L = _L()
    ws = W.example()
    res = L.shown(ws, "wall", "wAB")
    assert res.look.id == "sandwich" and L.colour_words(res, "") == "RAL 9002"
    assert L.shown(ws, "lining", "wAB").look.id == "liner"
    hall = next(r for r in ws.rooms if r.roof != "flat")
    flat = next(r for r in ws.rooms if r.roof == "flat")
    assert L.shown(ws, "roof", hall.id).look.id == "trapezoid"
    assert L.colour_words(L.shown(ws, "roof", hall.id), hall.roof_material) == "RAL 7016"
    assert L.shown(ws, "roof", flat.id).look.id == "bitumen"
    assert L.takes(L.shown(ws, "roof", flat.id).look) == ""          # bitumen: no colour button
    roller = next(o for o in ws.openings if o.kind == "roller")
    window = next(o for o in ws.openings if o.kind == "window")
    assert L.row_of_opening(roller) == "leaf" and L.row_of_opening(window) == "glass"
    assert L.shown(ws, "leaf", roller.id).look.id == "roller_slats"
    assert L.shown(ws, "glass", window.id).look.id == "glass_clear"


def test_a_shed_shows_its_own_standard_and_a_choice_that_does_not_read_its_note():
    L = _L()
    ws = W.example()
    for r in ws.rooms:
        r.eaves = 2.8
    assert L.shown(ws, "wall", "wAB").look.id == "trapezoid"
    assert L.shown(ws, "lining", "wAB").look.id == "block"
    ws.wall("wAB").material = "marble"
    res = L.shown(ws, "wall", "wAB")
    assert res.note and res.look.id == "trapezoid"
    ws.wall("wAB").material = "brick purple"
    res = L.shown(ws, "wall", "wAB")
    assert res.look.id == "brick" and res.note


def test_the_choice_strings_a_pick_writes():
    L = _L()
    assert L.with_look("sandwich RAL 7016", "trapezoid") == "trapezoid RAL 7016"     # the colour stays
    assert L.with_look("brick yellow", "sandwich") == "sandwich"                      # a tone is no RAL colour
    assert L.with_look("brick yellow", "block") == "block"
    assert L.with_look("", "brick") == "brick"
    assert L.with_look("trapezoid RAL 7016", "concrete_panel") == "concrete_panel"  # its own colour only
    assert L.with_look("trapezoid RAL 7016", "brick") == "brick"
    res = WL.resolve("wall_out", "trapezoid RAL 7016")
    assert L.with_colour("trapezoid RAL 7016", res, "RAL 5010") == "trapezoid RAL 5010"
    assert L.with_colour("trapezoid RAL 7016", res, "") == "trapezoid"
    for lid, _w, _t in WL.choices("wall"):                         # every pick reads back as its own look
        assert WL.resolve("wall_out", L.with_look("sandwich RAL 5010", lid)).note == ""
    assert [c[0] for c in L.COLOUR_ITEMS[1:4]] == ["1000", "1001", "1002"]


# ------------------------------------------------------------------------------------------------------ the changes

def test_a_look_change_re_points_faces_and_builds_no_mesh():
    sc = _scene()
    L, MW = _L(), _MW()
    meshes = {n: (ob.data.name, len(ob.data.polygons)) for n, ob in MW.objects(sc).items()}
    MW.TIMES.clear()
    assert L.set_choice(sc, "wall", "wAB", "trapezoid RAL 5010") == "slots"      # sheet → sheet: no flashing changes
    assert "rebuild_geometry" not in MW.TIMES                       # 0620's rebuild did not run
    assert {n: (ob.data.name, len(ob.data.polygons)) for n, ob in MW.objects(sc).items()} == meshes
    assert _keys(sc, "wall wAB", "wall_out") == {WL.resolve("wall_out", "trapezoid RAL 5010").key}
    assert MW.get(sc).wall("wAB").material == "trapezoid RAL 5010"
    hall = next(r for r in MW.get(sc).rooms if r.roof != "flat").id
    assert L.set_choice(sc, "roof", hall, "corrugated galvanised") == "slots"
    assert {k.split(":")[0] for k in _keys(sc, f"roof {hall}", "roof_out")} == {"corrugated"}
    assert L.set_choice(sc, "floor", hall, "epoxy_green") == "slots"
    assert L.set_choice(sc, "lining", "wAB", "brick") == "slots"
    assert L.set_choice(sc, "lining", "wAB", "brick") == ""                       # no change, nothing done
    for ob in MW.objects(sc).values():                                            # the slots stay in range
        mi = _faces(ob)
        assert mi.max() < len(ob.data.materials)


def test_sheet_to_brick_changes_the_building_and_back():
    sc = _scene()
    L, MW = _L(), _MW()
    flashing = {n for n in MW.objects(sc) if n.startswith("flashings ")}
    assert flashing
    for w in MW.get(sc).walls:
        L.set_choice(sc, "wall", w.id, "brick red")
    assert not {n for n in MW.objects(sc) if n.startswith("flashings ")}      # brick has no corner flashings
    assert _keys(sc, "wall wAB", "wall_out") == {WL.resolve("wall_out", "brick red").key}
    assert L.set_choice(sc, "wall", "wAB", "") == "rebuilt"
    assert any(n.startswith("flashings ") for n in MW.objects(sc))


def test_same_for_every_wall_and_the_weather():
    sc = _scene()
    L, MW = _L(), _MW()
    L.set_choice(sc, "wall", "wAB", "sandwich RAL 7016")
    L.set_choice(sc, "lining", "wAB", "block")
    n = L.same_for_every_wall(sc, "wAB")
    assert n == len(MW.get(sc).walls) - 1
    assert {(w.material, w.lining) for w in MW.get(sc).walls} == {("sandwich RAL 7016", "block")}
    assert L.same_for_every_wall(sc, "wAB") == 0
    L.set_weather(sc, "old")
    assert MW.get(sc).weather == "old"
    ages = {ob.data.materials[i].get("fr_ws_age") for ob in MW.objects(sc).values()
            for i in set(_faces(ob).tolist())}
    assert ages - {None} == {"old"}
    with pytest.raises(W.WorkshopError):
        L.set_weather(sc, "rusty")


def test_an_opening_s_leaf_follows_its_door():
    sc = _scene()
    L, MW = _L(), _MW()
    roller = next(o for o in MW.get(sc).openings if o.kind == "roller")
    assert L.set_choice(sc, "leaf", roller.id, "roller_slats RAL 3000") == "rebuilt"
    assert MW.get(sc).opening(roller.id).material == "roller_slats RAL 3000"


# ---------------------------------------------------------------------------------------------- operators and drawing

def test_the_buttons_change_the_picked_thing():
    sc = _scene()
    MW = _MW()
    _pick(sc, "wall wAB")
    assert bpy.ops.fresing.ws_look(row="wall", look="brick") == {"FINISHED"}
    assert MW.get(sc).wall("wAB").material == "brick"
    assert bpy.ops.fresing.ws_look_colour("EXEC_DEFAULT", row="wall", tone="yellow") == {"FINISHED"}
    assert MW.get(sc).wall("wAB").material == "brick yellow"
    assert bpy.ops.fresing.ws_look(row="wall", look="trapezoid") == {"FINISHED"}
    assert bpy.ops.fresing.ws_look_colour("EXEC_DEFAULT", row="wall", code="5010") == {"FINISHED"}
    assert MW.get(sc).wall("wAB").material == "trapezoid RAL 5010"
    assert bpy.ops.fresing.ws_look_colour("EXEC_DEFAULT", row="wall", code="STANDARD") == {"FINISHED"}
    assert MW.get(sc).wall("wAB").material == "trapezoid"
    assert bpy.ops.fresing.ws_look_all_walls() == {"FINISHED"}
    assert {w.material for w in MW.get(sc).walls} == {"trapezoid"}
    assert bpy.ops.fresing.ws_weather(weather="new") == {"FINISHED"}
    assert MW.get(sc).weather == "new"
    _pick(sc, "room hall")
    assert bpy.ops.fresing.ws_look(row="wall", look="brick") == {"CANCELLED"}     # a room has no wall row
    assert bpy.ops.fresing.ws_look(row="floor", look="epoxy") == {"FINISHED"}
    assert MW.get(sc).room("hall").floor == "epoxy"


def test_the_rows_draw_in_0620s_page():
    from fresing_render.blender import ui, ui_maker_workshop as P
    sc = _scene(build=False)
    sc.fresing.maker.mode = "MORE"
    ui.FOLDS.clear()
    for pick, step, want in (("wall wAB", "walls", {"Outside", "Inside"}), ("room hall", "rooms", {"Roof", "Floor"}),
                             ("opening o1", "openings", {"Door"}), ("opening o5", "openings", {"Glass"})):
        _pick(sc, pick)
        P.forget()
        ui.FOLDS.clear()
        ui.fold_set(P.FOLD + step, True)
        errors = []
        lay = Recorder(errors)
        P.draw(lay, bpy.context)
        assert not errors, errors
        assert want <= set(lay.seen["labels"]), (pick, lay.seen["labels"])
    ui.FOLDS.clear()
    ui.fold_set(P.FOLD + "building", True)
    errors = []
    lay = Recorder(errors)
    P.draw(lay, bpy.context)
    assert not errors, errors
    assert "Weather" in lay.seen["labels"]
    assert sum(1 for op, _t, _e in lay.seen["ops"] if op == "fresing.ws_weather") == 3


def test_every_button_has_a_tooltip():
    for cls in _L().CLASSES:
        assert (cls.__doc__ or "").strip(), cls.__name__
