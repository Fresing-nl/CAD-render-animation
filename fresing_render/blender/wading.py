"""Machines that stand, drive and dig in the sea, in the scene (task 0874). Without Blender: ``core/wading.py``.

**One sea.** The sea on the terrain is one more water of ``moving_water.py`` ("Moves the water", its film, by hand, undo, the
queue): ``water(scene)`` = the terrain's waters with the sea among them. There is no second surface and no hole: the sea's own
mesh gets one more modifier, "Moves", behind its waves. Inside the windows it makes the mesh as fine as the water that was
worked out and adds the difference that water made (0 at the window's border, so there is no seam); the sea's own material gets
foam where that says so. The numbers come from a small object that is never drawn, "FR moving water sea": points only, written in
place, four rows a point (``ROWS``). So the cut-away, the look from under water, the surf: all stay what they are.

**The live ground** (``soil.py``) is the bed of every moving water (``moving_water.BEDS``): a trench under the sea's level fills.

**Wet and dry** and **How deep**: ``wading_look.py``, ``wading_deep.py``. Nothing here is saved but the choices
(``scene.fresing.wading``)."""

from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import moving_water as MW
from ..core import wading as A
from . import live_made, maker_terrain, maker_water, wading_look

SEA = A.SEA
MOD = "Moves"
GROUP = "FR wading"
TAG = "fr_wading"
VERSION = 1                      # raise it when the nodes change
WINDOWS = 3                      # windows the sea's modifier can show at once
LOOPS = 14                       # the sea's faces are halved at most so often in a window (a plain sea's are 1 km long)
INS = ("X", "Y", "Size", "NX", "NY", "Start")
ROWS = 4                         # rows of points: (difference, deeper, foam), (drift 1 x, y, its share), (drift 2 x, y, stir), (slope x, y, 0)
F = np.float32
_WATER: dict = {}                # scene name -> (what it was made of, ``core.wading.Waters``)


# ---------------------------------------------------------------------------------------------------- the sea

def sea_object(scene):
    from . import shore
    return shore.sea_of(scene)


def seconds(scene, frame=None) -> float:
    """The sea's clock at a frame (Blender's Scene Time)."""
    f = scene.frame_current if frame is None else frame
    return float(f) * scene.render.fps_base / max(scene.render.fps, 1)


def key(scene) -> tuple:
    """Changes when the sea is another one (cheap: a panel and a check may ask)."""
    from . import shore
    if getattr(scene.fresing, "background", None) not in maker_water.SEA_KINDS:
        return ()
    ob = sea_object(scene)
    if ob is None:
        return ()
    sea, info = shore.SEA.get(scene.name) or {}, shore.INFO.get(scene.name) or {}
    return (ob.session_uid, *(round(v, 4) for v in ob.matrix_world.translation), scene.fresing.env_detail,
            bool(scene.fresing.sea_moving), info.get("stamp", ""), hash(repr(sea.get("rows"))),
            ob.data.materials[0].name if len(ob.data.materials) and ob.data.materials[0] else "")


def waves(scene):
    """The sea as it is drawn (``core.wading.Waves``)."""
    from . import floaters, shore, shore_maps
    level = maker_water.sea_level(scene)
    if bpy.app.background:
        shore_maps.sync_for_render(scene)
    info = shore.INFO.get(scene.name)
    own = None
    if info is not None and scene.fresing.env_detail == "DETAILED" and shore_maps.coast(scene):
        own = (info["atlas"], info["rows"])
    return A.Waves(floaters._drawn(scene), level, own, bool(scene.fresing.sea_moving), shore.place(scene))


