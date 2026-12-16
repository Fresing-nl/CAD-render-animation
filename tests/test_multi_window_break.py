"""Task 0611 P4: the independent tester tries to BREAK the Multi-crane lift window (Blender as a Python module).

Written by an agent that wrote none of the window's code, from the brief (tasks/0611-multi-crane-window.md, P4) and
CLAUDE.md 8: a crane taken out while the window shows the lift, the load deleted, a reopen (the draft back, the strip's
table "working out…" until it is made again), three cranes and a fourth refused, two lifts on one crane, undo flags and
a bar drag put back by Esc, garbage in the saved draft, the strip's geometry at its edges, a renamed lift's handle,
events renamed to each other's names.

Undo itself (``bpy.ops.ed.undo``) is not run here: Blender as a Python module has no undo stack (CLAUDE.md 8 – the undo
argument crashes there); the real-app test covers Ctrl+Z. What can be checked here is that every button that changes the
project is one undo step (``UNDO``) and the window's own fields are not, and that Esc mid-drag puts the rows back."""

from __future__ import annotations

import json
import math
import os
import sys
import types

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_multi_app as A  # noqa: E402

from fresing_render.core import lead_strip as S  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402

registered = A.registered
OUT = "/tmp/fr_multi_window_break"


def _mods():
    from fresing_render.blender import lifting as BL, lifting_multi as ML, lifting_multi_table as T, \
        multi_strip as MS, multi_window as MW, ops_multi_window as OP
    return BL, ML, T, MW, MS, OP


def _lift(propose=False):
    BL, ML, T, MW, MS, OP = _mods()
    sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
    MW.W.update(lift="", load="")
    MW.show(it)
    if propose:
        MW.use_recipe(sc, it, "TANDEM", lift_by=1.5, dx=0.0, dy=3.0, set_down=0.5)
        pr = MW.propose(sc, it)
        assert not pr.problems, pr.problems
        ML.check(sc, it)
        if not T.ready(it):
            T.schedule(sc, it, now=True)
    return sc, it


def _it(sc, name):
    _BL, ML, *_r = _mods()
    return ML.find(sc, name)


class _Layout:
    """A stand-in for a UILayout: every call is written down and gives another stand-in (test_lifting_multi_break's)."""

    def __init__(self, log):
        object.__setattr__(self, "log", log)

    def __getattr__(self, name):
        def call(*_a, **_k):
            self.log.append(name)
            return _Layout(self.log)
        return call

    def __setattr__(self, name, value):
        self.log.append("=" + name)


def _ctx(sc):
    return types.SimpleNamespace(scene=sc, window_manager=bpy.context.window_manager,
                                 region=types.SimpleNamespace(width=470, height=900, type="TOOLS"),
                                 preferences=bpy.context.preferences, area=None, window=None)


def _draw_page(sc, it):
    """Every section of the page as the panel draws it; returns the log."""
    _BL, _ML, _T, MW, _MS, OP = _mods()
    log = []
    n = 0
    for key, _t, _i in MW.SECTIONS:
        fn = OP.DRAW.get(key)
        if fn is None:
            continue
        n += key != "go"
        fn(_Layout(log), _ctx(sc), it, n)
    return log


def _strip_reads(sc, it):
    """What the strip reads while it draws – never raises."""
    _BL, ML, T, MW, MS, _OP = _mods()
    m = MW.master(sc, it)
    cranes = [r.crane for r in it.cranes]
    ev = MW.events_of(it)
    MW.bands_of(it)
    MW.lift_off_at(it)
    lay = MS.layout(1600, MS.height_for(len(cranes)), 1.0, cranes, MS.crane_bars(m, cranes), ev)
    MS.name_rows(lay, ev, lambda t: 7 * len(t))
    MS.gutter_rows(sc, it, float(m.position) if m is not None else 0.0)
    MS.hint_words(sc, it, ev)
    MS.picture(sc, it, 600)
    return lay


