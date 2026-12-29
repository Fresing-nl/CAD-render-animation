"""Test tour sets "lifting_mixed": lift points and slings round a part in one set (task 0656b).

The invented pipe spool of ``test_mixed.step`` (``tools/make_test_mixed.py``: a pipe Ø610 × 4.4 m with a flange at each
end, a padeye on top of one end, on two saddles), a chain with a shackle on the padeye and a web sling choked round the
plain pipe. Two sets (a stop's camera belongs to its set's build): to one hook (the card 'Padeye + sling round a part')
and under the built-in spreader beam SB-10 (the card 'Beam + 2 slings round a part', sling B taken off the canvas and a
chain, shackle and lift point added under the beam). Both click the padeye's hole and the pipe as the window's click
does, Put on the load, and hang it on the hook of the built-in AT-40. ``set_up_example`` is shared by the stops and the
PC check's line ``lifting.mixed`` (the same steps, no window needed)."""

from __future__ import annotations

import os

from ..tour import (
    ALL, DATA, LIFT_VIEW, MOTION, Build, _camera, _check, _shot, _update, _yard, _yard_crane, stop, tour_set)
from .lifting_wrap import WRAP_CRANE, WRAP_CRANE_AT

MIX_LOAD, MIX_PART, MIX_MASS = "Spool", "SPOOL.ASM", 1.0      # t: the invented spool (an estimate)
HOOK_SPOT = -1.0             # m along the pipe (world x): the sling's spot under one hook
BEAM_SPOT = -1.9             # m: under the SB-10, whose padeyes are 2 m either side of its middle
BEAM_SLING = 4.0             # m: the web sling under the beam (the card's 2 m do not go round a Ø610 pipe)


def spool_part(scene, name: str = MIX_PART):
    from .. import build, logic
    for r in build.model_roots(scene):
        for o in [r] + list(logic.descendants(r)):
            if o.get(build.PROP_NAME) == name:
                return o
    raise ValueError(f"No part '{name}' in the project: open test_mixed.step")


def _under_the_beam(scene, ld):
    """The card 'Beam + 2 slings round a part' with sling B and its end taken off the canvas (select, X) and a chain,
    a shackle and a lift point added under the spreader's other padeye; sling A made long enough."""
    import bpy

    from .. import gear_nodes as GN
    from .. import lifting_wrap as LW
    from ...core import gear_layout as GL
    from ...core import lifting_set as LS
    if bpy.ops.fresing.gear_card(card=LS.BEAM_ROUND) != {"FINISHED"}:
        raise ValueError("The card 'Beam + 2 slings round a part' did not start the set")
    g = GN.graph(ld)
    a, b = LW.end_ids(g)
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    for nid in (b, g.parent(b)):
        GL.remove(g, nid)
    GN.set_graph(ld, g, "remove")
    GN.select_node(None)
    if bpy.ops.fresing.gear_leg_length(node=GN.graph(ld).parent(a), length=BEAM_SLING) != {"FINISHED"}:
        raise ValueError(f"The sling could not be made {BEAM_SLING:g} m long")
    chain = GN.add("chain", under=sp, numbers={"grade": 8, "diameter": 10, "length": 4.0, "shorten_links": 0})
    shackle = GN.add("shackle", under=chain.id, numbers={"wll": 3.25, "style": "bow", "pin": "safety"})
    point = GN.add("lift_point", under=shackle.id)
    bad = [x.message for x in (chain, shackle, point) if not x.ok]
    if bad:
        raise ValueError("Under the spreader: " + "; ".join(bad))


