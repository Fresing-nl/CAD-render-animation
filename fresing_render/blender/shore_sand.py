"""The wet ground of the terrain's coast in the scene (task 0842c); the formulas are ``core/wet_sand.py``'s.

* The terrain's tiles carry four numbers a point (``ATTR``), worked out from the shore's maps and the ground's height:
  ``write`` – called when maps arrive (``shore.put_on``) and when the ground changed (``maker_water.refresh``). Tiles are
  emptied before a save, so nothing of it is in a project.
* The ground's material asks two small node groups how wet it is: "FR ground shore" and "FR ground shore near". They are made
  **empty** with the material and only filled once there is a coast (``fill``): a terrain without one pays nothing, and maps
  that arrive after the last undo step make no new datablock (task 0810).
* Nothing runs in Python while a film plays: the time is a driver, as the sea's own.
"""

from __future__ import annotations

import types

import bpy
import numpy as np

from ..core import water as W
from ..core import wet_sand as WS

ATTR = WS.ATTR
TREE = "fr_ground_shore"           # on the two groups: which one
SOCKETS = {"wet": ((("Drain", "Float"), ("Tops", "Float"), ("Order", "Float")),
                   (("Here", "Float"), ("Damp", "Float"), ("Film", "Float"))),
           "near": ((), (("Near", "Float"),))}
NEAR_AT = WS.REACH + WS.DRIES + 0.6           # half swashes: up to here the ground is drawn as near ground (it shines)
OMEGA = "fr_omega"                 # the node with the swash's frequency
AT = ("fr_at_x", "fr_at_y")
TIME = "fr_time"                   # … and the time (``surroundings._drive_time``)
STATS = {"tiles": 0}               # what the last ``write`` wrote (tests)

OPENING = [False]                  # a project is being opened: the maps in memory are still the last one's
_KEPT: dict = {}                   # terrain collection's pointer -> {tile: the numbers last written}


# ---------------------------------------------------------------------------------------------------- the shader

def group(kind: str = "wet") -> bpy.types.NodeTree:
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get(TREE) == kind), None)
    if ng is None:
        ng = bpy.data.node_groups.new("FR ground shore" + (" near" if kind == "near" else ""), "ShaderNodeTree")
        ng[TREE] = kind
        for way, socks in zip(("INPUT", "OUTPUT"), SOCKETS[kind]):
            for name, sort in socks:
                ng.interface.new_socket(name, in_out=way, socket_type=f"NodeSocket{sort}")
        from . import maker_cleanup
        maker_cleanup.made(ng, "ground")
    return ng


def _have() -> list:
    return [g for g in bpy.data.node_groups if g.library is None and g.get(TREE) in SOCKETS]


def _four(b) -> tuple:
    at = b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name=ATTR)
    return at.outputs


def _on(b, at, c):
    """The fourth number, 0 where a tile has none of them (task 0879b): far from the sea nothing is written, and Cycles reads the alpha of what is
    not there as 1 – the whole land was drawn as if it lay at the water. The swash's direction is 1 long wherever it is written."""
    long = b.math("ADD", b.math("MULTIPLY", c.outputs[1], c.outputs[1]), b.math("MULTIPLY", c.outputs[2], c.outputs[2]))
    return b.math("MULTIPLY", at["Alpha"], b.math("GREATER_THAN", long, 0.01))


def _wet_nodes(nt) -> None:
    from . import shore
    from . import surroundings as S
    b = S._NB(nt)
    gin, gout = b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput")
    at = _four(b)
    c = b.new("ShaderNodeSeparateColor")
    b.put(c.inputs[0], at["Color"])
    pos = b.sep(b.new("ShaderNodeNewGeometry").outputs["Position"])
    time, omega = b.new("ShaderNodeValue"), b.new("ShaderNodeValue")
    time.name, omega.name = TIME, OMEGA
    x0, y0 = b.new("ShaderNodeValue"), b.new("ShaderNodeValue")      # the waves count from the sea's own (0, 0)
    x0.name, y0.name = AT

    def n(v):
        return shore.N(b, v)
    F = shore.Nodes(b, None, None)
    on = _on(b, at, c)
    here = b.ramp(on, 0.0, 1.0)
    also = b.ramp(on, 1.0, 2.0)
    damp, film, _since = WS.wet(F, [n(c.outputs[i]) for i in range(3)] + [n(here)], n(b.math("SUBTRACT", pos["X"], x0.outputs[0])),
                                n(b.math("SUBTRACT", pos["Y"], y0.outputs[0])),
                                n(time.outputs[0]), n(omega.outputs[0]), n(gin["Drain"]), n(gin["Tops"]), n(gin["Order"]))
    b.put(gout.inputs["Here"], here)
    b.put(gout.inputs["Damp"], F.most(damp, n(also)).s)
    b.put(gout.inputs["Film"], F.most(film, n(also) * 0.5).s)


