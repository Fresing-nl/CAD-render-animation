"""Test tour set "mill": Milling a slot – its build and its stops.

Task 0585d3: one file per set, loaded by ``blender/tour.py`` (the framework); ``order=`` puts the set and
each stop at their place in the tour."""

from __future__ import annotations

from ..tour import (  # noqa: F401
    Build, LOOK, MACH, _camera, _check, _milled, _ob, _points_of, _realistic_answers, _shot, _xv_show_at, stop,
    tour_set)

XV_MILL = "Mill taken apart"              # task 0480i: the mill lesson's (lessons/mill.TAKE_APART)


def _check_realistic_mill(scene):
    from .. import xviews
    _v, by, _meta = _realistic_answers(scene, XV_MILL)
    out = [a for al in by.values() for a in al if a.status == "out"]
    stays = [a for al in by.values() for a in al if a.status == "stays"]
    _check(len(out) >= 20, f"only {len(out)} pieces of the mill found a way out")
    rounds = sorted({a.round for a in out})
    _check(len(rounds) >= 3, f"the mill comes apart in {len(rounds)} rounds (expected an order)")
    first = [a for a in out if a.round == rounds[0]]
    _check(first and all("head first" in a.text for a in first), "the screws do not leave first")
    shown = xviews.state().shown / 100.0
    moving = [a for a in out if a.window[0] < shown < a.window[1]]
    still = [a for a in out if a.window[0] >= shown]
    _check(still, "at the stop's slider every piece has left already (expected some still in place)")
    return (f"{len(out)} pieces out in {len(rounds)} rounds, {len(stays)} stay; at {shown * 100:.0f} %: "
            f"{len(moving)} on their way, {len(still)} still in place")


@tour_set("mill", "Milling a slot", "test_mill.step", added="0.2.47", changed="0.2.402", order=100)
def build_mill(b: Build):
    """The mill lesson's steps (``lessons/mill.py``, task 0230): View, Show me and Build it yourself make the same
    project; the stops show what it made."""
    from .. import lesson
    lesson.run(b.scene, "mill")
    mill_leads(b.scene)                          # task 0309: the table's two travels as lead motions
    b.scene.frame_set(b.scene.frame_start)
    from .. import build
    cam = b.scene.camera                         # task 0480i: the whole mill for its take-apart, then the close-up back
    _camera(b, "ISO", "Tour take-apart", points=_points_of(build.model_roots(b.scene)[0]))
    _shot(b, "@realistic_mill")
    b.scene.camera = cam


def mill_leads(scene) -> None:
    """The test mill's lead motions (task 0309): Table X travel and Table Y travel (the mill has no door)."""
    from ...core import lead_motions as core
    from .. import lead_motions
    s = scene.fresing
    for name, joint, to in (("Table X travel", "X", 0.3), ("Table Y travel", "Y", 0.2)):
        if s.lead_motions.get(name) is None and s.joints.get(joint) is not None:
            lead_motions.add(scene, name, [core.Row(joint, 0.0, to, easing="SMOOTH")], seconds=3.0)


def _check_cut_look(scene):
    import numpy as np

    from .. import machining
    scene.frame_set(scene.frame_end)
    me = _milled(scene)
    stock = _ob(scene, "STOCK 200x200x40")
    _check(me is not None and stock.data is me, "the block does not show its cut")
    n = int(me.get(machining.CUT_SLOT, -1))
    _check(0 < n < len(stock.material_slots), "the milled block has no material slot for cut faces")
    mi = np.empty(len(me.polygons), np.int32)
    me.polygons.foreach_get("material_index", mi)
    cut = int((mi == n).sum())
    _check(cut > 0, "no face of the slot has the cut look")
    mat = stock.material_slots[n].material
    _check(mat is not None and mat.get("fr_material") == "steel_machined",
           f"cut faces show '{mat.name if mat else 'nothing'}', not machined steel")
    return f"{cut} cut faces machined, the rest mill scale"


def _check_chips(scene):
    import bpy

    from .. import chips
    scene.frame_set(scene.frame_end)
    _milled(scene)
    scene.frame_set(scene.frame_end)
    n = sum(len(o.data.vertices) for o in (bpy.data.objects.get(chips.OBJ_RIDE), bpy.data.objects.get(chips.OBJ_WORLD))
            if o is not None)
    _check(n > 0, "no chips at the end of the cut")
    return f"{n} chips"


stop("cut_look", LOOK, "mill", "Cut faces and raw stock",
     "The steel block has dark mill scale outside; the walls and floor of the milled slot look freshly machined "
     "(bright steel).", where="4 Motion > Milling > Cut faces; 3 Looks (the block's group)",
     animation="Mill a slot", at=1.0, check=_check_cut_look, since="0.2.47", changed="0.2.195", order=130)

stop("chips", MACH, "mill", "Chips fly",
     "While the bit cuts the slot, aluminium-coloured chips fly out and land on the table, the clamps and the block.",
     where="4 Motion > Milling > Chips", animation="Mill a slot", play=True, check=_check_chips, auto="clip", since="0.2.47", changed="0.2.205",
     order=1170)

stop("realistic_mill", MACH, "mill", "The mill taken apart, halfway",
     "The test mill halfway through its realistic take-apart (Shown 50 %): the screws and the outer pieces have left "
     "along their own ways, some pieces are on their way, the pieces deeper in still stand where they were. Drag Shown "
     "in the Exploded views window to see the whole order; a piece with no way out stays and its row says what holds "
     "it.", where="Fresing > Exploded views… (Kind: Realistic take-apart)", setup=_xv_show_at(XV_MILL, 0.5),
     check=_check_realistic_mill, since="0.2.402", order=1180)
