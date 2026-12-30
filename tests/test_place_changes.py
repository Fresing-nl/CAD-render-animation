"""Task 1025. Work on the old square is still the user's until the new one is accepted."""

import bpy

from fresing_render.blender import make_place as MP, maker_site
from fresing_render.blender import maker_workshop as MW, ops_real_place as OP
from test_make_place import app, scene  # noqa: F401


def finish(j):
    j._thread.join(60)
    assert not j._thread.is_alive()
    while j.running:
        MP.step(j, 1)
    return j.state


def village():
    sc = scene()
    OP.set_up_test(sc, 130)
    assert not OP.replaces(sc)
    return sc


def test_edits_between_press_and_switch_even_after_agreeing_to_the_same_count():
    sc = village()
    b = maker_site.buildings(sc)[0]
    maker_site.move(sc, b.id, 2, 0)
    assert OP.make(sc) is None
    j = OP.make(sc, sure=True)
    maker_site.move(sc, b.id, 3, 0)
    old = MW.state(sc).workshop
    assert finish(j) == "waiting"
    assert MP.busy() and not j.switched and MP._builders() and any("building" in x for x in j.waiting)
    assert MW.state(sc).workshop == old
    assert OP.make(sc, sure=True) is j
    assert finish(j) == "done" and not MP._builders()
    assert not OP.replaces(sc)


def test_replacement_drops_both_picks_and_undo_and_redo_cannot_retarget_them():
    sc = village()
    mk = MW.state(sc)
    mk.site_pick, mk.pick = maker_site.buildings(sc)[0].stamp_id, "wall w1"
    bpy.ops.ed.undo_push(message="Before replacing")
    assert finish(OP.make(sc)) == "done"
    assert not mk.pick and not mk.site_pick
    mk.site_pick, mk.pick = maker_site.buildings(sc)[0].stamp_id, "roof r1"
    bpy.ops.ed.undo_push(message="After replacing")
    bpy.ops.ed.undo()
    assert not MW.state(scene()).site_pick and not MW.state(scene()).pick
    bpy.ops.ed.redo()
    assert not MW.state(scene()).site_pick and not MW.state(scene()).pick
