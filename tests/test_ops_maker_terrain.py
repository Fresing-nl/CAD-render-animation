"""Task 0627b (P2): the Outdoor tab's page and buttons and the brush tool, without the maker window.

``brush_stroke`` (the one function the brush tool, tests and the PC check share) raises, lowers, smooths, flattens,
paints and erases, and depends on the path only; the strength → amount mapping; the modal's keys (Ctrl / Shift, [ ],
the wheel, Esc, a press – moves – release with ONE undo step) driven with made-up events; the page draws in Simple and
More with and without a terrain; every operator and its settings have a tooltip.

``maker_terrain`` (P1) and ``maker_map`` (P3) are written at the same time: these tests put small stand-ins in their
place, so they run on their own; ``test_with_the_real_maker_terrain`` runs the stroke on the real module once it is
there. Blender as a Python module."""

from __future__ import annotations

import sys
import types
from types import SimpleNamespace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _scene():
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    return bpy.context.scene


# --------------------------------------------------------------------------------------------------------------------
# stand-ins for P1's maker_terrain and P3's maker_map

def _stub_terrain():
    m = types.ModuleType("fresing_render.blender.maker_terrain")
    m.live = {}
    m.calls = []
    m.off = False

    def key(scene):
        return scene.name

    m.take_the_floor = lambda scene: ""
    m.problem = lambda scene: ""
    m.collection = lambda scene: None                        # (the Real place line asks it: task 0863c)

    def current(scene):
        return m.live.get(key(scene))

    def make(scene, width, depth, step, centre=None):
        m.calls.append(("make", width, depth, step))
        t = T.Terrain.new(width, depth, step)
        m.live[key(scene)] = t
        return t

    def remove(scene):
        m.calls.append(("remove",))
        return m.live.pop(key(scene), None) is not None

    def update(scene):
        m.calls.append(("update",))
        t = current(scene)
        return len(t.take_dirty()) if t is not None else 0

    def hills(scene, amp, scale, seed, keep_flat):
        m.calls.append(("hills", amp, scale, seed, keep_flat))
        current(scene).hills(amp, scale, seed, float(keep_flat))

    def grow(scene, metres):
        m.calls.append(("grow", metres))
        t = current(scene)
        n = int(-(-metres // (T.TILE * t.step)))
        tx0, ty0, tx1, ty1 = t.tiles
        t.grow((tx0 - n, ty0 - n, tx1 + n, ty1 + n))

    def summary(scene):
        t = current(scene)
        if t is None:
            return ""
        x0, y0, x1, y1 = t.rect
        return f"{x1 - x0:g} × {y1 - y0:g} m · {t.step:g} m"

    m.current, m.make, m.remove, m.update, m.hills, m.grow, m.summary = (current, make, remove, update, hills, grow,
                                                                         summary)
    m.fit_pad = lambda scene: m.calls.append(("fit_pad",)) or True
    m.pad_off = lambda scene: m.off
    m.pad_step = lambda scene: m.step                        # task 0834c: how far the machine stands over its pad, m
    m.step = 0.0
    m.pad_settings = lambda scene: {"margin": 2.0, "slope": 6.0}
    m.set_pad = lambda scene, **kw: m.calls.append(("set_pad", kw))
    m.slot_colour = lambda scene, i: tuple(c / 255 for c in list(T.KINDS.values())[i].colour)
    m.slot_kind = lambda scene, i: current(scene).slots[i].kind if current(scene) else list(T.KINDS)[i]
    m.set_kind = lambda scene, i, kind: current(scene).set_slot(i, kind=kind)
    m.look = {"name": "the app's", "photo": False, "problem": "", "note": "", "offer": ""}     # task 0632
    m.look_info = lambda scene, i: dict(m.look)
    m.app_look = lambda scene, i: m.calls.append(("app_look", i)) or True
    return m


@pytest.fixture()
def mt(monkeypatch):
    from fresing_render import blender
    m = _stub_terrain()
    mp = types.ModuleType("fresing_render.blender.maker_map")
    mp.mode = "3D"
    mp.view = lambda scene: mp.mode
    mp.set_view = lambda scene, mode: setattr(mp, "mode", mode)
    for name, mod in (("maker_terrain", m), ("maker_map", mp)):
        monkeypatch.setitem(sys.modules, f"fresing_render.blender.{name}", mod)
        monkeypatch.setattr(blender, name, mod, raising=False)
    return m


def _ops():
    from fresing_render.blender import ops_maker_terrain
    return ops_maker_terrain


def _made(mt, size=60.0, step=0.5):
    sc = _scene()
    t = mt.make(sc, size, size, step)
    t.take_dirty()
    return sc, t


# --------------------------------------------------------------------------------------------------------------------
# brush_stroke

LINE = [(-4.0, 0.0), (4.0, 0.0)]


def test_raise_and_lower_follow_the_stroke(mt):
    O = _ops()
    sc, t = _made(mt)
    n = O.brush_stroke(sc, LINE, brush="RAISE")
    assert n == 5                                         # 8 m at 0.25 x 8 m = 2 m apart: 0, 2, 4, 6, 8
    mid = float(t.height(0.0, 0.0))
    assert 0.4 < mid < 1.2, mid                           # visible but gentle (the top of ops_maker_terrain)
    assert float(t.height(25.0, 25.0)) == 0.0             # far away: untouched
    assert float(t.height(0.0, 6.0)) < mid                # the soft edge falls off
    assert mt.calls.count(("update",)) == 1               # the tiles written once, at the end
    O.brush_stroke(sc, LINE, brush="LOWER")
    assert abs(float(t.height(0.0, 0.0))) < 1e-5          # lower is raise's exact opposite


def test_a_path_cut_into_more_points_gives_the_same_ground(mt):
    O = _ops()
    sc, t = _made(mt)
    path = [(-10.0, -3.0), (2.0, 5.0), (12.0, 1.0)]
    n1 = O.brush_stroke(sc, path, brush="RAISE")
    a = t.base.copy()
    sc2, t2 = _made(mt)
    fine = []
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        for k in range(17):
            fine.append((ax + (bx - ax) * k / 17, ay + (by - ay) * k / 17))
    fine.append(path[-1])
    n2 = O.brush_stroke(sc2, fine, brush="RAISE")
    assert n1 == n2
    assert np.allclose(a, t2.base, atol=1e-6)


def test_pressure_scales_a_raise(mt):
    O = _ops()
    sc, t = _made(mt)
    O.brush_stroke(sc, LINE, brush="RAISE", pressures=[1.0, 1.0])
    full = float(t.height(0.0, 0.0))
    sc, t = _made(mt)
    O.brush_stroke(sc, LINE, brush="RAISE", pressures=[0.5, 0.5])
    assert float(t.height(0.0, 0.0)) == pytest.approx(full / 2, rel=1e-5)
    with pytest.raises(T.TerrainError):
        O.brush_stroke(sc, LINE, pressures=[1.0])


def test_smooth_evens_out_bumps(mt):
    O = _ops()
    sc, t = _made(mt)
    t.dab("roughen", 0.0, 0.0, 3.0, 1.0)                  # bumps about 1 m across

    def rough():
        w = t.window(-4, -4, 4, 4)
        b = t.base[w].astype(np.float64)
        return float(np.abs(b[1:-1, 1:-1] * 4 - b[:-2, 1:-1] - b[2:, 1:-1] - b[1:-1, :-2] - b[1:-1, 2:]).mean())

    before = rough()
    assert before > 0
    O.brush_stroke(sc, LINE, brush="SMOOTH")              # the default strength
    assert rough() < 0.5 * before


def test_flatten_goes_to_the_height_where_the_stroke_starts(mt):
    O = _ops()
    sc, t = _made(mt)
    t.hills(4.0, 20.0, 5, 0.0)
    z0 = float(t.height(*LINE[0]))
    far = (0.0, 0.0)
    gap0 = abs(float(t.height(*far)) - z0)
    for _ in range(4):
        O.brush_stroke(sc, LINE, brush="FLATTEN", strength=1.0)
    assert abs(float(t.height(*far)) - z0) < 0.25 * gap0 + 1e-3
    # a typed height wins over the press
    o = sc.fresing.maker.outdoor
    o.flatten_typed, o.flatten_height = True, 2.0
    for _ in range(4):
        O.brush_stroke(sc, LINE, brush="FLATTEN", strength=1.0)
    assert float(t.height(0.0, 0.0)) == pytest.approx(2.0, abs=0.15)


def test_reset_brings_the_ground_back_to_the_floor(mt):
    O = _ops()
    sc, t = _made(mt)
    O.brush_stroke(sc, LINE, brush="RAISE", strength=1.0)
    up = float(t.height(0.0, 0.0))
    O.brush_stroke(sc, LINE, brush="RESET", strength=1.0)
    assert 0.0 <= float(t.height(0.0, 0.0)) < 0.5 * up


def test_paint_and_erase(mt):
    O = _ops()
    sc, t = _made(mt)
    sc.fresing.maker.outdoor.slot = 3
    O.brush_stroke(sc, LINE, brush="PAINT")
    s = t.shares_at(np.array([0.0]), np.array([0.0]))[0]
    assert s[3] > 0.95, s                                # strength 0.5 paints the middle line fully
    assert t.shares_at(np.array([25.0]), np.array([25.0]))[0][0] == pytest.approx(1.0)
    assert np.allclose(t.paint.sum(0), 1.0, atol=1e-5)
    O.brush_stroke(sc, LINE, brush="ERASE")
    assert t.shares_at(np.array([0.0]), np.array([0.0]))[0][0] > 0.95
    assert float(np.abs(t.base).max()) == 0.0           # paint never moves the ground


def test_no_terrain_is_said_in_words(mt):
    O = _ops()
    sc = _scene()
    with pytest.raises(T.TerrainError, match="Make terrain"):
        O.brush_stroke(sc, LINE)
    assert O.brush_stroke.__doc__


def test_strength_maps_to_the_cores_amount():
    O = _ops()
    t = T.Terrain.new(40, 40, 0.5)
    kw = dict(hardness=0.0, spacing=0.25)
    assert O.Painter(t, "RAISE", 8.0, 0.5, **kw).amount() == pytest.approx(0.2)        # metres a dab
    assert O.Painter(t, "LOWER", 8.0, 0.5, **kw).amount(0.5) == pytest.approx(0.1)
    assert O.Painter(t, "ROUGHEN", 8.0, 0.5, **kw).amount() == pytest.approx(0.1)
    for b in ("FLATTEN", "RESET"):
        assert O.Painter(t, b, 8.0, 0.5, **kw).amount() == pytest.approx(0.125)        # a share a dab
    assert O.Painter(t, "SMOOTH", 8.0, 0.5, **kw).amount() == pytest.approx(0.5)
    assert O.Painter(t, "PAINT", 8.0, 0.5, **kw).amount() == pytest.approx(0.5)
    assert O.Painter(t, "SMOOTH", 8.0, 1.0, hardness=0, spacing=2.0).amount() == 1.0   # never above 1
    # the same stroke with half the spacing raises the same (per metre of path), within the soft edge's sampling
    a = T.Terrain.new(40, 40, 0.5)
    b = T.Terrain.new(40, 40, 0.5)
    for tt, sp in ((a, 0.25), (b, 0.125)):
        p = O.Painter(tt, "RAISE", 8.0, 0.5, hardness=0.0, spacing=sp)
        for x in np.linspace(-8, 8, 33):
            p.stroke.to(float(x), 0.0)
    assert float(b.height(0.0, 0.0)) == pytest.approx(float(a.height(0.0, 0.0)), rel=0.05)
    with pytest.raises(T.TerrainError):
        O.Painter(t, "BLUR", 8.0, 0.5)


def test_the_keys_held_pick_the_brush():
    O = _ops()
    assert O.brush_for("RAISE", False, False) == "RAISE"
    assert O.brush_for("RAISE", True, False) == "LOWER"
    assert O.brush_for("LOWER", True, False) == "RAISE"
    assert O.brush_for("RAISE", False, True) == "SMOOTH"
    assert O.brush_for("FLATTEN", True, True) == "SMOOTH"
    assert O.brush_for("FLATTEN", True, False) == "FLATTEN"
    assert O.brush_for("PAINT", True, False) == "ERASE"
    assert O.brush_for("ERASE", True, False) == "PAINT"
    assert O.brush_for("PAINT", False, True) == "PAINT"            # Shift smooths only a shape brush
    assert O.resized(8.0, "RIGHT_BRACKET") == pytest.approx(10.0)
    assert O.resized(10.0, "LEFT_BRACKET") == pytest.approx(8.0)
    assert O.resized(0.25, "LEFT_BRACKET") == 0.25 and O.resized(200.0, "RIGHT_BRACKET") == 200.0


def test_the_planned_points_and_warning_match_the_core():
    O = _ops()
    for w, d, step in ((120, 120, 0.5), (250, 250, 0.5), (500, 300, 1.0), (1000, 1000, 0.25)):
        assert O.planned_points(w, d, step) == T.Terrain.new(w, d, step).points if w * d / step ** 2 < 3e6 \
            else O.planned_points(w, d, step) > T.POINT_BUDGET
    assert O.planned_warning(1000) == ""
    assert "million points" in O.planned_warning(T.POINT_BUDGET + 1)


# --------------------------------------------------------------------------------------------------------------------
# the modal, driven with made-up events

class _Area:
    def as_pointer(self):
        return 1

    spaces = SimpleNamespace(active=SimpleNamespace())


def _ev(kind, value="PRESS", at=None, ctrl=False, shift=False, pressure=1.0):
    ray = ((at[0], at[1], 200.0), (0.0, 0.0, -1.0)) if at is not None else None
    return SimpleNamespace(type=kind, value=value, ctrl=ctrl, shift=shift, pressure=pressure, ray=ray)


def _fake_op(O):
    B = O.FRESING_OT_terrain_brush

    class Fake:
        _ray = staticmethod(lambda ev: ev.ray)
        _finish = B._finish
        _end_stroke = B._end_stroke
        _tick_timer = B._tick_timer
        modal = B.modal

    f = Fake()
    f._area, f._painter, f._end_asked = _Area(), None, False
    f._writing = f._timer = None
    return f


def test_the_modal_strokes_with_one_undo_step_each(mt, monkeypatch):
    O = _ops()
    from fresing_render.blender import ops_panels
    steps = []
    monkeypatch.setattr(ops_panels, "undo_step", lambda msg: steps.append(msg))
    sc, t = _made(mt)
    op = _fake_op(O)
    ctx = SimpleNamespace(scene=sc)
    sc.fresing.maker.outdoor.brush = "RAISE"
    assert op.modal(ctx, _ev("MOUSEMOVE", at=(0.0, 0.0))) == {"RUNNING_MODAL"}
    assert O._TOOL["ring"] is not None and len(O._TOOL["ring"]) > 10           # the ring lies on the ground
    assert op._painter is None and not steps
    op.modal(ctx, _ev("LEFTMOUSE", at=(-4.0, 0.0), ctrl=True))                  # Ctrl at the press: Lower
    assert op._painter.brush == "LOWER"
    for x in (-2.0, 0.0, 2.0, 4.0):
        op.modal(ctx, _ev("MOUSEMOVE", at=(x, 0.0)))
    assert op.modal(ctx, _ev("LEFTMOUSE", "RELEASE", at=(4.0, 0.0))) == {"RUNNING_MODAL"}
    assert steps == ["Terrain stroke"] and op._painter is None
    assert float(t.height(0.0, 0.0)) < -0.3
    # the same stroke with brush_stroke gives the same ground
    sc2, t2 = _made(mt)
    O.brush_stroke(sc2, [(-4.0, 0.0), (-2.0, 0.0), (0.0, 0.0), (2.0, 0.0), (4.0, 0.0)], brush="LOWER")
    assert np.array_equal(t.base, t2.base)


def test_the_modal_passes_the_view_and_the_page_and_ends_on_esc(mt, monkeypatch):
    O = _ops()
    from fresing_render.blender import ops_panels
    steps = []
    monkeypatch.setattr(ops_panels, "undo_step", lambda msg: steps.append(msg))
    sc, t = _made(mt)
    o = sc.fresing.maker.outdoor
    o.radius = 8.0
    op = _fake_op(O)
    ctx = SimpleNamespace(scene=sc)
    assert op.modal(ctx, _ev("WHEELUPMOUSE", at=(0.0, 0.0))) == {"PASS_THROUGH"}      # zoom
    assert op.modal(ctx, _ev("MIDDLEMOUSE", at=(0.0, 0.0))) == {"PASS_THROUGH"}       # turn the view
    assert op.modal(ctx, _ev("LEFTMOUSE", at=None)) == {"PASS_THROUGH"}               # the page's own buttons
    assert op.modal(ctx, _ev("RIGHT_BRACKET", at=(0.0, 0.0))) == {"RUNNING_MODAL"}
    assert o.radius == pytest.approx(10.0)
    op.modal(ctx, _ev("LEFT_BRACKET", at=(0.0, 0.0)))
    assert o.radius == pytest.approx(8.0)
    assert op.modal(ctx, _ev("Z", ctrl=True, at=(0.0, 0.0))) == {"PASS_THROUGH"}      # Ctrl+Z between strokes
    assert op.modal(ctx, _ev("G", at=(0.0, 0.0))) == {"RUNNING_MODAL"}                # nothing else over the view
    op.modal(ctx, _ev("LEFTMOUSE", at=(0.0, 0.0)))                                     # a stroke under way …
    assert op.modal(ctx, _ev("Z", ctrl=True, at=(0.0, 0.0))) == {"RUNNING_MODAL"}     # … swallows Ctrl+Z
    assert op.modal(ctx, _ev("ESC")) == {"FINISHED"}                                   # … and Esc ends it with its step
    assert steps == ["Terrain stroke"] and O._TOOL["ring"] is None
    op = _fake_op(O)
    assert op.modal(ctx, _ev("RIGHTMOUSE", at=(0.0, 0.0))) == {"FINISHED"}
    assert steps == ["Terrain stroke"]                                                 # no stroke: no step
    mt.remove(sc)
    op = _fake_op(O)
    assert op.modal(ctx, _ev("MOUSEMOVE", at=(0.0, 0.0))) == {"CANCELLED"}            # the terrain went: it ends


def test_the_brush_needs_the_window(mt):
    sc, _t = _made(mt)
    said = []
    me = SimpleNamespace(brush="SMOOTH", report=lambda kind, text: said.append(text))
    ctx = SimpleNamespace(scene=sc, window=None, window_manager=bpy.context.window_manager)
    assert _ops().FRESING_OT_terrain_brush.invoke(me, ctx, _ev("LEFTMOUSE")) == {"CANCELLED"}
    assert said == ["Open the Surroundings maker first (Fresing > Surroundings maker…)"]
    assert sc.fresing.maker.outdoor.brush == "SMOOTH"         # the pick is kept for the next start
    assert not _ops().running()


# --------------------------------------------------------------------------------------------------------------------
# the page's buttons

def test_the_buttons(mt):
    sc = _scene()
    o = sc.fresing.maker.outdoor
    assert not bpy.ops.fresing.terrain_remove.poll()
    o.size, o.step = "SMALL", "1"
    assert bpy.ops.fresing.terrain_make() == {"FINISHED"}
    assert mt.calls[-1] == ("make", 120.0, 120.0, 1.0)
    o.size, o.width, o.depth = "TYPED", 90.0, 40.0
    bpy.ops.fresing.terrain_make()
    assert mt.calls[-1] == ("make", 90.0, 40.0, 1.0)
    bpy.ops.fresing.terrain_hills("EXEC_DEFAULT", height=3.0, spacing=40.0, seed=7, keep_flat=True, flat=20.0)
    assert mt.calls[-1] == ("hills", 3.0, 40.0, 7, 20.0)
    bpy.ops.fresing.terrain_hills("EXEC_DEFAULT", keep_flat=False)
    assert mt.calls[-1][-1] == 0.0
    before = mt.current(sc).points
    bpy.ops.fresing.terrain_grow("EXEC_DEFAULT", metres=10.0)
    assert mt.current(sc).points > before
    assert bpy.ops.fresing.terrain_fit_pad() == {"FINISHED"} and mt.calls[-1] == ("fit_pad",)
    o.brush = "RAISE"
    bpy.ops.fresing.terrain_slot(index=5)
    assert o.slot == 5 and o.brush == "PAINT"
    assert bpy.ops.fresing.terrain_remove() == {"FINISHED"} and mt.current(sc) is None


OPERATORS = ("terrain_make", "terrain_remove", "terrain_grow", "terrain_hills", "terrain_fit_pad", "terrain_slot",
             "terrain_brush", "terrain_app_look", "terrain_make_kind")


def test_every_button_and_setting_has_a_tooltip():
    O = _ops()
    for name in OPERATORS:
        rna = getattr(bpy.ops.fresing, name).get_rna_type()
        assert len(rna.description) > 30, name
        for p in rna.properties:
            if p.identifier != "rna_type":
                assert len(p.description) > 15, (name, p.identifier)
    for cls in O.CLASSES:
        assert cls.bl_idname.split(".")[1] in OPERATORS
        assert "UNDO" not in cls.bl_options or cls is not O.FRESING_OT_terrain_brush
        assert not {"GRAB_CURSOR", "BLOCKING"} & set(cls.bl_options)
    assert "UNDO" not in O.FRESING_OT_terrain_brush.bl_options             # task 0565: a step per stroke instead
    assert O.FRESING_OT_terrain_grow.fr_form == O.FRESING_OT_terrain_hills.fr_form == "window"
    d = O.FRESING_OT_terrain_brush.description(bpy.context, SimpleNamespace(brush="FLATTEN"))
    assert d.startswith("Flatten:") and "\n" not in d


# --------------------------------------------------------------------------------------------------------------------
# the page

_ICONS = None


def _icons():
    global _ICONS
    if _ICONS is None:
        _ICONS = set(bpy.types.UILayout.bl_rna.functions["label"].parameters["icon"].enum_items.keys())
    return _ICONS


class _Layout:
    """Writes down what is drawn and checks that every setting, operator, option and icon exists."""

    def __init__(self, out, errors):
        self._out, self._errors = out, errors

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)

        def call(*args, **kw):
            icon = kw.get("icon")
            if icon and icon not in _icons():
                self._errors.append(f"no icon {icon}")
            if kw.get("text"):
                self._out.append(kw["text"])
            if name in ("prop", "prop_enum"):
                data, prop = args[0], args[1]
                if prop not in data.bl_rna.properties:
                    self._errors.append(f"no setting {prop}")
                elif name == "prop_enum" and args[2] not in data.bl_rna.properties[prop].enum_items.keys():
                    self._errors.append(f"no choice {args[2]}")
                self._out.append("prop:" + prop)
            if name == "operator":
                mod, op = args[0].split(".")
                try:
                    rna = getattr(getattr(bpy.ops, mod), op).get_rna_type()
                except (AttributeError, KeyError):
                    self._errors.append(f"no operator {args[0]}")
                    return _Layout(self._out, self._errors)
                self._out.append("op:" + op)
                errors = self._errors

                class Props:
                    def __setattr__(self, k, v):
                        if k not in rna.properties:
                            errors.append(f"{args[0]} has no option {k}")
                return Props()
            return _Layout(self._out, self._errors)
        return call


def _draw(sc):
    from fresing_render.blender import ui_maker_outdoor
    out, errors = [], []
    ctx = SimpleNamespace(scene=sc, region=None, preferences=bpy.context.preferences)
    ui_maker_outdoor.draw(_Layout(out, errors), ctx)
    assert not errors, errors
    return out


@pytest.mark.parametrize("mode", ["SIMPLE", "MORE"])
def test_the_page_draws_with_and_without_a_terrain(mt, mode):
    sc = _scene()
    sc.fresing.maker.mode = mode
    out = _draw(sc)
    text = " | ".join(out)
    assert "none yet" in text and "Make terrain" in text and "Make the terrain first" in text, text
    assert "op:terrain_brush" not in out and "op:terrain_hills" not in out
    assert "Roads – a later update" in text and "Buildings – a later update" in text
    assert "Plants and rocks – a later update" in text      # task 0631c: without a terrain every step after 4 is listed
    assert "million points" in text
    mt.make(sc, 120.0, 120.0, 0.5)
    out = _draw(sc)
    text = " | ".join(out)
    assert "none yet" not in text.split("5  Plants")[0] and "Make it again (replaces it)" in text  # 0628c: 5 has its own
    assert "5  Plants and rocks" in text and "op:plants_brush" in out, text    # task 0628c
    for want in ("op:terrain_hills", "op:terrain_fit_pad", "prop:radius", "prop:strength", "prop:view", "Paint",
                 "Erase", "Grass", "Snow", "A level pad, no machine on it yet"):     # task 0746: no model here
        assert want in out or want in text, (want, text)
    assert out.count("op:terrain_slot") == 8
    more = mode == "MORE"
    for p in ("hardness", "spacing", "pressure", "flatten_height", "pad_margin", "pad_slope", "slot_kind", "width"
              if sc.fresing.maker.outdoor.size == "TYPED" else "step"):
        drawn = {"prop:" + p, "prop:" + p + "_u", "prop:" + p + "_u_i"}      # task 0536d: or its shown field
        assert bool(drawn & set(out)) == more, (p, mode)
    assert (out.count("op:terrain_brush") == 8) == more and (out.count("op:terrain_brush") == 6) != more
    assert ("op:terrain_grow" in out) == more and ("op:terrain_remove" in out) == more
    mt.off = True
    text = " | ".join(_draw(sc))
    assert "The machine has moved off its pad" in text
    mt.step = 1.25                                          # task 0834c: over its pad
    text = " | ".join(_draw(sc))
    assert "The machine stands 1.25 m over its pad" in text
    mt.step = -0.04
    assert "under its pad" in " | ".join(_draw(sc))


def test_the_look_row_pick_app_look_and_the_kind_offer(mt):
    """Task 0632: More draws "Look: … · Pick…" always; App look, the size line and the kind offer only for a photo."""
    sc = _scene()
    sc.fresing.maker.mode = "MORE"
    mt.make(sc, 120.0, 120.0, 0.5)
    out = _draw(sc)
    assert "Look: the app's" in out and "Pick…" in out and "App look" not in out
    mt.look = {"name": "Gravel path 2 m", "photo": True, "problem": "", "note": "This picture is only 0.3 m across: "
               "it repeats every 0.3 m on the ground.", "offer": "gravel"}
    out = _draw(sc)
    text = " | ".join(out)
    assert "Look: Gravel path 2 m" in out and "App look" in out and "op:terrain_app_look" in out
    assert "repeats every 0.3 m" in text and "Looks like gravel – make it Gravel" in out
    mt.look["problem"] = "Its material is no longer in this project"
    assert "no longer in this project" in " ".join(_draw(sc))             # (on as many lines as it needs, 0834h)
    sc.fresing.maker.mode = "SIMPLE"
    assert "Pick…" not in _draw(sc)
    assert bpy.ops.fresing.terrain_app_look(index=2) == {"FINISHED"} and ("app_look", 2) in mt.calls


def test_the_page_stays_still_when_the_size_warning_comes(mt):
    sc = _scene()
    o = sc.fresing.maker.outdoor
    sc.fresing.maker.mode = "MORE"
    o.size = "TYPED"
    o.width = o.depth = 200.0
    small = _draw(sc)
    o.width = o.depth = 3000.0
    large = _draw(sc)
    i_s, i_l = small.index("Make terrain"), large.index("Make terrain")
    assert i_s == i_l                                     # nothing above the button moved
    assert "slow" in large[i_l - 1] and "slow" not in small[i_s - 1]
    assert "million points (about" in " ".join(large[i_l:])      # the core's words, under the button


# --------------------------------------------------------------------------------------------------------------------
# once P1 is merged: the same stroke on the real module

def test_with_the_real_maker_terrain():
    try:
        from fresing_render.blender import maker_terrain
    except ImportError:
        pytest.skip("maker_terrain (0627b P1) is not on this branch yet")
    O = _ops()
    sc = _scene()
    maker_terrain.make(sc, 60.0, 60.0, 0.5)
    t = maker_terrain.current(sc)
    assert t is not None
    assert O.brush_stroke(sc, LINE, brush="RAISE") == 5
    assert float(maker_terrain.current(sc).height(0.0, 0.0)) > 0.4
    _draw(sc)


def test_the_page_says_the_size_it_will_make():
    """Small (120 m) at 0.5 m covers whole tiles of 32 m: the page says 128 m, as the area header will after Make."""
    import importlib
    ops = importlib.import_module("fresing_render.blender.ops_maker_terrain")
    assert ops.planned_size(120.0, 120.0, 0.5) == (128.0, 128.0)
    w, d = ops.planned_size(100.0, 60.0, 0.5)
    assert (w, d) == (128.0, 64.0)
    assert ops.planned_points(w, d, 0.5) == ops.planned_points(100.0, 60.0, 0.5)
