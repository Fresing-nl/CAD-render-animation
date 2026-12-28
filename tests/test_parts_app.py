"""Task 0859b: the parts library in the app – where a part goes, what is typed, its box, the Assets window's tab, the Client view.

The clicks themselves are in ``tools/ui_test_parts.py`` (the real app); here the same functions get the mouse's ray."""
import math
import os
import sys

import bpy  # noqa: I001 - addon_utils comes with it
import addon_utils
import numpy as np
import pytest
from mathutils import Vector

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
import fresing_render  # noqa: E402
from fresing_render.blender import build, hover, joints, ops_parts as O, parts as P, parts_arrows as A, parts_drives as D, parts_put as PP, workspaces  # noqa: E402
from fresing_render.core import asset_picker as AP, asset_pictures, part_hand as H, parts as core  # noqa: E402

CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    workspaces.use_all(bpy.context.scene)
    return bpy.context.scene


@pytest.fixture()
def crane(empty):
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def named(scene, name):
    return next(o for o in scene.objects if o.get(build.PROP_NAME) == name)


def spot(scene, eye, at, kind, text="", turn=0.0):
    k = core.get(kind)
    s = k.settle({}).s
    if text:
        s = k.read(text, s).s
    bpy.context.view_layer.update()
    o = Vector(eye)
    return PP.under(scene, bpy.context.evaluated_depsgraph_get(), o, Vector(at) - o, kind, s, turn)


def near(a, b, tol=1e-4):
    return (Vector(a) - Vector(b)).length < tol


# ---- what is typed and drawn, without Blender -------------------------------------------------------------------------------

def test_keys_while_it_hangs_on_the_mouse():
    assert H.key("", "r", True) == "turn" and H.key("315/80 ", "R", True) == "text"
    assert H.key("", "l", True) == "line" and H.key("", "L", False) == "text"        # "LM7": a coupling has no line
    assert H.key("", " ", True) == "" and H.key("M", " ", True) == "text" and H.key("", "\x1b", True) == ""


@pytest.mark.parametrize("text, mm", [("2400", 2400), ("2,5 m", 2500), ("1.2m", 1200), ("HEB 200", None), ("400 x 100", None), ("", None), ("-5", None),
                                      ("DN 200", None), ("200 flange", None)])
def test_a_bare_number_is_the_length_of_a_line(text, mm):
    assert H.only_length(text) == mm


def test_a_line_catches_the_axes_and_whole_steps():
    a, eye = (0, 0, 1), np.array((1.0, -6.0, 2.0))
    p = H.line_to(a, eye, np.array((2.003, 0.02, 1.01)) - eye)
    assert np.allclose(p, (2.0, 0, 1), atol=1e-6)                                    # along X, 10 mm steps
    q = H.line_to(p, eye, np.array((2.02, 0.0, 2.51)) - eye, before=(1, 0, 0))
    assert np.allclose(q[:2], (2.0, 0.0), atol=1e-6) and q[2] == pytest.approx(2.5, abs=0.02)
    assert np.allclose(H.line_to(a, eye, np.array((2.003, 0.02, 1.01)) - eye, length=1.234), (1.234, 0, 1))
    free = H.line_to(a, np.array((0, 0, 5.0)), np.array((1.0, 1.0, 1.0)) - (0, 0, 5.0), exact=True)
    assert np.allclose(free, (1, 1, 1))


def test_a_wheel_on_a_shaft_sits_at_the_click_and_catches_the_end():
    way, end = H.on_shaft(-0.5, 0.2, 0.1)
    assert way == 1 and end == pytest.approx(0.55)
    assert H.on_shaft(-0.5, 0.06, 0.1) == (1, pytest.approx(0.56))                   # near its end: flush with it
    assert H.on_shaft(-0.2, 0.5, 0.1) == (-1, pytest.approx(0.55))
    assert H.on_shaft(-0.01, 0.02, 0.1)[1] == pytest.approx(0.03)                    # a shaft shorter than the wheel is wide


