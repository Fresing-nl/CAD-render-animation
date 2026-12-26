"""**Put on the forks** (task 0891h): the user's own model or a prop on the forks of a machine from ``core/vehicles`` – its long side across them, the
forks at the width of its pockets (or half its own width) and long enough, the carriage against it; it rides along from then on.

    words = put_on(scene, machine, thing)      a machine with forks (another tool gives way to them); refused = ValueError, a sentence, nothing changed
    again(scene, machine)                      after ``vehicles.change`` (forks higher, another size): everything on it where the forks are now
    take_off(scene, thing)                     free again, on the spot where it is
    on_forks(scene, machine)                   what stands on them

It is held by the constraint a library part is fixed with (``build.HOLD``); its own place stays as it was, so what is saved is that one constraint.
How it goes on the forks is worked out by ``core/vehicles/goods.fit`` (no Blender); no button yet: the page of a machine is task 0891j."""
from __future__ import annotations

import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import build, logic, parts, vehicles
from ..core import vehicles as V
from ..core.vehicles import goods, machine_frame as F
from ..core.vehicles.machine_tools import forks as FK

FORKS = ("forks", "forks_move", "forks_turn")
GAP = .006                                                             # metres between the load and the carriage


def _top(ob):
    """What is put on: the whole model or prop ``ob`` belongs to."""
    while ob.parent is not None:
        ob = ob.parent
    return ob


def on_forks(scene, machine) -> list:
    own = set(machine.children_recursive) | {machine}
    return [o for o in scene.objects if o.parent is None and not parts.is_part(o) and (c := o.constraints.get(build.HOLD)) is not None and c.target in own]


def _upright(top) -> Matrix:
    """Its own place without what holds it."""
    return top.matrix_basis.copy()


def _shape(top) -> tuple:
    """(points, triangles) of all that shows of it, as it stands by itself: x along its own front, z up, metres."""
    here = logic.world(top)
    base = _upright(top)
    heading = Matrix.Rotation(-base.to_euler("XYZ").z, 4, "Z")
    lift = heading @ Matrix.Translation(-base.translation) @ base @ here.inverted()
    P, T, n = [], [], 0
    for o in [top, *top.children_recursive]:
        if o.type != "MESH" or o.hide_render or not len(o.data.vertices) or not len(o.data.polygons):
            continue
        me = o.data
        p = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", p)
        me.calc_loop_triangles()
        t = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", t)
        m = np.array(lift @ logic.world(o), float)
        P.append(p.reshape(-1, 3).astype(float) @ m[:3, :3].T + m[:3, 3])
        T.append(t.reshape(-1, 3) + n)
        n += len(P[-1])
    if not P:
        raise ValueError(f"'{top.name}' has no shape to put on the forks")
    return np.concatenate(P), np.concatenate(T)


def _forks(sp) -> tuple:
    """(layout, the node the forks ride on, their face between them there, their sizes)."""
    lay = F.FRAME.layout(sp)
    puts = [p for p in lay.rig.puts if p.kind == "tool" and p.v.get("part") == "fork"]
    one = next((p for p in lay.rig.puts if p.kind == "tool" and p.shape == "forks_35"), None)
    if one is not None:                                               # both forks in one piece (the 3.5 t with its finished look): measured as drawn
        from ..core.vehicles import modular as M
        P = np.concatenate([p.V for q in lay.pieces() if q.module.id == "forks_35" for p in M.model_of(q, "near", False, F.BUDGET).parts if p.name in ("FORK", "FORK TIP")])
        y, blade = P[P[:, 1] > 0, 1], P[(P[:, 0] > .8 * one.v["long"]), 2]
        return lay, one.on, one.at, (one.v["long"], float(np.ptp(y)), float(blade.max()), float(P[:, 2].max())), float(y.max() + y.min())
    if len(puts) != 2:
        raise ValueError("This machine has no forks")
    a, b = puts
    node = a.on if a.on == b.on else lay.tool_at[0]
    return lay, node, tuple((np.array(a.at) + np.array(b.at)) / 2), a.v["sizes"], abs(a.at[1] - b.at[1])


