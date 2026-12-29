"""Task 0851e: a wire drawn on the customer's machine (study 0830c rows 4, 5, 7, 12, 19). An invented hoist
(tests/data/test_hoist.step, tools/make_test_hoist.py): a drum, a sheave between two cheeks, a sheave in a portal, a load."""
import math
import os
import sys

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402
from fresing_render.blender import (drawn, hover, joints, lay_window, ops_drawn, paths, place, route_help,  # noqa: E402
                                    ui_paths)

DATA = os.path.join(ROOT, "tests", "data")
A, B = "SHEAVE", "SHEAVE.001"           # the deck sheave, the portal's (the drum's two parts and these are the wheels)
HEAD, FAIR = np.array([0.0, 0.0, 4.3]), np.array([3.0, 0.0, 0.55])


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def cache(tmp_path_factory):
    return tmp_path_factory.mktemp("cache")


def load(cache, name="test_hoist.step"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(cache)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, name), quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return sc


@pytest.fixture()
def hoist(cache):
    return load(cache)


def cast(sc, origin, direction):
    """A real click: (part, polygon, place, normal) along this ray (metres)."""
    bpy.context.view_layer.update()
    got = hover.cast(sc, bpy.context.evaluated_depsgraph_get(), Vector(origin), Vector(direction).normalized())
    assert got[1] >= 0, (origin, direction)
    return got


def drum(sc):
    return cast(sc, (9.0, 0.0, 2.0), (0, 0, -1))


def under(sc):
    ob, _i, loc, _n = cast(sc, (3.0, 0.0, 0.1), (0, 0, 1))
    assert ob.name == A
    return ob, np.array(loc), False


def over(sc):
    ob, _i, loc, _n = cast(sc, (0.0, 0.0, 4.65), (0, 0, -1))
    assert ob.name == B
    return ob, np.array(loc), False


def load_top(sc):
    ob, i, loc, n = cast(sc, (-0.25, 0.0, 2.0), (0, 0, -1))
    assert ob.name == "PUMP UNIT"
    return drawn.spot(ob, i, loc, n)


def post(sc):
    ob, i, loc, n = cast(sc, (0.0, 3.0, 2.5), (0, -1, 0))
    assert ob.name == "PORTAL"
    return drawn.spot(ob, i, loc, n)


def draw(sc, wheels=None, end=None, name="Hoist"):
    paths.draw_cable(sc, drawn.spot(*drum(sc)), wheels or [under(sc), over(sc)], end or load_top(sc), name=name)
    return paths.find(sc, name)


def rows(it):
    return [(c.kind, c.part.name if c.part else "", int(c.side), round(math.degrees(c.wrap)),
             round(1000 * c.radius)) for c in it.contacts]


def first_click(sc):
    ob, i, loc, n = drum(sc)
    return [(ob.name, i, tuple(loc), tuple(n))]


#: how the user looks at the portal's sheave: straight from the side, from the top (beside the beam), three-quarter
VIEWS = {"side": ((0, 1.5, 0), (0, -1, 0)), "other side": ((0, -1.5, 0), (0, 1, 0)), "top": ((0, 0, 1.0), (0, 0, -1)),
         "three-quarter": ((0.6, 0.75, 0.45), (-1.2, -1.5, -0.9))}


@pytest.mark.parametrize("view", list(VIEWS))
def test_a_click_on_a_sheave_is_that_sheave_from_every_side(hoist, view):
    """Row 7: the sheave's side said "Flat face – a click here ENDS the cable"; its hub and pin were wheels of their own."""
    sc = hoist
    off, d = VIEWS[view]
    seen = 0
    for x, z in ((0.18, 0.18), (-0.15, 0.21), (-0.2, 0.05), (0.09, 0.09), (-0.05, 0.02), (0.16, -0.12)):
        ob, i, loc, n = cast(sc, HEAD + np.array([x, 0.0, z]) + np.array(off), d)
        if ob.name not in (B, "SHEAVE PIN B"):  # (a post or the beam lies in front of it from there)
            continue
        seen += 1
        what, words, extra = ops_drawn.click_does(sc, first_click(sc), ob, i, loc, n)
        assert what == "wheel" and "ENDS" not in words, (x, z)
        wheel, hit = route_help.meant_wheel(sc, ob, extra if extra is not None else loc)
        assert wheel.name == B
        got = paths._wheel_at(sc, wheel, hit, 0.01)
        assert abs(got["radius"] - 0.247) < 0.001 and abs(got["centre"][1]) < 0.001, (x, z)     # in its groove
        side, click = hit - HEAD, np.array(loc) - HEAD
        side[1] = click[1] = 0.0
        assert side @ click > 0.99 * np.linalg.norm(side) * np.linalg.norm(click)                 # on the side clicked
    assert seen >= 3, seen