def test_a_bolt_as_long_as_its_hole():
    k = core.get("bolt")
    s = k.settle({"d": 16}).s
    t, note = H.through(k, s, 40)
    assert k.grip(t) >= 39.5 and not note and k.grip(k.with_(s, length=t["length"] - 5).s) < 40
    t, note = H.through(k, s, 40, room=False)
    assert t["nut"] == "none" and t["length"] == 40 and "No room" in note
    w = core.get("wheel").settle({}).s
    assert H.through(core.get("wheel"), w, 40) == (w, "")


def test_only_a_pipe_takes_a_third_point():
    assert H.takes_three(core.get("pipe"), core.get("pipe").settle({}).s)
    for k in ("beam", "shaft", "hydraulic_cylinder"):
        assert not H.takes_three(core.get(k), core.get(k).settle({}).s), k


def test_every_kind_has_a_drawing_with_edges():
    for k in core.kinds().values():
        pos, light, edges = H.drawing(k, k.settle({}).s)
        assert len(pos) == len(light) and len(pos) % 3 == 0 and len(edges) > 20 and 0 < light.min() and light.max() <= 1.0001, k.id


def test_the_button_names_the_size_that_was_typed():
    k = core.get("bolt")
    t = k.read("M13 x 50", k.settle({}).s)
    assert H.anyway(k, t.s, t.anyway) == "Make it M13 anyway"
    assert H.anyway(k, t.s, None) == "Make it anyway"


def test_it_says_how_long_putting_one_in_takes(monkeypatch):
    monkeypatch.setattr(H, "RATE", {})
    assert H.takes(300) == "" and H.takes(25000) == "takes about 3 s" and H.takes(25000, True) == "takes about 6 s"
    H.took(300, False, 9.0)                                                          # a small project says nothing about a big one
    assert H.takes(25000) == "takes about 3 s"
    H.took(25000, False, 1.7)
    assert H.takes(25000) == "takes about 2 s"


# ---- where it goes --------------------------------------------------------------------------------------------------------------

def test_a_bolt_in_a_hole(crane):
    screw = min((o for o in build.iter_parts(crane) if o.get(build.PROP_NAME, "").startswith("ISO 4762 M24")),
                key=lambda o: (o.matrix_world.translation - Vector((0.1, 0.98, 0.5))).length)
    screw.hide_set(True)
    screw.hide_viewport = True
    at = Vector((0.1, 0.98, 0.53))
    sp = spot(crane, at + Vector((-0.3, 0, 1.0)), at + Vector((0.0129, 0.0, 0.0)), "bolt")
    assert sp.how == "hole" and sp.s["d"] == 24 and sp.on == named(crane, "PEDESTAL").name, sp
    assert near(sp.frame.translation, (0.1, 0.975, 0.56)) and sp.frame.col[2].xyz.z > 0.9999
    assert sp.s["nut"] == "none" and "No room" in sp.note                            # it stands on the base: blind
    root, note = PP.place(crane, "bolt", sp)
    assert P.host(root).name == sp.on and near(root.matrix_world.translation, sp.frame.translation) and "No room" in note


def pin_spot(scene, kind="wheel", text="600 x 100", z=0.1):
    """On the end of the boom's pin, seen from the side."""
    pin = named(scene, "BOOM.PIN")
    return pin, spot(scene, (0.5, 0.9, 4.0), (0.5, 1.09, 2.4 + z), kind, text)


