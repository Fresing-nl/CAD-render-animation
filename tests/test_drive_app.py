"""Drives in Blender without a window (task 0846c): a thing on its path, the Drive step's length and keys, Stop, the ground,
two drives at once, model update, copy, Save As, undo, the line's dots. The mouse in a window: tools/ui_test_drive.py; the sums:
tests/test_drive_edit.py, tests/test_drive_core.py."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, drive as DR, drive_dots as DD, drive_view as V, lock,  # noqa: E402
                                    surroundings, workspaces)
from fresing_render.core import drive as D, drive_models  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh(step=""):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    if step:
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step + ".step"), quality="draft") == {"FINISHED"}
        scene = bpy.context.scene
        workspaces.switch(scene, "All functions")
        return scene, build.model_roots(scene)[0]
    return scene, None


def ground(name, x0, y0, x1, y1, z0=0.0, slope=0.0, up=0.0):
    """A flat floor, or one that rises ``slope`` per metre along x from ``up`` on."""
    me = bpy.data.meshes.new(name)
    xs = sorted({x0, min(max(up, x0), x1), x1})
    v = [(x, y, z0 + slope * max(x - up, 0.0)) for x in xs for y in (y0, y1)]
    me.from_pydata(v, [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(xs) - 1)])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def trolley(scene, x=0.0, y=0.0):
    ob = surroundings.add_prop(scene, "TOOL_TROLLEY")
    ob.location.x, ob.location.y = x, y
    bpy.context.view_layer.update()
    return ob


def built(scene, item):
    a, b = DR.add_step(scene, item)
    got = animation.bake(scene, a)
    return a, b, got


def foot(scene, item, frame):
    """The middle of its feet and its heading at a frame, read from Blender."""
    scene.frame_set(frame)
    ob = item.thing.evaluated_get(bpy.context.evaluated_depsgraph_get())
    G = np.array(ob.matrix_world) @ np.linalg.inv(DR.standing(item, np.array(ob.matrix_world)))
    return G


S_CURVE = [(0, 0), (4, 0), (8, 3), (12, 3)]


def test_a_prop_drives_its_path_and_stands_where_it_stood_after_stop():
    scene, _ = fresh()
    ob = trolley(scene)
    was = ob.matrix_world.copy()
    x, y, *_r = DR.home_place(scene, DR.add(scene, ob, S_CURVE), ob)
    item = DR.active(scene)
    assert abs(x) < 0.5 and abs(y) < 0.5
    a, b, got = built(scene, item)
    tr = DR.track_of(scene, item, animation.fps_of(a))
    assert b.duration == pytest.approx(tr.seconds, abs=0.05) and got["warnings"] == []
    f0 = animation.frame_of(a, b.start)
    for i in (0, len(tr) // 3, len(tr) - 1):
        G = foot(scene, item, f0 + i)
        assert np.allclose(G[:2, 3], (tr.x[i], tr.y[i]), atol=1e-3) and abs(G[2, 3] - 0.0) < 0.02
        assert math.cos(math.atan2(G[1, 0], G[0, 0]) - tr.heading[i]) > 0.99999
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    assert np.allclose(np.array(ob.matrix_world), np.array(was), atol=1e-6) and item.home == ""


def test_a_machine_climbs_a_ramp_and_leans_with_it():
    scene, root = fresh("test_crane_a")
    ground("ramp", -60, -60, 90, 60, slope=0.1, up=20.0)
    item = DR.add(scene, root, [(0, 0), (45, 0)], 0.0)
    a, b, got = built(scene, item)
    end = animation.frame_of(a, b.start) + len(DR.track_of(scene, item, animation.fps_of(a))) - 1
    G = foot(scene, item, end)
    assert G[2, 3] == pytest.approx(2.5, abs=0.05)
    assert math.degrees(math.asin(G[2, 0])) == pytest.approx(math.degrees(math.atan(0.1)), abs=0.3)
    item.ride = "UPRIGHT"
    animation.bake(scene, a)
    G = foot(scene, item, end)
    assert abs(G[2, 0]) < 1e-4 and G[2, 3] > 2.5


def test_it_goes_round_corners_and_a_table_is_not_climbed():
    scene, _ = fresh()
    ob = trolley(scene)
    ground("floor", -20, -20, 40, 20)
    ground("table", 5, -1, 6, 1, z0=0.75)
    ground("plank", 9, -1, 10, 1, z0=0.1)
    item = DR.add(scene, ob, [(0, 0), (14, 0)], 0.0)
    tr = DR.track_of(scene, item)
    G, said = DR.places(item, tr, DR.surface_of(scene, item))
    assert G[:, 2, 3].max() == pytest.approx(0.1, abs=0.02) and G[-1, 2, 3] == pytest.approx(0.0, abs=1e-3)
    assert np.abs(np.diff(G[:, 2, 3])).max() < 0.03          # over the plank's edge, not in one frame


def test_two_drives_of_one_thing_at_the_same_time_are_said():
    scene, _ = fresh()
    ob = trolley(scene)
    one = DR.add(scene, ob, [(0, 0), (6, 0)]).name
    DR.add(scene, ob, [(0, 5), (6, 5)])
    a, b1 = DR.add_step(scene, DR.get(scene, one))
    a, b2 = DR.add_step(scene, DR.active(scene))
    said = " ".join(animation.bake(scene, a)["warnings"])
    assert "jumps there" in said and "same time" not in said
    b2.start_rule = "AT"
    b2.start = a.blocks[0].start + 1.0
    said = " ".join(animation.bake(scene, a)["warnings"])
    assert "both drive" in said and "takes over" in said and one in said
    assert np.allclose(foot(scene, DR.active(scene), animation.frame_of(a, a.blocks[1].start))[:2, 3], (0, 5), atol=1e-3)
    animation.clear_keys(scene)
    assert abs(ob.location.y) < 1e-6 and not any(it.home for it in DR.items(scene))


def test_a_step_without_its_drive_says_so_and_the_rest_is_built():
    scene, _ = fresh()
    ob = trolley(scene)
    a, b, _got = built(scene, DR.add(scene, ob, S_CURVE))
    scene.objects  # the thing goes
    bpy.data.objects.remove(ob)
    said = " ".join(animation.bake(scene, a)["warnings"])
    assert "is gone" in said
    DR.remove(scene, DR.active(scene))
    assert "pick one" in " ".join(animation.bake(scene, a)["warnings"])


def test_renamed_saved_and_opened_again(tmp_path):
    scene, _ = fresh()
    ob = trolley(scene)
    a, b, _got = built(scene, DR.add(scene, ob, S_CURVE))
    DR.active(scene).name = "Round the corner"
    assert b.drive == "Round the corner"
    was = DR.track_of(scene, DR.active(scene)).seconds
    p = str(tmp_path / "drives é.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    bpy.ops.wm.open_mainfile(filepath=p)
    scene = bpy.context.scene
    item = DR.active(scene)
    assert DR.track_of(scene, item).seconds == was and item.home
    animation.clear_keys(scene)                                  # Stop in another session puts it back too
    assert abs(item.thing.location.x) < 1e-6 and not item.home


def test_a_model_update_drives_on_and_a_copy_stands_still():
    from fresing_render.blender import copy as CP
    scene, root = fresh("test_crane_a")
    item = DR.add(scene, root, S_CURVE)
    built(scene, item)
    was = DR.home_place(scene, item, root)
    data = item.data
    got = CP.paste(scene, [root])
    assert any("Drive" in t and "not copied" in t for t in got["left"]) and not animation.has_keys(scene)
    assert len(DR.items(scene)) == 1 and DR.active(scene).thing == root
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_crane_b.step"), quality="draft",
                                       update_root=root.name) == {"FINISHED"}
    item = DR.active(scene)
    new = DR.thing_of(scene, item)
    assert new is not None and new in build.model_roots(scene) and not item.home and item.data == data
    assert np.allclose(DR.home_place(scene, item, new)[:2], was[:2], atol=0.5)
    assert not [t for t in animation.bake(scene, animation.active(scene))["warnings"] if "gone" in t]


def test_its_row_and_step_show_the_machine_and_find_in_finds_them():
    from fresing_render.blender import find_in, part_rows, part_show
    scene, root = fresh("test_crane_a")
    item = DR.add(scene, root, S_CURVE)
    a, b = DR.add_step(scene, item)
    n = len(part_show.meshes([root]))
    assert n > 10
    assert len(part_rows.parts_of(scene, "drives", item, 0)["main"]) == n
    step = next(r.key for r in part_rows.ROWS if r.coll == "blocks")
    assert len(part_rows.parts_of(scene, step, b, 0)["main"]) == n
    part = part_show.meshes([root])[3]
    got = {k for p in find_in.places(scene, part) for k, _i in p.path}
    assert "drives" in got and step in got, got


def test_the_load_swings_when_its_crane_drives_and_brakes():
    """Task 0803a's swing reads the drive's keys: a crane that starts and stops moves the load on its hook."""
    from swing_scenes import mobile
    from fresing_render.blender import joints, swing
    scene, _ = fresh()
    c, _ld, a, hoist = mobile(scene, "LIVELY")
    while len(a.blocks) > 1:                      # lifted off the ground, then she drives
        a.blocks.remove(len(a.blocks) - 1)
    root = joints.find(scene, hoist).motion
    while root.parent is not None:
        root = root.parent
    x, y, _z = root.matrix_world.translation
    item = DR.add(scene, root, [(x, y), (x + 12, y)])
    b = DR.add_step(scene, item)[1]
    got = animation.bake(scene, a)
    assert b.enabled and got["frames"] > 30
    assert math.degrees(swing.LAST[0]["angle"].max()) > 0.5, got


def test_the_3d_page_takes_the_drive_along(tmp_path):
    import json
    import struct
    from fresing_render.blender import web3d
    scene, root = fresh("test_crane_a")
    item = DR.add(scene, root, S_CURVE)
    built(scene, item)
    out = str(tmp_path / "a.glb")
    web3d.export(scene, out, size=512, animation=True, page=False, light="LIVE")
    with open(out, "rb") as fh:
        raw = fh.read()
    n = struct.unpack("<I", raw[12:16])[0]
    g, data = json.loads(raw[20:20 + n]), raw[28 + n:]
    longest = 0.0
    for an in g["animations"]:
        for ch in an["channels"]:
            if ch["target"]["path"] == "translation":
                acc = g["accessors"][an["samplers"][ch["sampler"]]["output"]]
                bv = g["bufferViews"][acc["bufferView"]]
                at = bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
                v = np.frombuffer(data, "<f4", acc["count"] * 3, at).reshape(-1, 3)
                longest = max(longest, float(np.linalg.norm(v[-1] - v[0])))
    assert longest == pytest.approx(math.hypot(12, 3), abs=1.5)


def test_the_front_and_the_thing_change():
    scene, _ = fresh()
    ob = trolley(scene)
    item = DR.add(scene, ob, S_CURVE)
    size = DR.measured(item)["size"][:2]
    assert size[0] >= size[1] - 1e-3
    DR.turn_front(scene, item)
    assert np.allclose(DR.measured(item)["size"][:2], size[::-1], atol=1e-4)
    a, b, _got = built(scene, item)
    G = foot(scene, item, animation.frame_of(a, b.start))
    assert math.atan2(G[1, 0], G[0, 0]) == pytest.approx(DR.track_of(scene, item).heading[0], abs=1e-4)   # its new front
    crate = surroundings.add_prop(scene, "PALLET")
    crate.location.y = 4.0
    bpy.context.view_layer.update()
    DR.take(scene, item, crate)
    assert item.thing == crate and not item.home and abs(ob.location.x) < 1e-6


# ------------------------------------------------------------------------------------------------- the dots

class Glider(drive_models.Glide):
    pass


def line(scene):
    return DD.line_of(scene, DR.active(scene), True)


def dot(ln, *want):
    return next(d for d in ln.dots if d.id == want)


@pytest.mark.parametrize("key,kind,mode", [
    (("section", 1), "speed", "line"),
    (("speed", 0, 0), "speed", "line"),
    (("heading", 0, 0), "heading", "line"),
    (("turn", 1, 0), "heading", "point"),
    (("stand", 1, 0), "stop", "point"),
    (("goal", 1), "stop", "point"),
    (("node", "fork"), "heading", "line"),
])
def test_drag_uses_the_dots_kind_except_for_ship_manoeuvres(monkeypatch, key, kind, mode):
    from types import SimpleNamespace
    line = V.Line("path", np.zeros((2, 3)))
    dot = V.Dot(key, kind, (0., 0., 0.), 0.)
    src = SimpleNamespace(work=lambda ctx, ln: SimpleNamespace(line=ln))
    monkeypatch.setattr(V, "look", lambda ctx, event: (src, line, dot, dot.row))
    monkeypatch.setattr(V, "view", lambda ctx: (None, None, None))
    op = SimpleNamespace(_start=lambda ctx, hold: hold.mode)
    event = SimpleNamespace(mouse_x=0, mouse_y=0)
    assert V.FRESING_OT_path_grab.invoke(op, bpy.context, event) == mode


def test_dots_are_moved_added_slid_and_taken_away():
    scene, _ = fresh()
    item = DR.add(scene, trolley(scene), S_CURVE)
    ln = line(scene)
    assert [d.id for d in ln.dots] == [("point", 0, j) for j in range(4)] and ln.track is not None
    w = DD.SOURCE.work(bpy.context, ln)
    got = w.move(dot(ln, "point", 0, 1), (4.0, 1.0, 0.0))
    assert got.at[:2] == pytest.approx((4.0, 1.0), abs=1e-6)
    got = w.add(V.nearest(w.line.way[:, :2], (6.0, 2.0))[0])
    assert got.id == ("point", 0, 2) and len(w.drive.pieces[0].points) == 5
    w.delete(got)
    assert len(w.drive.pieces[0].points) == 4
    s = w.add_key("speed", float(len(w.line.way)) / 2)
    row = s.row
    s = w.slide(s, row + 5)
    assert s.row > row
    v = float(w.drive.pieces[0].speed_keys[0, 1])
    s = w.turn(s, 2, False)
    assert float(w.drive.pieces[0].speed_keys[0, 1]) > v
    assert DR.read(item) is not w.drive and len(DR.read(item).pieces[0].points) == 4   # nothing written yet
    while not w.rest(0.01):
        pass
    assert w.line.track is not None and max(w.line.track.u) == pytest.approx(float(w.drive.pieces[0].speed_keys[0, 1]), rel=0.02)
    w.keep(bpy.context)
    assert DR.read(item).pieces[0].speed_keys is not None


def test_a_stop_on_the_way_and_backwards_are_one_line():
    scene, _ = fresh()
    item = DR.add(scene, trolley(scene), S_CURVE)
    before = DR.track_of(scene, item).seconds
    ln = line(scene)
    w = DD.SOURCE.work(bpy.context, ln)
    got = w.stop(dot(ln, "point", 0, 1), 0.0)
    assert got.kind == "stop" and "2 s" in got.label
    assert sum(d.id[0] == "point" for d in w.line.dots) == 4 == DR.count(w.drive)        # the joint is one dot
    got = w.turn(got, 3, False)
    assert "5 s" in got.label
    w.keep(bpy.context)
    assert DR.track_of(scene, item).seconds > before + 5.0
    ln = line(scene)
    w = DD.SOURCE.work(bpy.context, ln)
    joint = next(d for d in ln.dots if d.kind == "stop")
    got = w.move(joint, (4.0, -1.0, 0.0))
    ends = [p.points for p in w.drive.pieces if p.kind == "drive"]
    assert np.allclose(ends[0][-1], (4, -1)) and np.allclose(ends[1][0], (4, -1))
    w.delete(got)
    assert len([p for p in w.drive.pieces if p.kind == "drive"]) == 1


def test_every_kind_of_vehicle_drives_the_same_path_and_the_panel_draws_it():
    """Task 0846b's vehicles come into the panel by themselves (``drive_models.kinds``)."""
    from unittest.mock import MagicMock
    from fresing_render.blender import panels, ui_drive
    kinds = [k for k in drive_models.kinds() if k != "vessel"]                # (a ship: test_drive_sea.py)
    assert {"glide", "car", "truck"} <= set(kinds)
    for kind in kinds:
        scene, _ = fresh()
        item = DR.add(scene, trolley(scene), [(0, 0), (20, 0), (40, 12), (70, 12)])
        DR.set_kind(scene, item, kind)
        a, b, got = built(scene, item)
        end = foot(scene, item, got["frames"])
        assert math.hypot(end[0, 3] - 70, end[1, 3] - 12) < 0.2, kind
        fake = MagicMock()
        panels.body_of(ui_drive.FRESING_PT_drive)(fake, bpy.context)
        assert DR.slides(item) == (kind in ("crane", "tracked", "spmt")), kind


