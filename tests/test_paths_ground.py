"""Cables from the ground into the ground, in Blender without a window (task 0870b): the set-up by clicks, Build, what is drawn
against the numbers, live posing, the settings, save, model update, copy, removal, the 3D page. The sums: tests/test_land_lay.py,
tests/test_ground_cable.py; the clicks in a window: tools/ui_test_ground_cables.py."""

import json
import math
import os
import struct
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, drive, ground_cable_example as EX, ground_drag as GD, joints,  # noqa: E402
                                    ops_paths_ground as OPS, paths, paths_ground as PG, paths_riders, paths_sea, workspaces)

DATA = os.path.join(os.path.dirname(__file__), "data")
_KEPT = {}


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, EX.MODEL), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene, build.model_roots(scene)[0]


def on_floor():
    """The machine on the empty scene's floor with its five cables; nothing drives it."""
    scene, root = fresh()
    EX.add_cables(scene)
    return scene, root


@pytest.fixture(scope="module")
def film(tmp_path_factory):
    """The example built and saved once: its file."""
    if "film" not in _KEPT:
        scene, root = fresh()
        got = EX.set_up_test(scene, root)
        _KEPT["warnings"] = animation.bake(scene, got["animation"])["warnings"]
        _KEPT["film"] = str(tmp_path_factory.mktemp("film") / "film.blend")
        bpy.ops.wm.save_as_mainfile(filepath=_KEPT["film"])
    return _KEPT["film"]