def test_the_hover_says_what_the_click_does_at_the_place_of_the_mouse(hoist):
    """Row 7: the hover judged a face by its middle – which lies on a sheave's axis."""
    sc = hoist
    dg = bpy.context.evaluated_depsgraph_get()
    op = type("Op", (), {"_clicks": first_click(sc)})()
    says = {}
    for name, x, z in (("side", 0.18, 0.18), ("middle", 0.0, 0.0), ("post", 0.05, -1.5)):
        h = hover.look(sc, dg, Vector((x, 3.0, 4.3 + z)), Vector((0, -1, 0)))
        says[name] = ops_drawn.FRESING_OT_cable_draw._hover_what(op, bpy.context, sc.objects[h.part], h)[0], h.part
    assert says == {"side": ("wheel", B), "middle": ("refused", "SHEAVE PIN B"), "post": ("end", "PORTAL")}


def test_only_a_face_of_no_round_part_ends_the_cable(hoist):
    sc = hoist
    ob, i, loc, n = cast(sc, (-0.25, 0.0, 2.0), (0, 0, -1))
    assert ops_drawn.click_does(sc, first_click(sc), ob, i, loc, n)[0] == "end"
    pin = cast(sc, (0.0, 3.0, 4.3), (0, -1, 0))
    what, words, _x = ops_drawn.click_does(sc, first_click(sc), *pin)
    assert what == "refused" and "nearer its rim" in words


def test_the_lay_line_window_takes_a_sheaves_side_as_that_sheave(hoist):
    sc = hoist
    p = lay_window.Plan()
    ob, i, loc, n = drum(sc)
    p.rows.append(lay_window.click(sc, p, ob, i, tuple(loc), tuple(n)))
    ob, i, loc, n = cast(sc, HEAD + (0.02, 3.0, 0.015), (0, -1, 0))
    assert ob.name == "SHEAVE PIN B"            # (the pin's end in the post means the sheave on it)
    assert lay_window.part_of(sc, lay_window.click(sc, p, ob, i, tuple(loc), tuple(n))).name == B


# ---------------------------------------------------------------------------------------------------------------------
# row 4: the wheel that is on the wrong side is named, not the part the cable runs into because of it
# ---------------------------------------------------------------------------------------------------------------------

def lay_route(sc, sheave_top: bool):
    """The lay line up to the second deck roller; the loading arm's guide sheave clicked on its top, or as it should."""
    from fresing_render.blender.lessons import lay
    got = [cast(sc, np.array(o) * 0.001, d) for (o, d), _n in lay.CLICKS]
    if sheave_top:
        g = got[1][0]
        c = np.mean([np.array(g.matrix_world @ Vector(k)) for k in g.bound_box], axis=0)
        got[1] = cast(sc, (c[0], c[1], 9.0), (0, 0, -1))
        assert got[1][0] == g
    return got