def set_up_example(scene, crane=None, hang: bool = True, beam: bool = False):
    """The spool as a load, its padeye's hole and a spot on its pipe clicked (a ray each, as the window's click), Put
    on the load, then – ``hang`` and a ``crane`` – the hook put above it and the spool hung on the hook. ``beam``: from
    the SB-10 instead of one hook. Returns (load, Put on's ``WrapPut``); ValueError with the plain reason."""
    import bpy
    import numpy as np
    from mathutils import Vector

    from .. import gear_nodes as GN
    from .. import gear_window as GW
    from .. import lifting, lifting_rig
    from ...core import lifting_set as LS
    spool = spool_part(scene)
    pipe, padeye = spool_part(scene, "PIPE"), spool_part(scene, "PADEYE")
    ld = lifting.new_load(scene, [spool], MIX_LOAD)
    ld.mass_mode, ld.mass_t, ld.source = "ENTERED", MIX_MASS, "ESTIMATE"
    GW.set_load(ld)
    if beam:
        _under_the_beam(scene, ld)
    elif bpy.ops.fresing.gear_card(card=LS.PADEYE_ROUND) != {"FINISHED"}:
        raise ValueError("The card 'Padeye + sling round a part' did not start the set")
    GN.select_node(None)
    _update()
    # the padeye's hole, clicked in its middle along its axis (the ray goes through it)
    ray = next((r for r in GW.hole_rays(padeye) if 1.0 < r[2] < 100.0), None)
    if ray is None:
        raise ValueError("the padeye's hole was not found")
    centre = np.array(ray[0])
    got, why = GW.pick_ray(bpy.context, (float(centre[0]), float(centre[1]) - 1.0, float(centre[2])), (0.0, 1.0, 0.0))
    if why or got != 1:
        raise ValueError(f"The padeye's hole: {why or got}")
    bb = np.array([pipe.matrix_world @ Vector(c) for c in pipe.bound_box])
    x = BEAM_SPOT if beam else HOOK_SPOT
    got, why = GW.pick_ray(bpy.context, (x, float(bb[:, 1].mean()), float(bb[:, 2].max()) + 1.0), (0.0, 0.0, -1.0))
    if why or got != "A":
        raise ValueError(f"The sling's spot: {why or got}")
    put = GW.put_on(bpy.context, GW.the_load(scene))
    if put.blocked:
        raise ValueError("Put on the load: " + "; ".join(w for w, s in put.words if s == "bad"))
    ld = GW.the_load(scene)
    if hang and crane is not None:
        p = lifting.above_load(scene, ld, rigging=True, crane=crane)
        if p is None:
            raise ValueError("The AT-40 does not reach above the spool")
        a = lifting.hook_to(scene, crane, p, ld)
        if not a.ok:
            raise ValueError(f"Hook to here: {a.reason}")
        lifting_rig.hang(scene, crane, ld)
        _update()
    return ld, put


def summary(scene) -> dict:
    """What the stops and the PC check judge: the sling and the point's gear drawn, the tilt, the checks, the rows."""
    from .. import lifting_rig, lifting_wrap
    ld = next((x for x in scene.fresing.lifting.loads if x.name == MIX_LOAD), None)
    if ld is None:
        raise ValueError("the spool is not a load")
    r = lifting_rig.result(ld) or {}
    drawn = [x.obj for x in ld.rig_objects if x.obj is not None]
    return {"load": ld, "state": ld.rig_state, "wraps": r.get("wraps", []), "legs": r.get("legs", []),
            "tilt": float(r.get("tilt", 99.0)), "checks": r.get("checks", []), "drawn": lifting_wrap.drawn(ld),
            "pieces": drawn, "rows": lifting_rig.wrap_rows(scene, ld)}


def _points(scene):
    """The spool, its gear and the hook block: what the picture frames."""
    import numpy as np

    from .. import lifting
    s = summary(scene)
    obs = list(lifting.load_parts(s["load"])) + s["pieces"] + s["drawn"]
    pts = []
    for ob in obs:
        M = np.array(ob.matrix_world)
        for c in ob.bound_box:
            pts.append((M @ np.r_[np.asarray(c, float), 1.0])[:3])
    L = lifting.plan(scene)
    if L.cranes:
        h = np.asarray(lifting._hook_block_world(scene, L.cranes[0]), float)
        pts += [h + (0.0, 0.0, 0.6), h - (0.0, 0.0, 0.3)]
    return np.array(pts)