def opened(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    return bpy.context.scene


def cables(scene):
    return [it for it in scene.fresing.cables if PG.is_ground(it)]


def drawn(scene, it):
    """(middle of each ring, its metres) as Blender draws the cable now, world."""
    ob = it.part.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ob.to_mesh()
    co, a = np.empty(3 * len(me.vertices), np.float32), np.empty(3 * len(me.vertices), np.float32)
    me.vertices.foreach_get("co", co)
    me.attributes["fr_cable"].data.foreach_get("vector", a)
    ob.to_mesh_clear()
    m = np.array(it.part.matrix_world)
    n = len(co) // 3 // paths.SIDES
    ring = (co.reshape(-1, 3)[:n * paths.SIDES] @ m[:3, :3].T + m[:3, 3]).reshape(n, paths.SIDES, 3)
    return ring.mean(axis=1), a.reshape(-1, 3)[:n * paths.SIDES, 2].reshape(n, paths.SIDES)[:, 0], ring


def check_drawn(scene):
    for it in cables(scene):
        pts, s = PG.shape_now(scene, it)
        mid, at, ring = drawn(scene, it)
        assert len(mid) == len(pts) and np.abs(mid - pts).max() < 1e-4 and np.abs(at - s).max() < 1e-4
        assert np.linalg.norm(ring - mid[:, None], axis=2)[0].mean() == pytest.approx(0.5 * it.diameter, rel=1e-3)


def place_at(pts, s, metres):
    return np.array([np.interp(metres, s, pts[:, k]) for k in range(3)])


# ---- the film -----------------------------------------------------------------------------------------------------------

def test_five_cables_of_three_thicknesses_over_a_bend_with_a_change_of_depth(film):
    scene = opened(film)
    assert _KEPT["warnings"] == []
    assert sorted({round(it.diameter, 3) for it in cables(scene)}) == [0.06, 0.10, 0.12] and len(cables(scene)) == 5
    got = EX.test_check(scene)
    assert got["cables"] == 5 and got["drawn"] < 1e-3 and got["still"] < 1e-3
    assert 0.7 < got["deep"] < 1.3 and got["went"] > 30.0
    assert all(paths.status(scene, it)[1] == "OK" for it in cables(scene))
    lay = PG.lays(scene)[0]
    assert "drive" in PG.mover_words(scene, lay) and [r.cable for r in lay.order] == [f"Cable {k}" for k in range(1, 6)]


def test_what_lies_in_the_ground_never_moves_and_no_two_cables_touch(film):
    scene = opened(film)
    last = scene.frame_end
    ends = {}
    for f in (last, last - 40, last - 120):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        for it in cables(scene):
            pts, s = PG.shape_now(scene, it)
            lies = s[-1] - 25.0                             # far behind the machine at all three pictures
            ends.setdefault(it.name, []).append(np.array([place_at(pts, s, m) for m in np.linspace(lies, s[-1] - 2.0, 12)]))
    for name, got in ends.items():
        for q in got[1:]:
            assert np.abs(q - got[0]).max() < 5e-3, name
    scene.frame_set(last)
    its = cables(scene)
    lines = []
    for it in its:
        pts, s = PG.shape_now(scene, it)
        lines.append(np.array([place_at(pts, s, m) for m in np.arange(0.0, s[-1], 0.05)]))
    for i in range(len(its)):
        for j in range(i):
            d = min(np.linalg.norm(lines[j] - p, axis=1).min() for p in lines[i][::4])
            assert d > 0.5 * (its[i].diameter + its[j].diameter) - 0.004


def test_its_wheels_turn_as_the_cable_runs_over_them(film):
    scene = opened(film)
    lay = PG.lays(scene)[0]
    its = PG._usable(scene, lay)
    places, first = PG._stored(scene, lay, its)
    laid = PG._solve(scene, lay, its, places)
    seen = 0
    for it, c in zip(its, laid.cables):
        w = it.contacts[0]
        if w.kind != "SHEAVE":
            continue
        seen += 1
        j = joints.find(scene, w.joint)
        for f in (1, 120, 333, scene.frame_end):
            scene.frame_set(f)
            assert joints.get_value(j) == pytest.approx(float(c.turn[f - first, 0]), abs=2e-3)
        frame = np.array(j.motion.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)
        assert abs(math.degrees(joints.get_value(j))) > 700.0 and np.isfinite(frame).all()
    assert seen == 2                                        # the two outer ones are round all the way; quadrants stand still


def test_the_way_goes_on_under_the_water_line(film):
    """The beach falls under the water at z -0.8: the cable has no kink, gap or jump in its metres there."""
    scene = opened(film)
    scene.frame_set(scene.frame_end)
    bpy.context.view_layer.update()
    for it in cables(scene):
        mid, s, _r = drawn(scene, it)
        d = np.linalg.norm(np.diff(mid, axis=0), axis=1)
        assert np.abs(np.diff(s) - d).max() < 0.02 and mid[:, 2].min() < -1.5
        p = np.array([place_at(mid, s, m) for m in np.arange(1.0, s[-1] - 1.0, 0.2)])
        t = np.diff(p, axis=0)
        t /= np.linalg.norm(t, axis=1)[:, None]
        turn = np.degrees(np.arccos(np.clip((t[1:] * t[:-1]).sum(axis=1), -1.0, 1.0)))
        assert turn.max() < np.degrees(0.2 / (0.9 * it.mbr)) + 1.0


def test_saved_and_opened_again_it_is_the_same(film):
    scene = opened(film)
    was = {}
    for f in (1, 200, scene.frame_end):
        scene.frame_set(f)
        bpy.context.view_layer.update()
        check_drawn(scene)
        was[f] = [drawn(scene, it)[0] for it in cables(scene)]
    assert PG.rebuild_all(scene) == []                      # … and worked out again from the places it kept
    for f, lines in was.items():
        scene.frame_set(f)
        bpy.context.view_layer.update()
        for it, line in zip(cables(scene), lines):
            now = drawn(scene, it)[0]
            assert now.shape == line.shape and np.abs(now - line).max() < 1e-4


def test_a_setting_changed_after_build_needs_no_second_pass(film):
    scene = opened(film)
    lay = PG.lays(scene)[0]
    lay.depth_from, lay.depth = "TYPED", 0.5
    scene.frame_set(scene.frame_end)
    assert not lay.problem and EX.test_check(scene, [scene.frame_end])["deep"] == pytest.approx(0.5, abs=0.06)
    animation.clear_keys(scene)
    assert PG.PLACES not in lay and all(it.moving for it in cables(scene))
    check_drawn(scene)


def test_the_3d_page_shows_them_running(film, tmp_path):
    from fresing_render.blender import web3d
    scene = opened(film)
    scene.frame_end = 60                                    # (the export's time goes with the pictures)
    out = str(tmp_path / "a.glb")
    web3d.export(scene, out, size=512, animation=True, page=False, light="LIVE")
    raw = open(out, "rb").read()
    g = json.loads(raw[20:20 + struct.unpack("<I", raw[12:16])[0]])
    tubes = [n["extras"]["fr_tube"] for n in g["nodes"] if "fr_tube" in n.get("extras", {})]
    assert len(tubes) == 5 and all(t["k"] > 10 and 50 < t["n"] < 400 for t in tubes)


# ---- posing and settings ------------------------------------------------------------------------------------------------

def test_the_cables_follow_the_machine_live():
    scene, root = on_floor()
    check_drawn(scene)
    was = [PG.shape_now(scene, it)[0].copy() for it in cables(scene)]
    root.location.x += 1.5
    bpy.context.view_layer.update()
    paths.refresh(scene)
    bpy.context.view_layer.update()
    for it, old in zip(cables(scene), was):
        now, _s = PG.shape_now(scene, it)
        assert now[:, 2].max() == pytest.approx(old[:, 2].max(), abs=1e-3)
        assert now[int(np.argmax(now[:, 2])), 0] - old[int(np.argmax(old[:, 2])), 0] == pytest.approx(1.5, abs=0.02)
    check_drawn(scene)


def test_width_order_and_pile():
    scene, _root = on_floor()
    lay = PG.lays(scene)[0]
    assert lay.width == pytest.approx(0.8, abs=2e-3) and lay.radius == pytest.approx(2.8, abs=0.02)
    lay.width = 0.3
    assert any("2 layers" in t or "3 layers" in t for t in PG.notes_of(lay)) and not lay.problem
    lay.width = 0.05                                        # no cable fits: they stay as they were drawn, and it says so
    assert lay.problem and all(paths.status(scene, it)[1] == "ERROR" for it in cables(scene))
    lay.width = 0.8
    assert not lay.problem and not PG.notes_of(lay)
    lay.arrange = "OVER"
    low = [float(PG.shape_now(scene, it)[0][-3, 2]) for it in cables(scene)]
    assert len({round(z, 2) for z in low}) == 5 and [r.cable for r in lay.order][0]
    lay.arrange = "BESIDE"
    assert PG.move_in_order(scene, lay, 0, up=False) and lay.own_order and lay.order[0].cable == "Cable 2"
    y = {it.name: float(PG.shape_now(scene, it)[0][-3, 1]) for it in cables(scene)}
    assert y["Cable 2"] > y["Cable 1"] > y["Cable 3"]
    lay.own_order = False
    assert [r.cable for r in lay.order] == [f"Cable {k}" for k in range(1, 6)]
    cables(scene)[2].diameter = 0.09
    assert PG.shape_now(scene, cables(scene)[2])[0][:, 2].max() == pytest.approx(4.7 + 0.045, abs=0.004)


def test_depth_is_the_guides_foot_or_typed():
    scene, _root = on_floor()
    lay = PG.lays(scene)[0]
    it = cables(scene)[0]
    assert PG.shape_now(scene, it)[0][-1, 2] == pytest.approx(0.05, abs=0.01)     # the foot stands over the ground: they lie on it
    lay.depth_from, lay.depth = "TYPED", 1.0
    assert PG.shape_now(scene, it)[0][-1, 2] == pytest.approx(-0.95, abs=0.01)
    lay.behind = 5.0
    short = it.length
    lay.behind = 30.0
    assert it.length > short + 20.0


def test_what_rides_along_is_no_ground():
    """The machine drives on the ground its cables lie on, never over them; they lie on the ground, never on the machine."""
    scene, root = on_floor()
    g = GD.Ground(scene, GD.members(scene, [root]))
    names = {ob.name for ob, _i in g.objs}
    assert not names & {it.part.name for it in cables(scene)}
    for it in cables(scene):
        assert PG.shape_now(scene, it)[0][0, 2] == pytest.approx(0.5 * it.diameter, abs=1e-3)


def test_a_click_on_the_rim_finds_its_groove():
    scene, _root = fresh()
    x, z, seat = EX.WHEEL
    for y, thick, _kind in EX.LANES[:3]:
        w = EX.wheel(scene, y)
        for r, dy in ((seat, 0.0), (seat + 0.55 * thick, 0.12), (seat - 0.05, 0.13), (seat - 0.05, -0.13), (1.0, 0.045)):
            got = PG.wheel_at(scene, w, (x, y + dy, z + r), thick)
            assert got["radius"] - 0.5 * thick == pytest.approx(seat, abs=1e-3) and got["centre"][1] == pytest.approx(y, abs=0.01)


# ---- changes to the project ---------------------------------------------------------------------------------------------

def test_refusals_say_why_and_leave_nothing():
    scene, _root = fresh()
    s = scene.fresing
    joints_were = len(s.joints)
    guide, w = EX.named(scene, "CABLE GUIDE"), EX.wheel(scene, 1.04)
    top = (EX.WHEEL[0], 1.04, EX.WHEEL[1] + EX.WHEEL[2])
    with pytest.raises(paths.PathError):                    # not a wheel
        PG.add(scene, [(EX.named(scene, "CABIN"), (5.0, 2.3, 3.0))], guide, EX.TOP, EX.FOOT, 0.1)
    with pytest.raises(paths.PathError, match="not round where you clicked"):     # the chassis with its stub axles
        PG.add(scene, [(EX.named(scene, "CHASSIS"), (0.0, 1.5, 1.32))], guide, EX.TOP, EX.FOOT, 0.1)
    with pytest.raises(paths.PathError, match="too near each other|cannot be read"):         # its foot over its top
        PG.add(scene, [(w, top)], guide, EX.FOOT, EX.TOP, 0.1)
    with pytest.raises(paths.PathError, match="too near each other|cannot be read"):       # twice the same place
        PG.add(scene, [(w, top)], guide, EX.TOP, EX.TOP, 0.1)
    with pytest.raises(paths.PathError, match="'CABLE WHEEL' to the guide|too near each other"):    # a cabin is no guide
        PG.add(scene, [(w, top)], EX.named(scene, "CABIN"), (5.0, 2.86, 3.0), (5.0, 2.86, 2.9), 0.1)
    with pytest.raises(paths.PathError, match="wide"):      # thicker than the guide
        PG.add(scene, [(w, top)], guide, EX.TOP, EX.FOOT, 0.9)
    assert not len(s.cables) and not len(PG.lays(scene)) and len(s.joints) == joints_were
    it, _n = PG.add(scene, [(w, top)], guide, EX.TOP, EX.FOOT, 0.1)
    lay = PG.lays(scene)[0]
    with pytest.raises(paths.PathError, match="already"):
        PG.add_next(scene, lay, [(w, top)], 0.1)
    assert len(s.cables) == 1 and len(lay.order) == 1
    for call in (lambda: paths.set_end(scene, it, "A", w), lambda: paths.let_go(scene, it, "a"),
                 lambda: paths_sea.add_sea_end(scene, it), lambda: paths.remove_contact(scene, it, 0),
                 lambda: paths.read_cad(scene, it, it.part)):
        with pytest.raises(paths.PathError):
            call()
    with pytest.raises(paths_riders.RiderError):
        paths_riders.add(scene, it, [w])


def test_one_out_of_the_middle_the_others_close_up_and_the_last_takes_all():
    scene, _root = on_floor()
    s = scene.fresing
    y = float(PG.shape_now(scene, cables(scene)[4])[0][-1, 1])
    paths.remove(scene, 2)
    lay = PG.lays(scene)[0]
    assert [r.cable for r in lay.order] == ["Cable 1", "Cable 2", "Cable 4", "Cable 5"]
    assert abs(float(PG.shape_now(scene, cables(scene)[3])[0][-1, 1]) - y) > 0.02
    s.cables[0].enabled = False
    assert [it.name for it in PG._usable(scene, lay)] == ["Cable 2", "Cable 4", "Cable 5"]
    s.cables[0].enabled = True
    while len(s.cables):
        paths.remove(scene, 0)
    assert not len(PG.lays(scene)) and not len(s.joints)
    assert not [o for o in bpy.data.objects if "FR cable shapes" in o.name and o.users]


def test_what_these_cables_cannot_do_is_refused():
    scene, _root = fresh()
    item = EX.add_cables(scene)[0]
    assert not bpy.ops.fresing.cable_motor_step.poll()      # (the machine's way makes them run)
    with pytest.raises(paths.PathError, match="from the start"):
        paths.set_reaches_later(scene, item, 0, True)
    with pytest.raises(paths.PathError, match="lies still already"):
        paths.let_go(scene, item, "A")


def test_names_go_along():
    scene, root = on_floor()
    d = drive.add(scene, root, EX.WAY)
    lay = PG.lays(scene)[0]
    lay.mover = d.name
    d.name = "Site drive"
    cables(scene)[1].name = "North"
    assert lay.mover == "Site drive" and [r.cable for r in lay.order][1] == "North" and PG.mover(scene, lay) == root
    lay.mover = "Nobody"
    assert "Nobody" in paths.status(scene, cables(scene)[0])[0]
    lay.mover = ""
    assert paths.status(scene, cables(scene)[0])[1] == "OK"


def test_wheels_come_and_go():
    scene, _root = fresh()
    w = EX.wheel(scene, 1.04)
    top = (EX.WHEEL[0], 1.04, EX.WHEEL[1] + EX.WHEEL[2])
    PG.add(scene, [(w, top)], EX.named(scene, "CABLE GUIDE"), EX.TOP, EX.FOOT, 0.1)
    it = scene.fresing.cables[0]
    high = float(PG.shape_now(scene, it)[0][:, 2].max())
    side = it.contacts[0].side
    try:
        paths.flip_contact(scene, it, 0)                    # under the wheel, where there is a way …
        assert it.contacts[0].side == -side and float(PG.shape_now(scene, it)[0][:, 2].max()) < high - 1.0
        paths.flip_contact(scene, it, 0)
    except paths.PathError:                                 # … else refused, and it lies as it lay
        pass
    assert it.contacts[0].side == side and float(PG.shape_now(scene, it)[0][:, 2].max()) == pytest.approx(high, abs=1e-6)
    assert paths.status(scene, it)[1] == "OK" and len(it.contacts) == 1
    check_drawn(scene)


def test_a_new_revision_with_bigger_wheels_and_a_longer_guide(tmp_path):
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))
    import make_test_ground_cables as M
    new = str(tmp_path / EX.MODEL)
    M.write(new, True)
    scene, root = on_floor()
    lay = PG.lays(scene)[0]
    entry = tuple(lay.entry)
    assert bpy.ops.fresing.import_step(filepath=new, quality="draft", update_root=root.name) == {"FINISHED"}
    lay = PG.lays(scene)[0]
    its = cables(scene)
    assert len(its) == 5 and all(paths.status(scene, it)[1] == "OK" for it in its), [paths.status(scene, it) for it in its]
    for it, (_y, thick, _k) in zip(its, EX.LANES):
        assert it.contacts[0].surface == pytest.approx(2.1, abs=2e-3)
        assert PG.shape_now(scene, it)[0][:, 2].max() == pytest.approx(EX.WHEEL[1] + 2.1 + 0.5 * thick, abs=0.004)
    assert lay.entry[2] == pytest.approx(entry[2] + 0.06, abs=0.02)
    check_drawn(scene)


