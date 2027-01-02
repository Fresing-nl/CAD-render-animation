"""1054c. Count invalidations at the source, without a graphics driver."""

SECS = 22      # until a run has recorded it (task 1022)
from types import SimpleNamespace as NS

import pytest

bpy = pytest.importorskip("bpy")


def area(calls, key):
    def region(kind):
        return NS(type=kind, tag_redraw=lambda: calls.append((key, kind)))
    return NS(type="VIEW_3D", as_pointer=lambda: key, tag_redraw=lambda: calls.append((key, "ALL")),
              regions=[region(k) for k in ("WINDOW", "UI", "TOOLS", "HEADER")])


def test_drag_turn_and_cancel():
    from fresing_render.blender import view_nav as nav
    calls = []
    a = area(calls, 1)
    view = NS(is_orthographic_side_view=False)
    op = NS(_area=a, _rv3d=view, _moved=True, _trackball=False, _rot=(1, 0, 0, 0), _rot0=(1, 0, 0, 0),
            _loc0=(0, 0, 0), _pivot=(1, 0, 0), _prev=(1, 1), _sens=0.1, _reverse=1, _persp0="PERSP")
    nav.FRESING_OT_view_turn._apply(op, None, (2, 1))
    assert calls == [(1, "WINDOW")]
    nav.FRESING_OT_view_turn.modal(op, None, NS(type="ESC", value="PRESS"))
    assert calls == [(1, "WINDOW")] * 2 and view.view_location == op._loc0


def windows(monkeypatch, module):
    calls = []
    areas = [area(calls, i) for i in (1, 2)]
    wm = NS(windows=[NS(screen=NS(areas=[a])) for a in areas])
    monkeypatch.setattr(module, "bpy", NS(context=NS(window_manager=wm)))
    return calls, areas


def test_hover_crosses_windows(monkeypatch):
    from fresing_render.blender import hover
    calls, (a, b) = windows(monkeypatch, hover)
    monkeypatch.setattr(hover, "_S", dict(hover._S, op=object(), mouse=None, hover=None, area=0))
    monkeypatch.setattr(hover, "_region_ray", lambda *_: (None, 0, 1))
    monkeypatch.setattr(hover, "enabled", lambda: True)
    monkeypatch.setattr(hover, "look", lambda *_: NS(text="hit"))
    event = NS(mouse_x=4, mouse_y=5)
    ctx = NS(area=a, scene=None, evaluated_depsgraph_get=lambda: None)
    hover.move(ctx, event)
    assert calls == [(1, "WINDOW")]
    calls.clear()
    ctx.area = b
    hover.move(ctx, event)
    assert sorted(calls) == [(1, "WINDOW"), (2, "WINDOW")]
    calls.clear()
    hover.end(None)
    assert calls == [(2, "WINDOW")]


@pytest.mark.parametrize("panes", (1, 4))
def test_pick_list_hover(monkeypatch, panes):
    from fresing_render.blender import hover, pick_list as pick
    calls = []
    op = NS(_gen=9, _region=NS(x=0, y=0, tag_redraw=lambda: calls.append((1, "WINDOW"))), _area=area(calls, 1))
    op._area.regions.extend(area(calls, 1).regions[0] for _ in range(panes - 1))
    monkeypatch.setattr(pick, "_S", dict(on=True, gen=9, hover=-1, rows=[]))
    monkeypatch.setattr(hover, "undo_asked", lambda *_: "")
    monkeypatch.setattr(pick, "box_for", lambda *_: None)
    monkeypatch.setattr(pick.core, "row_at", lambda *_: 1)
    monkeypatch.setattr(pick.core, "inside", lambda *_: True)
    e = NS(mouse_x=4, mouse_y=4, type="MOUSEMOVE", value="NOTHING")
    for _ in range(2):
        pick.FRESING_OT_pick_from_list.modal(op, None, e)
    assert calls == [(1, "WINDOW")] * panes


def test_marker_shade_lives_one_draw(monkeypatch):
    from fresing_render.blender import side_look as look
    calls = []
    region = NS(as_pointer=lambda: 99, type="UI")
    context = NS(region=region)
    monkeypatch.setattr(look, "bpy", NS(context=context))
    monkeypatch.setattr(look, "_in_side_panel", lambda _: True)
    monkeypatch.setattr(look, "lines_on", lambda: False)
    monkeypatch.setattr(look, "_S", dict(look._S, expect={}, pc={"r_step_1": NS(icon_id=2)}, line="#FFFFFF",
                                        handle=object()))
    monkeypatch.setattr(look, "line_hex", lambda: calls.append(1) or "#FFFFFF")
    for turn in (1, 2):
        for _ in range(40):
            look.expect(context)
            assert look.arrow(False, "step") == 2
        look._draw()
        assert len(calls) == turn