def ground(scene):
    """``f(x, y)`` = what lies under the sea there (world z): the terrain, the background's flat sea bed where that lies
    higher (a drive goes over it), and a hollow the sea does not reach as dry ground."""
    t = maker_terrain.current(scene)
    level, sh = maker_water.sea_level(scene), maker_water.shore(scene, t)
    flat = level - float(scene.fresing.sea_depth) if scene.fresing.background == "SEA" else -math.inf
    dry = sh.dry_below if sh is not None and sh.dry_below.any() else None

    def at(x, y):
        x, y = np.asarray(x, float), np.asarray(y, float)
        z = np.maximum(np.asarray(t.height(x, y), float), flat)
        if dry is not None:
            i = np.clip(np.rint((x - t.rect[0]) / t.step), 0, dry.shape[1] - 1).astype(int)
            j = np.clip(np.rint((y - t.rect[1]) / t.step), 0, dry.shape[0] - 1).astype(int)
            z = np.where(dry[j, i], np.maximum(z, level + 0.05), z)
        return z if t.outline is None else np.where(t.inside(x, y), z, flat)
    return at


def names(scene) -> set:
    """What moves through the sea on a terrain and makes its own foam there: no ring of hull foam is drawn round it where it
    stood once (``surroundings._still_names``)."""
    from . import drive, moving_water
    if getattr(scene.fresing, "background", None) != "SEA" or maker_terrain.collection(scene) is None:
        return set()
    ring = moving_water.ringed(scene)                    # task 0862e: a vessel on the open sea keeps her ring, one in a harbour not
    ticked = [o for o in moving_water.nodes(scene) if o.name not in ring]
    out = {drive.thing_of(scene, it) for it in drive.items(scene)} | set(ticked)
    return {o.name for o in out if o is not None} | moving_water.hull_names(scene, ticked)


def water(scene):
    """``maker_water.water`` with the sea among the waters (the same one as long as nothing changed)."""
    own = maker_water.water(scene)
    if own is None or getattr(scene.fresing, "background", None) not in maker_water.SEA_KINDS or sea_object(scene) is None:
        return own
    t = maker_terrain.current(scene)
    sh = maker_water.shore(scene, t)
    if sh is None:
        return own
    if bpy.app.background:
        from . import shore_maps
        shore_maps.sync_for_render(scene)
    k = key(scene)
    got = _WATER.get(scene.name)
    if got is None or got[0] is not own or got[1] is not sh or got[2] != k:
        sea = got[4] if got is not None and got[1] is sh and got[2] == k else A.body_of(t, sh, 0.9 * sh.hs)
        got = _WATER[scene.name] = (own, sh, k, A.Waters(own, sea), sea)
    return got[3]


def lay(scene, win, first: int, **kw):
    """The sea's patch for a window of ``moving_water``; ``first`` = the film's first frame."""
    t = maker_terrain.current(scene)
    return A.lay(t, maker_water.shore(scene, t), waves(scene), win.rect, win.dx, t0=seconds(scene, first), **kw)


# ---------------------------------------------------------------------------------------------------- what is drawn

def look(scene, carrier) -> None:
    """The carrier is never drawn; the sea gets its modifier before floods and contact foam."""
    if not carrier.hide_render or not carrier.hide_viewport:
        carrier.hide_render = carrier.hide_viewport = True
    ob = sea_object(scene)
    if ob is None:
        return
    mod = ob.modifiers.get(MOD)
    ng = _tree()
    if mod is None:
        mod = ob.modifiers.new(MOD, "NODES")
        mod.show_viewport = mod.show_render = False
    if mod.node_group != ng:
        mod.node_group = ng
    wading_look.sea_order.ensure(ob.modifiers)
    sock = _socks(mod)["Numbers"]
    if sock.value != carrier:
        sock.value = carrier
    if len(ob.data.materials) and ob.data.materials[0] is not None:
        wading_look.attach(ob.data.materials[0])


def _socks(mod) -> dict:
    ng = mod.node_group
    return {it.name: getattr(mod.properties.inputs, it.identifier) for it in ng.interface.items_tree
            if it.item_type == "SOCKET" and it.in_out == "INPUT" and it.socket_type != "NodeSocketGeometry"}