def test_refusals_leave_the_line_as_it_was():
    scene, _ = fresh()
    item = DR.add(scene, trolley(scene), [(0, 0), (5, 0)])
    ln = line(scene)
    w = DD.SOURCE.work(bpy.context, ln)
    keep = w.drive
    with pytest.raises(ValueError):
        w.delete(ln.dots[0])
    with pytest.raises(ValueError):
        w.move(ln.dots[0], (5.0, 0.0, 0.0))
    assert w.drive is keep and item.data and w.line is ln
    lock.ON[0], was = True, lock.ON[0]
    try:
        assert not bpy.ops.fresing.drive_draw.poll() and not bpy.ops.fresing.drive_add_step.poll()
    finally:
        lock.ON[0] = was


def test_the_wide_bend_says_why():
    scene, _ = fresh()
    item = DR.add(scene, trolley(scene), [(0, 0), (6, 0), (6.5, 0.6), (6, 1.2), (0, 1.2)])
    item.radius = 3.0
    ln = line(scene)
    assert ln.real and "turns no tighter" in ln.notes[0][1]
    ring = DD.SOURCE.outline(bpy.context, ln, 3.0)
    assert ring.shape[1] == 3 and np.ptp(ring[:, 0]) < 2.0
    assert any("s" in t for t in DD.SOURCE.words(bpy.context, ln, None, 5.0))