def _check_hung(scene, beam: bool) -> str:
    s = summary(scene)
    _check(s["state"] == "HUNG", f"the spool is not on the hook ({s['state']})")
    _check(len(s["wraps"]) == 1, f"{len(s['wraps'])} slings round the pipe in Rigging: 1 expected")
    _check(len(s["drawn"]) == 1, f"{len(s['drawn'])} slings drawn round the pipe: 1 expected")
    _check(len([lg for lg in s["legs"] if lg.get("name") == "1"]) == 1, f"the padeye's leg is not in the hang: {s['legs']}")
    names = {o.name for o in s["pieces"]}            # (Hang on the hook's own names: the point's, then the sling's)
    want = {f"FR shackle {MIX_LOAD} 1", f"FR sling {MIX_LOAD} 1", f"FR wrap {MIX_LOAD} A"}
    if beam:
        want.add(f"FR spreader {MIX_LOAD}")
    _check(want <= names, f"drawn: {sorted(names)} – {sorted(want - names)} missing")
    _check(abs(s["tilt"]) < 1.0, f"the spool tilts {s['tilt']:.1f}°")
    titles = {c.get("title") for c in s["checks"]}
    _check({"Lift points", "Slings round a part"} <= titles, f"Rigging's checks: {sorted(titles)}")
    _check(not [c for c in s["checks"] if c.get("status") == "red"],
           f"a red check: {[c for c in s['checks'] if c.get('status') == 'red']}")
    whole = next((p for c in s["checks"] for p in c.get("parts") or [] if p.get("title") == "the whole set"), None)
    _check(whole is not None and whole.get("use") is not None, "Rigging has no row for the whole set against its rating")
    _check(whole["use"] <= 1.0, f"the set carries {whole['use'] * 100:.0f} % of its rating")       # task 0930b
    return f"a chain on the padeye and a sling round the pipe, tilt {s['tilt']:.1f}°"


def _build(b: Build, beam: bool, camera: str, shot: str):
    sc = b.scene
    _yard(b)
    c = _yard_crane(b, os.path.join(DATA, "lifting", WRAP_CRANE), WRAP_CRANE_AT)
    try:
        set_up_example(sc, c, beam=beam)
    except ValueError as exc:
        _check(False, str(exc))
    _camera(b, LIFT_VIEW, camera, lens=35.0, points=_points(sc))
    _shot(b, shot)


@tour_set("lifting_mixed", "Lifting plan, a padeye and a sling round a part", "test_mixed.step", added="0.2.700",
          order=609.4)
def build_lifting_mixed(b: Build):
    """Task 0656b: the spool on a quayside yard with a chain on its padeye and a web sling round its pipe, on the hook
    of the AT-40 behind it."""
    _build(b, False, "Tour lifting mixed", "@lifting_mixed")


def _check_lifting_mixed(scene):
    return _check_hung(scene, False)


stop("lifting_mixed", MOTION, "lifting_mixed", "Lifting: padeye and a sling",
     "A pipe spool (Ø610 mm, 4.4 m, 1 t – invented) lies on two saddles; it has one padeye on one end and plain pipe on "
     "the other. In 8 Lifting plan > Rigging > Lifting gear… the card 'Padeye + sling round a part' started its set: a "
     "crane hook, a master link, a web sling ending in 'Round a part' and a 10 mm chain with a shackle ending in lift "
     "point 1. The padeye's hole was clicked, then the pipe, and Put on the load shortened the chain until the spool "
     "hangs level. Hang on the hook hung it on the AT-40: the chain runs down to the padeye, the sling down to the pipe "
     "and once round it. Rigging lists a row for the sling and two C4 rows, one for the lift points and one for the "
     "slings round a part, none red.",
     where="8 Lifting plan > Rigging > Lifting gear…", since="0.2.700", check=_check_lifting_mixed, setup=None,
     models=ALL, order=813.3)


@tour_set("lifting_mixed_beam", "Lifting plan, a padeye and a sling round a part from a spreader", "test_mixed.step",
          added="0.2.700", order=609.5)
def build_lifting_mixed_beam(b: Build):
    """Task 0656b: the same spool under the SB-10: the chain from one padeye of the beam, the sling from the other."""
    _build(b, True, "Tour lifting mixed beam", "@lifting_mixed_beam")


def _check_lifting_mixed_beam(scene):
    return _check_hung(scene, True)


stop("lifting_mixed_beam", MOTION, "lifting_mixed_beam", "Lifting: padeye, sling, beam",
     "The same spool under the built-in spreader beam SB-10. The set was the card 'Beam + 2 slings round a part' with "
     "sling B taken off (select the sling and its end on the canvas, X) and a chain, a shackle and a lift point added "
     "under the beam's other padeye. Sling A, made 4 m long, runs round the pipe near one end; the chain runs to the "
     "padeye near the other, shortened so the spool hangs level under the beam. Rigging lists the sling, the lift "
     "point, the spreader and its top legs, none red.",
     where="8 Lifting plan > Rigging > Lifting gear…", since="0.2.700", check=_check_lifting_mixed_beam, setup=None,
     models=ALL, order=813.4)