def _near_nodes(nt) -> None:
    from . import surroundings as S
    b = S._NB(nt)
    gout = b.new("NodeGroupOutput")
    at = _four(b)
    c = b.new("ShaderNodeSeparateColor")
    b.put(c.inputs[0], at["Color"])
    b.put(gout.inputs["Near"], b.math("MULTIPLY", b.math("LESS_THAN", c.outputs[0], NEAR_AT), _on(b, at, c)))


def fill(scene, omega: float, moving: bool, at=(0.0, 0.0)) -> None:
    """The two groups with their nodes and the sea's numbers (nothing where the terrain's material has none yet)."""
    from . import surroundings as S
    for ng in _have():
        if ng.get("fr_v") != WS.VERSION or not len(ng.nodes):
            ng.nodes.clear()
            (_wet_nodes if ng[TREE] == "wet" else _near_nodes)(ng)
            ng["fr_v"] = WS.VERSION
        if ng[TREE] == "wet":
            for name, v in ((OMEGA, omega), (AT[0], at[0]), (AT[1], at[1])):
                out = ng.nodes[name].outputs[0]
                if abs(out.default_value - v) > 1e-6:
                    out.default_value = v
            S._drive_time(types.SimpleNamespace(node_tree=ng), scene, moving)


def _empty() -> None:
    for ng in _have():
        if len(ng.nodes):
            if ng.animation_data is not None:
                ng.animation_data_clear()
            ng.nodes.clear()


# ---------------------------------------------------------------------------------------------------- the ground

def _also(scene, t) -> np.ndarray | None:
    """How wet the ground is for another reason than the sea's waves (ponds, the tide), 0 … 1; None = nowhere."""
    from . import maker_water as MW
    w = MW.water(scene)
    out = MW.wetness(t, w) if w is not None and w.bodies else None
    for fn in list(MW.WET_ALSO):
        more = fn(scene, t)
        if more is not None:
            out = more if out is None else np.maximum(out, more)
    return out


def _dry_behind(t, sh, v: np.ndarray) -> None:
    """A hollow behind a dune lies as low as the beach and stays dry: only ground the water reaches from the sea is wet."""
    low = (v[..., 3] > 0.0) & (v[..., 0] < NEAR_AT)
    v[..., 0][low & ~W.flood(low | sh.sea, sh.sea)] = WS.HIGH


def values(scene, t, info) -> np.ndarray:
    """``core/wet_sand.values`` at every point of the terrain."""
    X, Y = t.grid(t.whole())
    also = _also(scene, t)
    v = WS.values(info["atlas"], X - info["at"][0], Y - info["at"][1], np.asarray(t.h, float) - info["maps"].level, 0.0 if also is None else also)
    from . import maker_water as MW
    sh = MW.shore(scene, t)
    if sh is not None:
        _dry_behind(t, sh, v)
    return v


def write(scene, t=None) -> int:
    """The tiles' numbers for the maps on show; returns how many tiles changed. Without maps: none."""
    from . import maker_terrain as MT
    from . import shore
    STATS["tiles"] = 0
    if OPENING[0]:
        return 0
    tc = MT.collection(scene)
    t = t if t is not None else (MT.current(scene) if tc is not None else None)
    if t is None:
        return 0
    info = shore.INFO.get(scene.name)
    have = MT._tile_map(tc)
    if info is None and not any(ob.data.attributes.get(ATTR) is not None for ob in have.values() if MT._full(ob)):
        return 0
    if info is not None:                           # (the material may have been made just now)
        fill(scene, float(info["atlas"].omega), bool(scene.fresing.sea_moving), info["at"])
    kept = _KEPT.setdefault(tc.as_pointer(), {})
    v = values(scene, t, info) if info is not None else None
    n = 0
    for tid in t.tile_ids():
        ob = have.get(tid)
        if ob is None or not MT._full(ob):
            kept.pop(tid, None)
            continue
        me = ob.data
        a = np.ascontiguousarray(v[t.tile_window(*tid)], np.float32).ravel() if v is not None else None
        at = me.attributes.get(ATTR)
        if a is None or not a.any():
            kept.pop(tid, None)
            if at is None:
                continue
            me.attributes.remove(at)
        else:
            if at is not None and np.array_equal(kept.get(tid), a):
                continue
            MT._attr(me, ATTR, "FLOAT_COLOR").data.foreach_set("color", a)
            kept[tid] = a
        me.update()
        n += 1
    STATS["tiles"] = n
    now = info["stamp"] if info is not None else ""
    if n or kept.get("beyond", "") != now:         # a Beach…'s coast goes on past the terrain
        from . import maker_coast
        maker_coast.write_shore(scene)
        kept["beyond"] = now
    if n:
        from . import soil
        soil.look_again(scene)
    return n


def off(scene) -> None:
    """No coast any more."""
    _empty()
    write(scene)


def forget() -> None:
    _KEPT.clear()
