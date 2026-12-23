"""Task 0532e: the Lay line window's list on the lay line test model (test_lay.step) – Find stations, the check and which
two rows it marks (0715's four routes), Make, Update, the list of a cable that is there, clicks, the window's words."""

from __future__ import annotations

import os
import re

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, drawn, flex, hover, joints, paths, spool, tracks, tree_maps  # noqa: E402
from fresing_render.blender import lay_window as W  # noqa: E402
from fresing_render.blender import ops_lay_window as OW  # noqa: E402
from fresing_render.blender import ui_lay_window as UW  # noqa: E402
from fresing_render.core import lay_list as L  # noqa: E402

STEP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_lay.step")
O = bpy.ops.fresing
WHOLE = [("SPOOL", "CABLE COIL"), ("SHEAVE", "GUIDE SHEAVE"), ("TENSIONER", "TENSIONER"), ("TENSIONER", "TENSIONER"),
         ("ROLLER", "DECK ROLLER"), ("ROLLER", "DECK ROLLER"), ("CHUTE", "STERN CHUTE")]
NINE = 25.7766                          # m: 0715's nine clicks, from the first click on the coil
LINE = 24.9719                          # m: the same cable once made, from where it comes off the coil (task 0835d)


@pytest.fixture(scope="module")
def blend(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    folder = tmp_path_factory.mktemp("lay_window")
    bpy.context.scene.fresing.out_folder = str(folder)
    assert O.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    path = str(folder / "lay.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path
    fresing_render.unregister()


@pytest.fixture
def scene(blend):
    bpy.ops.wm.open_mainfile(filepath=blend)
    W.forget()
    flex.forget()
    paths.forget()
    bpy.context.view_layer.update()
    return bpy.context.scene


def kinds(scene):
    return [(r.kind, r.name) for r in W.plan(scene).rows]


def drop(scene, *rows):
    for i in sorted(rows, reverse=True):
        W.plan(scene).picked = i
        assert O.lay_remove() == {"FINISHED"}


# -- finding ----------------------------------------------------------------------------------------------------------

def test_find_gives_the_whole_line_and_names_what_it_leaves_out(scene):
    found = W.find(scene, 0.12)
    assert found.sure
    assert [(r.kind, r.name) for r in found.rows] == WHOLE       # (no sea in this project: none proposed)
    assert "'QUADRANT'" in found.note
    where = [scene.objects[r.part].matrix_world.translation.x for r in found.rows[2:4]]
    assert where[0] > where[1]                                   # the tensioner nearer the carousel first


def test_find_proposes_nothing_it_is_not_sure_of(scene):
    """The tensioners' cable rollers gone: no line to follow – the coil alone, and a sentence."""
    for ob in list(build.iter_parts(scene)):
        if ob.name.startswith("CABLE ROLLER"):
            ob[build.PROP_EXCLUDED] = True
    found = W.find(scene, 0.12)
    assert [r.kind for r in found.rows] == ["SPOOL"]
    assert "by hand" in found.note


def test_a_guide_sheave_out_of_line_is_not_proposed(scene):
    ob = scene.objects["GUIDE SHEAVE"]
    m = ob.matrix_world.copy()
    m.translation.y += 0.5
    ob.matrix_world = m
    bpy.context.view_layer.update()
    names = [r.name for r in W.find(scene, 0.12).rows]
    assert "GUIDE SHEAVE" not in names and "STERN CHUTE" in names


# -- the check, and the two rows it marks ----------------------------------------------------------------------------

def test_the_list_gives_the_nine_clicks_route(scene):
    """The same length as the nine clicks (± 10 mm), the reel's metres as the app winds it."""
    p = W.plan(scene)
    p.rows = W.find(scene, 0.12).rows
    got = W.check(scene, p)
    assert got.fault is None
    start, wheels = paths.lay_clicks(scene)
    path = paths._lay(scene, start, wheels, None, 0.06)[0]
    assert float(path.s[-1]) == pytest.approx(NINE, abs=0.001)
    assert got.length == pytest.approx(LINE, abs=0.010)             # (what still lies on the coil is the reel's)
    assert got.reel == pytest.approx(227.7, abs=0.5)


@pytest.mark.parametrize("gone, marks, into, add", [
    ((), (), "", False),                                         # all of it: fits
    ((2, 3), (1, 2), "TRACK PAD", True),                         # no tensioner
    ((2, 3, 4), (1, 2), "TRACK PAD", True),                      # … and a deck roller less
    ((2,), (1, 2), "TRACK PAD", True),                           # the first tensioner forgotten
])
def test_0715s_routes_mark_the_two_rows(scene, gone, marks, into, add):
    p = W.plan(scene)
    p.rows = W.find(scene, 0.12).rows
    drop(scene, *gone)
    v = UW.view(scene)
    if not gone:
        assert v["state"] == "tight" and not any(r[6] for r in v["rows"])
        return
    fault = W.check(scene, p).fault
    assert tuple(fault.rows) == marks
    assert [i for i, r in enumerate(v["rows"]) if r[6]] == list(marks)
    assert into in fault.text and "after row 2 'GUIDE SHEAVE'" in fault.text and "before row 3 " in fault.text
    assert "Backspace" not in fault.text and "click" not in fault.text.lower()
    assert v["state"] == "wrong" and bool(v["add"]) == add
    assert not O.lay_make.poll()
    # the one-click fix, as often as it is offered: the line fits in the end
    for _ in range(2):
        if W.check(scene, p).fault is None:
            break
        assert O.lay_fix() == {"FINISHED"}
    assert W.check(scene, p).fault is None


def test_0715s_chute_twice_marks_both(scene):
    p = W.plan(scene)
    p.rows = W.find(scene, 0.12).rows
    O.lay_add(name_="STERN CHUTE")
    fault = W.check(scene, p).fault
    assert fault.rows == (6, 7) and "twice" in fault.text and "Remove row 8" in fault.text


def test_a_station_on_its_other_side(scene):
    p = W.plan(scene)
    p.rows = W.find(scene, 0.12).rows
    good = W.check(scene, p).length
    p.picked = 6
    assert O.lay_side() == {"FINISHED"}
    fault = W.check(scene, p).fault
    assert fault is not None and 6 in fault.rows, fault
    O.lay_side()
    assert W.check(scene, p).length == pytest.approx(good)
    p.picked = 2
    assert not O.lay_side.poll()                                 # (a tensioner has no other side)


def test_what_the_list_says_before_it_is_a_line(scene):
    assert UW.view(scene)["state"] == "wait"                     # empty: not an error
    O.lay_sea()
    v = UW.view(scene)
    assert v["state"] == "wait" and "start" in v["sentence"]
    O.lay_add(name_="CABLE COIL")
    assert kinds(scene) == [("SPOOL", "CABLE COIL"), ("SEA", "Into the sea")]
    assert "hang from" in UW.view(scene)["sentence"]
    O.lay_add(name_="STERN CHUTE")
    assert kinds(scene)[1] == ("CHUTE", "STERN CHUTE")           # between the start and the sea


def test_a_part_that_went_away_is_said(scene):
    p = W.plan(scene)
    p.rows = W.find(scene, 0.12).rows
    bpy.data.objects.remove(scene.objects["DECK ROLLER"])
    fault = W.check(scene, p).fault
    assert fault.rows == (4,) and "not in the model" in fault.text


def test_the_check_is_worked_out_once_until_something_changes(scene):
    p = W.plan(scene)
    p.rows = W.find(scene, 0.12).rows
    n = W.STATS["checks"]
    for _ in range(5):
        UW.view(scene)
    assert W.STATS["checks"] == n + 1
    p.picked = 4
    UW.view(scene)
    assert W.STATS["checks"] == n + 1                            # picking a row changes no route
    ob = scene.objects["STERN CHUTE"]
    m = ob.matrix_world.copy()
    m.translation.x -= 0.1
    ob.matrix_world = m
    bpy.context.view_layer.update()
    UW.view(scene)
    assert W.STATS["checks"] == n + 2                            # a station's part moved


# -- make, update, the list of a cable that is there --------------------------------------------------------------------

def made(scene, sea=True):
    O.lay_find()
    if sea:
        O.lay_sea()
    assert O.lay_make() == {"FINISHED"}
    return paths.find(scene, "Lay cable")


def test_make_gives_the_same_cable_as_the_nine_clicks(scene, blend):
    item = made(scene)
    got = float(item.length), float(item.cad_length) if hasattr(item, "cad_length") else 0.0
    assert item.b_kind == "SEA" and item.a_kind == "SPOOL" and item.drawn
    assert float(item.sea_depth) == 20.0 and float(item.sea_layback) == 30.0
    order = [c.part.name for c in item.contacts if c.part is not None]
    assert len(scene.fresing.spools) == 1 and len(scene.fresing.cables) == 1
    bpy.ops.wm.open_mainfile(filepath=blend)
    W.forget(), paths.forget()
    sc = bpy.context.scene
    paths.set_up_lay_line(sc)
    clicked = paths.active(sc)
    assert got[0] == pytest.approx(float(clicked.length), abs=0.010)
    assert order == [c.part.name for c in clicked.contacts if c.part is not None]


def test_the_list_of_a_made_cable_and_of_a_clicked_one(scene):
    made(scene)
    want = WHOLE + [("SEA", "Into the sea")]
    assert W.shown(scene) == "Lay cable" and kinds(scene) == want
    v = UW.view(scene)
    assert v["state"] == "tight" and not v["changed"] and "119.5 m" in v["lengths"]
    assert v["rows"][0][5] and v["rows"][7][3].startswith("R 22")          # 0532d's pull and bend
    assert not O.lay_make.poll()                                 # it is as the list says


@pytest.mark.parametrize("sea", [False, True])
def test_the_length_is_the_same_before_and_after_make(scene, sea):
    """Task 0835d (finding 16): 25.777 m before Make, 24.972 m after – the 0.81 m still lying on the coil were counted
    before only. Every one of its numbers is measured from where the cable comes off its reel."""
    p = W.plan(scene)
    p.rows = W.find(scene, 0.12).rows + ([W.sea_row()] if sea else [])
    before = W.check(scene, p)
    assert before.fault is None
    assert O.lay_make() == {"FINISHED"}
    item, after = paths.active(scene), W.check(scene, W.plan(scene))
    W.touched(W.plan(scene))
    again = W.check(scene, W.plan(scene))
    lengths = [c.length + c.sea for c in (before, after, again)] + [float(item.length)]
    assert max(lengths) - min(lengths) < 0.020, lengths
    assert float(item.length) == pytest.approx(119.50 if sea else LINE, abs=0.010)
    if not sea:
        assert before.length == pytest.approx(after.length, abs=0.005)


def test_a_roller_taken_out_that_the_cable_lies_on_says_why_it_is_back(scene):
    """Task 0835d (finding 29): it came back at Update as if it were a new find."""
    made(scene, sea=False)
    p = W.plan(scene)
    p.picked = 4
    assert p.rows[4].name == "DECK ROLLER"
    assert O.lay_remove() == {"FINISHED"} and len(W.plan(scene).rows) == len(WHOLE) - 1
    assert O.lay_make() == {"FINISHED"}
    assert kinds(scene) == WHOLE
    assert UW.view(scene)["note"] == \
        "You took out 'DECK ROLLER' (row 5), but the cable still lies on it: it is back in the list."
    W.plan(scene).picked = 6                                     # the chute: the line ends before it, nothing comes back
    O.lay_remove()
    assert O.lay_make() == {"FINISHED"}
    assert UW.view(scene)["note"] == "" and len(kinds(scene)) == len(WHOLE) - 1


def test_a_drawn_cable_whose_chute_is_deleted_names_a_button_it_has(scene):
    item = made(scene, sea=False)                                # ("From CAD cable again" is not there for a drawn one)
    bpy.data.objects.remove(scene.objects["STERN CHUTE"])
    text, level = paths.status(scene, paths.find(scene, "Lay cable"))
    assert level == "ERROR" and "'STERN CHUTE'" in text and "draw the cable again" in text and "CAD" not in text
    item = paths.find(scene, "Lay cable")
    paths.remove_contact(scene, item, next(i for i, c in enumerate(item.contacts) if c.name == "STERN CHUTE"))
    assert paths.status(scene, paths.find(scene, "Lay cable"))[1] != "ERROR"


def test_a_cable_clicked_by_hand_opens_in_the_list(scene):
    paths.set_up_lay_line(scene)
    item = paths.active(scene)
    before = float(item.length)
    p = OW.open_on(scene)
    assert p.cable == item.name and kinds(scene) == WHOLE + [("SEA", "Into the sea")]
    W.touched(p)
    assert W.check(scene, p).fault is None
    assert W.check(scene, p).total == pytest.approx(before, abs=0.03)


def test_a_change_by_hand_shows_in_the_list(scene):
    item = made(scene, sea=False)
    k = next(i for i, c in enumerate(item.contacts) if c.part is not None and c.part.name == "DECK ROLLER")
    paths.remove_contact(scene, item, k)
    assert ("ROLLER", "DECK ROLLER") in kinds(scene) and len(kinds(scene)) == len(WHOLE) - 1


def test_update_keeps_the_cable_and_its_joints(scene):
    item = made(scene)
    names = sorted(j.name for j in scene.fresing.joints)
    speed, part = item.joint, item.part.name
    p = W.plan(scene)
    p.layback = 40.0
    W.touched(p)
    assert O.lay_make() == {"FINISHED"}
    item = paths.find(scene, "Lay cable")
    assert len(scene.fresing.cables) == 1 and item.joint == speed and item.part.name == part
    assert sorted(j.name for j in scene.fresing.joints) == names
    assert float(item.sea_layback) == 40.0
    longer = float(item.length)
    drop(scene, 7)                                               # out of the sea again
    assert O.lay_make() == {"FINISHED"}
    item = paths.find(scene, "Lay cable")
    assert item.b_kind != "SEA" and float(item.length) < longer - 50.0
    assert len(scene.fresing.spools) == 1


def test_a_station_the_cable_lies_on_anyway_is_said(scene):
    O.lay_find()
    drop(scene, 3)                                               # the second tensioner: its rollers lie in line
    assert O.lay_make() == {"FINISHED"}
    assert kinds(scene) == WHOLE
    assert "also runs over 'TENSIONER' (row 4)" in W.plan(scene).note


def test_a_refused_update_leaves_the_cable_as_it_was(scene, monkeypatch):
    item = made(scene, sea=False)
    was = float(item.length), item.get(paths.ROUTE), len(item.contacts), len(item.part.data.vertices)
    p = W.plan(scene)
    drop(scene, 4)

    def no(*_a, **_k):
        raise paths.PathError("'a bend' and 'a bend' overlap, 12.0 m from its start")
    monkeypatch.setattr(paths, "read_cad", no)
    with pytest.raises(W.LayFault) as exc:
        W.make(scene, p)
    monkeypatch.undo()
    item = paths.find(scene, "Lay cable")
    assert (float(item.length), item.get(paths.ROUTE), len(item.contacts), len(item.part.data.vertices)) == was
    assert exc.value.fault.rows                                  # (between two rows)


def test_a_new_name_and_diameter_reach_the_cable(scene):
    made(scene, sea=False)
    p = W.plan(scene)
    p.name, p.diameter = "Export cable", 0.10
    W.touched(p)
    assert O.lay_make() == {"FINISHED"}
    item = paths.find(scene, "Export cable")
    assert item is not None and float(item.diameter) == pytest.approx(0.10)
    assert W.shown(scene) == "Export cable" and spool.of_cable(scene, item) is not None


def test_made_tracks_stay_one_row(scene):
    item = made(scene, sea=False)
    paths.lay_tracks(scene)
    assert any(c.kind == "GRIP" for c in paths.find(scene, item.name).contacts)
    assert kinds(scene) == WHOLE
    W.touched(W.plan(scene))
    assert W.check(scene, W.plan(scene)).length == pytest.approx(LINE, abs=0.010)


def test_the_new_line_is_empty_after_its_cable_was_made_and_back_when_it_is_gone(scene):
    made(scene, sea=False)
    assert W.show(scene, "").rows == []
    W.forget()
    made(scene, sea=False)
    item = W.shown(scene)
    paths.remove(scene, next(i for i, c in enumerate(scene.fresing.cables) if c.name == item))
    assert W.shown(scene) == "" and kinds(scene) == WHOLE        # (as after Ctrl+Z)


# -- picking ------------------------------------------------------------------------------------------------------------

def cast(scene, o, d):
    dg = bpy.context.evaluated_depsgraph_get()
    return hover.cast(scene, dg, o, d)


def test_nine_clicks_make_the_list(scene):
    """The nine clicks of 0715 in the window's own pick: one row per tensioner, whichever of its parts is clicked."""
    p = W.plan(scene)
    for (o, d), _want in paths.LAY_CLICKS:
        ob, index, loc, normal = cast(scene, np.array(o) * 0.001, d)
        row = W.click(scene, p, ob, index, loc, normal)
        if not (row.kind == L.TENSIONER and p.rows and p.rows[-1].part == row.part):
            p.picked = L.put(p.rows, p.picked, row)
    assert kinds(scene) == WHOLE
    W.touched(p)
    assert W.check(scene, p).length == pytest.approx(LINE, abs=0.005)      # (laid against read back: 3 mm)


def test_a_click_on_a_tensioners_frame_is_the_tensioner(scene):
    p = W.plan(scene)
    p.rows = W.find(scene, 0.12).rows[:2]
    ob, index, loc, normal = cast(scene, (12.8, 3.0, 4.0), (0.0, -1.0, 0.0))
    assert ob.get(build.PROP_NAME) == "BASE FRAME"
    assert W.click(scene, p, ob, index, loc, normal).kind == L.TENSIONER


def test_a_flat_face_ends_the_line_but_never_the_sea(scene):
    p = W.plan(scene)
    p.rows = W.find(scene, 0.12).rows
    hit = cast(scene, (16.0, 0.0, 8.0), (0.0, 0.0, -1.0))
    assert W.click(scene, p, *hit).kind == L.END
    p.rows.append(W.sea_row())
    with pytest.raises(paths.PathError, match="ends in the sea"):
        W.click(scene, p, *hit)


def test_the_list_to_add_from_is_near_first_and_has_no_small_parts(scene):
    p = W.plan(scene)
    names = [n for n, _t in W.choices(scene, p)]
    assert "CABLE COIL" in names and "TENSIONER.ASM" in names and "GUIDE SHEAVE" in names
    assert not any(n.startswith(("CABLE ROLLER", "TRACK PAD", "SUPPORT ROLLER")) for n in names)    # a tensioner's
    p.rows = [W.station(scene, scene.objects["CABLE COIL"], 0.06), W.station(scene, scene.objects["STERN CHUTE"], 0.06)]
    p.picked = 1
    near = [float(re.search(r"([\d.]+) m from here", t).group(1)) for _n, t in W.choices(scene, p)]
    assert near == sorted(near) and "STERN CHUTE" not in [n for n, _t in W.choices(scene, p)]


def test_a_part_without_a_round_face_is_refused_in_words(scene):
    with pytest.raises((paths.PathError, drawn.DrawError), match="round"):
        W.station(scene, scene.objects["HULL"], 0.06)


# -- the window -----------------------------------------------------------------------------------------------------------

def test_the_windows_fields_are_the_lists_numbers(scene):
    """get / set on the list: nothing of it in the project; the user's units."""
    from fresing_render.blender import form_window
    group = form_window.make_group(OW.FRESING_OT_lay_window)
    d = form_window.data("fresing.lay_window")
    assert group is not None and d.cable == OW.NEW and d.cable_name == "Lay cable"
    assert d.diameter == pytest.approx(120.0) and d.depth == pytest.approx(20.0)
    d.diameter, d.depth, d.cable_name = 100.0, 35.0, "Export"
    p = W.plan(scene)
    assert (p.diameter, p.depth, p.name) == (pytest.approx(0.1), pytest.approx(35.0), "Export")
    made(scene, sea=False)
    d.cable = OW.NEW
    assert W.shown(scene) == "" and W.plan(scene).rows == []
    d.cable = "Export"
    assert W.shown(scene) == "Export" and kinds(scene) == WHOLE


def test_a_warning_sign_when_it_bends_tighter_than_allowed(scene, monkeypatch):
    """The owner, 21 Dec 2026: the tick only when nothing is under the smallest bend."""
    p = W.plan(scene)
    p.rows = W.find(scene, 0.12).rows
    v = UW.view(scene)
    assert v["state"] == "tight" and "tighter" in v["sentence"] and any(r[4] for r in v["rows"])
    assert O.lay_make.poll()                                     # (a warning: the cable can still be made)
    monkeypatch.setattr(W, "_min_bend", lambda *_a: 0.1)
    W.touched(p)
    v = UW.view(scene)
    assert v["state"] == "ok" and "nothing in the way" in v["sentence"] and not any(r[4] for r in v["rows"])


def test_the_boxes_read_in_one_go_leave_out_no_part(scene):
    """``paths._parts_near`` before ``cuts_into``'s own tests: every part whose box reaches the box asked for, in the
    scene's order (a part moved and turned by its assembly too)."""
    root = next(iter(build.model_roots(scene)))
    root.rotation_mode = "XYZ"
    root.rotation_euler, root.location = (0.1, -0.2, 0.7), (3.0, -2.0, 1.0)
    bpy.context.view_layer.update()
    some = 0
    for lo, hi in (((-8, -8, -4), (22, 14, 9)), ((10, 0, 1), (10.5, 0.5, 2)), ((5, 5, 2), (18, 14, 7)), ((90, 90, 90), (91, 91, 91))):
        want = []
        for ob in build.iter_parts(scene):
            c = paths._at(paths._world(ob), np.array([tuple(v) for v in ob.bound_box], dtype=float))
            if (c.min(axis=0) <= hi).all() and (c.max(axis=0) >= lo).all():
                want.append(ob.name)
        got = [ob.name for ob in paths._parts_near(scene, np.array(lo, dtype=float), np.array(hi, dtype=float))]
        assert [n for n in got if n in set(want)] == want and len(got) <= len(want) + 10
        some += len(want)
    assert some > 50


def test_one_map_of_the_file_per_check(scene):
    O.lay_find()
    n0 = tree_maps.SCANS[0]
    W.touched(W.plan(scene))
    assert W.check(scene).fault is None
    assert tree_maps.SCANS[0] - n0 <= 2                          # (11 before task 0532e's ``reads``)


def test_nothing_of_the_list_is_saved(scene, tmp_path):
    O.lay_find()
    path = str(tmp_path / "x.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert W.plan(bpy.context.scene).rows == []                  # (dropped by the load handler)


def test_a_cable_read_from_the_cad_file_is_only_shown(scene):
    item = made(scene, sea=False)
    item.drawn = False
    W.show(scene, item.name)
    p = W.plan(scene)
    assert not p.drawn and [k for k, _n in kinds(scene)][1:] == [k for k, _n in WHOLE][1:]
    assert not O.lay_find.poll() and not O.lay_make.poll()
    assert UW.view(scene)["state"] in ("ok", "tight")
    assert len(scene.fresing.joints) > 0 and joints.find(scene, item.joint) is not None
    assert len(scene.fresing.tracks) == 0 and tracks is not None