def _place(sp, node, at) -> Matrix:
    """The forks' face in the machine's own coordinates as it stands: x along the forks, z up from their underside."""
    st = F.FRAME.layout(sp).state
    o = np.array(st.at(node, at), float)
    x, y, z = (np.array(st.at(node, tuple(np.add(at, d))), float) - o for d in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    return Matrix([[x[i], y[i], z[i], o[i]] for i in range(3)] + [[0, 0, 0, 1]])


def _check(machine, thing):
    if not vehicles.is_vehicle(machine):
        raise ValueError("Click a machine with forks")
    if V.design_of(vehicles.spec(machine)).frame is not F.FRAME:
        raise ValueError("This vehicle carries no forks")
    top = _top(thing)
    if top == _top(machine):
        raise ValueError("A machine cannot stand on its own forks")
    if vehicles.is_vehicle(top) or parts.is_part(top) or top.type not in ("EMPTY", "MESH"):
        raise ValueError("Pick a model or a prop to put on the forks")
    p = machine
    while p is not None:
        if p == top:
            raise ValueError(f"The machine itself stands on '{top.name}'")
        p = build.above(p)
    return top


def put_on(scene, machine, thing) -> str:
    """Put the model or prop ``thing`` belongs to on the machine's forks, the forks set to it. Says in a sentence how it went."""
    top = _check(machine, thing)
    bpy.context.view_layer.update()
    P, T = _shape(top)
    sp = vehicles.spec(machine)
    first = {}
    if sp.get("tool") not in FORKS:
        why = V.why_not(sp, "tool", "forks")
        if why:
            raise ValueError(why)
        first["tool"] = "forks"
    if sp.get("tool_load", "none") != "none" or first:
        first["tool_load"] = "none"
    if first.get("tool"):
        sp = V.change(sp, tool="forks")
    sp = V.change(sp, tool_load="none")
    _lay, _n, _a, (_L, w, t, _h), _s = _forks(sp)
    move = sp["tool"] == "forks_move"
    if move:
        q = next(m for m in F.FRAME.layout(sp).rig.moves if m.id == "spread")
        lo, hi, step = q.lo, q.hi, .01
    else:
        f = V.field_of(sp, "tool_spread")
        lo, hi, step = max(f.lo, w + .03), f.hi, f.step
        wide = FK.fork_size(F.FRAME.layout(sp).v("tool"))[5]
        hi = min(hi, max(wide - w, .3))
    long = V.field_of(sp, "tool_long")
    got = goods.fit(P.min(0), P.max(0), P, T, w + .01, t + .01, (lo, hi), long.hi)
    want = {"tool_long": long.on_step(got.long, math.ceil), "to_spread" if move else "tool_spread": round(min(hi, max(lo, round(got.spread / step) * step)), 3)}
    sp = V.change(sp, **want)
    vehicles.change(scene, machine, **{**first, **{k: sp[k] for k in want}})
    _seat(scene, machine, top, got, P)
    L = _forks(sp)[3][0]
    out = f"It stands on the forks, {'which go into its pockets' if got.pockets else 'on top of them'}: they are {got.spread:.2f} m apart and {L:.2f} m long"
    if got.size[0] > 1.5 * L:
        out += f". It sticks out {got.size[0] - L:.1f} m past their tips"
    return out


def _seat(scene, machine, top, got, P) -> None:
    sp = vehicles.spec(machine)
    _lay, node, at, (_L, _w, t, _h), _s = _forks(sp)
    turn = Matrix.Rotation(math.pi / 2, 4, "Z") if got.quarter else Matrix.Identity(4)
    Q = P @ np.array(turn.to_3x3()).T
    lo, hi = Q.min(0), Q.max(0)
    base = _upright(top)
    stands = Matrix.Rotation(-base.to_euler("XYZ").z, 4, "Z") @ Matrix.Translation(-base.translation) @ base      # as ``_shape`` saw it
    to = Matrix.Translation(Vector((GAP - lo[0], -(lo[1] + hi[1]) / 2, t + got.z - lo[2]))) @ turn @ stands
    want = logic.world(machine) @ _place(sp, node, at) @ to
    on = machine
    if machine.type != "MESH":                                         # a machine in parts: on the part that carries the forks
        on = next((o for o in machine.children_recursive if o.get(vehicles.PART) == node), machine)
    bpy.context.view_layer.update()
    parts.hold_by(top, on, logic.world(on).inverted() @ want @ base.inverted())
    bpy.context.view_layer.update()
    parts._ride(scene)


def again(scene, machine) -> int:
    """What stands on the forks, where they are now (its fit is worked out from its own shape, so it is the same every time) -> how many."""
    have = on_forks(scene, machine)
    if not have:
        return 0
    sp = vehicles.spec(machine)
    if sp.get("tool") not in FORKS:
        for top in have:
            take_off(scene, top)
        return 0
    _lay, _n, _a, (_L, w, t, _h), apart = _forks(sp)
    if sp["tool"] == "forks_move":
        apart = F.FRAME.layout(sp).state.p["spread"]
    for top in have:
        P, T = _shape(top)
        got = goods.fit(P.min(0), P.max(0), P, T, w + .01, t + .01, (apart - .03, apart + .03), 2.4)
        _seat(scene, machine, top, got, P)
    return len(have)


def take_off(scene, thing) -> None:
    """Free again, where it is now."""
    top = _top(thing)
    c = top.constraints.get(build.HOLD)
    if c is None:
        return
    here = logic.world(top) if c.target is None else logic.world(c.target) @ c.inverse_matrix @ top.matrix_basis
    top.constraints.remove(c)
    top.matrix_basis = here
    if top.get(build.PROP_KIND) in build.MODEL_KINDS:
        build.set_mat(top, build.PROP_REST_BASIS, here)
    bpy.context.view_layer.update()
    parts._ride(scene)