def test_the_wrong_side_is_named_and_can_be_turned(cache):
    """Row 4: "would run 6 mm into BASE FRAME … click the cable rollers" – they were clicked; the guide sheave two stops
    before was passed on its wrong side."""
    sc = load(cache, "test_lay_lesson.step")
    got = lay_route(sc, True)
    start, wheels = drawn.spot(*got[0]), [(g[0], np.array(g[2]), False) for g in got[1:9]]
    why, fix = paths.route_check(sc, start, wheels, None, 0.02)
    assert fix is not None and fix["name"] == "GUIDE SHEAVE" and fix["index"] == 0
    assert "passes 'GUIDE SHEAVE' on the wrong side" in why and "cable rollers" not in why
    wheels[0] = (wheels[0][0], wheels[0][1], True)
    assert paths.route_check(sc, start, wheels, None, 0.02) == ("", None)
    # the pick does it: its F key and the panel's button turn that wheel, every other click stays
    pick = type("Pick", (), {"_clicks": [(g[0].name, g[1], tuple(g[2]), tuple(g[3])) for g in got[:9]],
                             "_groups": [1, 1, 2, 2, 1, 1], "_ended": False})()
    cls = ops_drawn.FRESING_OT_cable_draw
    pick._clicks_of = lambda: cls._clicks_of(pick)
    n = len(pick._clicks)
    cls._other_side(pick, sc, 0)
    assert len(pick._clicks) == n + 1 and pick._groups == [2, 1, 2, 2, 1, 1]
    assert [w[2] for w in cls._route(pick, sc)[1]] == [True] + [False] * 7
    cls._other_side(pick, sc, 0)                # … and back
    assert len(pick._clicks) == n and pick._groups == [1, 1, 2, 2, 1, 1]
    # a route no single wheel puts right is still said as before (a skipped tensioner: test_paths_lay.py)
    good = [(g[0], np.array(g[2]), False) for g in lay_route(sc, False)[1:9]]
    why, fix = paths.route_check(sc, start, good[:1] + good[6:], None, 0.02)
    assert fix is None and "'INLET CHUTE STAND'" in why and "Backspace" in why


# ---------------------------------------------------------------------------------------------------------------------
# row 5: the wire that does not reach its load
# ---------------------------------------------------------------------------------------------------------------------

def test_a_wire_that_does_not_reach_its_load_says_so(hoist):
    sc = hoist
    draw(sc, end=post(sc))
    assert paths.status(sc, paths.find(sc, "Hoist"))[1] == "OK"             # (nothing moves yet: nothing to say)
    joints.create(sc, "SLIDE", [sc.objects["PUMP UNIT"]], Vector((-0.25, 0, 0.9)), Vector((0, 0, 1)), name="Load up")
    paths.set_keep_tight(sc, paths.find(sc, "Hoist"), True)
    text, level = paths.status(sc, paths.find(sc, "Hoist"))
    assert level == "WARN" and "'PORTAL'" in text and "'PUMP UNIT'" in text and "'Load up'" in text
    assert ui_paths.short_status(sc, paths.find(sc, "Hoist")) == ("check end", True)
    # Ends on: the click moves the end, not only its label
    spot = load_top(sc)
    paths.set_end(sc, paths.find(sc, "Hoist"), "B", sc.objects["PUMP UNIT"], spot=spot)
    it = paths.find(sc, "Hoist")
    end = np.asarray(paths.shape_now(sc, it))[-1]
    assert np.linalg.norm(end - np.array(spot["point"])) < 0.02 and it.b_part.name == "PUMP UNIT"
    assert all(c.kind != "BEND" for c in it.contacts) and paths.status(sc, it)[1] == "OK"
    joints.set_value(joints.find(sc, "Load up"), 1.0)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    it = paths.find(sc, "Hoist")
    assert abs(paths.tight_payout(sc, it) + 1.0) < 0.005
    joints.set_value(joints.find(sc, "Load up"), 0.0)
    bpy.context.view_layer.update()
    assert paths.relay(sc, paths.find(sc, "Hoist"))                          # (a model update keeps the new end)
    assert np.linalg.norm(np.asarray(paths.shape_now(sc, paths.find(sc, "Hoist")))[-1] - end) < 0.02


def test_a_joints_turned_axis_asks_the_wires_warning_anew(hoist):
    """Task 0937 (0933b 6): the load moved along the floor; its joint's axis is set upright. The wire still said OK."""
    sc = hoist
    draw(sc, end=post(sc))
    joints.create(sc, "SLIDE", [sc.objects["PUMP UNIT"]], Vector((-0.25, 0, 0.9)), Vector((1, 0, 0)), name="Load up")
    paths.set_keep_tight(sc, paths.find(sc, "Hoist"), True)
    assert paths.status(sc, paths.find(sc, "Hoist"))[1] == "OK"
    j = joints.find(sc, "Load up")
    joints.set_axis(sc, j, Vector((-0.25, 0, 0.9)), Vector((0, 0, 1)))
    bpy.context.view_layer.update()
    text, level = paths.status(sc, paths.find(sc, "Hoist"))
    assert level == "WARN" and "'Load up'" in text
    joints.set_axis(sc, joints.find(sc, "Load up"), Vector((-0.25, 0, 0.9)), Vector((1, 0, 0)))
    bpy.context.view_layer.update()
    assert paths.status(sc, paths.find(sc, "Hoist"))[1] == "OK"