def test_a_wheel_on_a_shaft_turns_with_it(crane):
    pin, sp = pin_spot(crane)
    assert sp.how == "shaft" and sp.on == pin.name and sp.s["bore"] == 100, sp
    joints.create(crane, "ROTATE", [pin], pin.matrix_world.translation, Vector((0, 1, 0)), name="Pin")
    pin, sp = pin_spot(crane)
    root, _note = PP.place(crane, "wheel", sp)
    assert near(root.matrix_world.translation, sp.frame.translation, 1e-3)           # where the drawing showed it
    end = max(abs(c[1] - 1.5) for c in (pin.matrix_world @ Vector(v) for v in pin.bound_box))
    far = max(abs(c[1] - 1.5) for o in P.objects(root).values() if o.type == "MESH" for c in (o.matrix_world @ Vector(v) for v in o.bound_box))
    assert far <= end + 0.12
    j = joints.find(crane, P.turns(crane, root) and joints.joint_of_object(crane, P.objects(root)[core.get("wheel").joints(sp.s)[0].moves]).name)
    assert j.follows == "Pin" and abs(j.couple_ratio) == pytest.approx(1)


def test_a_wheel_on_a_still_shaft_is_only_fixed(crane):
    pin, sp = pin_spot(crane)
    root, _ = PP.place(crane, "wheel", sp)
    assert P.host(root) == pin and not P.turns(crane, root)
    P.turn(crane, root)
    assert P.turns(crane, root)


def test_a_wheel_does_not_go_into_a_hole_but_on_its_face(crane):
    sp = spot(crane, (2.6, 1.0, 2.75), (2.6, 1.42, 2.03 + 0.069), "wheel")
    assert sp is not None and sp.how in ("face", "shaft")


def test_on_a_face_with_a_turn(crane):
    sp = spot(crane, (3.0, 0.5, 4.0), (2.9, 0.5, 0.5), "beam", "HEB 200 x 1000", turn=30)
    assert sp.how == "face" and sp.frame.col[2].xyz.z == pytest.approx(1) and near(sp.frame.translation, (2.9, 0.5, 0.5), 2e-3)
    assert math.degrees(math.atan2(sp.frame[1][0], sp.frame[0][0])) == pytest.approx(30, abs=1e-3)
    root, _ = PP.place(crane, "beam", sp)
    assert P.host(root).name == sp.on and P.settings(root)["length"] == 1000


def test_on_the_floor_of_an_empty_project(empty):
    sp = spot(empty, (3, -3, 3), (1, 1, 0), "gears")
    assert sp.how == "floor" and near(sp.frame.translation, (1, 1, 0)) and not sp.on
    root, _ = PP.place(empty, "gears", sp)
    assert P.host(root) is None and near(root.matrix_world.translation, (1, 1, 0))
    assert spot(empty, (3, -3, 3), (3, 3, 9), "gears") is None                       # the sky


def test_a_motor_gets_a_coupling_on_its_shaft(empty):
    motor = P.make(empty, "motor", at=(0, 0, 0))
    q = next(q for q in D.ports(motor) if q.gives)
    W = motor.matrix_world @ D.frame(q)
    tip, side = W @ Vector((q.dia * 0.0005, 0, q.length * 0.0005)), W.col[0].xyz
    sp = spot(empty, tip + side * 2, tip, "coupling")
    assert sp.how == "part" and sp.on == motor.name and sp.s["bore1"] == q.dia, sp
    root, _ = PP.place(empty, "coupling", sp)
    assert P.host(root) == motor and near(root.matrix_world.translation, sp.frame.translation)


def test_a_line_kind_through_points(empty):
    sp = PP.line("pipe", core.get("pipe").settle({"dn": 100}).s, [(0, 0, 1), (2, 0, 1), (2, 1.5, 1)])
    root, _ = PP.place(empty, "pipe", sp)
    s = P.settings(root)
    assert s["run"] != "straight" and s["dn"] == 100
    v = np.array([o.matrix_world @ Vector(c) for o in P.objects(root).values() if o.type == "MESH" for c in o.bound_box])
    assert v[:, 0].min() == pytest.approx(0, abs=0.02) and v[:, 1].max() == pytest.approx(1.5, abs=0.02)


# ---- in the hand ----------------------------------------------------------------------------------------------------------------------