def test_a_copied_machine_says_its_cables_stay():
    from fresing_render.blender import copy as CP
    scene, root = on_floor()
    got = CP.paste(scene, [root])
    assert sum("Cable" in t and "not copied" in t for t in got["left"]) == 5 and len(scene.fresing.cables) == 5
    check_drawn(scene)


def test_undo_brings_a_cable_back():
    scene, _root = on_floor()
    bpy.ops.ed.undo_push(message="Five")
    paths.remove(scene, 0)
    bpy.ops.ed.undo_push(message="Four")
    if not bpy.ops.ed.undo.poll():
        pytest.skip("no undo in this Blender")
    bpy.ops.ed.undo()
    scene = bpy.context.scene
    assert len(cables(scene)) == 5 and len(PG.lays(scene)[0].order) == 5
    bpy.context.view_layer.update()
    check_drawn(scene)


def test_the_words_of_the_panel():
    scene, _root = on_floor()
    from fresing_render.blender import ui_paths
    it = cables(scene)[0]
    assert ui_paths.end_text(it, "A") == ("Start: lies on the ground before the machine", False)
    assert ui_paths.end_text(it, "B") == ("End: goes into the ground", False)
    assert ui_paths.short_status(scene, it) == ("", False) and ui_paths.pass_word(scene, it, 0) == "over"
    assert "(5 cables in it)" in OPS.said(scene, it)
    it.mbr = 3.0
    PG.rebuild(scene, PG.lays(scene)[0])
    assert ui_paths.short_status(scene, cables(scene)[0]) == ("tight bend", True) or paths.status(scene, cables(scene)[0])[1] == "WARN"


