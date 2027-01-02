"""1054c. Count invalidations at the source, without a graphics driver."""
from types import SimpleNamespace as NS

import bpy
import pytest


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


def test_pick_list_hover(monkeypatch):
    from fresing_render.blender import hover, pick_list as pick
    calls = []
    op = NS(_gen=9, _region=NS(x=0, y=0, tag_redraw=lambda: calls.append((1, "WINDOW"))), _area=area(calls, 1))
    monkeypatch.setattr(pick, "_S", dict(on=True, gen=9, hover=-1, rows=[]))
    monkeypatch.setattr(hover, "undo_asked", lambda *_: "")
    monkeypatch.setattr(pick, "box_for", lambda *_: None)
    monkeypatch.setattr(pick.core, "row_at", lambda *_: 1)
    monkeypatch.setattr(pick.core, "inside", lambda *_: True)
    e = NS(mouse_x=4, mouse_y=4, type="MOUSEMOVE", value="NOTHING")
    for _ in range(2):
        pick.FRESING_OT_pick_from_list.modal(op, None, e)
    assert calls == [(1, "WINDOW")]
