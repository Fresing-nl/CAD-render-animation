"""Bridges, tunnel mouths, quays, jetties, fences, walls, hedges and gardens in the scene (task 1015a). The pieces are stamps
of the terrain (``core/extra_pieces.py``, ``core/area_pieces.py``), saved with it; this file only draws them – **nothing here is
a saved choice** – the way ``maker_roads.py`` draws the streets:

- one object per piece ("FR piece <id>", tag ``TAG`` = its id) in the collection "FR pieces" inside the terrain's, not
  selectable, its mesh ``extra_pieces.shape`` standing at a whole metre near it;
- emptied before a save and written again after it, after a load and after an undo; the hook of ``maker_terrain.AFTER_UPDATE``
  writes those whose ground or settings changed (``KEY``) and never makes a datablock (CLAUDE.md 8, task 0682);
- the page's calls ``change``, ``remove``, ``remove_gardens``, ``add``: each ONE change of the ground, before the button's undo
  step. A refusal is the core's ``TerrainError`` in words."""

from __future__ import annotations

import json
import math
import time
import zlib

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import area_pieces as A
from ..core import area_shapes as AS
from ..core import extra_pieces as X
from ..core import road_look as RL
from ..core import terrain as T
from . import barrier_looks as BL
from . import maker_roads as MR
from . import maker_terrain as MT

COLL = "FR pieces"
COLL_TAG = "fr_extras"
TAG = "fr_extra"
KEY = "fr_extra_key"
TIMES: dict = {}
_COLOURS = {k: c for k, _w, c in (*X.LOOKS, *AS.KINDS)}


# ------------------------------------------------------------------------------------------------------------ finding

def collection(scene):
    tc = MT.collection(scene)
    return next((c for c in tc.children if c.get(COLL_TAG)), None) if tc is not None else None


def objects(scene) -> list:
    """The scene's drawn pieces (none: [])."""
    c = collection(scene)
    return [ob for ob in c.objects if ob.get(TAG) is not None] if c is not None else []


def pieces(scene) -> list:
    t = MT.current(scene)
    return X.pieces(t) if t is not None else []


def _make_coll(scene):
    c = collection(scene)
    tc = MT.collection(scene)
    if c is None and tc is not None:
        c = bpy.data.collections.new(COLL)
        c[COLL_TAG] = 1
        tc.children.link(c)
    return c


# --------------------------------------------------------------------------------------------------------------- looks

def _nodes(nt):
    N, L = nt.nodes, nt.links

    def noise(vec, scale, detail=4.0, rough=0.55):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        n.inputs["Roughness"].default_value = rough
        L.new(vec, n.inputs["Vector"])
        return n.outputs["Fac"]

    def ramp(x, *stops):
        r = N.new("ShaderNodeValToRGB")
        el = r.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for e, (at, c) in zip(el, stops):
            e.position, e.color = at, (*c, 1.0)
        L.new(x, r.inputs[0])
        return r.outputs[0]

    def times(a, b, share=1.0):
        m = N.new("ShaderNodeMix")
        m.data_type, m.blend_type = "RGBA", "MULTIPLY"
        m.inputs["Factor"].default_value = share
        L.new(a, m.inputs[6])
        L.new(b, m.inputs[7])
        return m.outputs[2]

    def stretch(vec, by):
        v = N.new("ShaderNodeVectorMath")
        v.operation = "MULTIPLY"
        v.inputs[1].default_value = by
        L.new(vec, v.inputs[0])
        return v.outputs[0]

    def bump(height, strength, deep, invert=False):
        b = N.new("ShaderNodeBump")
        b.inputs["Strength"].default_value, b.inputs["Distance"].default_value = strength, deep
        b.invert = invert
        L.new(height, b.inputs["Height"])
        L.new(b.outputs[0], N["Principled BSDF"].inputs["Normal"])
    return noise, ramp, times, stretch, bump


def _place(nt):
    return nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]


def _uv(nt):
    n = nt.nodes.new("ShaderNodeUVMap")
    n.uv_map = "UVMap"
    return n.outputs[0]