def _no_traceback(op, **kw):
    """Press a button as a user would: FINISHED / CANCELLED, or a refusal in words – never a Python traceback."""
    try:
        return getattr(bpy.ops.fresing, op)(**kw)
    except RuntimeError as e:
        assert "Traceback" not in str(e), f"{op} crashed:\n{e}"
        return {"REFUSED": str(e)}


# =====================================================================================================================
# 1 · a crane taken out of the plan while the window shows the lift

def test_a_crane_removed_while_the_window_shows_the_lift():
    BL, ML, T, MW, MS, OP = _mods()
    sc, it = _lift(propose=True)
    name = it.name
    MW.ghost(sc, it)
    east = next(c for c in BL.plan(sc).cranes if c.name == "East")
    BL.remove(sc, east)
    it = _it(sc, name)
    assert it is not None, "taking a crane out deleted the lift (0610: it stays and says so)"
    assert MW.the_lift(sc) is not None and MW.the_lift(sc).name == name
    # what the window reads never raises
    MW.events_of(it)
    assert MW.shared_words(sc, it) == ""
    _strip_reads(sc, it)
    _draw_page(sc, it)
    # Propose refuses in words, naming the crane
    with pytest.raises(MM.LiftError) as e:
        MW.propose(sc, it)
    assert "East" in str(e.value) and "no longer" in str(e.value), str(e.value)
    got = _no_traceback("multi_window_propose")
    assert "FINISHED" not in got
    # the page's other buttons: no traceback
    for op, kw in (("multi_window_check", {}), ("multi_recipe", {}), ("multi_holds_auto", {}),
                   ("multi_pose", {"what": "ADD"}), ("multi_go", {"at": 40.0})):
        _no_traceback(op, **kw)
    # Now dragged / the release (the exact numbers) – in words at most
    MW.set_now(sc, it, 30.0)
    try:
        MW.exact_now(sc, it)
    except MM.LiftError:
        pass
    words = MW.touched_up(sc, it)
    assert isinstance(words, str)
    # the ghost can go
    assert MW.remove_ghost(sc, it)
    ML.remove(sc, it)
    assert ML.find(sc, name) is None


def test_a_crane_model_deleted_by_hand_while_the_window_shows_the_lift():
    """The crane's root object deleted in Blender's own Outliner (the plan keeps the crane, its root pointer is None):
    Propose says so in words, as 0610's problems do."""
    BL, ML, T, MW, MS, OP = _mods()
    sc, it = _lift()
    MW.use_recipe(sc, it, "TANDEM", lift_by=1.0, dx=0.0, dy=2.0)
    east = next(c for c in BL.plan(sc).cranes if c.name == "East")
    bpy.data.objects.remove(east.root, do_unlink=True)
    A.T._update()
    it = MW.the_lift(sc)
    assert any("East" in w for w in ML.problems(sc, it)), ML.problems(sc, it)
    _draw_page(sc, it)
    _strip_reads(sc, it)
    with pytest.raises(MM.LiftError) as e:
        MW.propose(sc, it)
    assert "East" in str(e.value), str(e.value)
    _no_traceback("multi_window_propose")
    _no_traceback("multi_holds_auto")


# =====================================================================================================================
# 2 · the load deleted from the plan