# ---- what the independent tester of task 0870b found

def _over_their_wheels(scene, tol=0.03):
    """Every cable passes the top of its first wheel where that stands now."""
    for it in scene.fresing.cables:
        c = paths._wheels(it)[0]
        m = np.array(paths._world(c.carrier))
        top = m[:3, :3] @ np.array(c.centre) + m[:3, 3] + (0.0, 0.0, paths.radius_of(it, c))
        assert _near(PG.shape_now(scene, it)[0], top) < tol, it.name


def _near(pts, p):
    a, e = pts[:-1], np.diff(pts, axis=0)
    w = np.clip(((p - a) * e).sum(axis=1) / np.maximum((e * e).sum(axis=1), 1e-12), 0.0, 1.0)
    return float(np.linalg.norm(a + w[:, None] * e - p, axis=1).min())


def _in_the_guide(scene):
    """[how far each cable lies to the left in the guide] at its foot, in the model's own numbers."""
    return [round(float(r), 3) for r in _left(scene)]


def _left(scene):
    lay = PG.lays(scene)[0]
    its = PG._usable(scene, lay)
    laid = PG._solve(scene, lay, its, PG._mats_now(scene, lay, its))
    return [c.left for c in laid.cables]


def test_no_cable_leaves_the_guide_nor_touches_the_blade_in_the_film():
    from fresing_render.blender import flex_avoid
    scene, root = fresh()
    a = EX.set_up_test(scene, root)["animation"]
    assert animation.bake(scene, a)["warnings"] == []
    for f in (1, 60, 110, 160, 260, 340, 420, 500):
        scene.frame_set(f)
        for name in ("CABLE GUIDE", "SHARE"):
            ob = EX.named(scene, name)
            body, inv = flex_avoid.body_of(ob), np.linalg.inv(flex_avoid._rigid(np.array(ob.matrix_world)))
            for it in scene.fresing.cables:
                p = PG.shape_now(scene, it)[0] @ inv[:3, :3].T + inv[:3, 3]
                assert float(body.distance(p)[0].min()) > 0.5 * it.diameter - 0.012, (f, name, it.name)