def _hedge(nt):
    """Clipped leaves: dark between them, single light ones, brown twigs low down."""
    noise, ramp, times, _s, bump = _nodes(nt)
    p = _place(nt)
    b = nt.nodes["Principled BSDF"]
    leaf = nt.nodes.new("ShaderNodeTexVoronoi")
    leaf.inputs["Scale"].default_value = 26.0
    nt.links.new(p, leaf.inputs["Vector"])
    one = ramp(leaf.outputs["Distance"], (0.05, (0.13, 0.20, 0.055)), (0.32, (0.055, 0.105, 0.026)), (0.62, (0.010, 0.022, 0.006)))
    wide = ramp(noise(p, 1.1, 5.0), (0.3, (0.55, 0.58, 0.5)), (0.7, (1.0, 1.0, 1.0)))
    nt.links.new(times(one, wide), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    bump(leaf.outputs["Distance"], 0.9, 0.045, True)


def _wood(tint, boards: float = 0.0):
    """Weathered wood, its grain along the piece's height (``boards`` m: planks laid across instead)."""
    def build(nt):
        noise, ramp, times, stretch, bump = _nodes(nt)
        b = nt.nodes["Principled BSDF"]
        uv = _uv(nt)
        grain = noise(stretch(uv, (38.0, 2.2, 1.0) if not boards else (2.0, 30.0, 1.0)), 1.0, 5.0)
        lo, hi = tuple(0.55 * c for c in tint), tuple(min(1.0, 1.35 * c) for c in tint)
        out = times(ramp(grain, (0.3, lo), (0.7, hi)), ramp(noise(_place(nt), 0.9, 3.0), (0.3, (0.62,) * 3), (0.7, (1.0,) * 3)))
        if boards:
            w = nt.nodes.new("ShaderNodeTexBrick")
            w.offset = 0.0
            for k, c in (("Color1", (1.0,) * 3), ("Color2", (0.72,) * 3), ("Mortar", (0.08,) * 3)):
                w.inputs[k].default_value = (*c, 1.0)
            for k, v in (("Scale", 1.0), ("Brick Width", 60.0), ("Row Height", boards), ("Mortar Size", 0.007)):
                w.inputs[k].default_value = v
            nt.links.new(uv, w.inputs["Vector"])
            out = times(out, w.outputs["Color"])
        nt.links.new(out, b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = 0.82
        bump(grain, 0.25, 0.004)
    return build


def _courses(c1, c2, joint, wide, high, gap, rough):
    """Masonry on the piece's own metres: bricks or stones in level courses."""
    def build(nt):
        noise, ramp, times, stretch, bump = _nodes(nt)
        b = nt.nodes["Principled BSDF"]
        uv = _uv(nt)
        if high > 0.12:                                    # field stones: the courses wander
            bend = nt.nodes.new("ShaderNodeVectorMath")
            bend.operation = "MULTIPLY_ADD"
            n = nt.nodes.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value = 2.6
            nt.links.new(uv, n.inputs["Vector"])
            nt.links.new(n.outputs["Color"], bend.inputs[0])
            bend.inputs[1].default_value = (0.22, 0.13, 0.0)
            nt.links.new(uv, bend.inputs[2])
            uv = bend.outputs[0]
        w = nt.nodes.new("ShaderNodeTexBrick")
        for k, c in (("Color1", c1), ("Color2", c2), ("Mortar", joint)):
            w.inputs[k].default_value = (*c, 1.0)
        for k, v in (("Scale", 1.0), ("Brick Width", wide), ("Row Height", high), ("Mortar Size", gap), ("Mortar Smooth", 0.3)):
            w.inputs[k].default_value = v
        nt.links.new(uv, w.inputs["Vector"])
        p = _place(nt)
        nt.links.new(times(w.outputs["Color"], ramp(noise(p, 0.8, 6.0), (0.28, (0.5, 0.5, 0.48)), (0.7, (1.0,) * 3))),
                     b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
        bump(w.outputs["Fac"], 0.5, 0.008, True)
    return build


def _metal(colour, rough, metallic=0.0):
    def build(nt):
        noise, ramp, _t, _s, _b = _nodes(nt)
        b = nt.nodes["Principled BSDF"]
        nt.links.new(ramp(noise(_place(nt), 3.0, 5.0), (0.3, tuple(0.75 * c for c in colour)),
                          (0.7, tuple(min(1.0, 1.1 * c) for c in colour))), b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
        b.inputs["Metallic"].default_value = metallic
    return build


def _dark(nt):
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.002, 0.002, 0.0025, 1.0)
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0


def _sheet(nt):
    """Sheet piles: rust in streaks, darker where the water stands."""
    noise, ramp, times, stretch, _b = _nodes(nt)
    b = nt.nodes["Principled BSDF"]
    p = _place(nt)
    nt.links.new(times(ramp(noise(stretch(p, (6.0, 6.0, 0.5)), 1.0, 6.0), (0.3, (0.10, 0.055, 0.035)), (0.68, (0.27, 0.16, 0.10))),
                       ramp(noise(p, 0.7), (0.3, (0.6,) * 3), (0.7, (1.0,) * 3))), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.85


def _wire(size: float, thick: float, colour, upright=False):
    """A sheet with holes: a mesh fence's wires, or a palisade's pales."""
    def build(nt):
        N, L = nt.nodes, nt.links
        b = N["Principled BSDF"]
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(_uv(nt), sep.inputs[0])

        def op(kind, a, c=None):
            n = N.new("ShaderNodeMath")
            n.operation = kind
            for k, x in enumerate((a, c)):
                if x is None:
                    continue
                if isinstance(x, (int, float)):
                    n.inputs[k].default_value = x
                else:
                    L.new(x, n.inputs[k])
            return n.outputs[0]

        def bar(x, every):
            return op("LESS_THAN", op("PINGPONG", x, every / 2), thick / 2)
        if upright:
            on = bar(sep.outputs[0], size)
        else:
            u, v = sep.outputs[0], sep.outputs[1]
            on = op("MAXIMUM", bar(op("ADD", u, v), size), bar(op("SUBTRACT", u, v), size))
        L.new(on, b.inputs["Alpha"])
        b.inputs["Base Color"].default_value = (*colour, 1.0)
        b.inputs["Metallic"].default_value, b.inputs["Roughness"].default_value = 0.3, 0.5
    return build


_BUILD = {
    "steel": _metal((0.45, 0.46, 0.46), 0.45, 0.6), "planks": _wood(_COLOURS["planks"], 0.145), "wood": _wood(_COLOURS["wood"]),
    "hedge": _hedge, "brick": _courses((0.27, 0.095, 0.06), (0.37, 0.16, 0.10), (0.33, 0.31, 0.28), 0.22, 0.0625, 0.010, 0.88),
    "stone": _courses((0.38, 0.355, 0.31), (0.23, 0.215, 0.19), (0.15, 0.145, 0.13), 0.42, 0.21, 0.022, 0.9),
    "slabs": MR._tiles((0.40, 0.385, 0.355), (0.32, 0.31, 0.29), (0.12, 0.11, 0.09), 0.4, 0.4, 0.4),
    "felt": _metal((0.075, 0.075, 0.08), 0.95), "dark": _dark, "sheet_pile": _sheet,
    "fence_wire": _wire(0.05, 0.004, (0.42, 0.50, 0.45)), "fence_pales": _wire(0.15, 0.07, (0.36, 0.40, 0.42), True),
}


def _look(kind: str, new: bool = True):
    """The material of a look (made when missing)."""
    if kind in ("road", "road_kerb", "road_walk"):
        return MR.materials(new)[("road", "road_kerb", "road_walk").index(kind)]
    if kind in ("deck", "cement", "concrete", "quay_wall", "slab_edge"):
        return MR.concrete_material(new)
    colour = _COLOURS[kind]
    build = _BUILD.get(kind) or BL.builder(kind)
    if build is None:
        build = MR._stone(colour, 0.85) if kind in ("coping", "cope", "kerb") else _metal(colour, 0.6 if kind != "fender" else 0.9)
    m = MR._mat(f"FR piece {kind}", build, new)
    if m is not None and any(abs(a - b) > 1e-6 for a, b in zip(m.diffuse_color, colour)):
        m.diffuse_color = (*colour, 0.35 if kind in AS.SEE_THROUGH else 1.0)
    return m


def looks(shapes) -> None:
    """Every look of these shapes made (a step of the putting down)."""
    for k in dict.fromkeys(k for s in shapes for k in s.looks):
        _look(k)


# ------------------------------------------------------------------------------------------------------------- drawing

def _key(t: T.Terrain, st) -> str:
    """What a piece is drawn from: its settings and the ground under it."""
    win = t.window(*st.bounds())
    ground = 0
    if win is not None:
        ground = zlib.crc32(np.round(t.h[win], 3).tobytes())
        if isinstance(st, X.TunnelMouth):
            ground = zlib.crc32(np.round(t.base[win], 3).tobytes(), ground)
    return f"{zlib.crc32(json.dumps(st.to_data(), sort_keys=True, default=str).encode()):08x}{ground:08x}"


def _origin(st) -> tuple:
    x0, y0, _x, _y = st.bounds()
    return (float(math.floor(x0)), float(math.floor(y0)), 0.0)


def _fill(ob, s: X.Shape, new: bool) -> bool:
    """The mesh written in place; False: a look it needs is not there and may not be made now."""
    me = ob.data
    mats = [_look(k, new) for k in s.looks]
    if any(m is None for m in mats):
        return False
    me.clear_geometry()
    if list(me.materials) != mats:
        me.materials.clear()
        for m in mats:
            me.materials.append(m)
    co = (s.co - np.array(ob.location, float)).astype(np.float32)
    me.vertices.add(len(co))
    me.vertices.foreach_set("co", co.ravel())
    me.loops.add(len(s.loops))
    me.loops.foreach_set("vertex_index", s.loops.astype(np.int32))
    me.polygons.add(len(s.total))
    me.polygons.foreach_set("loop_start", (np.cumsum(s.total) - s.total).astype(np.int32))
    me.polygons.foreach_set("material_index", s.look.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.asarray(s.smooth, bool))
    me.update(calc_edges=True)
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", s.uv[s.loops].astype(np.float32).ravel())
    if s.tint is not None:                                  # task 1015f: what a fence's, wall's or hedge's look reads per point
        a = me.attributes.get(BL.TINT) or me.attributes.new(BL.TINT, "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", np.asarray(s.tint, np.float32).ravel())
    if s.road is not None:                                 # a bridge's own street: the asphalt draws its lines from these
        r = s.road
        for name, v in ((MR.MARK, s.mark), (MR.WEAR, s.wear)):
            a = me.attributes.get(name) or me.attributes.new(name, "FLOAT", "POINT")
            a.data.foreach_set("value", np.asarray(v, np.float32))
        c = RL.country(r.country)
        ob[MR.STYLE], ob[MR.HALF], ob[MR.RING] = float(MR.STYLES.get(r.markings, 0)), float(r.half), 0.0
        ob[MR.LINE] = 1.0 if c is not None and c.line == "yellow" else 0.0
        ob[MR.CYCLE] = float(RL.CYCLE_W if r.cycle else 0.0)
    return True


def new_object(coll, t, st, s: X.Shape):
    """A piece's object, drawn (a user's change, or a place being put down)."""
    name = f"FR piece {st.id}"
    ob = bpy.data.objects.new(name, bpy.data.meshes.new(name))
    ob[TAG] = st.id
    ob.hide_select = True
    ob.location = _origin(st)
    _fill(ob, s, True)
    ob[KEY] = _key(t, st)
    coll.objects.link(ob)
    return ob


def write(scene, ids=None, new: bool = True) -> int:
    """The pieces ``ids`` (None: all whose ground or settings changed) drawn; ``new``: objects are made and taken away."""
    t = MT.current(scene)
    if t is None:
        return 0
    t0 = time.perf_counter()
    show = X.pieces(t)
    coll = _make_coll(scene) if new and show else collection(scene)
    if coll is None:
        return 0
    have = {str(ob.get(TAG)): ob for ob in coll.objects if ob.get(TAG) is not None}
    n = 0
    for st in show:
        ob = have.get(st.id)
        if ids is not None and st.id not in ids or ob is None and not new:
            continue
        key = _key(t, st)
        if ob is not None and ob.get(KEY) == key and len(ob.data.vertices):
            continue
        s = X.shape(t, st)
        if s is None:
            if ob is not None:
                ob.data.clear_geometry()
            continue
        if ob is None:
            new_object(coll, t, st, s)
        else:
            if tuple(ob.location) != _origin(st):
                ob.location = _origin(st)
            if _fill(ob, s, new):
                ob[KEY] = key
        n += 1
    if new:
        keep = {st.id for st in show}
        gone = [ob for i, ob in have.items() if i not in keep]
        if gone:
            MT._remove_objects(gone)
    TIMES["write"] = time.perf_counter() - t0
    return n


# --------------------------------------------------------------------------------------------- the hook, saving, undo

_HOLD: list = []


def on_tiles(scene, ids) -> None:
    """``maker_terrain.AFTER_UPDATE``: the pieces on the written tiles whose ground changed."""
    t = MT.current(scene)
    if t is None:
        for c in [c for c in bpy.data.collections if c.get(COLL_TAG) and c.users == 0]:
            obs = [ob for ob in c.objects if ob.get(TAG) is not None]
            if obs:
                MT._remove_objects(obs)
            bpy.data.collections.remove(c)
        return
    if not ids or _HOLD or collection(scene) is None:
        return
    step = t.step * T.TILE
    tiles = np.array([(int(i[0]), int(i[1])) for i in ids], float) * step
    want = set()
    for st in X.pieces(t):
        x0, y0, x1, y1 = st.bounds()
        if ((tiles[:, 0] <= x1) & (tiles[:, 0] + step >= x0) & (tiles[:, 1] <= y1) & (tiles[:, 1] + step >= y0)).any():
            want.add(st.id)
    if want:
        write(scene, want, new=False)


@persistent
def save_pre(*_args) -> None:
    if MT._terrains() and not MT._blocked():
        for sc, _coll in MT._terrains():
            for ob in objects(sc):
                if ob.data is not None and len(ob.data.vertices):
                    ob.data.clear_geometry()


@persistent
def refill(*_args) -> None:
    """Pieces that are empty (after a save, a load, an undo) written again in place."""
    for sc, _coll in MT._terrains():
        empty = {str(ob.get(TAG)) for ob in objects(sc) if ob.data is not None and not len(ob.data.vertices)}
        if empty:
            write(sc, empty, new=False)


_HANDLERS = (("save_pre", save_pre), ("save_post", refill), ("load_post", refill), ("undo_post", refill), ("redo_post", refill))


def register() -> None:
    if on_tiles not in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.append(on_tiles)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    while on_tiles in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.remove(on_tiles)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)


# --------------------------------------------------------------------------------------------------- the page's calls

def _change(scene, fn):
    t = MT.current(scene)
    if t is None:
        raise T.TerrainError("There is no ground here: make the place first")
    out = fn(t)
    MT._put_meta(MT.collection(scene), t)
    _HOLD.append(1)
    try:
        MT.update(scene)
    finally:
        _HOLD.pop()
    write(scene)
    return out


def add(scene, piece):
    """A piece put on the terrain (tests, the tour, the PC check)."""
    return _change(scene, lambda t: _add(t, piece))


def _add(t, piece):
    if t.stamp(piece.id) is not None:
        raise T.TerrainError(f"There is already a '{piece.id}' on this terrain")
    t.add_stamp(piece)
    return piece


def change(scene, pid: str, **values):
    """Settings of a piece changed; a refusal changes nothing."""
    return _change(scene, lambda t: _changed(t, pid, values))


def _changed(t, pid, values):
    st = t.stamp(pid)
    if not isinstance(st, X.DRAWN):
        raise T.TerrainError(f"There is no '{pid}' here any more")
    if isinstance(st, A.Piece) and st.KIND in A.KINDS:
        return A.change(t, pid, **values)
    was = {k: getattr(st, k) for k in values}
    rect = st.areas()
    try:
        for k, v in values.items():
            setattr(st, k, v)
        T._checked(st)
    except Exception:
        for k, v in was.items():
            setattr(st, k, v)
        T._checked(st)
        raise
    t.refresh_areas([*rect, *st.areas()])
    return st


def remove(scene, ids) -> int:
    """Pieces taken away; the ground under them is as it was."""
    ids = {ids} if isinstance(ids, str) else set(ids)

    def gone(t):
        out = [st for st in t.stamps if st.id in ids and isinstance(st, X.DRAWN)]
        rects = [r for st in out for r in st.areas()]
        t.stamps[:] = [st for st in t.stamps if not any(st is o for o in out)]
        t.refresh_areas(rects)
        return len(out)
    return _change(scene, gone)


def remove_gardens(scene) -> int:
    return remove(scene, [st.id for st in pieces(scene) if isinstance(st, X.Garden)])
