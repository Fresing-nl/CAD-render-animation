"""Task 0624c: the view tools for mezzanines, stairs and floor markings (blender/ops_maker_mezz.py) in Blender as a
Python module. Each tool's own ``invoke`` / ``modal`` runs here on made-up events (``Tool``: the floor point is given,
the window parts are stood in for), so what is checked is the tool's code:

* each tool makes exactly the dict 0624a's call makes for the same input (a second scene, the call made directly);
* one undo step per finished change, and Ctrl+Z after it takes exactly that change away (no crash);
* Ctrl+Z is swallowed while something is pending (a first corner, a drag, a half-drawn chain) – nothing has changed;
* Esc drops what is pending, a second Esc stops; a dragged deck changes the project once, at the release.

The same tools by simulated clicks in the real app: ``tools/ui_test_maker_mezz.py``.

    ~/venv/bin/python -m pytest -q tests/test_ops_maker_mezz.py
"""

from __future__ import annotations

import json
import types

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_mezz_view as V  # noqa: E402

MPP = 0.02                                   # metres a pixel spans in the made-up view (12 px = 0.24 m)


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
    from fresing_render.blender import maker_workshop, maker_workshop_draw, ops_maker_mezz
    return maker_workshop, maker_workshop_draw, ops_maker_mezz


def _scene():
    from fresing_render.blender import workspaces
    MW, DR, _O = _mods()
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    MW.forget()
    DR.release(everything=True)
    sc = bpy.context.scene
    MW.new_from(sc, W.example())
    bpy.ops.ed.undo_push(message="made")
    return sc


class Ev:
    def __init__(self, type, value="PRESS", at=None, ctrl=False):
        self.type, self.value, self.at, self.ctrl = type, value, at, ctrl
        self.oskey = self.shift = self.alt = False


class Tool:
    """The operator's own functions on a plain object: ``floor`` reads the made-up event's floor point."""

    def __init__(self, cls, **props):
        object.__setattr__(self, "_cls", cls)
        for k, v in props.items():
            object.__setattr__(self, k, v)
        self.reports = []

    def __getattr__(self, name):
        for k in self._cls.__mro__:
            if k.__module__.startswith("bpy"):
                continue
            if name in k.__dict__:
                v = k.__dict__[name]
                return types.MethodType(v, self) if isinstance(v, types.FunctionType) else v
        raise AttributeError(name)

    def start_tool(self, context):
        _mods()[1].hold(self.WHO)
        return {"RUNNING_MODAL"}

    def gone(self):
        return False

    def floor(self, context, event):
        return None if event.at is None else (event.at[0], event.at[1], MPP)

    def report(self, kind, text):
        self.reports.append(text)

    def run(self, *events):
        out = None
        for e in events:
            out = self.modal(bpy.context, e)
        return out


def click(p, ctrl=False):
    return [Ev("MOUSEMOVE", "NOTHING", p, ctrl), Ev("LEFTMOUSE", "PRESS", p, ctrl), Ev("LEFTMOUSE", "RELEASE", p, ctrl)]


def key(t, value="PRESS", ctrl=False):
    return Ev(t, value, None, ctrl)


def _data(sc) -> dict:
    MW = _mods()[0]
    MW.forget()
    return json.loads(MW.state(sc).workshop)


def _undo():
    bpy.ops.ed.undo()
    _mods()[0].forget()
    return bpy.context.scene


def _open(cls, **props):
    t = Tool(cls, **props)
    assert t.invoke(bpy.context, key("NONE")) == {"RUNNING_MODAL"}
    return t


# ------------------------------------------------------------------------------------------------- Draw mezzanine

A, B = (0.17, 16.85), (14.13, 21.83)          # near the hall's left face and its back-left … caught on the faces


def test_draw_mezzanine_makes_what_add_mezzanine_makes_and_one_undo_takes_it_away():
    MW, DR, O = _mods()
    sc = _scene()
    t = _open(O.FRESING_OT_ws_mezzanine)
    t.run(*click(A))
    assert t._a is not None and DR.DRAW["clicks"]
    t.run(Ev("MOUSEMOVE", "NOTHING", B))
    assert len(DR.DRAW["mezz"]) == 1 and len(DR.DRAW["mezz"][0]) == 4
    t.run(*click(B))
    got = _data(sc)["mezzanines"]
    assert len(got) == 1 and MW.state(sc).pick == "mezzanine m1"
    assert "mezzanine m1" in MW.objects(sc)
    # the same from the call itself
    sn = V.Snapper(W.example())
    a, b = sn.snap(A, 12 * MPP), sn.snap(B, 12 * MPP)
    sc2 = _scene()
    rid, settings = V.from_corners(MW.get(sc2), a.point, b.point, a.along)
    MW.add_mezzanine(sc2, rid, **settings)
    assert _data(sc2)["mezzanines"] == got
    # Ctrl+Z after the tool's step: no mezzanine, no object
    sc = _scene()
    t = _open(O.FRESING_OT_ws_mezzanine)
    t.run(*click(A), *click(B))
    assert len(_data(sc)["mezzanines"]) == 1
    assert t.run(key("Z", ctrl=True)) == {"PASS_THROUGH"}
    sc = _undo()
    assert _data(sc)["mezzanines"] == [] and "mezzanine m1" not in MW.objects(sc)
    assert t.run(key("ESC")) == {"FINISHED"}