def test_the_load_deleted_from_the_plan():
    BL, ML, T, MW, MS, OP = _mods()
    sc, it = _lift(propose=True)
    name = it.name
    MW.ghost(sc, it)
    ld = BL.plan(sc).loads[it.load]
    BL.remove_load(sc, ld)
    A.T._update()
    it = _it(sc, name)
    assert it is not None
    probs = ML.problems(sc, it)
    assert probs and "no longer in the lifting plan" in probs[0], probs
    MW.events_of(it)
    _draw_page(sc, it)
    _strip_reads(sc, it)
    with pytest.raises(MM.LiftError, match="no longer in the lifting plan"):
        MW.propose(sc, it)
    # a recipe on a load that is gone: words, not an AttributeError
    with pytest.raises(MM.LiftError):
        MW.use_recipe(sc, it, "TANDEM", lift_by=1.0)
    # the page's buttons: no traceback (Add pose asks for the handle, which stands on the load's CoG)
    bad = []
    for op, kw in (("multi_pose", {"what": "ADD"}), ("multi_pose", {"what": "GO", "index": 0}),
                   ("multi_pose", {"what": "SET", "index": 0}),
                   ("multi_recipe", {}), ("multi_holds_auto", {}), ("multi_window_propose", {}),
                   ("multi_window_check", {}), ("multi_window", {})):
        try:
            _no_traceback(op, **kw)
        except AssertionError as e:
            last = [ln.strip() for ln in str(e).splitlines() if "Error:" in ln and "Traceback" not in ln]
            bad.append(f"{op}({kw}): " + (last[-1] if last else str(e)[:200]))
    # the ghost can be removed, then the lift
    MW.remove_ghost(sc, it)
    assert not bad, "buttons that crash once the load is gone:\n" + "\n".join(bad)
    assert not [o for o in bpy.data.objects if o.name.startswith(MW.GHOST)]
    assert MW.ghost(sc, it, make=False) is None
    ML.remove(sc, it)
    assert ML.find(sc, name) is None


# =====================================================================================================================
# 3 · reopen: the draft back, the strip "working out…" until the table is made again

def test_reopen_keeps_the_draft_and_the_strip_waits_for_the_table():
    BL, ML, T, MW, MS, OP = _mods()
    sc, it = _lift(propose=True)
    name = it.name
    # a pose added by hand on top of the recipe (the recipe becomes "by hand")
    from mathutils import Matrix
    h = MW.ghost(sc, it)
    h.matrix_world = Matrix.Translation((0.0, 1.0, 0.4)) @ h.matrix_world
    A.T._update()
    MW.add_pose(sc, it, "Nudge", span=10)
    ML.rename_event(sc, it, "off", "Beam free")
    draft_before = MW.draft(it)
    shown_before = [(i, p.name) for i, p in MW.shown_poses(it)]
    mats_before = [np.asarray(p.matrix, float) for p in MW.draft_poses(it) if p.matrix is not None]
    events_before = MW.events_of(it)
    assert shown_before[-1][1] == "Nudge" and draft_before["recipe"] == "HAND"

    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "reopen.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    BL.forget()
    it = _it(sc, name)
    assert it is not None
    assert MW.W["lift"] == "" and MW.W["exact"] is None, "the window kept the last project's lift over a reopen"
    assert MW.the_lift(sc) is not None and MW.the_lift(sc).name == name
    # the draft is back: recipe, args, poses
    assert MW.draft(it) == json.loads(json.dumps(draft_before)), "the draft changed over save + reopen"
    assert [(i, p.name) for i, p in MW.shown_poses(it)] == shown_before
    mats = [np.asarray(p.matrix, float) for p in MW.draft_poses(it) if p.matrix is not None]
    assert len(mats) == len(mats_before) and all(np.allclose(a, b, atol=1e-9) for a, b in zip(mats, mats_before))
    assert MW.events_of(it) == events_before
    # the strip: no curves until the table is made again; the gutter says "working out…"
    assert not T.ready(it)
    assert T.curves(it) is None
    rows = MS.gutter_rows(sc, it, 50.0)
    assert any(isinstance(r, tuple) and "working out" in r[1] for r in rows), rows
    MS.picture(sc, it, 600)                                  # drawn without curves
    _draw_page(sc, it)
    # the page's recipe fields follow the draft
    OP.fields_from_draft(bpy.context, it)
    assert OP.fields(bpy.context).recipe == "HAND"
    # the table again: the curves come back
    T.schedule(sc, it, now=True)
    assert T.ready(it)
    got = T.curves(it)
    assert got is not None and set(got[1]) == {"West", "East"}
    rows = MS.gutter_rows(sc, it, 50.0)
    assert {r[0] for r in rows if isinstance(r, tuple)} == {"West", "East"}, rows
    # Propose from the reopened draft works
    pr = MW.propose(sc, it)
    assert not pr.problems, pr.problems