def test_a_cable_added_while_the_film_is_shown_lies_on_its_wheel():
    scene, root = fresh()
    a = EX.set_up_test(scene, root, ground=False)["animation"]
    paths.remove(scene, 4)
    animation.bake(scene, a)
    scene.frame_set(250)
    y = EX.LANES[4][0]
    x, z, r = EX.WHEEL
    hit = tuple(root.matrix_world @ Vector((x, y, z + r)))
    assert hit[0] > 10.0
    PG.add_next(scene, PG.lays(scene)[0], [(EX.wheel(scene, y), hit)], 0.1)
    assert not paths._baked(scene)
    _over_their_wheels(scene)
    assert animation.bake(scene, a)["warnings"] == []
    scene.frame_set(400)
    _over_their_wheels(scene)


@pytest.mark.parametrize("how", ["slide", "y_up", "mirror"])
def test_whatever_moves_the_machine_the_cables_lie_the_same(how):
    from mathutils import Matrix
    scene, root = fresh()
    top = [o for o in scene.objects if o.parent == root]
    if how == "slide":
        joints.create(scene, "SLIDE", top, Vector((0.0, 0.0, 1.0)), Vector((1.0, 0.0, 0.0)), name="Travel")
    else:                                                   # the root lies on its side or is mirrored, its parts stand
        was = {o.name: o.matrix_world.copy() for o in top}
        root.matrix_world = Matrix.Rotation(np.pi / 2.0, 4, "X") if how == "y_up" else Matrix.Diagonal((1.0, -1.0, 1.0, 1.0))
        bpy.context.view_layer.update()
        for o in top:
            o.matrix_world = was[o.name]
    bpy.context.view_layer.update()
    guide = EX.named(scene, "CABLE GUIDE")
    x, z, r = EX.WHEEL
    names = ("CABLE WHEEL", "CABLE QUADRANT 120", "CABLE QUADRANT 60")
    for k, (y, thick, kind) in enumerate(EX.LANES):
        w = min((o for o in scene.objects if o.get(build.PROP_NAME) in names), key=lambda o: abs(o.matrix_world.translation.y - y))
        pick = [(w, (x, y, z + r))]
        if k:
            PG.add_next(scene, PG.lays(scene)[0], pick, thick, kind)
        else:
            PG.add(scene, pick, guide, EX.TOP, EX.FOOT, thick, kind)
    assert _in_the_guide(scene) == [0.22, 0.1, 0.0, -0.1, -0.22]
    assert all(paths.status(scene, it)[1] == "OK" for it in scene.fresing.cables) and PG.notes_of(PG.lays(scene)[0]) == []