def test_wear_sliders_read_selection_once(monkeypatch):
    from fresing_render.blender import ui_condition as wear
    scene = NS(fresing=NS(wear_for="THING"))
    context = NS(scene=scene)
    calls = []
    monkeypatch.setattr(wear, "bpy", NS(context=context))
    monkeypatch.setattr(wear, "target", lambda _: calls.append(1) or wear.Target())
    monkeypatch.setattr(wear, "now", lambda *_: (wear.CO.NEW, "", False))
    monkeypatch.setattr(wear, "ready_buttons", lambda *_: None)
    monkeypatch.setattr(wear, "gap", lambda *_: None)
    monkeypatch.setattr(wear, "hint", lambda *_: None)

    class Layout:
        def prop(self, settings, key, **kw):
            if key not in ("wear_show", "wear_for"):
                assert wear._choice() is wear.CO.NEW

        def __getattr__(self, _):
            return lambda *a, **k: self

    panel = NS(layout=Layout())
    for i in (1, 2):
        draw = wear.FRESING_PT_wear.draw
        getattr(draw, "_fr_body", draw)(panel, context)
        assert len(calls) == i
    wear._choice()
    assert len(calls) == 3


def test_pulse_refreshes_both_views_without_panels(monkeypatch):
    from fresing_render.blender import part_show
    calls, _ = windows(monkeypatch, part_show)
    part_show._redraw()
    assert calls == [(1, "WINDOW"), (2, "WINDOW")]


def test_path_hover_moves_between_windows(monkeypatch):
    from fresing_render.blender import drive_view as drive
    calls, (a, b) = windows(monkeypatch, drive)
    ctx = drive.bpy.context
    monkeypatch.setattr(drive, "STATE", dict(drive.STATE, hover=None))
    monkeypatch.setattr(drive, "_quiet", lambda _: False)
    monkeypatch.setattr(drive, "_busy", lambda: False)
    monkeypatch.setattr(drive, "lines", lambda _: [1])
    monkeypatch.setattr(drive, "_here", lambda *_: NS(x=0, y=0))
    monkeypatch.setattr(drive, "view", lambda _: (None, ctx.area, None))
    monkeypatch.setattr(drive, "rv3d_of", lambda _: None)
    monkeypatch.setattr(drive, "find", lambda *_: (None, NS(key="path"), None, 1))
    e = NS(mouse_x=4, mouse_y=4)
    ctx.area = a
    drive.look(ctx, e)
    assert calls == [(1, "WINDOW")]
    calls.clear()
    ctx.area = b
    drive.look(ctx, e)
    assert sorted(calls) == [(1, "WINDOW"), (2, "WINDOW")]
    assert drive.under(ctx) is not None
    ctx.area = a
    assert drive.under(ctx) is None


def test_window_opening_waits_for_dimensions_not_fixed_delays(monkeypatch):
    from fresing_render.blender import ops_setup as setup, editors
    job = dict(todo=["HORIZONTAL"], pair=True, tries=0, win=object(), gen=1)
    monkeypatch.setattr(setup, "_STATE", dict(busy=True, gen=1, phase=1))
    monkeypatch.setattr(setup, "_alive", lambda _: True)
    monkeypatch.setattr(editors, "settled", lambda: True)
    monkeypatch.setattr(setup, "_settled", lambda _: False)
    monkeypatch.setattr(setup, "_take", lambda _: None)
    monkeypatch.setattr(setup, "_split", lambda *_: True)
    monkeypatch.setattr(setup, "_finish", lambda _: None)
    assert setup.opening_progress() == 1 / 3
    assert setup._run(job) and job["todo"]
    monkeypatch.setattr(setup, "_settled", lambda _: True)
    assert 0 < setup._run(job) <= .02
    assert setup.opening_progress() == 2 / 3 and not job["todo"]
    assert setup._run(job) is None and not setup.opening_progress()