def write(scene, rt, carrier, here) -> bool:
    """The windows' pictures for the sea's modifier; ``here`` = the areas that have one."""
    ob = sea_object(scene)
    mod = ob.modifiers.get(MOD) if ob is not None else None
    if here and (mod is None or mod.node_group is None):
        look(scene, carrier)
        mod = ob.modifiers.get(MOD) if ob is not None else None
    me = carrier.data
    if mod is None or not here:
        if mod is not None and (mod.show_viewport or mod.show_render):
            mod.show_viewport = mod.show_render = False
        if len(me.vertices):
            me.clear_geometry()
        rt.drawn.pop(SEA, None)
        return True
    if len(here) > WINDOWS:
        said = f"The sea: only the {WINDOWS} largest of {len(here)} places where it moves are drawn"
        if said not in rt.left:
            rt.left.append(said)
    from . import shore
    ox, oy = shore.place(scene)                          # the modifier reads places in the sea's own coordinates
    here = sorted(here, key=lambda a: -a.patch.nx * a.patch.ny)[:WINDOWS]
    if len(ob.data.materials) and ob.data.materials[0] is not None:
        wading_look.attach(ob.data.materials[0])
    n = sum((a.patch.nx + 1) * (a.patch.ny + 1) for a in here)
    X = np.empty((ROWS, n, 3), F)
    i, nums = 0, []
    for a in here:
        p, pic = a.patch, a.pic
        m = (p.nx + 1) * (p.ny + 1)
        one = lambda k: np.asarray(pic[k], F).reshape(m, -1)              # noqa: E731, B023
        X[0, i:i + m] = np.concatenate([one("z"), one("deeper"), one("foam")], 1)
        X[1, i:i + m, :2], X[1, i:i + m, 2] = one("c1"), pic["mix"]
        X[2, i:i + m] = np.concatenate([one("c2"), one("stir")], 1)
        X[3, i:i + m, :2], X[3, i:i + m, 2] = one("slope"), 0.0
        nums.append((p.x0 - ox, p.y0 - oy, p.dx, p.nx, p.ny, i))
        i += m
    if len(me.vertices) != ROWS * n:
        me.clear_geometry()
        me.vertices.add(ROWS * n)
    me.vertices.foreach_set("co", X.reshape(-1))
    socks = _socks(mod)
    _set(socks["Points"], n)
    for w in range(WINDOWS):
        vals = nums[w] if w < len(nums) else (0.0, 0.0, 0.0, 0, 0, 0)
        for name, v in zip(INS, vals):
            _set(socks[f"{name} {w + 1}"], float(v))
    if not mod.show_viewport or not mod.show_render:
        mod.show_viewport = mod.show_render = True
    body = here[0].body
    rt.drawn[SEA] = (body, tuple(a.rect for a in here), tuple((a.rect, a.patch.dx, id(a.patch)) for a in here))
    return True


def _set(sock, v: float) -> None:
    if abs(sock.value - v) > 1e-6 * max(abs(v), 1.0):
        sock.value = v