def test_a_moved_load_hook_or_joint_asks_the_wires_warning_anew(hoist):
    """Task 0963 (0959a 4): drawn past its load, which stood 3 m beside the hook; put back under it the wire still said OK."""
    sc = hoist
    pump, last = sc.objects["PUMP UNIT"], bpy.context.view_layer.update
    draw(sc, end=post(sc))
    place.move(sc, [pump], Matrix.Translation((3, 0, 0)))
    last()
    joints.create(sc, "SLIDE", [pump], Vector((2.75, 0, 0.9)), Vector((0, 0, 1)), name="Load up")
    paths.set_keep_tight(sc, paths.find(sc, "Hoist"), True)
    rng, seen = np.random.default_rng(963), set()

    def level():
        last()
        said = paths.status(sc, paths.find(sc, "Hoist"))
        route_help.forget()                                                   # (what a project just opened says)
        assert paths.status(sc, paths.find(sc, "Hoist")) == said
        seen.add(said[1])
        return said[1]
    assert level() == "OK"
    place.move(sc, [pump], Matrix.Translation((-3, 0, 0)))                    # the load
    assert level() == "WARN"
    motion = joints.find(sc, "Load up").motion
    for thing in (joints.find(sc, "Load up").frame, motion, pump):            # its joint, and what hangs on it
        was = thing.matrix_basis.copy()
        thing.matrix_basis = Matrix.Translation((4, 0, 0)) @ was
        assert level() == "OK", thing.name
        thing.matrix_basis = was
        assert level() == "WARN", thing.name
    for _ in range(40):
        x = rng.uniform(-3, 3)
        place.move(sc, [pump], Matrix.Translation((x - pump.matrix_world.translation.x, 0, 0)))
        level()
    assert seen == {"OK", "WARN"}


def test_a_wires_warning_is_kept_while_nothing_moves(hoist, monkeypatch):
    """A panel asks at every redraw: a click or a redraw reads no part again (task 0963)."""
    sc = hoist
    draw(sc, end=post(sc))
    joints.create(sc, "SLIDE", [sc.objects["PUMP UNIT"]], Vector((-0.25, 0, 0.9)), Vector((0, 0, 1)), name="Load up")
    bpy.context.view_layer.update()
    asked, note, boxes = [], route_help._end_note, route_help._boxes_of
    monkeypatch.setattr(route_help, "_end_note", lambda *a: asked.append("note") or note(*a))
    monkeypatch.setattr(route_help, "_boxes_of", lambda *a: asked.append("boxes") or boxes(*a))
    route_help.forget()
    for _ in range(5):
        paths.status(sc, paths.find(sc, "Hoist"))
        sc.objects["PORTAL"].select_set(not sc.objects["PORTAL"].select_get())
        bpy.context.view_layer.update()
    assert asked == ["note", "boxes"]


def test_a_good_wire_and_an_end_named_without_a_click_stay_as_they_were(hoist):
    sc = hoist
    top = load_top(sc)                          # (before the wire hangs in the way of the click)
    draw(sc, end=top)
    joints.create(sc, "SLIDE", [sc.objects["PUMP UNIT"]], Vector((-0.25, 0, 0.9)), Vector((0, 0, 1)), name="Load up")
    it = paths.find(sc, "Hoist")
    assert paths.status(sc, it)[1] == "OK"
    before = np.asarray(paths.shape_now(sc, it))[-1].copy()
    paths.set_end(sc, it, "B", sc.objects["PORTAL"])                          # (scripts, tracks: only what it goes with)
    assert np.linalg.norm(np.asarray(paths.shape_now(sc, paths.find(sc, "Hoist")))[-1] - before) < 1e-4
    paths.set_end(sc, paths.find(sc, "Hoist"), "B", sc.objects["PUMP UNIT"], spot=top)      # lies on it already
    assert np.linalg.norm(np.asarray(paths.shape_now(sc, paths.find(sc, "Hoist")))[-1] - before) < 1e-4