def test_selection_probes_never_count_the_graph():
    from fresing_render.blender import handlers, web3d
    u = NS(is_updated_transform=False, is_updated_geometry=False, is_updated_shading=False)

    class Updates:
        def __init__(self):
            self.read = 0

        def __iter__(self):
            for _ in range(25000):
                self.read += 1
                yield u

    dg = NS(updates=Updates(), id_type_updated=lambda kind: kind == "SCENE")
    assert not handlers._only_selection(dg)
    assert dg.updates.read == 2
    dg.id_type_updated = lambda kind: kind == "OBJECT"
    assert not web3d._only_selection(dg)
    assert dg.updates.read == 2
    dg.id_type_updated = lambda kind: kind == "SCENE"
    dg.updates = [u]
    assert web3d._only_selection(dg) and handlers._only_selection(dg)


def test_plain_panel_counts_once_per_project_change(monkeypatch):
    from fresing_render.blender import panel_cache as cache, panels
    reads = []

    class Objects:
        def __len__(self):
            reads.append(1)
            return len(reads)

    ctx = NS(region=True, scene=NS(session_uid=-1))
    monkeypatch.setattr(cache, "bpy", NS(data=NS(objects=Objects())))
    monkeypatch.setattr(cache, "_N", {"key": None})
    monkeypatch.setattr(cache, "_CHANGED", [0])
    monkeypatch.setattr(cache, "STATS", cache.STATS.copy())

    def draw(self, context):
        return [cache.state_key(context.scene)[1] for _ in range(5)]

    call = panels._plain_draw(draw)
    for n in (1, 2):
        assert call(None, ctx) == [n] * 5
        assert call(None, ctx) == [n] * 5
        cache.changed()
    assert len(reads) == 2
    assert cache.state_key(ctx.scene)[1] == 3


def test_tree_reads_kind_once_and_warms_before_hover_boxes(monkeypatch):
    from fresing_render.blender import build, hover, logic, tree
    reads = []

    def get(key):
        if key == build.PROP_KIND:
            reads.append(key)
            return "part"
        return None

    sc = NS(objects=[NS(get=get, parent=None)] * 100, name="ship")
    monkeypatch.setattr(logic, "_TREE", dict(tree=None, key=None, gen=0))
    monkeypatch.setattr(tree, "warm_rows", lambda _: iter(["rows"]))
    monkeypatch.setattr(hover, "_B", {})
    monkeypatch.setattr(hover, "_moved_on", lambda *_: None)
    work = hover._warm_pieces(sc, None, ())
    assert next(work) == "rows"
    assert logic.tree_kept() and len(reads) == 100


def test_maker_draw_lists_only_editable_pieces_in_one_pass(monkeypatch):
    from fresing_render.blender import ops_maker_area as area
    visits = []
    pieces = [NS(id=str(i), KIND="surface", surface="stone") for i in range(100)]
    pieces[1:1] = [NS(id="garden", KIND="garden"), NS(id="car park 1", KIND="surface"),
                   NS(id="pad", KIND="ground_pad")]
    monkeypatch.setattr(area.M, "pieces", lambda _: visits.append(1) or pieces)
    rows = area.rows(None)
    assert len(rows) == 101
    labels = list(area.labels(rows))
    assert visits == [1]
    assert labels == [area.name_of(None, st) for st in rows]
    assert labels[:3] == ["Surface 1 · stone", "Level ground", "Surface 2 · stone"]


def test_stress_counts_turn_probes_and_panel_draws():
    from fresing_render.pccheck import interface_cost
    result = {}
    interface_cost.counts(bpy.context.scene, lambda name, n, *unit: result.update({name: n}))
    assert result["turn, view redraws"] == 1
    assert result["turn, other redraws"] == 0
    assert result["selection check, entries read"] == 2
    assert result["move, Web 3D entries read"] == 0
    assert result["ten tab questions, object counts"] <= 1


def test_stress_counts_each_change_handler(monkeypatch):
    from fresing_render.pccheck import interface_cost
    result = {}

    def on_click():
        return True

    monkeypatch.setattr(on_click, "__module__", "fresing_render.blender.sample")
    listeners = bpy.app.handlers.depsgraph_update_post
    listeners.append(on_click)
    try:
        interface_cost.change(lambda: (on_click(), on_click()), lambda name, n, *unit: result.update({name: n}))
    finally:
        listeners.remove(on_click)
    assert result["selection, handler calls"] == 2
    assert result["selection, sample.on_click calls"] == 2
    assert result["selection, sample.on_click mean"] >= 0