def aim(h, scene, eye, at):
    bpy.context.view_layer.update()
    o = Vector(eye)
    h.aim(scene, bpy.context.evaluated_depsgraph_get(), o, (Vector(at) - o).normalized())


def test_the_hand_from_the_first_move_to_the_click(empty):
    h = O.Hold(empty, "beam")
    aim(h, empty, (3, -3, 3), (0, 0, 0))
    assert h.click() and h.spot.how == "floor"
    for c in "HEB 210 x 2 m":
        assert h.type(c)
    assert "HEB 210 x 2 m_" in h.rows()[0]
    assert h.base["length"] == 3000                                                   # half typed: not drawn yet
    h.typed_at -= 1.0
    assert h.rest() and h.typing and h.base["length"] == 2000 and not h.rest()         # a pause: drawn, open for more
    h.typed_at -= 3.0
    assert h.rest() and not h.typing
    h.type("r")
    aim(h, empty, (3, -3, 3), (0, 0, 0))
    root, msg = O.put_down(bpy.context, h)
    assert O.selected(bpy.context) == root and "HEB" in msg
    assert "210" in O.said(root) and O.wanted(root)["size"] == 210
    assert bpy.ops.fresing.part_anyway() == {"FINISHED"} and P.settings(root)["size"] == 210


def test_the_hand_draws_a_beam_with_a_typed_length(empty):
    h = O.Hold(empty, "beam")
    assert h.type("L") and h.line
    aim(h, empty, (3, -5, 3), (0, 0, 0))
    assert not h.click() and len(h.points) == 1
    aim(h, empty, (3, -5, 3), (1.5, 0.02, 0))
    assert h.spot.s["length"] == pytest.approx(1500, abs=30)
    for c in "2400":
        h.type(c)
    h.take()
    aim(h, empty, (3, -5, 3), (1.5, 0.02, 0))
    assert h.spot.s["length"] == 2400 and h.enough()
    root, _ = O.put_down(bpy.context, h)
    assert P.settings(root)["length"] == 2400


def test_backspace_takes_a_point_back(empty):
    h = O.Hold(empty, "pipe")
    h.type("l")
    for p in ((0, 0, 0), (1, 0, 0)):
        aim(h, empty, (3, -5, 3), p)
        assert not h.click()
    h.back()
    assert len(h.points) == 1


# ---- its box ----------------------------------------------------------------------------------------------------------------------------

def test_the_box_changes_the_selected_part(empty):
    root = P.make(empty, "wheel", {"d": 400}, at=(0, 0, 1))
    O.select(bpy.context, root)
    wm = bpy.context.window_manager
    assert wm.fr_part_text.startswith("400 x 100")
    wm.fr_part_text = "600 x 150"
    assert P.settings(root)["d"] == 600 and P.settings(root)["w"] == 150 and wm.fr_part_text.startswith("600 x 150")
    wm.fr_part_wheel.d = 500
    assert P.settings(root)["d"] == 500 and wm.fr_part_wheel.d == 500
    wm.fr_part_text = "rubbish"
    assert P.settings(root)["d"] == 500 and "Type a size" in O.said(root)
    k = core.get("wheel")
    style = k.field("style")
    wm.fr_part_wheel.style = str(style.choices[1][0])
    assert P.settings(root)["style"] == style.choices[1][0]


def _with_field(kind):
    """The settings that must have a field: all but a chain's "apart" and a list (points and the like have none: they are
    drawn or typed as words, ``ops_parts._field``)."""
    return [f.key for f in kind.fields if f.key != "apart" and not isinstance(kind.start[f.key], list)]


class _Layout:
    """Takes every call, as a panel's layout would; keeps the names of the settings drawn."""
    def __init__(self, drawn):
        object.__setattr__(self, "drawn", drawn)

    def __getattr__(self, name):
        def call(*a, **k):
            if name == "prop" and len(a) > 1:
                self.drawn.append(a[1])
            return _Layout(self.drawn)
        return call

    def __setattr__(self, name, value):
        pass


