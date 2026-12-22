"""Task 0532g, piece C: the cable's second end in the Lay line window – Find stations proposes the quadrant, a tick and
Update put it on the cable, the three rows under the list (comes off, held, let go), every refusal word for word, the
columns, and the lay's own check left alone. The invented lay line (test_lay.step), Draft."""

from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, form_window, joints, lay_stations, paths, second_end, ui  # noqa: E402
from fresing_render.blender import lay_window as W  # noqa: E402
from fresing_render.blender import ops_lay_window as OW  # noqa: E402
from fresing_render.blender import ui_lay_window as UW  # noqa: E402
from fresing_render.core import lay_list as L  # noqa: E402

STEP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_lay.step")
O = bpy.ops.fresing
PIVOT = Vector((1.2, 2.0, 3.7))
AXES = (("Quadrant across", "SLIDE", (0, -1, 0)), ("Quadrant aft", "SLIDE", (-1, 0, 0)), ("Quadrant up", "SLIDE", (0, 0, 1)),
        ("Quadrant tip", "ROTATE", (0, -1, 0)))
PARKED = {"Quadrant across": 0.0, "Quadrant aft": 0.0, "Quadrant up": 0.0, "Quadrant tip": 0.0}
UNDER = {"Quadrant across": 2.0, "Quadrant aft": 4.2, "Quadrant up": -3.2, "Quadrant tip": 0.0}    # under the cable
OFF_AT = 5.0
LAY = ["CABLE COIL", "GUIDE SHEAVE", "TENSIONER", "TENSIONER", "DECK ROLLER", "DECK ROLLER", "STERN CHUTE", "Into the sea"]


def sc():
    return bpy.context.scene


def cable():
    return paths.active(sc())


def quadrant():
    return next(o for o in sc().objects if o.get(build.PROP_NAME) == "QUADRANT")


def pose(**values):
    for name, v in values.items():
        joints.set_value(joints.find(sc(), name.replace("_", " ")), v)
    bpy.context.view_layer.update()


def view():
    return UW.view(sc())


def second():
    return view()["second"]