# =====================================================================================================================
# 4 · three cranes work, a fourth is refused in words

def test_three_cranes_work_and_a_fourth_is_refused():
    BL, ML, T, MW, MS, OP = _mods()
    from mathutils import Vector
    from fresing_render.blender import lifting_rig as RG
    sc = A.T._new(step=None)
    at100 = os.path.join(A.T.DATA, "lifting", "AT-100")
    for xy, turn, name in (((-6.0, -10.0), 0.0, "West"), ((6.0, -10.0), 0.0, "East"), ((0.0, 11.0), math.pi, "North")):
        c = BL.place(bpy.context, at100, (xy[0], xy[1], 0.0), turn, name)
        BL.apply_pose(sc, c, "Set up")
    ld = BL.new_box(sc, (9.0, 4.0, 1.0), 12.0, location=(0.0, 0.0, 0.0), name="Plate")
    A.T._update()
    box = ld.box
    for local in ((-4.0, -1.5, 1.0), (4.0, -1.5, 1.0), (0.0, 1.5, 1.0)):
        RG.add_point(sc, ld, box, np.array(box.matrix_world @ Vector(local)))
    for p in ld.points:
        p.length = 5.0
    MW.W.update(lift="", load=ld.name)
    assert bpy.ops.fresing.multi_new() == {"FINISHED"}
    it = MW.the_lift(sc)
    assert [r.crane for r in it.cranes] == ["West", "East", "North"]
    assert sorted(h.crane for h in it.holds) == ["East", "North", "West"], [(h.point, h.crane) for h in it.holds]
    poses = MW.use_recipe(sc, it, "TANDEM", lift_by=1.0, dx=0.0, dy=1.0, set_down=0.5)
    assert poses
    pr = MW.propose(sc, it)
    assert not pr.problems, pr.problems
    ML.check(sc, it)
    if not T.ready(it):
        T.schedule(sc, it, now=True)
    xs, per = T.curves(it)
    assert set(per) == {"West", "East", "North"}
    lay = _strip_reads(sc, it)
    assert set(lay.lanes) == {"West", "East", "North"}
    assert MS.height_for(3) > MS.height_for(2)
    # every crane takes part of the load somewhere off the ground
    for k in per:
        assert np.nanmax(per[k][xs > 20, 0]) > 100.0, f"{k} never takes a share"
    _draw_page(sc, it)
    # UPEND with three cranes: two different among the three
    with pytest.raises(MM.LiftError, match="two different"):
        MW.use_recipe(sc, it, "UPEND", main="North", tail="North")

    # a fourth crane: the lift refuses it in words, the page's New too
    c = BL.place(bpy.context, at100, (14.0, 0.0, 0.0), math.pi / 2, "South")
    BL.apply_pose(sc, c, "Set up")
    ld2 = BL.new_box(sc, (2.0, 2.0, 2.0), 4.0, location=(30.0, 0.0, 0.0), name="Block")
    A.T._update()
    b2 = ld2.box
    RG.add_point(sc, ld2, b2, np.array(b2.matrix_world @ Vector((0.0, 0.0, 1.0))))
    n = len(ML.lifts(sc))
    plan = BL.plan(sc)
    assert len(plan.cranes) == 4
    with pytest.raises(ValueError) as e:
        ML.add(sc, plan.loads["Block"], list(plan.cranes))
    assert "statics cannot say" in str(e.value)
    MW.W.update(lift="", load="Block")
    got = _no_traceback("multi_new")
    assert "REFUSED" in got and "statics cannot say" in got["REFUSED"], got
    assert len(ML.lifts(sc)) == n


# =====================================================================================================================
# 5 · two lifts sharing one crane