# ---------------------------------------------------------------------------------------------------------------------
# row 12: What it touches – back to its place, up and down
# ---------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("index", [1, 2])
@pytest.mark.parametrize("click", ["none", "side", "three-quarter"])
def test_remove_and_add_puts_a_sheave_back(hoist, index, click):
    sc = hoist
    it = draw(sc)
    was = rows(it)
    ob = it.contacts[index].part
    c = FAIR if index == 1 else HEAD
    paths.remove_contact(sc, it, index)
    hit = None
    if click == "side":
        got = cast(sc, c + ((0.18, -1.5, 0.18) if index == 1 else (0.18, 1.5, 0.18)), (0, 1 if index == 1 else -1, 0))
    elif click == "three-quarter":
        got = cast(sc, c + (0.6 - 0.15, 0.75, 0.45 + 0.21), (-1.2, -1.5, -0.9))
    if click != "none":
        ob, hit = got[0], np.array(got[2])
    assert paths.add_contact(sc, paths.find(sc, "Hoist"), ob, hit=hit) == index
    assert rows(paths.find(sc, "Hoist")) == was


def test_up_and_down_change_the_order_the_wire_runs_in(hoist):
    sc = hoist
    it = draw(sc)
    was = rows(it)
    names = [r[1] for r in was]
    assert route_help.can_move(it, 0, 1) and route_help.can_move(it, 1, -1) and route_help.can_move(it, 2, 1)
    assert route_help.move_contact(sc, it, 1, 1) == 2
    it = paths.find(sc, "Hoist")
    assert [c.part.name for c in it.contacts] == [names[0], names[2], names[1]] and it.contacts_index == 2
    assert paths.status(sc, it)[1] == "OK" and all(joints.find(sc, c.joint) for c in it.contacts)
    assert [w["uid"] for w in route_help._route_data(it)["wheels"]] == [c.part_uid for c in it.contacts][1:]
    assert route_help.move_contact(sc, it, 2, -1) == 1
    assert rows(paths.find(sc, "Hoist")) == was
    with pytest.raises(paths.PathError, match="starts on the first"):
        route_help.move_contact(sc, paths.find(sc, "Hoist"), 1, -1)


# ---------------------------------------------------------------------------------------------------------------------
# row 19: a sheave is not a chute
# ---------------------------------------------------------------------------------------------------------------------

def test_a_chute_that_is_a_sheave_turns(hoist):
    """The wire laid on the frame's own round hole read "Chute … does not turn"; its row offers the change."""
    sc = hoist
    frame = (sc.objects["PORTAL"], HEAD + (0.0, 0.05, 0.0), False)
    it = draw(sc, wheels=[under(sc), frame])
    assert it.contacts[2].kind == "CHUTE" and it.contacts[2].part.name == "PORTAL"
    it.contacts_index = 2
    assert bpy.ops.fresing.cable_contact_turns() == {"FINISHED"}
    c = paths.find(sc, "Hoist").contacts[2]
    assert (c.kind, c.part.name) == ("SHEAVE", B) and abs(c.radius - 0.247) < 0.001
    assert c.turns and joints.find(sc, c.joint) is not None and abs(c.ratio) > 0.1
    assert paths.relay(sc, paths.find(sc, "Hoist"))
    assert paths.find(sc, "Hoist").contacts[2].part.name == B


def test_a_click_on_the_frames_hole_takes_the_sheave_in_it(hoist):
    sc = hoist
    assert route_help.meant_wheel(sc, sc.objects["PORTAL"], HEAD + (0.0, 0.7, 0.031))[0].name == B
    ob, hit = route_help.meant_wheel(sc, sc.objects["WIRE ON DRUM"], np.array([9.0, 0.0, 0.95]))
    assert ob.name == "WIRE ON DRUM" and np.allclose(hit, (9.0, 0.0, 0.95))                # (a drum stays as clicked)
