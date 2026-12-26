"""Task 0579b1: a screen on a clicked face, the Screens box's buttons and list, the model update (``reimport.py``
calls ``screens.carry_over``) and the screen in the "stuck on a part" kind lines (tree, cut, fade, remove, weather).
Real Blender as a Python module."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

import fresing_render  # noqa: E402
from fresing_render.blender import build, decals, logic, ops_import, ops_screens, screens, ui_screens  # noqa: E402

DECALS_A = os.path.join(HERE, "data", "test_decals_a.step")
DECALS_B = os.path.join(HERE, "data", "test_decals_b.step")
VIDEO = os.path.join(ROOT, "tests", "data", "hmi_720p25.mp4")
TOP, PLUS_X, ROUND = 5, 1, 0          # a box: 0 -X, 1 +X … 5 +Z; a cylinder: 0 the round face


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("cache"))]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    ops_import._ROOT_OVERRIDE[:] = []


def fresh(path=DECALS_A):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    ops_screens.set_picked("")
    return bpy.context.scene


def part(sc, name, n=0):
    hits = sorted((o for o in build.iter_parts(sc) if o[build.PROP_NAME] == name), key=lambda o: o[build.PROP_UID])
    return hits[n]


def screen_objects():
    return [o for o in bpy.data.objects if screens.is_screen(o)]


def ray_spot(sc, origin, direction=(0, 0, -1)):
    """What a click along this ray gives the Add screen tool: the ray of every picker (``hover.cast``), then
    ``decals.surface_hit`` – as ``ops_screens.spot_of`` does with the mouse."""
    from fresing_render.blender import hover
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    got = hover.cast(sc, dg, origin, direction)
    assert got[1] >= 0, "the ray missed every part"
    spot = decals.surface_hit(*got)
    return (*spot, (0.0, 1.0, 0.0))


# =============================================================================== Add screen: the click
def test_a_click_on_a_flat_face_adds_a_screen_and_a_round_face_is_refused():
    sc = fresh()
    ok, text = ops_screens.click(bpy.context, ray_spot(sc, (0.2, 0.15, 1.0)))
    assert ok, text
    (p, it), = screens.all_screens(sc)
    assert p[build.PROP_NAME] == "PANEL" and it.face == TOP and ops_screens.picked() == it.key
    assert "put on PANEL" in text and "pick its video below" in text
    assert sc.fresing_screen.count == 1 and len(screen_objects()) == 1
    # a second click on the screen itself lands on its face again: a second screen, clicked through the first
    ok, _t = ops_screens.click(bpy.context, ray_spot(sc, (0.21, 0.16, 1.0)))
    assert ok and [i.name for i in screens.items_of(p)] == ["Screen", "Screen 2"]
    # the round face of the drum: refused with the reason, nothing added
    drum = part(sc, "BARREL")
    n = len(screen_objects())
    ok, text = ops_screens.click(bpy.context, (drum, ROUND, (0.29, 0.0, 0.4), (1.0, 0.0, 0.0), None))
    assert not ok and "flat faces" in text and len(screen_objects()) == n
    # the hover note says it before the click
    assert "round" in ops_screens.flat_note(drum, "BARREL", ROUND, None, None)
    assert "lies flat" in ops_screens.flat_note(p, "PANEL", TOP, None, None)


def test_only_this_copy_from_the_box():
    sc = fresh()
    b0, b1 = part(sc, "BARREL", 0), part(sc, "BARREL", 1)
    face = next(f for f in range(6) if not decals.wraps_round(b0, f))
    pos, _n = decals.face_triangles(decals.cad_mesh(b0), face)
    mid = tuple(pos.reshape(-1, 3).mean(axis=0))
    nrm = tuple(np.cross(pos[0, 1] - pos[0, 0], pos[0, 2] - pos[0, 0]) /
                np.linalg.norm(np.cross(pos[0, 1] - pos[0, 0], pos[0, 2] - pos[0, 0])))
    sc.fresing_screen.only_copy = True
    ok, text = ops_screens.click(bpy.context, (b1, face, mid, nrm, None))
    assert ok and "this copy of BARREL" in text
    assert [i.name for i in screens.items_of(b1)] == ["Screen"] and screens.items_of(b0) == []


def test_the_operators_turn_remove_and_pick():
    sc = fresh()
    ok, _t = ops_screens.click(bpy.context, ray_spot(sc, (0.2, 0.15, 1.0)))
    (_p, it), = screens.all_screens(sc)
    key = it.key
    x0, y0, x1, y1 = it.rect
    assert (x1 - x0) > (y1 - y0)                                       # 16:9 lies down
    assert bpy.ops.fresing.screen_turn(key=key) == {"FINISHED"}
    _p, it = screens.find(key)
    x0, y0, x1, y1 = it.rect
    assert it.turned and (y1 - y0) == pytest.approx((x1 - x0) * 16 / 9, rel=1e-5)
    assert bpy.ops.fresing.screen_row(key="nothing") == {"FINISHED"} and ops_screens.picked() == "nothing"
    assert bpy.ops.fresing.screen_row(key=key) == {"FINISHED"} and ops_screens.picked() == key
    assert bpy.ops.fresing.screen_remove(key=key) == {"FINISHED"}
    assert screens.all_screens(sc) == [] and screen_objects() == [] and ops_screens.picked() == ""
    assert bpy.ops.fresing.screen_remove(key=key) == {"CANCELLED"}


def test_the_list_reads_the_file_only_when_the_screens_change(monkeypatch):
    sc = fresh()
    assert ui_screens.rows(sc) == []
    for x in (0.1, 0.3):
        assert ops_screens.click(bpy.context, ray_spot(sc, (x, 0.15, 1.0)))[0]
    assert [it.name for _p, it in ui_screens.rows(sc)] == ["Screen", "Screen 2"]
    calls = []
    real = screens.all_screens
    monkeypatch.setattr(screens, "all_screens", lambda *a: calls.append(1) or real(*a))
    for _k in range(5):                                                # redraws: no pass over the file
        got = ui_screens.rows(sc)
    assert calls == [] and [it.name for _p, it in got] == ["Screen", "Screen 2"]
    got[0][1].name = "Display"                                         # a rename: the same rows
    assert [it.name for _p, it in ui_screens.rows(sc)] == ["Display", "Screen 2"] and calls == []
    screens.remove(got[0][1])                                          # one gone: read again
    assert [it.name for _p, it in ui_screens.rows(sc)] == ["Screen 2"] and calls == [1]
    # the box shows the picked screen, else the first
    ops_screens.set_picked("")
    assert ui_screens.picked_row(sc, ui_screens.rows(sc))[1].name == "Screen 2"


# =============================================================================== the model update
def test_a_model_update_carries_the_screens_over_and_a_lost_one_is_placed_again():
    """test_decals_a → _b through the real model update: the PANEL's and the BOX top's screens move to the new
    parts, the BOX's +X face moved – its screen is kept, off, with a line in the update's report; 'Place again'
    puts it back on a face of its part."""
    sc = fresh()
    panel = part(sc, "PANEL")
    p_scr = screens.add(panel, TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO)
    box = part(sc, "BOX")
    top = screens.add(box, TOP, (0.05, 0.05, 0.1), (0, 0, 1))
    side = screens.add(box, PLUS_X, (0.1, 0.05, 0.05), (1, 0, 0))
    k_panel, k_top, k_side = p_scr.key, top.key, side.key
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=DECALS_B, quality="draft", update_root=root.name) == {"FINISHED"}
    by_key = {it.key: (p, it) for p, it in screens.all_screens(sc)}
    assert set(by_key) == {k_panel, k_top, k_side}
    assert not by_key[k_panel][1].lost and not by_key[k_top][1].lost and by_key[k_side][1].lost
    assert by_key[k_panel][1].video is not None
    shown_on = sorted((o.parent[build.PROP_NAME], o[screens.PROP_KEY]) for o in screen_objects())
    assert shown_on == sorted([("PANEL", k_panel), ("BOX", k_top)])
    assert all(o.parent.name in sc.objects for o in screen_objects())
    notes = [n.text for n in sc.fresing.report_notes if "screen" in n.text.lower()]
    assert len(notes) == 1 and notes[0].startswith("BOX:") and "screen 'Screen 2'" in notes[0]
    # Place again: another part is refused, a flat face of its own part takes it
    new_box, lost = by_key[k_side]
    ok, text = ops_screens.click(bpy.context, (part(sc, "PANEL"), TOP, (0.2, 0.15, 0.01), (0, 0, 1), None),
                                 key=k_side)
    assert not ok and "is on BOX" in text and lost.lost
    ok, text = ops_screens.click(bpy.context, (new_box, TOP, (0.03, 0.03, 0.1), (0, 0, 1), None), key=k_side)
    assert ok and "placed again" in text
    _p, lost = screens.find(k_side)
    assert not lost.lost and lost.face == TOP
    assert sorted(o[screens.PROP_KEY] for o in screen_objects()) == sorted([k_panel, k_top, k_side])


# =============================================================================== the kind lines
def test_a_screen_rides_on_its_part_in_the_tree_the_cut_the_fade_and_the_remove():
    from fresing_render.blender import fade, remove, section, tree_maps, weather_look
    sc = fresh()
    panel = part(sc, "PANEL")
    it = screens.add(panel, TOP, (0.2, 0.15, 0.01), (0, 0, 1))
    (ob,) = screen_objects()
    # not a part of the structure tree (2 Structure lists parts and assemblies only)
    tree = logic.Tree(sc)
    assert all(ob not in tree.kids.get(k, []) for k in tree.kids)
    # cut with its part, never capped (a thin sheet)
    with tree_maps.operation():
        assert ob in section._decals_of(panel)
        # faded and X-rayed with its part, never alone
        assert ob in fade.decals_of(panel)
    # no weather look on the glass (wet / snow are for the model's own surfaces)
    assert it.material not in weather_look.target_materials(sc)
    # removing the part takes its screen object with it
    remove.remove(sc, [panel])
    assert screen_objects() == []