def test_another_mover_after_build_takes_the_film_off():
    scene, root = fresh()
    a = EX.set_up_test(scene, root, ground=False)["animation"]
    animation.bake(scene, a)
    scene.frame_set(250)
    PG.lays(scene)[0].mover = EX.GUIDE
    assert not paths._baked(scene) and "Build & play again" in scene.fresing.last_message
    _over_their_wheels(scene)


def test_a_guide_and_a_groove_are_used_once():
    scene, _root = fresh()
    EX.add_cables(scene)
    x, z, r = EX.WHEEL
    n = len(scene.objects)
    with pytest.raises(paths.PathError, match="press Next cable"):
        PG.add(scene, [(EX.wheel(scene, 1.04), (x, 1.04, z + r))], EX.named(scene, "CABLE GUIDE"), EX.TOP, EX.FOOT, 0.1)
    with pytest.raises(paths.PathError, match="groove already"):
        PG.add_next(scene, PG.lays(scene)[0], [(EX.wheel(scene, 0.52), (x, 0.52, z + r))], 0.1)
    assert len(PG.lays(scene)) == 1 and len(scene.fresing.cables) == 5 and len(scene.objects) == n


def test_the_ground_changed_after_build_is_said():
    from fresing_render.blender import maker_terrain
    scene, root = fresh()
    a = EX.set_up_test(scene, root)["animation"]
    animation.bake(scene, a)
    t = maker_terrain.current(scene)
    win = t.whole()
    t.base[win] = t.base[win] + 0.3
    t._changed(win)
    maker_terrain.update(scene)
    assert "press Build & play again" in paths.status(scene, scene.fresing.cables[0])[0]
    animation.bake(scene, a)
    assert paths.status(scene, scene.fresing.cables[0])[1] == "OK"


