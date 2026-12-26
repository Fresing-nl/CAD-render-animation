"""Task 0620c: the Workshop tab's page, steps 2–7 (blender/ui_maker_workshop.py) – drawn with a fake layout (Blender as
a Python module): every field and operator it names exists, each step with each kind of pick, ONE step open at a time
(a new pick opens its step), a button whose operator is not registered yet is drawn greyed, the problems line is always
there, a row of the rooms' list picks its room, and the page's draw stays under 5 ms with a 40-room workshop.

    ~/venv/bin/python -m pytest -q tests/test_ui_maker_workshop.py
"""

from __future__ import annotations

import time

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import workshop as W  # noqa: E402

from test_blender import FakeLayout  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _P():
    from fresing_render.blender import ui_maker_workshop
    return ui_maker_workshop


def _MW():
    from fresing_render.blender import maker_workshop
    return maker_workshop


class Recorder(FakeLayout):
    """FakeLayout that also keeps every label text and operator id drawn (shared by its children)."""

    def __init__(self, errors, seen=None):
        super().__init__(errors)
        self.seen = seen if seen is not None else {"labels": [], "ops": [], "props": []}
        self.enabled = True
        self.alert = False
        self.use_property_split = False
        self.use_property_decorate = False
        self.ui_units_x = 0
        self.scale_x = 1

    def _child(self, *a, **k):
        return Recorder(self.errors, self.seen)

    row = column = box = split = grid_flow = _child

    def label(self, *a, text="", **k):
        self.seen["labels"].append(text)

    def prop(self, data, name, *a, **k):
        super().prop(data, name, *a, **k)
        self.seen["props"].append(name)

    def operator(self, idname, *a, **k):
        self.seen["ops"].append((idname, k.get("text", ""), self.enabled))
        return super().operator(idname, *a, **k)


def _scene(ws=None, mode="MORE"):
    from fresing_render.blender import ui, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    _MW().forget()
    _P().forget()
    ui.FOLDS.clear()
    sc = bpy.context.scene
    sc.fresing.maker.mode = mode
    if ws is not None:
        _MW().put(sc, ws)                  # the settings only: the page reads them, nothing has to be built
    return sc


def _draw():
    errors = []
    lay = Recorder(errors)
    _P().one_open(bpy.context.scene)
    _P().draw(lay, bpy.context)
    assert not errors, errors
    return lay.seen


def _draw_window():
    from fresing_render.blender import ui_maker
    errors = []
    lay = Recorder(errors)
    ui_maker.draw_window(lay, bpy.context)
    assert not errors, errors
    return lay.seen


def _open(key):
    from fresing_render.blender import ui
    ui.fold_set(_P().FOLD + key, True)


def test_no_workshop_more_and_simple():
    sc = _scene()
    seen = _draw_window()
    assert "No workshop yet" in seen["labels"]
    assert "2  Walls" not in seen["labels"]              # the step titles are fold buttons, not labels
    titles = [t for _i, t, _e in seen["ops"] if t.split(" ")[0].isdigit()]
    assert titles == ["1  Floor plan", "2  Walls", "3  Rooms", "4  Doors and windows", "5  Columns", "6  Cranes",
                      "7  Mezzanines", "8  Floor markings", "9  The machine", "10  Building"], titles
    # task 0623b: 6 Cranes; task 0624b: 7 Mezzanines, 8 Floor markings
    steps = _P().open_steps(sc)
    assert steps["plan"] and sum(steps.values()) == 1          # no workshop yet: 1 Floor plan is the open step
    sc.fresing.maker.mode = "SIMPLE"
    seen = _draw_window()
    assert "No workshop yet" in seen["labels"]
    assert not any(t.startswith("3 ") for _i, t, _e in seen["ops"])


def test_every_step_with_every_pick_draws():
    ws = W.example()
    sc = _scene(ws)
    mk = sc.fresing.maker
    picks = ["", f"room {ws.rooms[0].id}", f"wall {ws.walls[0].id}", f"corner {next(iter(ws.nodes))}",
             f"opening {ws.openings[0].id}"]
    if ws.columns:
        picks.append(f"column {ws.columns[0].id}")
    for pick in picks:
        mk.pick = pick
        _draw()                                            # a new pick opens its step first
        props = set()
        for _n, key, _t in _P().STEPS[1:]:
            _open(key)
            props |= set(_draw()["props"])
            assert _P().open_steps(bpy.context.scene)[key]
        seen = {"props": props}
        kind = pick.partition(" ")[0]
        if kind == "room":
            assert {"room_eaves", "room_roof", "room_pitch", "room_lamps", "room_columns"} <= set(seen["props"])
        if kind == "wall":
            assert {"wall_thickness", "wall_height", "wall_plinth"} <= set(seen["props"])
        if kind == "opening":
            assert {"opening_width", "opening_at", "opening_flip", "door_hand", "door_hood", "door_style",
                    "door_swing"} <= set(seen["props"])          # task 0622b: always there, greyed when not used
        if kind == "corner":
            assert {"corner_x", "corner_y"} <= set(seen["props"])
    # the step states on the title rows
    assert _P().state_of(sc, ws, "walls") == f"{len(ws.walls)} walls"
    assert _P().state_of(sc, ws, "rooms") == f"{len(ws.rooms)} rooms"
    assert _P().state_of(sc, ws, "building") == "Full"