def test_two_real_lifts_on_one_crane():
    BL, ML, T, MW, MS, OP = _mods()
    from mathutils import Vector
    from fresing_render.blender import lifting_rig as RG
    sc, it = _lift()
    name1 = it.name
    MW.use_recipe(sc, it, "TANDEM", lift_by=1.0, dx=0.0, dy=2.0)
    ld2 = BL.new_box(sc, (2.0, 2.0, 2.0), 4.0, location=(0.0, 8.0, 0.0), name="Block")
    A.T._update()
    b2 = ld2.box
    RG.add_point(sc, ld2, b2, np.array(b2.matrix_world @ Vector((0.0, 0.0, 1.0))))
    plan = BL.plan(sc)
    it2 = ML.add(sc, plan.loads["Block"], [c for c in plan.cranes if c.name == "East"], "Block on East")
    ML.hold(it2, plan.loads["Block"].points[0].name, "East")
    it = _it(sc, name1)
    w1, w2 = MW.shared_words(sc, it), MW.shared_words(sc, it2)
    assert "Block on East" in w1 and "East" in w1, w1
    assert name1 in w2, w2
    with pytest.raises(MM.LiftError, match="Block on East"):
        MW.propose(sc, it)
    MW.show(it)
    got = _no_traceback("multi_window_propose")
    assert "REFUSED" in got and "Block on East" in got["REFUSED"], got
    log = _draw_page(sc, it)
    assert log
    # the other lift gone: Propose works
    ML.remove(sc, _it(sc, "Block on East"))
    it = _it(sc, name1)
    assert MW.shared_words(sc, it) == ""
    assert not MW.propose(sc, it).problems


# =====================================================================================================================
# 6 · undo: the flags; Esc mid-drag puts the row back exactly

def test_undo_flags_of_the_page_and_the_strip():
    _BL, _ML, _T, _MW, MS, OP = _mods()
    window_only = {"fresing.multi_role"}                   # only the window manager's fields change
    for cls in OP.CLASSES + MS.CLASSES:
        if not issubclass(cls, bpy.types.Operator):
            continue
        idn = cls.bl_idname
        if idn in window_only or idn == "fresing.multi_strip_hover":
            assert "UNDO" not in cls.bl_options, f"{idn} changes nothing of the project, yet it is an undo step"
        else:
            assert "UNDO" in cls.bl_options, f"{idn} changes the project without an undo step"
    # the role buttons write window-manager fields only (never saved, never undone)
    assert OP.FRMultiWindowFields.__name__ in {c.__name__ for c in OP.CLASSES}


@pytest.mark.parametrize("part", [S.BODY, S.START, S.END])
def test_a_crane_bar_dragged_then_esc_puts_it_back(part):
    BL, ML, T, MW, MS, OP = _mods()
    from fresing_render.blender import ops_lead_strip as OLS
    sc, it = _lift(propose=True)
    name = it.name
    m = MW.master(sc, it)
    cranes = [r.crane for r in it.cranes]
    ev = MW.events_of(it)
    lay = MS.layout(1600, MS.height_for(len(cranes)), 1.0, cranes, MS.crane_bars(m, cranes), ev)
    p = max(lay.placed, key=lambda q: q.x1 - q.x0)        # the widest bar: room for both ends
    rows_before = [(r.kind, r.child, r.joint, float(r.start), float(r.end)) for r in m.rows]
    vals_before = {c.name: dict(BL.values(sc, c)) for c in BL.plan(sc).cranes}
    assert not ML.touched(sc, it)
    # (4 px in: within 3 px of a seam the bar before / after wins – 0572c's core/lead_strip.hit, first bar in the list)
    x = {S.BODY: (p.x0 + p.x1) / 2, S.START: p.x0 + 4, S.END: p.x1 - 4}[part]
    # the press as the strip's hit finds it
    y = (p.y0 + p.y1) / 2
    h = MS.hit(lay, x, y, ev)
    assert h is not None and h[0] == "bar" and h[1].bar.index == p.bar.index and h[2] == part, h
    d = OLS.Drag(sc, m, lay, x, part, p.bar.index)
    d.start()
    for dx in (40, 120, -300, 90):
        d.move(x + dx)
    A.T._update()
    m = MW.master(sc, _it(sc, name))
    r = m.rows[p.bar.index]
    assert (float(r.start), float(r.end)) != rows_before[p.bar.index][3:], "the drag moved nothing"
    assert ML.touched(sc, _it(sc, name)), "a crane's bar dragged and the lift does not say it was touched"
    d.cancel()
    A.T._update()
    it = _it(sc, name)
    m = MW.master(sc, it)
    rows_after = [(r.kind, r.child, r.joint, float(r.start), float(r.end)) for r in m.rows]
    assert rows_after == rows_before, "Esc did not put the rows back exactly"
    assert not ML.touched(sc, it), "after Esc the lift still says it was touched by hand"
    vals = {c.name: dict(BL.values(sc, c)) for c in BL.plan(sc).cranes}
    for k, v in vals_before.items():
        for jn, a in v.items():
            assert vals[k][jn] == pytest.approx(a, abs=1e-6), (k, jn, vals[k][jn], a)
    # a real drag released: touched up, Check again – words, and the lift says it
    d = OLS.Drag(sc, m, lay, x, part, p.bar.index)
    d.start()
    d.move(x + 60)
    words = MW.touched_up(sc, it)
    assert isinstance(words, str)
    assert ML.touched(sc, it)