def test_the_tours_own_drive():
    scene, _ = fresh("test_crane_a")
    item, a, b = DR.set_up_test(scene)
    got = animation.bake(scene, a)
    c = DR.test_check(scene, item, a, b)
    print(c, got["warnings"], DR.summary(scene, item))
    assert c["end"] < 0.05 and c["lean"] > 2.0 and c["stands"] >= 1.9 and c["step"] < 0.05 and got["warnings"] == []


def test_changing_machine_explains_the_typed_speed(capfd):
    scene, _ = fresh()
    item = DR.add(scene, trolley(scene), [(0, 0), (50, 0)])
    item.speed_shown = 18
    assert bpy.ops.fresing.drive_kind(kind="tracked", preset="Excavator") == {"FINISHED"}
    assert item.speed_shown == pytest.approx(18)
    assert max(DR.track_of(scene, item).u) <= 1.501
    words = capfd.readouterr().out
    assert "18" in words and "limit" in words


def test_deck_resurvey_sees_an_edit_inside_its_old_bounds():
    from fresing_render.blender import cable_run as R, ground_drag
    scene, _ = fresh()
    deck = ground("deck", -5, -5, 5, 5, up=0, slope=0.2)

    def key():
        bpy.context.view_layer.update()
        g = ground_drag.Ground(scene, only=[deck.name])
        assert g.objs
        return R._ground_key(g)
    was = key()
    assert key() == was
    deck.data.vertices[2].co.z += 0.25
    deck.data.update()
    assert key() != was