def test_open_the_doors_is_drawn_under_the_openings():
    """Task 0622d: step 4 draws Open the doors under the list of openings, whatever is picked (greyed by its poll when
    the workshop has no doors that open – the settings alone are stored here: nothing is built)."""
    sc = _scene(W.example())
    sc.fresing.maker.pick = "opening o1"                  # a pick opens its step
    ops = [i for i, _t, _e in _draw()["ops"]]
    assert "fresing.maker_open_doors" in ops, ops

def test_one_step_open_and_a_pick_opens_its_step():
    from fresing_render.blender import ui
    ws = W.example()
    sc = _scene(ws)
    _draw()
    assert [k for k, on in _P().open_steps(bpy.context.scene).items() if on] == ["walls"]
    _open("building")                                      # the user opens 7: 2 closes
    _draw()
    assert [k for k, on in _P().open_steps(bpy.context.scene).items() if on] == ["building"]
    sc.fresing.maker.pick = f"opening {ws.openings[0].id}"   # a click on a door in the view
    _draw()
    assert [k for k, on in _P().open_steps(bpy.context.scene).items() if on] == ["openings"]
    ui.fold_set(_P().FOLD + "openings", False)            # closing it leaves none open
    _draw()
    assert not any(_P().open_steps(bpy.context.scene).values())
    sc.fresing.maker.pick = f"room {ws.rooms[1].id}"
    _draw()
    assert [k for k, on in _P().open_steps(bpy.context.scene).items() if on] == ["rooms"]
    _open("plan")                                          # 1 Floor plan is one of the group too
    _draw_window()
    assert [k for k, on in _P().open_steps(bpy.context.scene).items() if on] == ["plan"]


def test_picked_settings_write_the_text():
    ws = W.example()
    sc = _scene(ws)
    mk = sc.fresing.maker
    r = ws.rooms[0]
    bpy.ops.fresing.ws_show(what=f"room {r.id}")
    assert mk.pick == f"room {r.id}"
    mk.room_eaves = 7.5                                    # the field the page draws
    assert _MW().get(sc).room(r.id).eaves == pytest.approx(7.5)
    bpy.ops.fresing.ws_show(what=f"room {r.id}")           # the picked row again: picks nothing
    assert mk.pick == ""
    assert bpy.ops.fresing.ws_show(what="nonsense x") == {"CANCELLED"}


def test_a_button_not_registered_yet_is_greyed():
    sc = _scene(W.example())
    _P()._HAVE.clear()
    seen = _draw()
    have = _P().have("fresing.ws_draw")
    drawn = [(i, e) for i, t, e in seen["ops"] if t == "Draw walls"]
    if have:
        assert drawn == [("fresing.ws_draw", True)]
    else:
        assert drawn == [("fresing.ws_later", False)]
        txt = bpy.ops.fresing.ws_later.get_rna_type()
        assert txt is not None

    class Dummy(bpy.types.Operator):
        """Test stand-in"""
        bl_idname = "fresing.ws_column"
        bl_label = "Add column"

        def execute(self, context):
            return {"FINISHED"}

    registered = not _P().have("fresing.ws_column")
    if registered:
        bpy.utils.register_class(Dummy)
    try:
        _open("columns")
        seen = _draw()
        assert ("fresing.ws_column", "Add column", True) in seen["ops"]
    finally:
        if registered:
            bpy.utils.unregister_class(Dummy)
            _P()._HAVE.clear()


def test_the_problems_line_is_always_there():
    ws = W.example()
    sc = _scene(ws)
    seen = _draw()
    assert _MW().problem_line(sc) in seen["labels"]
    sc.fresing.maker.workshop = '{"format": 999}'          # a newer app's settings: one sentence, never a traceback
    seen = _draw()
    assert any("workshop" in t.lower() for t in seen["labels"]), seen["labels"]


def _grid(nx=8, ny=5, cell=10.0):
    ws = W.Workshop(name="Grid")
    ids = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            ids[i, j] = ws.add_node(i * cell, j * cell)
    for i in range(nx + 1):
        for j in range(ny + 1):
            if i < nx:
                ws.add_wall(ids[i, j], ids[i + 1, j], sync=False)
            if j < ny:
                ws.add_wall(ids[i, j], ids[i, j + 1], sync=False)
    ws.sync_rooms()
    return ws


def test_draw_time_with_40_rooms():
    ws = _grid()
    assert len(ws.rooms) == 40
    sc = _scene(ws)
    sc.fresing.maker.pick = f"room {ws.rooms[-1].id}"
    _draw()                                                # the first draw reads the text once
    times = []
    for _ in range(20):
        t0 = time.perf_counter()
        _draw()
        times.append(time.perf_counter() - t0)
    best = sorted(times)[len(times) // 2]
    print(f"page draw, 40 rooms, rooms step open: median {best * 1000:.2f} ms")
    assert best < 0.005, times