def test_now_dragged_on_the_ruler_then_esc():
    BL, ML, T, MW, MS, OP = _mods()
    from fresing_render.blender import ops_lead_strip as OLS
    sc, it = _lift(propose=True)
    m = MW.master(sc, it)
    MW.set_now(sc, it, 20.0)
    cranes = [r.crane for r in it.cranes]
    lay = MS.layout(1600, MS.height_for(2), 1.0, cranes, MS.crane_bars(m, cranes), MW.events_of(it))
    d = OLS.Drag(sc, m, lay, lay.x_of(70.0), S.RULER, -1)
    d.start()
    assert m.position == pytest.approx(70.0, abs=0.1)
    d.move(lay.x_of(95.0))
    d.move(lay.right + 500)                                  # past 100 %
    assert m.position == pytest.approx(100.0)
    d.move(-500)                                             # past 0 %, into the gutter
    assert m.position == pytest.approx(0.0)
    d.cancel()
    assert m.position == pytest.approx(20.0)
    assert not ML.touched(sc, it), "moving Now counted as a touch-up"


# =====================================================================================================================
# 7 · garbage in the saved draft

GARBAGE = ["not json", "[]", "null", "5", '"text"', "{", '{"recipe": 7, "args": null, "poses": null}',
           '{"args": [1, 2]}', '{"args": "lift_by"}', '{"poses": 5}', '{"poses": "abc"}', '{"poses": [5]}',
           '{"poses": {"a": 1}}', '{"poses": [{"matrix": [1, 2, 3]}]}', '{"poses": [{"name": "A"}]}',
           '{"poses": [{"name": "A", "matrix": ["x"]}]}', '{"poses": [{"name": "A", "span": "wide"}]}',
           '{"poses": [{"name": "A", "release": 5}]}', '{"poses": [{"name": "A", "names": "ab"}]}',
           '{"poses": [{"name": "A", "about": 3}]}',
           '{"poses": [{"name": "A", "matrix": [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]}]}',
           '{"poses": [{"name": "A", "matrix": [NaN, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]}]}',
           '{"poses": [{"name": "A", "matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 1], "span": 0}]}',
           '{"poses": [{"name": "A", "matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 1], "span": -5}]}',
           '{"poses": [{"name": "A", "matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 1], "via": true}]}',
           '{"poses": [{"name": "A", "matrix": [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 1, 0, 0, 0, 1], '
           '"release": "West"}]}']


