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