def test_ctrl_z_is_swallowed_while_the_first_corner_is_down_and_esc_drops_it():
    MW, DR, O = _mods()
    sc = _scene()
    text = MW.state(sc).workshop
    t = _open(O.FRESING_OT_ws_mezzanine)
    t.run(*click(A))
    assert t.run(key("Z", ctrl=True)) == {"RUNNING_MODAL"}
    assert t.run(key("ESC")) == {"RUNNING_MODAL"} and t._a is None and not DR.DRAW["clicks"]
    assert t.run(key("ESC")) == {"CANCELLED"} and MW.state(sc).workshop == text


def test_a_deck_outside_the_rooms_is_refused_and_nothing_changes():
    MW, DR, O = _mods()
    sc = _scene()
    text = MW.state(sc).workshop
    t = _open(O.FRESING_OT_ws_mezzanine)
    t.run(*click((50.0, 50.0)), *click((55.0, 53.0)))
    assert MW.state(sc).workshop == text
    from fresing_render.blender import maker_window
    assert maker_window.HELP["bad"] and "in a room" in maker_window.HELP["text"]


def test_a_deck_dragged_moves_once_at_the_release_with_one_undo_step():
    MW, DR, O = _mods()
    sc = _scene()
    MW.add_mezzanine(sc, "hall", x=10.0, y=10.0, length=4.0, depth=2.0, stairs=[])
    bpy.ops.ed.undo_push(message="mezzanine")
    text = MW.state(sc).workshop
    t = _open(O.FRESING_OT_ws_mezzanine)
    t.run(Ev("MOUSEMOVE", "NOTHING", (10.5, 10.2)), Ev("LEFTMOUSE", "PRESS", (10.5, 10.2)))
    assert t._drag is not None and MW.state(sc).pick == "mezzanine m1"
    for k in range(1, 6):
        t.run(Ev("MOUSEMOVE", "NOTHING", (10.5 + k, 10.2)))
        assert MW.state(sc).workshop == text                       # nothing changes while the mouse moves
    assert DR.DRAW["mezz"]
    assert t.run(key("Z", ctrl=True)) == {"RUNNING_MODAL"}
    t.run(Ev("LEFTMOUSE", "RELEASE", (15.5, 10.2)))
    d = _data(sc)["mezzanines"][0]
    assert (d["x"], d["y"]) == pytest.approx((15.0, 10.0))
    sc = _undo()
    d = _data(sc)["mezzanines"][0]
    assert (d["x"], d["y"]) == pytest.approx((10.0, 10.0))


def test_esc_puts_a_dragged_deck_back_unchanged():
    MW, DR, O = _mods()
    sc = _scene()
    MW.add_mezzanine(sc, "hall", x=10.0, y=10.0, length=4.0, depth=2.0, stairs=[])
    text = MW.state(sc).workshop
    t = _open(O.FRESING_OT_ws_mezzanine)
    t.run(Ev("LEFTMOUSE", "PRESS", (10.0, 10.0)), Ev("MOUSEMOVE", "NOTHING", (13.0, 11.0)))
    t.run(key("ESC"))
    t.run(Ev("LEFTMOUSE", "RELEASE", (13.0, 11.0)))
    assert MW.state(sc).workshop == text and not DR.DRAW["mezz"]


# ------------------------------------------------------------------------------------------------------ Add stair

def test_add_stair_makes_what_add_stair_makes_tab_turns_it_and_undo_takes_it_away():
    MW, DR, O = _mods()
    sc = _scene()
    MW.add_mezzanine(sc, "hall", x=7.15, y=19.35, length=14.0, depth=5.0, stairs=[])
    bpy.ops.ed.undo_push(message="mezzanine")
    t = _open(O.FRESING_OT_ws_stair, width=1.0)
    t.run(Ev("MOUSEMOVE", "NOTHING", (13.9, 16.8)))
    assert DR.DRAW["stair"] is not None and not DR.DRAW["stair"][1]
    t.run(key("TAB"))
    assert t._run == 1 and len(DR.DRAW["stair"][0]) == 2              # along the edge: flight + landing
    t.run(key("TAB"), key("TAB"))
    t.run(*click((5.03, 16.8)))
    got = _data(sc)["mezzanines"][0]["stairs"]
    assert got == [{"edge": "front", "at": pytest.approx(-2.1), "width": 1.0, "run": "out"}]
    sc2 = _scene()
    MW.add_mezzanine(sc2, "hall", x=7.15, y=19.35, length=14.0, depth=5.0, stairs=[])
    MW.add_stair(sc2, "m1", **V.stair_at(MW.get(sc2), (5.03, 16.8), 12 * MPP).stair)
    assert _data(sc2)["mezzanines"][0]["stairs"] == got
    sc = _scene()
    MW.add_mezzanine(sc, "hall", x=7.15, y=19.35, length=14.0, depth=5.0, stairs=[])
    bpy.ops.ed.undo_push(message="mezzanine")
    t = _open(O.FRESING_OT_ws_stair, width=1.0)
    t.run(*click((5.03, 16.8)))
    assert len(_data(sc)["mezzanines"][0]["stairs"]) == 1
    sc = _undo()
    assert _data(sc)["mezzanines"][0]["stairs"] == []


