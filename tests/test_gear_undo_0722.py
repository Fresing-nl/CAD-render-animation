"""Task 0722 – one Ctrl+Z is one step on the lifting-gear canvas: a canvas whose load is gone (the test tour's lifting
project: its canvas names the load "IBC", which a later stop took out) can never match a text, so it is not "half done"
and an undo does not step on past it. 0545's real half-done drop is still passed over (``test_gear_nodes.py``)."""
from __future__ import annotations

import os
import sys

import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gear_sets  # noqa: E402

import fresing_render  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _fresh():
    from fresing_render.blender import gear_nodes as gn
    bpy.ops.wm.read_homefile(use_empty=True)
    gn.STATE.update({"g_text": None, "g": None, "last_sel": None, "msg": "", "fold_on": False, "open": {}})
    sc = bpy.context.scene
    ld = sc.fresing.lifting.loads.add()
    ld.name = "IBC"
    gn.set_graph(ld, gear_sets.SETS["a"]())
    t = gn.canvas(None, ld)
    return sc, ld, t, gn


def test_a_canvas_whose_load_is_gone_is_not_half_done():
    sc, ld, t, gn = _fresh()
    assert t.get(gn.LOAD_KEY, "").startswith("LD:")
    assert not gn._half_done(t)
    n = next(iter(t.nodes))
    n.location = (n.location.x + 500, n.location.y)     # a real half-done step while the load is there
    assert gn._half_done(t)
    sc.fresing.lifting.loads.remove(sc.fresing.lifting.loads.find("IBC"))
    assert gn.load_of(t) == bpy.context.scene           # the canvas falls back: an empty set, nodes left
    assert len(t.nodes) > 0
    assert not gn._half_done(t)                         # never matchable: one Ctrl+Z stays one step
    s0 = gn.STATE["skipped"]
    gn.STATE.update({"auto": 0, "taking_back": 0, "text_wins": False})
    gn._after_undo(False)
    assert gn.STATE["skipped"] == s0
    gn.STATE.update({"text_wins": False, "dirty": False, "auto": 0, "g_text": None, "g": None})
    bpy.ops.wm.read_homefile(use_empty=True)