def test_a_setting_that_is_a_list_has_no_field(empty, monkeypatch):
    """Task 0882: a kind with a list (a handrail's posts, a pipe's points) must not stop the panel or lose the list."""
    from fresing_render.blender import ui as UI, ui_parts

    class Rail(core.Kind):
        id, label, set = "test_rail", "Rail", "Test"
        start = {"a": 100, "more": [], "tall": False}
        fields = (core.Field("a", "Side", 10, 1000), core.Field("more", "Posts"), core.Field("tall", "Tall"))

        def parts(self, s):
            from fresing_render.core.parts.shapes import Plate, poly
            a = s["a"]
            return {"": {"Rail": ("steel", [Plate(poly((0, 0), (a, 0), (a, a), (0, a)), 0, a)])}}

    core.add(Rail())
    try:
        O.unregister()
        O.register()                                                     # the fields are made of the kinds there are
        kind = core.get("test_rail")
        assert O.fields(kind) == ["a", "tall"] == _with_field(kind)
        root = P.make(empty, "test_rail", {"more": [1, 2.5]})
        O.select(bpy.context, root)
        monkeypatch.setattr(UI, "fold_is_open", lambda idname, closed=True: True)
        drawn = []
        ui_parts.box(_Layout(drawn), bpy.context, root)
        assert [d for d in drawn if d != "fr_part_text"] == ["a", "tall"]
        bpy.context.window_manager.fr_part_test_rail.a = 250
        assert P.settings(root) == {"a": 250, "more": [1, 2.5], "tall": False}
    finally:
        core._KINDS.pop("test_rail")
        O.unregister()
        O.register()


def test_every_setting_of_every_kind_has_a_field(empty):
    wm = bpy.context.window_manager
    for k in core.kinds().values():
        root = P.make(empty, k.id)
        O.select(bpy.context, root)
        g = getattr(wm, f"fr_part_{k.id}")
        shown = O.fields(k)
        assert set(shown) >= set(_with_field(k)), k.id
        s = P.settings(root)
        for key in shown:
            v = getattr(g, key)
            assert (v == pytest.approx(s[key], abs=1e-3)) if isinstance(s[key], (int, float)) and not isinstance(v, str) else str(s[key]) == v, (k.id, key)
            assert g.bl_rna.properties[key].description, (k.id, key)


def test_the_colours_are_typed_in_a_field(empty):
    wm = bpy.context.window_manager
    for kind, key, typed, got in (("button_box", "buttons", "noodstop groen", "stop green black"),
                                  ("signal_lamp", "colours", "blue white", "blue white")):
        root = P.make(empty, kind)
        O.select(bpy.context, root)
        setattr(getattr(wm, f"fr_part_{kind}"), key, typed)
        assert P.settings(root)[key] == got == getattr(getattr(wm, f"fr_part_{kind}"), key), kind


def test_make_it_turn_and_back(empty):
    for kind in ("gears", "toothbelt"):
        root = P.make(empty, kind)
        O.select(bpy.context, root)
        assert bpy.ops.fresing.part_turn() == {"FINISHED"} and len(P.turns(empty, root)) == 2
        assert (D.track_of(empty, root) is not None) == (kind == "toothbelt")
        assert bpy.ops.fresing.part_turn() == {"FINISHED"} and not P.turns(empty, root) and D.track_of(empty, root) is None
    root = P.make(empty, "beam")
    O.select(bpy.context, root)
    assert not core.get("beam").joints(P.settings(root))


def test_let_go_and_remove(crane):
    sp = spot(crane, (3.0, 0.5, 4.0), (2.9, 0.5, 0.5), "beam")
    root, _ = PP.place(crane, "beam", sp)
    O.select(bpy.context, root)
    assert bpy.ops.fresing.part_let_go() == {"FINISHED"} and P.host(root) is None
    n = len(crane.objects)
    assert bpy.ops.fresing.part_remove() == {"FINISHED"} and len(crane.objects) < n and not P.roots(crane)
    assert not bpy.ops.fresing.part_remove.poll()


