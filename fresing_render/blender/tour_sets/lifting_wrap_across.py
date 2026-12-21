"""Test tour set "lifting_wrap_across": one sling round a part, its two ends on two padeyes of a spreader (task 0655e).

The box beam of ``test_wrap.step`` under the built-in SB-10, the way a user gets there: the card 'Beam + 2 slings round
a part', sling B taken off the canvas, sling A made 6 m long and set to **2 padeyes** (a basket under the beam, one end up
to each padeye), its spot clicked on the beam's middle, Put on the load, hung on the AT-40's hook. ``set_up_example`` is
shared by the stop and the PC check's line ``lifting.wrap_across``."""

from __future__ import annotations

import os

from ..tour import (
    ALL, DATA, LIFT_VIEW, MOTION, Build, _camera, _check, _shot, _yard, _yard_crane, stop, tour_set)
from . import lifting_wrap_spreader as TS
from .lifting_wrap import WRAP_CRANE, WRAP_CRANE_AT

LENGTH = 6.0                                               # m: long enough to go under the beam and up to both padeyes


def one_sling_across(scene, ld) -> str:
    """The card's set with sling B removed and sling A on both padeyes, by the window's own buttons; A's end id."""
    import bpy

    from .. import gear_nodes as GN
    from .. import lifting_wrap as LW
    from ...core import gear_layout as GL
    from ...core import lifting_set as LS
    if bpy.ops.fresing.gear_card(card=LS.BEAM_ROUND) != {"FINISHED"}:
        raise ValueError("The card 'Beam + 2 slings round a part' did not start the set")
    g = GN.graph(ld)
    a, b = LW.end_ids(g)
    for nid in (b, g.parent(b)):                          # sling B with its end: selected on the canvas, X
        GL.remove(g, nid)
    GN.set_graph(ld, g, "remove")
    GN.select_node(None)
    if bpy.ops.fresing.gear_leg_length(node=g.parent(a), length=LENGTH) != {"FINISHED"}:
        raise ValueError(f"The sling could not be made {LENGTH:g} m long")
    if bpy.ops.fresing.gear_end_set(node=a, key="hitch", value="across") != {"FINISHED"}:
        raise ValueError("'2 padeyes' did not hang the sling from both padeyes")
    return a


def set_up_example(scene, crane=None, hang: bool = True):
    """The beam as a load in one basket across the SB-10's two padeyes, Put on the load, then – ``hang`` and a ``crane``
    – hung on the hook. Returns (load, Put on's ``WrapPut``); ValueError with the plain reason."""
    import bpy
    import numpy as np
    from mathutils import Vector

    from .. import gear_window as GW
    from .. import lifting, lifting_rig
    from ..tour import _update
    beam = TS.spreader_part(scene)
    ld = lifting.new_load(scene, [beam], TS.SP_LOAD)
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", TS.SP_MASS, "ESTIMATE"
    GW.set_load(ld)
    one_sling_across(scene, ld)
    _update()
    bb = np.array([beam.matrix_world @ Vector(c) for c in beam.bound_box])
    o = (float(bb[:, 0].mean()), float(bb[:, 1].mean()), float(bb[:, 2].max()) + 1.0)
    got, why = GW.pick_ray(bpy.context, o, (0.0, 0.0, -1.0))
    if why or got != "A":
        raise ValueError(f"The sling's spot: {why or got}")
    put = GW.put_on(bpy.context, GW.the_load(scene))
    if put.blocked:
        raise ValueError("Put on the load: " + "; ".join(w for w, s in put.words if s == "bad"))
    ld = GW.the_load(scene)
    if hang and crane is not None:
        p = lifting.above_load(scene, ld, rigging=True, crane=crane)
        if p is None:
            raise ValueError("The AT-40 does not reach above the beam")
        a = lifting.hook_to(scene, crane, p, ld)
        if not a.ok:
            raise ValueError(f"Hook to here: {a.reason}")
        lifting_rig.hang(scene, crane, ld)
        _update()
    return ld, put


@tour_set("lifting_wrap_across", "Lifting plan, one sling across two padeyes", "test_wrap.step", added="next", order=608)
def build_lifting_wrap_across(b: Build):
    """Task 0655e: the box beam on a quayside yard in one web sling under it, one end up to each padeye of the SB-10, on
    the hook of the AT-40 behind it."""
    sc = b.scene
    _yard(b)
    c = _yard_crane(b, os.path.join(DATA, "lifting", WRAP_CRANE), WRAP_CRANE_AT)
    try:
        set_up_example(sc, c)
    except ValueError as exc:
        _check(False, str(exc))
    _camera(b, LIFT_VIEW, "Tour lifting wrap across", lens=35.0, points=TS._points(sc))
    _shot(b, "@lifting_wrap_across")


def _check_lifting_wrap_across(scene):
    from .. import lifting_rig
    s = TS.summary(scene)
    _check(s["state"] == "HUNG", f"the beam is not on the hook ({s['state']})")
    _check(len(s["wraps"]) == 1 and s["wraps"][0].get("across"), f"one sling across two padeyes expected: {s['rows']}")
    _check(len(s["drawn"]) == 1, f"{len(s['drawn'])} slings drawn round the beam: 1 expected")
    _check(len(s["spreader"]) >= 3, f"the spreader's pieces drawn: {len(s['spreader'])} (spreader, link, top legs)")
    f = [lg["force"] for lg in lifting_rig.result(s["load"])["legs"] if not lg["at_hook"]]
    _check(len(f) == 2 and max(f) - min(f) <= 0.02 * max(f), f"the sling's two legs do not pull alike: {f}")
    _check(abs(s["tilt"]) < 0.5, f"the beam tilts {s['tilt']:.1f}° in the sling")
    _check(bool(s["c4"]) and all(c["status"] != "red" for c in s["c4"]), "a C4 row is red or missing")
    return f"{s['rows'][0]}; legs {f[0] / 1000:.2f} and {f[1] / 1000:.2f} kN, tilt {s['tilt']:.1f}°"


stop("lifting_wrap_across", MOTION, "lifting_wrap_across", "Lifting: one sling across two padeyes",
     "A box beam (0.85 t – invented) hangs on the AT-40 in one web sling: the sling goes under the beam's middle and its "
     "two ends run up to the two padeyes of the spreader beam SB-10. In 8 Lifting plan > Rigging > Lifting gear… the end "
     "'A' is set to Hitch > 2 padeyes, so two lines go from the sling up to the spreader on the canvas. The beam hangs level "
     "across the spreader and both ends of the sling pull alike. Rigging says 'Sling A round BOX BEAM – basket across two "
     "padeyes'; the C4 row is amber: the sling's ends run far off the plumb, and one sling holds the beam level "
     "on its width alone (two slings, or tag lines).",
     where="8 Lifting plan > Rigging > Lifting gear…", since="next", check=_check_lifting_wrap_across,
     setup=None, models=ALL, order=814)