def test_garbage_in_the_saved_draft_reads_and_draws():
    """draft / draft_poses / shown_poses / pose_words / the page's way section / the recipe fields never raise."""
    BL, ML, T, MW, MS, OP = _mods()
    sc, it = _lift()
    bad = []
    for g in GARBAGE:
        it.draft = g
        try:
            d = MW.draft(it)
            assert isinstance(d, dict) and {"recipe", "args", "poses"} <= set(d)
            ps = MW.draft_poses(it)
            assert isinstance(ps, list)
            for _i, p in MW.shown_poses(it):
                MW.pose_words(p)
            OP.draw_way(_Layout([]), _ctx(sc), it, 3)
        except Exception as e:  # noqa: BLE001
            bad.append(f"{g!r}: reading / drawing: {type(e).__name__}: {e}")
            continue
        try:
            OP.fields_from_draft(bpy.context, it)
        except Exception as e:  # noqa: BLE001
            bad.append(f"{g!r}: fields_from_draft (the window's Open button): {type(e).__name__}: {e}")
    assert not bad, "\n".join(bad)


def test_garbage_in_the_saved_draft_propose_refuses_in_words():
    BL, ML, T, MW, MS, OP = _mods()
    sc, it = _lift()
    bad = []
    for g in GARBAGE:
        it = MW.the_lift(sc)
        it.draft = g
        try:
            MW.propose(sc, it)
        except MM.LiftError:
            continue
        except Exception as e:  # noqa: BLE001
            bad.append(f"{g!r}: {type(e).__name__}: {e}")
            continue
        # proposed: then it must play something sane – a degenerate pose that "worked" is a fault too
        it = MW.the_lift(sc)
        if ML.problems(sc, it):
            continue
        lift = ML.core_lift(sc, it)
        for p in (0.0, 50.0, 100.0):
            M = lift.moment(p).poses[0]
            if not np.all(np.isfinite(M)):
                bad.append(f"{g!r}: proposed without a word, the load's pose at {p} % is not finite")
                break
    # Add pose after garbage: the draft becomes good again
    it = MW.the_lift(sc)
    it.draft = "not json"
    i = MW.add_pose(sc, it, "Again")
    assert [p.name for _j, p in MW.shown_poses(it)] == ["Again"] and i == 0
    assert not bad, "\n".join(bad)


# =====================================================================================================================
# 8 · the strip's geometry at its edges

def _w(t):
    return 7 * len(t)


@pytest.mark.parametrize("width", [1600, 400, 300])
def test_strip_geometry_at_the_edges(width):
    _BL, _ML, _T, _MW, MS, _OP = _mods()
    bars = {"West": [S.Bar(0, 0.0, 0.0, "West · Lift", child=True), S.Bar(1, 0.0, 100.0, "West · All", True)],
            "East": [S.Bar(2, 100.0, 100.0, "East · End", child=True), S.Bar(3, 60.0, 40.0, "East · Back", True)],
            "North": []}
    cases = {
        "none": [],
        "same": [(50.0, f"Event {k}", f"e{k}") for k in range(30)],
        "ends": [(0.0, "Off the ground", "off"), (100.0, "Set down on the deck", "down")],
        "long": [(0.0, "The beam comes free of its two supports now", "a"),
                 (50.0, "Handed over to West – East's rope goes slack", "b"),
                 (100.0, "Set down on the grillage on the barge deck", "c")],
        "dense": [(i * 0.7, f"E{i}", f"e{i}") for i in range(144)],
    }
    for height in (MS.height_for(3), 40.0):
        for key, ev in cases.items():
            lay = MS.layout(width, height, 1.0, ["West", "East", "North"], bars, ev)
            rows = MS.name_rows(lay, ev, _w)
            assert len(rows) == len(ev)
            # hit never raises, anywhere (and a bit outside)
            for x in np.linspace(-20, width + 20, 41):
                for y in np.linspace(-10, height + 10, 23):
                    MS.hit(lay, float(x), float(y), ev, rows, _w)
                    MS.hit(lay, float(x), float(y), ev)
            if key == "none":
                assert rows == []
            if key == "same":
                assert rows[:2] == [0, 1] and all(r is None for r in rows[2:]), rows
            # names never start left of 0 px or end past the region
            for (at, name, _id), row in zip(ev, rows):
                if row is None:
                    continue
                x0 = MS.name_x(lay, at, _w(name))
                assert x0 >= 0 and x0 + _w(name) <= width, \
                    f"{width} px, {key}: “{name}” at {at} % drawn from {x0:.0f} to {x0 + _w(name):.0f} px"
    # the curves' helpers on empty and odd input
    lay = MS.layout(width, MS.height_for(2), 1.0, ["West", "East"], {}, [])
    assert MS.curve_points(lay, [], [], 1.0) == []
    assert MS.curve_points(lay, [0.0, 50.0], [float("nan"), float("inf")], 1.0) == []
    assert MS.dashed([]) == [] and MS.dashed([(5.0, 5.0)]) == [] and MS.dashed([(1.0, 1.0), (1.0, 1.0)]) == []
    assert MS.total_of({}) == 1.0
    assert MS.total_of({"West": np.full((4, 5), np.nan)}) == 1.0
    assert MS.total_of({"West": np.zeros((0, 5))}) == 1.0
    assert MS.crane_bars(None, ["West"]) == {"West": []}