def test_a_setting_after_build_is_not_taken_for_the_users_own_keys():
    scene, root = fresh()
    a = EX.set_up_test(scene, root, ground=False)["animation"]
    animation.bake(scene, a)
    lay = PG.lays(scene)[0]
    lay.arrange = "OVER"
    assert not animation.edited_keys(scene)
    animation.clear_keys(scene)
    lay.arrange = "BESIDE"
    assert not [w for w in animation.bake(scene, a)["warnings"] if "your own change" in w]


def test_a_wheel_that_is_gone_is_said():
    scene, _root = fresh()
    EX.add_cables(scene)
    bpy.data.objects.remove(EX.wheel(scene, 0.52))
    said = [paths.status(scene, it)[0] for it in scene.fresing.cables]
    assert "its wheel 'CABLE QUADRANT 120' is gone" in said[1] and sum("gone" in s for s in said) == 1


def test_wheels_clicked_from_the_back_to_the_front():
    from mathutils import Matrix
    scene, _root = fresh()
    w = EX.wheel(scene, 1.04)
    front = w.copy()
    w.users_collection[0].objects.link(front)
    front.matrix_world = Matrix.Translation((5.5, 0.0, -0.6)) @ w.matrix_world
    bpy.context.view_layer.update()
    for key in (build.PROP_CAD_BASIS, build.PROP_REST_BASIS):
        build.set_mat(front, key, front.matrix_basis)
    x, z, r = EX.WHEEL
    guide = EX.named(scene, "CABLE GUIDE")
    item, _n = PG.add(scene, [(w, (x, 1.04, z + r)), (front, (x + 5.5, 1.04, z + r - 0.6))], guide, EX.TOP, EX.FOOT, 0.1)
    assert [c.part for c in paths._wheels(item)] == [front, w] and [c.side for c in paths._wheels(item)] == [-1, -1]
    assert item.length < 80.0


# ---- with the live ground (task 0861b)

def test_dug_soil_is_no_ground_to_lie_on(monkeypatch):
    """What the live ground draws is left out, and a bed of soil says how high the ground was before anything dug in it."""
    import types
    scene, _root = fresh()
    EX.add_cables(scene)
    lay = PG.lays(scene)[0]
    at = np.array([[-20.0, 0.0, 6.0]])

    def z():
        PG._STATE["ground"].clear()
        return float(PG.ground_of(scene, lay, PG._usable(scene, lay), at)(np.array([-20.0]), np.array([0.0]))[0])
    was = z()
    bpy.ops.mesh.primitive_cube_add(size=4.0, location=(-20.0, 0.0, 0.0))
    assert abs(z() - 2.0) < 1e-3                            # any other thing on the ground counts …
    bpy.context.object[PG.SOIL] = "tile"
    assert abs(z() - was) < 1e-6                            # … a heap of dug soil does not
    soil = types.SimpleNamespace(wanted=lambda s: True, ground_kind=lambda s: "BED", settings=lambda s: types.SimpleNamespace(level=0.4))
    monkeypatch.setattr(sys.modules["fresing_render.blender"], "soil", soil, raising=False)
    assert abs(z() - 0.4) < 1e-6
    soil.ground_kind = lambda s: "TERRAIN"
    assert abs(z() - was) < 1e-6