def _tree():
    """The modifier's nodes: which window a point lies in, the sea's faces halved there, the difference added."""
    ng = next((g for g in bpy.data.node_groups if g.library is None and g.get(TAG) == f"sea {VERSION}"), None)
    if ng is not None:
        return ng
    from . import shore as H
    from . import surroundings as S
    from .moving_water import TAG as WATER
    ng = live_made.made("node_groups", bpy.data.node_groups.new(GROUP, "GeometryNodeTree"))
    ng[TAG], ng[WATER] = f"sea {VERSION}", SEA
    face = ng.interface.new_socket
    face("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    face("Numbers", in_out="INPUT", socket_type="NodeSocketObject")
    face("Points", in_out="INPUT", socket_type="NodeSocketFloat")
    for w in range(WINDOWS):
        for name in INS:
            face(f"{name} {w + 1}", in_out="INPUT", socket_type="NodeSocketFloat")
    face("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    b = S._NB(ng)
    gin, gout = b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput").inputs

    def windows():
        """(1 in a window, its x0, y0, cell, cells along x and y, its first point) where a point lies now."""
        p = b.sep(b.new("GeometryNodeInputPosition").outputs[0])
        here, sums = None, [None] * len(INS)
        for w in range(WINDOWS):
            x0, y0, dx, nx, ny, start = (gin[f"{name} {w + 1}"] for name in INS)
            hx, hy = (b.math("MULTIPLY", b.math("MULTIPLY", n, dx), 0.5) for n in (nx, ny))
            inside = b.math("MULTIPLY", b.math("COMPARE", p["X"], b.math("ADD", x0, hx), hx),
                            b.math("COMPARE", p["Y"], b.math("ADD", y0, hy), hy))
            inside = b.math("MULTIPLY", inside, b.math("GREATER_THAN", dx, 0.0))
            here = inside if here is None else b.math("MAXIMUM", here, inside)
            sums = [b.acc(s, inside, v) for s, v in zip(sums, (x0, y0, dx, nx, ny, start))]
        return p, here, sums

    def on(kind, value, domain):
        n = b.new("GeometryNodeFieldOnDomain", data_type=kind, domain=domain)
        b.put(n.inputs[0], value)
        return n.outputs[0]

    # 1. as fine as the water: the sea's faces that reach into a window are halved, their new points on the old faces (outside
    # the windows nothing is added, so nothing opens beside them)
    enter = b.new("GeometryNodeRepeatInput")
    leave = b.new("GeometryNodeRepeatOutput")
    enter.pair_with_output(leave)
    if "done" not in [it.name for it in leave.repeat_items]:
        leave.repeat_items.new("GEOMETRY", "done")
    enter.inputs["Iterations"].default_value = LOOPS
    b.put(enter.inputs["Geometry"], gin["Geometry"])
    geo, done = enter.outputs["Geometry"], enter.outputs["done"]
    ends = b.new("GeometryNodeFieldMinAndMax", data_type="FLOAT_VECTOR", domain="CORNER")
    b.put(ends.inputs["Value"], b.new("GeometryNodeInputPosition").outputs[0])
    b.put(ends.inputs["Group ID"], b.new("GeometryNodeFaceOfCorner").outputs["Face Index"])
    lo, hi = b.sep(ends.outputs["Min"]), b.sep(ends.outputs["Max"])
    cell = None                                         # the finest cell of the windows a face reaches into, 1e6 = none
    for w in range(WINDOWS):
        x0, y0, dx, nx, ny, _s = (gin[f"{name} {w + 1}"] for name in INS)
        over = b.math("GREATER_THAN", dx, 0.0)
        for low, high, o, n in ((lo["X"], hi["X"], x0, nx), (lo["Y"], hi["Y"], y0, ny)):
            over = b.math("MULTIPLY", over, b.math("LESS_THAN", low, b.math("SUBTRACT", b.math("MULTIPLY_ADD", n, dx, o), 1e-3)))
            over = b.math("MULTIPLY", over, b.math("GREATER_THAN", high, b.math("ADD", o, 1e-3)))
        want = b.math("MULTIPLY_ADD", over, dx, b.math("MULTIPLY", b.math("SUBTRACT", 1.0, over), 1e6))
        cell = want if cell is None else b.math("MINIMUM", cell, want)
    pick = b.math("GREATER_THAN", b.new("GeometryNodeInputMeshFaceArea").outputs[0],
                  b.math("MULTIPLY", b.math("MULTIPLY", on("FLOAT", cell, "FACE"), on("FLOAT", cell, "FACE")), 2.2))
    split = b.new("GeometryNodeSeparateGeometry", domain="FACE")
    b.put(split.inputs["Geometry"], geo)
    b.put(split.inputs["Selection"], pick)
    b.put(leave.inputs["Geometry"], H._halve(b, split.outputs["Selection"], 1))
    b.put(leave.inputs["done"], H._join(b, done, split.outputs["Inverted"]))
    weld = b.new("GeometryNodeMergeByDistance")
    b.put(weld.inputs["Geometry"], H._join(b, leave.outputs["done"], leave.outputs["Geometry"]))
    lone = b.math("COMPARE", b.new("GeometryNodeInputMeshEdgeNeighbors").outputs[0], 1.0, 0.1)
    b.put(weld.inputs["Selection"], b.math("GREATER_THAN", on("FLOAT", lone, "POINT"), 0.01))
    weld.inputs["Distance"].default_value = 0.002
    geo = weld.outputs[0]

    # 2. the numbers there, read between four points
    p, here, (x0, y0, dx, nx, ny, start) = windows()
    dx = b.math("MAXIMUM", dx, 1e-6)
    info = b.new("GeometryNodeObjectInfo", transform_space="ORIGINAL")
    b.put(info.inputs["Object"], gin["Numbers"])
    fx, fy = (b.math("MINIMUM", b.math("MAXIMUM", b.math("DIVIDE", b.math("SUBTRACT", v, o), dx), 0.0),
                     b.math("SUBTRACT", n, 0.0001)) for v, o, n in ((p["X"], x0, nx), (p["Y"], y0, ny)))
    i, j = b.math("FLOOR", fx), b.math("FLOOR", fy)
    u, v = b.math("SUBTRACT", fx, i), b.math("SUBTRACT", fy, j)
    wide = b.math("ADD", nx, 1.0)
    first = b.math("ADD", b.math("MULTIPLY_ADD", j, wide, i), start)

    def row(r: int):
        total = None
        for di, dj in ((0, 0), (1, 0), (0, 1), (1, 1)):
            at = first if not di else b.math("ADD", first, 1.0)
            if dj:
                at = b.math("ADD", at, wide)
            if r:
                at = b.math("MULTIPLY_ADD", gin["Points"], float(r), at)
            s = b.new("GeometryNodeSampleIndex", data_type="FLOAT_VECTOR", domain="POINT")
            b.put(s.inputs["Geometry"], info.outputs["Geometry"])
            b.put(s.inputs["Value"], b.new("GeometryNodeInputPosition").outputs[0])
            to = b.new("FunctionNodeFloatToInt", rounding_mode="ROUND")
            b.put(to.inputs[0], at)
            b.put(s.inputs["Index"], to.outputs[0])
            share = b.math("MULTIPLY", u if di else b.math("SUBTRACT", 1.0, u), v if dj else b.math("SUBTRACT", 1.0, v))
            part = b.vec("SCALE", s.outputs[0], scale=share)
            total = part if total is None else b.vec("ADD", total, part)
        return b.vec("SCALE", total, scale=here)
    ten = b.new("GeometryNodeInputPosition").outputs[0]
    geo, (one, c1, c2, lean, was) = H._capture(b, geo, [row(0), row(1), row(2), row(3), ten])
    a = b.sep(one)
    # 3. a point halfway along a neighbour's longer side lies on that side
    total = b.new("GeometryNodeEdgesOfVertex").outputs["Total"]
    odd = b.math("MULTIPLY", b.math("COMPARE", total, 3.0, 0.1), b.math("COMPARE", on("FLOAT", lone, "POINT"), 2 / 3, 0.05))
    geo = H._store(b, geo, "fr_odd", "FLOAT", b.math("MULTIPLY", odd, here))
    geo = H._place(b, geo, b.vec("ADD", was, b.comb(0.0, 0.0, a["X"])), here)
    geo = H._stitch(b, geo)
    geo = H._store(b, geo, "fr_df", "FLOAT_VECTOR", b.comb(a["Y"], a["Z"], 0.0))
    d1, d2 = b.sep(c1), b.sep(c2)
    geo = H._store(b, geo, "fr_c1", "FLOAT_VECTOR", b.comb(d1["X"], d1["Y"], 0.0))
    geo = H._store(b, geo, "fr_c2", "FLOAT_VECTOR", b.comb(d2["X"], d2["Y"], 0.0))
    geo = H._store(b, geo, "fr_mix", "FLOAT_VECTOR", b.comb(d1["Z"], d2["Z"], 0.0))
    # what the surf's look reads: how the water leans, how deep it is
    n, s = b.sep(H._named(b, "fr_sh_n", "FLOAT_VECTOR")), b.sep(lean)
    nz = b.math("MAXIMUM", n["Z"], 0.12)
    geo = H._store(b, geo, "fr_sh_n", "FLOAT_VECTOR", b.comb(
        b.math("SUBTRACT", n["X"], b.math("MULTIPLY", s["X"], nz)), b.math("SUBTRACT", n["Y"], b.math("MULTIPLY", s["Y"], nz)), n["Z"]))
    sh = b.sep(H._named(b, "fr_sh_a", "FLOAT_VECTOR"))
    geo = H._store(b, geo, "fr_sh_a", "FLOAT_VECTOR", b.comb(sh["X"], sh["Y"], b.math("ADD", sh["Z"], a["Y"])))
    smooth = b.new("GeometryNodeSetShadeSmooth")
    b.put(smooth.inputs[0], geo)
    b.put(gout[0], smooth.outputs[0])
    return ng


# ---------------------------------------------------------------------------------------------------- the live ground is its bed

class Bed:
    """The live ground under one window: ``ground(frame)`` = a height per cell, None = as it was."""

    def __init__(self, scene, patch):
        self.scene, self.patch = scene.name, patch
        p = patch
        q = 0.25 * p.dx
        x, y = p.x0 + (np.arange(p.nx) + 0.5) * p.dx, p.y0 + (np.arange(p.ny) + 0.5) * p.dx
        X, Y = np.meshgrid(x, y)
        self.x = np.stack([X - q, X + q, X - q, X + q])
        self.y = np.stack([Y - q, Y - q, Y + q, Y + q])

    def ground(self, frame):
        from . import soil
        scene = bpy.data.scenes.get(self.scene)
        d = soil.dug(scene, self.x, self.y, frame) if scene is not None else None
        if d is None:
            return None
        return self.patch.b_ref + d.mean(0).astype(F)

    def prints(self, scene, ob, film):
        """Use the live bed's sand look and follow its ruts, leaving its soil simulation alone."""
        from . import moving_water_look, soil
        run = soil.run_of(scene, new=False)
        active = run is not None and run.sim is not None and soil.wanted(scene)
        sand = active and soil.settings(scene).kind == "DRY"
        if bool(ob.data.materials[0].node_tree.nodes.get("Wet sand")) != bool(sand):
            ob.data.materials.clear()
            moving_water_look.prints(ob, sand=sand)
        if active:
            film.bed = self

    def cloud(self, _frame):
        return None                              # (the cloud round a tool: 0861c's and 0862c's work)


def bed(scene, patch):
    """``moving_water.BEDS``."""
    return Bed(scene, patch)


def take_away(scene) -> None:
    """Nothing moves the water any more: the sea's modifier, its foam node and their groups go, inside the button's own step."""
    ob = sea_object(scene)
    if ob is None:
        return
    mod = ob.modifiers.get(MOD)
    if mod is not None:
        ob.modifiers.remove(mod)
    for m in ob.data.materials:
        if m is not None:
            wading_look.detach(m)
    for ng in [g for g in bpy.data.node_groups if g.library is None and g.get(TAG) and not g.users]:
        bpy.data.node_groups.remove(ng)


@persistent
def forget(*_args) -> None:
    from . import wading_machine
    _WATER.clear()
    wading_machine.forget()


def register() -> None:
    from . import moving_water
    if bed not in moving_water.BEDS:
        moving_water.BEDS.append(bed)
    if forget not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(forget)


def unregister() -> None:
    from . import moving_water
    while bed in moving_water.BEDS:
        moving_water.BEDS.remove(bed)
    while forget in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(forget)
    forget()


__all__ = ["SEA", "MW", "bed", "key", "lay", "look", "seconds", "water", "waves", "write"]
