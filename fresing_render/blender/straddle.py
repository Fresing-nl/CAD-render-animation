"""Slings on a hull of the user's (task 0889e): a boat lift takes any model that stands between its wheels.

``carry(scene, root, objs)`` reads the shapes of ``objs`` where they stand now and gives the boat lift slings that lie round them (``core/vehicles/slings.py``).
Nothing runs while playing: the lines are numbers in the machine's choices. ``tasks/0889/STRADDLE-API.md``.
"""
from __future__ import annotations

import bpy
import numpy as np

from ..core.vehicles import slings, spec as SP
from . import vehicles

LEAST = .05                                                       # metres: what is flatter than this is no hull


def shape_of(scene, root, objs) -> tuple:
    """Every point and triangle of the objects and what hangs below them, in the machine's own metres."""
    dg = bpy.context.evaluated_depsgraph_get()
    every, inv = [], np.array(root.matrix_world.inverted())
    for ob in objs:
        every += [o for o in (ob, *ob.children_recursive) if o.type == "MESH" and o not in every]
    Vs, Ts, n = [], [], 0
    for ob in every:
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        v, t = np.empty(3 * len(me.vertices), "f4"), np.empty(3 * len(me.loop_triangles), "i4")
        me.vertices.foreach_get("co", v)
        me.loop_triangles.foreach_get("vertices", t)
        M = inv @ np.array(ev.matrix_world)
        Vs.append(v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        Ts.append(t.reshape(-1, 3) + n)
        n += len(Vs[-1])
        ev.to_mesh_clear()
    if not Vs or not n:
        raise ValueError("There is no shape in what is picked: pick the boat")
    return np.concatenate(Vs), np.concatenate(Ts)


def fitted(sp: dict, V, T) -> dict:
    """The choices of a boat lift whose slings lie round this hull (points in the machine's metres). ``ValueError`` in plain words when it does not go."""
    lay = SP.design_of(sp).frame.layout({**sp, "load": "none", "lift": None, "hull": None})
    if lay.clashes:
        raise ValueError(lay.clashes[0].text)
    W, H, B, n = (lay.value(k) for k in ("width", "height", "wheelbase", "slings"))
    lo, hi = V.min(0), V.max(0)
    if min(hi - lo) < LEAST:
        raise ValueError("What is picked is flat: pick the whole hull")
    front, back = lay.reach
    if lo[0] > front or hi[0] < back:
        raise ValueError("The boat does not lie between the wheels: put it under the boat lift first")
    web = lay.value("web")
    xs = slings.places(V, T, n, back, front, web)
    yb = W / 2 - .12 * (lay.tonnes / 100) ** (1 / 3)
    r = lay.blocks
    # the hang points stand over the deck at the slings, as low as they can
    deck = [slings.section(V, T, x - web, x + web) for x in xs]
    if not all(len(q) for q in deck):
        raise ValueError("A sling would find nothing to hold: put the boat further under the boat lift")
    over = [q[np.abs(q[:, 0]) > .30 * np.abs(q[:, 0]).max()] for q in deck]
    half = max(np.abs(q[:, 0]).max() for q in deck)
    if half > W / 2 - .05:
        raise ValueError(f"The boat is {2 * half:.1f} m wide where the slings go, or lies beside the middle: {W:g} m is what fits between the legs")
    top = H - 1.9 * r - 2.9 * r
    hang = min(max(float(q[:, 1].max()) for q in over) + .35, top)
    low = min(float(q[:, 1].min()) for q in deck)
    if hang < low + .3:
        raise ValueError("The boat stands too high for this boat lift: a higher one, or the boat lower")
    got = slings.fit(V, T, xs, (yb, hang), (-yb, hang), web, .014)
    if not all(q["touches"] for q in got):
        raise ValueError("A sling would hang free beside the hull: put the boat further under the boat lift")
    return {**sp, "load": "none", "lift": 0.0, "hull": {"slings": [[q["x"], [list(p) for p in q["line"]]] for q in got]}}


def carry(scene, root, objs) -> dict:
    """Slings of this boat lift round ``objs``, where they are now. Returns how many and how long: {"slings": 2, "long": [9.1, 9.4]}."""
    sp = vehicles.spec(root)
    if sp.get("kind") != "boat_lift":
        raise ValueError("Slings go with a boat lift: pick one")
    V, T = shape_of(scene, root, objs)
    new = fitted(sp, V, T)
    vehicles.change(scene, root, **{k: new[k] for k in ("load", "lift", "hull")})
    return {"slings": len(new["hull"]["slings"]), "long": [round(slings.length(q[1]), 2) for q in new["hull"]["slings"]]}