# =====================================================================================================================
# more: a renamed lift's handle, events renamed to each other's names

def test_a_renamed_lift_keeps_its_handle():
    """The lift's name is the user's: renamed, its pose handle is still found (Add pose, Close takes it)."""
    BL, ML, T, MW, MS, OP = _mods()
    sc, it = _lift()
    h = MW.ghost(sc, it)
    hname = h.name
    it.name = "Beam turned"
    it = _it(sc, "Beam turned")
    MW.show(it)
    assert MW.ghost(sc, it, make=False) is not None, "the renamed lift lost its pose handle"
    assert bpy.ops.fresing.multi_window_close() == {"FINISHED"}
    left = [o.name for o in bpy.data.objects if o.name.startswith(MW.GHOST)]
    assert not left, f"Close left the old pose handle behind: {left} (was {hname})"


def test_events_renamed_to_each_others_names():
    """Rename an event to the name another one has, then rename that one: the slider's stops follow each event by its
    id, not by its old name."""
    BL, ML, T, MW, MS, OP = _mods()
    sc, it = _lift()
    MW.use_recipe(sc, it, "UPEND", main="West", tail="East", lift_off=0.5)
    assert not MW.propose(sc, it).problems
    ML.check(sc, it)
    ev = MW.events_of(it)
    assert len(ev) >= 3, ev
    # finding 2: the hand-over and the slack rope lie close together – their names never sit on each other
    lay = MS.layout(1600, MS.height_for(2), 1.0, ["West", "East"], {}, ev)
    rows = MS.name_rows(lay, ev, _w)
    spans = [(r, MS.name_x(lay, at, _w(n)), MS.name_x(lay, at, _w(n)) + _w(n)) for (at, n, _i), r in zip(ev, rows)
             if r is not None]
    for i, a in enumerate(spans):
        for b in spans[i + 1:]:
            assert a[0] != b[0] or a[2] <= b[1] or b[2] <= a[1], f"two event names on each other: {spans}"
    (a_at, a_name, a_id), (b_at, b_name, b_id) = ev[0], ev[1]
    ML.rename_event(sc, it, a_id, b_name)                    # A now has B's name
    ML.rename_event(sc, it, b_id, "Second")                  # B renamed: A must keep its (B's old) name
    names = {e: n for _at, n, e in MW.events_of(it)}
    assert names[a_id] == b_name and names[b_id] == "Second"
    stops = sorted((round(st.at, 3), st.name) for st in MW.master(sc, it).stops)
    want = {round(a_at, 3): b_name, round(b_at, 3): "Second"}
    for at, nm in want.items():
        got = [n for a, n in stops if abs(a - at) < 0.01]
        assert got and got[0] == nm, f"the stop at {at} % is called {got} (its event is “{nm}”)"
    # an empty name from the rename dialog is refused, no traceback
    got = _no_traceback("multi_event_name", event=a_id, name="   ")
    assert "FINISHED" not in got