def test_take_the_new_shape(empty):
    import json
    root = P.make(empty, "beam")
    d = json.loads(root[P.TAG])
    root[P.TAG] = json.dumps(dict(d, v=0))
    O.select(bpy.context, root)
    assert P.is_old(root) and bpy.ops.fresing.part_new_shape() == {"FINISHED"} and not P.is_old(root)


def test_a_part_of_a_newer_app_stays_as_it_is(empty):
    import json
    root = P.make(empty, "beam")
    O.select(bpy.context, root)
    root[P.TAG] = json.dumps({"kind": "spaceship", "v": 1, "s": {}})
    assert bpy.context.window_manager.fr_part_text == ""
    assert bpy.ops.fresing.part_change(text="HEB 300") == {"CANCELLED"}


# ---- the Assets window, the Client view ------------------------------------------------------------------------------------------------------

def test_the_parts_tab_shows_every_kind_and_finds_it_in_three_languages(empty):
    from fresing_render.blender import libraries
    items = libraries.items("part")
    assert [i.code for i in items] == list(core.kinds()) and AP.TAB_OF["part"] == "PARTS"
    for word, code in (("bout", "bolt"), ("Schraube", "bolt"), ("beam", "beam"), ("drives", "motor"), ("wiel", "wheel")):
        assert code in [i.code for i in AP.filter_items(items, word)], word


def test_a_new_kind_and_a_new_version_get_a_picture(empty):
    class Block(core.Kind):
        id, label, set = "test_block", "Block", "Test"
        start = {"a": 100}
        fields = (core.Field("a", "Side", 10, 1000),)

        def parts(self, s):
            from fresing_render.core.parts.shapes import Plate, poly
            a = s["a"]
            return {"": {"Block": ("steel", [Plate(poly((0, 0), (a, 0), (a, a), (0, a)), 0, a)])}}
    from fresing_render.blender import asset_pictures as AB, libraries
    k = core.add(Block())
    try:
        assert "test_block" in [i.code for i in libraries.items("part")]
        assert AB.image("part", "test_block", wait=True).max() > 0.2
        one = asset_pictures.key("part", "test_block")
        k.version = 2
        assert asset_pictures.key("part", "test_block") != one
    finally:
        core._KINDS.pop("test_block")


def test_not_in_the_client_view(crane):
    root = P.make(crane, "wheel", at=(0, 0, 3))
    O.select(bpy.context, root)
    assert bpy.ops.fresing.part_turn.poll() and bpy.ops.fresing.part_use.poll()
    crane.fresing.ws_name = "client_view"
    from fresing_render.blender import lock
    lock.ON[0] or lock.apply(crane, True)
    try:
        assert lock.ON[0]
        for op in ("part_use", "part_add", "part_change", "part_turn", "part_let_go", "part_remove", "part_arrow"):
            assert not getattr(bpy.ops.fresing, op).poll(), op
        was = dict(P.settings(root))
        bpy.context.window_manager.fr_part_text = "900 x 100"
        assert P.settings(root) == was
    finally:
        workspaces.use_all(crane)


# ---- the arrows ------------------------------------------------------------------------------------------------------------------------------------

def test_pulling_an_arrow_gives_real_sizes(empty):
    root = P.make(empty, "beam", {"length": 3000})
    kind, s = O.now(root)
    ar = next(a for a in kind.arrows(s) if a.key == "length")
    h = A.Hold(None, root, A.Seen(ar, (100, 100), (146, 100), 10.0), (110, 100))
    h.to((160, 100))
    assert h.s["length"] == pytest.approx(3000 + 500 * ar.per, abs=1) and P.settings(root)["length"] == 3000
    ar = next(a for a in kind.arrows(s) if a.key == "size")
    h = A.Hold(None, root, A.Seen(ar, (0, 0), (0, 46), 1.0), (0, 0))
    h.to((0, 30))
    assert h.s["size"] in kind.table("size", h.s) and h.s["size"] > s["size"] and "Size" in h.rows()[0] or "HEB" in h.rows()[1]