def test_a_stair_into_a_wall_is_not_put_and_says_why():
    MW, DR, O = _mods()
    sc = _scene()
    MW.add_mezzanine(sc, "hall", x=7.15, y=19.35, length=14.0, depth=5.0, stairs=[])
    text = MW.state(sc).workshop
    t = _open(O.FRESING_OT_ws_stair, width=1.0)
    t.run(*click((5.0, 21.8)))
    from fresing_render.blender import maker_window
    assert MW.state(sc).workshop == text and DR.DRAW["stair"][1]
    assert maker_window.HELP["bad"] and "runs into the wall from" in maker_window.HELP["text"]


def test_add_stair_waits_for_a_mezzanine():
    MW, DR, O = _mods()
    _scene()
    t = Tool(O.FRESING_OT_ws_stair, width=1.0)
    assert t.invoke(bpy.context, key("NONE")) == {"CANCELLED"} and t.reports


# ------------------------------------------------------------------------------------------------- Draw marking

WALK = [(2.0, 3.0), (20.0, 3.0), (20.0, 10.0)]


def test_draw_marking_makes_what_add_marking_makes_and_undo_takes_it_away():
    MW, DR, O = _mods()
    sc = _scene()
    t = _open(O.FRESING_OT_ws_marking, kind="walkway")
    for p in WALK:
        t.run(*click(p))
    assert len(DR.DRAW["paths"]) == 3
    assert t.run(key("Z", ctrl=True)) == {"RUNNING_MODAL"}            # a chain is half drawn
    t.run(key("RET"))
    got = _data(sc)["markings"]
    assert len(got) == 1 and MW.state(sc).pick == "marking mk1"
    sc2 = _scene()
    MW.add_marking(sc2, "walkway", [list(p) for p in WALK])
    assert _data(sc2)["markings"] == got
    sc = _scene()
    t = _open(O.FRESING_OT_ws_marking, kind="walkway")
    for p in WALK:
        t.run(*click(p))
    t.run(key("RET"))
    assert t.run(key("Z", ctrl=True)) == {"PASS_THROUGH"}
    sc = _undo()
    assert _data(sc)["markings"] == [] and "markings" not in MW.objects(sc)


def test_a_click_on_the_first_point_closes_a_hatched_area():
    MW, DR, O = _mods()
    sc = _scene()
    t = _open(O.FRESING_OT_ws_marking, kind="hatch")
    for p in ((4.0, 4.0), (10.0, 4.0), (10.0, 8.0), (4.05, 4.03)):
        t.run(*click(p))
    got = _data(sc)["markings"]
    assert len(got) == 1 and got[0]["kind"] == "hatch" and len(got[0]["points"]) == 3


def test_a_click_on_the_last_point_again_ends_a_line():
    MW, DR, O = _mods()
    sc = _scene()
    t = _open(O.FRESING_OT_ws_marking, kind="line")
    t.run(*click((3.0, 3.0)), *click((8.0, 3.0)), *click((8.05, 3.0)))
    got = _data(sc)["markings"]
    assert len(got) == 1 and got[0]["points"] == [[3.0, 3.0], [8.0, 3.0]]


def test_a_double_click_ends_a_line():
    MW, DR, O = _mods()
    sc = _scene()
    t = _open(O.FRESING_OT_ws_marking, kind="line")
    t.run(*click((3.0, 3.0)), *click((8.0, 3.0)), Ev("LEFTMOUSE", "DOUBLE_CLICK", (8.0, 3.0)))
    got = _data(sc)["markings"]
    assert len(got) == 1 and got[0]["points"] == [[3.0, 3.0], [8.0, 3.0]] and "closed" not in got[0]


def test_backspace_esc_and_too_few_points():
    MW, DR, O = _mods()
    sc = _scene()
    text = MW.state(sc).workshop
    t = _open(O.FRESING_OT_ws_marking, kind="zone")
    t.run(*click((3.0, 3.0)), *click((8.0, 3.0)))
    t.run(key("RET"))
    assert MW.state(sc).workshop == text                              # a zone needs three points
    t.run(key("BACK_SPACE"))
    assert len(t._chain.points) == 1
    assert t.run(key("ESC")) == {"RUNNING_MODAL"} and not t._chain.points
    assert t.run(key("ESC")) == {"CANCELLED"} and MW.state(sc).workshop == text


def test_the_tools_drawing_goes_when_they_stop():
    MW, DR, O = _mods()
    _scene()
    t = _open(O.FRESING_OT_ws_marking, kind="line")
    t.run(*click((3.0, 3.0)), Ev("MOUSEMOVE", "NOTHING", (6.0, 3.0)))
    assert DR.DRAW["paths"] and DR.active()
    t.run(key("ESC"), key("ESC"))
    assert not DR.DRAW["paths"] and not DR.active()