def test_the_clash_check_finds_a_cable_through_a_part():
    from fresing_render.blender import clash
    scene, root = fresh()
    a = EX.set_up_test(scene, root, ground=False)["animation"]
    box = EX.named(scene, "POWER UNIT")
    lo, hi = (np.array(box.bound_box).min(axis=0), np.array(box.bound_box).max(axis=0))
    mid = box.matrix_world @ Vector(tuple(0.5 * (lo + hi)))
    pts = PG.shape_now(scene, scene.fresing.cables[2])[0]
    top = pts[int(np.argmax(pts[:, 2]))]
    on = pts[int(np.argmin(np.abs(pts[:, 0] - (top[0] - 2.5)) + 100.0 * (pts[:, 2] < 1.0)))]      # between the wheel and the guide
    box.matrix_world.translation += Vector(tuple(on)) - mid
    bpy.context.view_layer.update()
    for key in (build.PROP_CAD_BASIS, build.PROP_REST_BASIS):
        build.set_mat(box, key, box.matrix_basis)
    animation.bake(scene, a)
    said = [(r.a, r.b, str(r)) for r in clash.check(scene, store=False).rows]
    assert any("Cable 3" in " ".join(x) and "POWER UNIT" in " ".join(x) for x in said), said


def test_cable_depth_between_points_at_a_corner():
    """Both ends are outside the box. The closest point is off-centre, just either side of the 1 mm limit."""
    from fresing_render.blender import flex_avoid

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add(size=0.05)
    cube = flex_avoid.body_of(bpy.context.object)

    def distance(line):
        return PG._line_distance(cube, np.array(line), grow=0.042, clash_at=0.029, near_at=0.040)

    along = np.array([1., -1., 0.])
    for gap in (0.02899, 0.02901):
        at = np.array([1., 1., 0.]) * (0.025 + gap / math.sqrt(2))
        d = distance([at - 0.1 * along, at + 0.22 * along])
        assert (d < 0.029) == (gap < 0.029)
        assert d == pytest.approx(gap, abs=0.00005)
    # A crossing keeps its depth inside the part, including when a point is repeated.
    assert distance([(-0.2, 0, 0), (-0.2, 0, 0), (0.1, 0, 0)]) == pytest.approx(-0.025, abs=0.00005)


def test_one_list_in_wheel_order_and_one_guide():
    scene, root = fresh()
    def click(ob, p):
        return [ob.name, list(root.matrix_world @ Vector(p))]
    wheels = [click(EX.wheel(scene, y), (EX.WHEEL[0], y, sum(EX.WHEEL[1:]))) for y, _, _ in EX.LANES]
    guide = [click(EX.named(scene, "CABLE GUIDE"), p) for p in (EX.TOP, EX.FOOT)]
    rows = "100 Power; 120 LAND; 60 Data; 120 Power; 100 Power"
    def make(picks, text):
        return bpy.ops.fresing.ground_bundle(picks=json.dumps(picks + guide), sizes=text)
    assert make(wheels, "100 Power; 120 Data") == {"CANCELLED"}
    assert make(wheels, rows.replace("60 Data", "-60 Data")) == {"CANCELLED"}
    assert make(wheels[:-1] + [wheels[0]], rows) == {"CANCELLED"}
    assert not cables(scene) and not PG.lays(scene) and not scene.fresing.joints
    assert make(wheels, rows) == {"FINISHED"}
    assert len(cables(scene)) == 5 and len(PG.lays(scene)) == 1
    for it, (y, diameter, kind) in zip(cables(scene), EX.LANES):
        assert it.cable_kind == kind and it.diameter == pytest.approx(diameter)
        assert paths._wheels(it)[0].part == EX.wheel(scene, y)
    check_drawn(scene)


def test_one_list_opens_with_a_row_per_wheel_and_the_guides_button():
    from types import SimpleNamespace
    from fresing_render.blender.ops_paths_ground import FRESING_OT_ground_bundle

    def dialog(op, **options):
        assert options.get("confirm_text") == "Lay the cables"
        assert op.sizes == "; ".join(["100 Power"] * 5)
        return {"RUNNING_MODAL"}

    op = SimpleNamespace(picks=json.dumps([["wheel", [0, 0, 0]]] * 5 + [["guide", [0, 0, 0]]] * 2))
    context = SimpleNamespace(scene=SimpleNamespace(fresing=SimpleNamespace(ground_thickness=0.1, ground_kind="LAND")),
                              window_manager=SimpleNamespace(invoke_props_dialog=dialog))
    assert FRESING_OT_ground_bundle.invoke(op, context, None) == {"RUNNING_MODAL"}