@pytest.fixture(scope="module")
def blend(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    folder = tmp_path_factory.mktemp("second_end_window")
    sc().fresing.out_folder = str(folder)
    assert O.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    bare = str(folder / "bare.blend")
    bpy.ops.wm.save_as_mainfile(filepath=bare)
    paths.set_up_lay_line(sc(), sea=True)
    q = next(o for o in sc().objects if o.get(build.PROP_NAME) == "QUADRANT.ASM")
    for name, kind, axis in AXES:                    # (each rides on the one before; the last carries the quadrant)
        joints.create(sc(), kind, [q], PIVOT, Vector(axis), name=name)
    bpy.context.view_layer.update()
    whole = str(folder / "lay.blend")
    bpy.ops.wm.save_as_mainfile(filepath=whole)
    form_window.make_group(OW.FRESING_OT_lay_window)
    yield {"bare": bare, "lay": whole, "folder": folder}
    fresing_render.unregister()


def opened(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    W.forget()
    paths.forget()
    bpy.context.view_layer.update()
    return sc()


def form():
    return form_window.data("fresing.lay_window")


def rows(v=None):
    """The lay's own rows: (text, bend, pull)."""
    return [(r[2], r[3], r[5]) for r in (v or view())["rows"]]


def pay(metres):
    pose(**{cable().joint: metres})


def refused(op, words, **kw):
    """The button says no with the engine's own sentence, on the page and in the message line."""
    assert op(**kw) == {"CANCELLED"}
    s = second()
    assert words in s["says"] and s["alert"] and sc().fresing.last_message == s["says"], s["says"]


# -- the list -----------------------------------------------------------------------------------------------------------

def test_the_quadrant_is_no_station_of_the_lay():
    a = [L.Row(L.SPOOL, "COIL", part="COIL", uid="1"), L.Row(L.CHUTE, "CHUTE", part="CHUTE", uid="2")]
    assert L.same_line(a, a + [L.Row(L.SEA, "Into the sea")]) and not L.same_line(a, a[::-1])
    assert L.Row(L.SECOND, "Q").word == "Quadrant – second end" and L.SECOND not in L.STARTS + L.ENDS
    for state in ("", "NONE", "SPOOL", "OFF", "HELD"):
        assert L.second_state_words(state, "Q").endswith(".")
    assert "3.2 m" in L.second_state_words("HELD", "Q", 3.21)


# -- a new cable ---------------------------------------------------------------------------------------------------------

def test_find_tick_make_a_new_cable(blend):
    """Everything from the empty list: proposed without a tick, outside the lay's check; Make puts it on last."""
    opened(blend["bare"])
    assert O.lay_find() == {"FINISHED"}
    O.lay_sea()
    p = W.plan(sc())
    assert [r.name for r in p.rows] == LAY and p.second.name == "QUADRANT" and not p.second.on
    before = W.check(sc(), p)
    s = second()
    assert s["text"] == "Add as the second end's quadrant  –  QUADRANT" and not s["ready"] and "Tick" in s["says"]
    assert not O.lay_end_hold.poll() and not O.lay_end_off.poll() and not O.lay_end_go.poll()
    n = W.STATS["checks"]
    assert O.lay_second() == {"FINISHED"}
    after = W.check(sc(), p)
    assert after is before and W.STATS["checks"] == n                    # the route check never sees it
    assert second()["on"] and second()["text"] == "Quadrant – second end  –  QUADRANT" and second()["bend"] == "–"
    assert O.lay_make() == {"FINISHED"}
    it = paths.find(sc(), W.shown(sc()))
    c = it.contacts[-1]
    assert c.part == quadrant() and paths.reaches_later(c) and c.user and W.second_index(it) == len(it.contacts) - 1
    assert [r.name for r in W.plan(sc()).rows] == LAY and second()["ready"]
    assert W.check(sc()).total == pytest.approx(before.total, abs=0.03)


def test_not_ticked_it_stays_a_proposal(blend):
    """Make without the tick: the cable is without it, the row is still there to tick – and then only it is added."""
    opened(blend["lay"])
    OW.open_on(sc())
    assert second() is None                                              # (a cable without one: no row, no block)
    n = len(cable().contacts)
    O.lay_find()
    p = W.plan(sc())
    assert p.second is not None and not p.edited and not O.lay_make.poll()   # the same stations: nothing to lay again
    assert W.keeps_list(p, W.find(sc(), p.diameter)) and not W.keeps_list(p, L.Found(p.rows[:3]))  # (then it asks first)
    p.layback = 31.0
    W.touched(p)
    assert O.lay_make() == {"FINISHED"}
    assert len(cable().contacts) == n and second() is not None and not second()["on"]
    route, s0 = cable().get(paths.ROUTE), [c.s for c in cable().contacts]
    O.lay_second()
    assert O.lay_make() == {"FINISHED"} and "updated" in sc().fresing.last_message
    assert cable().get(paths.ROUTE) == route and [c.s for c in cable().contacts][:n] == pytest.approx(s0, abs=1e-3)
    assert cable().contacts[-1].part == quadrant()
    # its row picked: Remove takes it off the list, Update off the cable
    O.lay_row(index=W.SECOND)
    assert second()["picked"] and O.lay_show.poll() and not O.lay_move.poll() and not O.lay_side.poll()
    assert O.lay_remove() == {"FINISHED"} and second() is None and O.lay_make() == {"FINISHED"}
    assert len(cable().contacts) == n and second() is None


@pytest.mark.parametrize("turned", [0.7, -2.4])
def test_added_wherever_it_stands_parked_and_turned(blend, turned):
    opened(blend["lay"])
    pose(Quadrant_tip=turned, Quadrant_aft=1.0)
    OW.open_on(sc())
    ob = quadrant()
    q = np.linalg.inv(np.array(ob.matrix_world)) @ np.append(W.groove_point(sc(), ob, 0.06), 1.0)
    O.lay_add(name_=ob.name)                                             # From the list…: the second end's at once
    assert second()["on"] and [r.name for r in W.plan(sc()).rows] == LAY
    assert O.lay_make() == {"FINISHED"} and second()["ready"], sc().fresing.last_message
    pose(Quadrant_tip=0.0, Quadrant_aft=0.0)
    d = np.array(ob.matrix_world.to_3x3()) @ q[:3]                         # (the disc stands from straight up to straight aft)
    assert d[0] < 0.0 < d[2] and abs(abs(d[0]) - d[2]) < 0.05 * d[2]


def test_a_click_on_the_quadrant_is_the_second_end(blend):
    opened(blend["lay"])
    OW.open_on(sc())
    p, ob = W.plan(sc()), quadrant()
    row = W.click(sc(), p, ob, 0, W.groove_point(sc(), ob, 0.06), (0.0, 0.0, 1.0))
    assert row.kind == L.SECOND and row.hit is not None
    p.second, p.picked = row, W.SECOND
    W.touched(p, route=False)
    assert O.lay_make() == {"FINISHED"} and second()["ready"]


def test_a_refused_quadrant_leaves_the_cable_and_says_why(blend, monkeypatch):
    opened(blend["lay"])
    OW.open_on(sc())
    O.lay_find()
    O.lay_second()
    n = len(cable().contacts)

    def no(*_a, **_k):
        raise paths.PathError("'QUADRANT' is not round where it was clicked: click the bottom of its groove")
    monkeypatch.setattr(second_end, "add_later", no)
    assert O.lay_make() == {"FINISHED"}
    assert len(cable().contacts) == n and not second()["on"] and second()["alert"]
    assert second()["says"] == "'QUADRANT' is not round where it was clicked: click the bottom of its groove"


# -- the end: comes off, held, let go -------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def ready(blend):
    """The lay line with its quadrant on, by the window's own buttons."""
    opened(blend["lay"])
    OW.open_on(sc())
    O.lay_find(), O.lay_second()
    assert O.lay_make() == {"FINISHED"}
    path = str(blend["folder"] / "ready.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def test_the_whole_job_with_the_windows_buttons(ready):
    opened(ready)
    OW.open_on(sc())
    assert second()["ready"] and [r.name for r in W.plan(sc()).rows] == LAY      # read back from the cable
    still = [r[:2] for r in rows()[:7]]                                       # (the sea's own numbers come with the first solve)
    # hold before anything is typed; more than there is; the number typed in the window's field
    refused(O.lay_end_hold, "Type first at how many metres paid out the end comes off")
    assert form().end_off == pytest.approx(second_end.metres_wound(sc(), cable()), rel=1e-5) and second()["off"] is None
    form().end_off = 1.0e4
    assert "are wound on" in second()["says"] and second()["alert"] and cable().a_off_at < 0.0
    form().end_off = OFF_AT
    assert cable().a_off_at == pytest.approx(OFF_AT) and form().end_off == pytest.approx(OFF_AT)
    assert "still on the carousel" in second()["says"] and not second()["alert"]
    assert [r[:2] for r in rows()[:7]] == still
    # the end on its way
    refused(O.lay_end_hold, "still on the drum or carousel: pay out")
    pose(**{k.replace(" ", "_"): v for k, v in UNDER.items()})
    assert not second()["alert"]                                             # (another pose: the old refusal is gone)
    pay(15.0)
    assert "runs along the line" in second()["says"]
    assert view()["rows"][1][3] == "–" and view()["rows"][1][5] == "–"         # past the guide sheave
    assert view()["rows"][6][3].startswith("R ")                               # … not past the chute
    refused(O.lay_end_hold, "before 'QUADRANT': pay out that much more")
    assert not O.lay_end_go.poll()
    pay(45.0)
    refused(O.lay_end_hold, "past 'QUADRANT'")
    pay(28.0)
    assert O.lay_end_hold() == {"FINISHED"}
    s = second()
    assert s["held"] == pytest.approx(28.0) and s["held_text"] == "Held by QUADRANT after  28.0 m"
    assert s["bend"].startswith("R 2.4") and s["pull"].endswith("kN") and "holds the end" in s["says"]
    v = view()
    assert all(r[3] == "–" and r[5] == "–" for r in v["rows"][:7]) and v["rows"][7][3].startswith("R ")
    # let go at the frame shown, hold again, not held, never off
    sc().frame_set(120)
    pose(**{k.replace(" ", "_"): v for k, v in UNDER.items()}, **{cable().joint: 28.0})
    assert O.lay_end_go() == {"FINISHED"}, sc().fresing.last_message
    k = str(second_end.holder_index(cable()))
    assert second()["frame"] == 120 == paths.let_go_frame(cable(), "a") == paths.let_go_frame(cable(), k)
    assert second()["go_text"] == "Let go at frame  120" and "is let go" in second()["says"]
    assert O.lay_end_go(again=True) == {"FINISHED"} and second()["frame"] == -1
    # laid again: the quadrant and the metres stay, the hold is gone and that is said
    pose(**{k.replace(" ", "_"): v for k, v in PARKED.items()}, **{cable().joint: 0.0})
    p = W.plan(sc())
    p.layback = 32.0
    W.touched(p)
    assert O.lay_make() == {"FINISHED"}, sc().fresing.last_message
    s = second()
    assert s["ready"] and s["held"] is None and s["off"] == pytest.approx(OFF_AT) and s["says"] == W.HOLD_GONE
    assert cable().contacts[-1].part == quadrant() and [r.name for r in W.plan(sc()).rows] == LAY
    assert O.lay_end_off(never=True) == {"FINISHED"} and second()["off"] is None and cable().a_off_at < 0.0


def test_a_new_name_keeps_the_hold_and_unhold_frees_it(ready):
    opened(ready)
    OW.open_on(sc())
    form().end_off = OFF_AT
    pose(**{k.replace(" ", "_"): v for k, v in UNDER.items()}, **{cable().joint: 28.0})
    assert O.lay_end_hold() == {"FINISHED"}
    form().cable_name = "Export cable"
    assert O.lay_make() == {"FINISHED"} and W.shown(sc()) == "Export cable"
    assert second()["held"] == pytest.approx(28.0)
    assert O.lay_end_hold(free=True) == {"FINISHED"} and second()["held"] is None and second()["off"] == pytest.approx(OFF_AT)


def test_the_metres_in_feet(ready, monkeypatch):
    opened(ready)
    OW.open_on(sc())
    monkeypatch.setattr(OW.UF, "shown_unit", lambda kind, stored=None, choice=None: (1.0 / 0.3048, "ft", True))
    form().end_off = 20.0
    assert cable().a_off_at == pytest.approx(6.096, abs=1e-4) and form().end_off == pytest.approx(20.0, abs=1e-3)


def test_a_station_that_left_the_table_shows_a_dash(ready, monkeypatch):
    """The stations the end has run past are not in the table any more: two rollers with one name are still told apart."""
    opened(ready)
    OW.open_on(sc())
    form().end_off = OFF_AT
    pose(**{k.replace(" ", "_"): v for k, v in UNDER.items()}, **{cable().joint: 20.0})
    whole = lay_stations.now(sc(), cable())
    at = max(i for i, st in enumerate(whole["stations"]) if st["name"] == "DECK ROLLER")
    monkeypatch.setattr(lay_stations, "now", lambda *_a: dict(whole, stations=whole["stations"][at:]))
    bends = [r[3] for r in view()["rows"]]
    assert bends[:5] == ["–"] * 5 and bends[5] == "straight" and bends[6].startswith("R ")


# -- the page -------------------------------------------------------------------------------------------------------------

class _Lay:
    """Notes what a draw puts on the page: labels, buttons, fields, in order."""

    def __init__(self, out, on=True):
        object.__setattr__(self, "out", out)
        object.__setattr__(self, "on", on)
        object.__setattr__(self, "enabled", True)

    def _sub(self, *_a, **_k):
        return _Lay(self.out)

    row = column = split = box = _sub

    def __setattr__(self, k, v):
        object.__setattr__(self, k, v)

    def label(self, text="", icon="NONE", **_k):
        self.out.append(("label", text))

    def separator(self, **_k):
        pass

    def prop(self, _data, name, **_k):
        self.out.append(("prop", name))

    def operator(self, idname, text=None, **_k):
        self.out.append(("op", idname))
        return type("P", (), {})()


def drawn_page():
    out = []
    UW.draw(_Lay(out), bpy.context, form())
    return out


def block(out):
    a = next(i for i, x in enumerate(out) if x[1].startswith("The end comes off after"))
    return out[a:]


def test_the_block_is_always_whole(blend, ready, monkeypatch):
    """Three rows and two lines of words, whatever the end does, in the narrowest window: nothing under them moves."""
    def chars(_context, inset=0):
        return int((520 - 34 - inset) / 6.6)
    monkeypatch.setattr(UW, "_chars_per_line", chars)
    monkeypatch.setattr(ui, "_chars_per_line", chars)
    opened(blend["lay"])
    OW.open_on(sc())
    assert not any("lay_end" in x[1] or x[1] == "end_off" for x in drawn_page())
    O.lay_find()
    want = [x[1] for x in block(drawn_page()) if x[0] != "label"]
    assert want[:7] == ["end_off", "fresing.lay_end_off", "fresing.lay_end_hold", "fresing.lay_end_hold", "fresing.lay_end_go",
                        "fresing.lay_end_go", "fresing.lay_fix"]
    page = drawn_page()
    text = [x[1] for x in page]
    assert text.index("fresing.lay_second") > max(i for i, x in enumerate(page) if x[1] == "7")     # behind the chute …
    assert text.index("fresing.lay_second") < text.index("8")                                     # … before the sea
    opened(ready)
    OW.open_on(sc())
    sizes = [len(block(drawn_page()))]
    form().end_off = OFF_AT
    for metres in (0.0, 15.0, 28.0):
        pose(**{k.replace(" ", "_"): v for k, v in UNDER.items()}, **{cable().joint: metres})
        O.lay_end_hold()
        sizes.append(len(block(drawn_page())))
    assert second()["held"] is not None and len(set(sizes)) == 1


def test_undo_steps_and_tooltips_declared():
    for cls in (OW.FRESING_OT_lay_end_off, OW.FRESING_OT_lay_end_hold, OW.FRESING_OT_lay_end_go, OW.FRESING_OT_lay_make):
        assert "UNDO" in cls.bl_options
    assert "UNDO" not in OW.FRESING_OT_lay_second.bl_options                  # (only the window's own list)
    for cls, prop in ((OW.FRESING_OT_lay_end_off, "never"), (OW.FRESING_OT_lay_end_hold, "free"),
                      (OW.FRESING_OT_lay_end_go, "again")):
        a, b = (cls.description(bpy.context, type("P", (), {prop: v})()) for v in (False, True))
        assert a != b and "\n" not in a + b