def test_fix_it_to_a_part(crane):
    from types import SimpleNamespace
    base = named(crane, "BASE")
    root = P.make(crane, "beam", at=(1.9, 0.35, 0.5))
    O.select(bpy.context, root)
    was = root.matrix_world.translation.copy()
    O.FRESING_OT_part_fix.do(SimpleNamespace(got=[base]), bpy.context, root)
    bpy.context.view_layer.update()
    assert P.host(root) == base and near(root.matrix_world.translation, was)


def test_a_cylinder_drawn_from_pin_to_pin_pushes(crane):
    from types import SimpleNamespace
    foot, eye = named(crane, "PEDESTAL.LUFF.PIN"), named(crane, "BOOM.LUFF.PIN")
    joints.create(crane, "ROTATE", [named(crane, "BOOM.ASM")], named(crane, "BOOM.PIN").matrix_world.translation, Vector((0, 1, 0)), name="Luff")
    h = O.Hold(crane, "hydraulic_cylinder")
    assert h.line
    for x, z in ((0.95, 1.38), (2.6, 2.025)):                                      # on the pins' heads, from the side
        aim(h, crane, (x, -3.0, z + 0.5), (x + 0.02, 1.36, z + 0.02))
        ready = h.click()
    assert ready and [on for _p, on in h.points] == [foot.name, eye.name], h.points
    assert abs(h.points[0][0][1] - h.points[1][0][1]) < 1e-4                       # one plane
    root, _ = O.put_down(bpy.context, h)
    text = O.FRESING_OT_part_cylinder.do(SimpleNamespace(got=[foot, eye]), bpy.context, root)
    cyl = D.cylinder_of(crane, root)
    assert "It pushes now" in text and cyl is not None
    rod = P.objects(root)["Rod"]
    bpy.context.view_layer.update()
    inside = eye.matrix_world.inverted() @ rod.matrix_world.translation
    was = rod.matrix_world.translation.copy()
    joints.set_value(joints.find(crane, "Luff"), math.radians(-5), use_limits=False)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    assert (rod.matrix_world.translation - was).length > 0.01
    assert P.data(root)["kind"] == "hydraulic_cylinder" and inside is not None
    with pytest.raises(P.PartError):
        O.FRESING_OT_part_cylinder.do(SimpleNamespace(got=[foot]), bpy.context, root)


def test_a_new_size_keeps_its_place_and_what_it_stands_on(crane):
    sp = spot(crane, (3.0, 0.5, 4.0), (2.9, 0.5, 0.5), "beam")
    root, _ = PP.place(crane, "beam", sp)
    O.select(bpy.context, root)
    host = P.host(root)
    bpy.context.window_manager.fr_part_text = "IPE 200 x 900"
    assert P.host(root) == host and P.settings(root)["family"] == "IPE" and near(root.matrix_world.translation, sp.frame.translation)


def test_a_wheel_on_the_flat_end_of_a_shaft(crane):
    pin = named(crane, "BOOM.PIN")
    sp = spot(crane, (0.4, -3.0, 2.6), (0.51, 1.05, 2.41), "wheel", "400 x 60")
    assert sp.how == "shaft" and sp.on == pin.name and sp.s["bore"] == 100, sp
    beam = spot(crane, (0.4, -3.0, 2.6), (0.51, 1.05, 2.41), "beam")
    assert beam.how == "face"                                                      # what has no bore stands on it
    side = spot(crane, (1.5, -3.0, 2.6), (1.5, 1.25, 2.45), "wheel")               # the boom's flat side is no shaft's end
    assert side.how == "face"
