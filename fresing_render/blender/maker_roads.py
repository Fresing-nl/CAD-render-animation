"""Roads in the scene (prep 0629 prototype; the design is ``tasks/0629_prep/DESIGN.md`` §4). The numbers live in
``core/roads.py``; a road is a stamp of the terrain, so its settings are saved with the terrain's own store (no new
saved field) and an undo brings them back with the terrain's settings.

- **One object per ribbon road** ("FR road <id>", tag ``TAG`` = the road's id) in the collection "FR roads" (tag
  ``COLL_TAG``), linked into the terrain's collection once. Its mesh is derived: written from ``core/roads.mesh``
  draped on the ground as drawn, emptied for a save like the tiles (the build task: ``save_pre`` / ``save_post``).
  Unselectable, no ``fr_env`` / ``fr_kind`` (as the tiles).
- **Three material slots:** "FR road asphalt" (markings drawn from the ribbon's UVs: u = offset, v = station, and its
  ``fr_road_mark`` point attribute; the style from the object's ``fr_road_style`` / ``fr_road_half`` – Attribute
  nodes of type OBJECT, no driver), "FR road kerb", "FR road pavement".
- **Holes in the ground:** ``maker_terrain.AFTER_UPDATE`` hook ``on_tiles``: for every tile written, the faces wholly
  under a ribbon get the FACE attribute ``fr_hide``; one Geometry Nodes modifier "FR terrain hole" on each tile deletes
  them (a kerb's 0.5 m ramp would show 12 cm into the carriageway). Ribbons whose areas meet the written tiles are
  written again (they lie on the ground).
"""

from __future__ import annotations

import bpy
import numpy as np

from ..core import roads as R
from . import maker_terrain as MT

COLL = "FR roads"
COLL_TAG = "fr_roads"
TAG = "fr_road"
HIDE = "fr_hide"
HOLE_GROUP = "FR terrain hole"
STYLE = {"none": 0, "centre": 1, "edges": 2, "edges_centre": 3}


def _coll(scene):
    tc = MT.collection(scene)
    if tc is None:
        return None
    for c in tc.children:
        if c.get(COLL_TAG):
            return c
    c = bpy.data.collections.new(COLL)
    c[COLL_TAG] = 1
    tc.children.link(c)
    return c


# ---------------------------------------------------------------------------------------------------- materials

def _mat(name, build):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        build(m.node_tree)
    return m


def _asphalt(nt):
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    uv = N.new("ShaderNodeUVMap")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(uv.outputs[0], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]

    def op(kind, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath")
        n.operation = kind
        n.use_clamp = clamp
        for k, x in enumerate((a, b)):
            if x is None:
                continue
            if isinstance(x, (int, float)):
                n.inputs[k].default_value = x
            else:
                L.new(x, n.inputs[k])
        return n.outputs[0]

    def attr(name, kind="OBJECT"):
        a = N.new("ShaderNodeAttribute")
        a.attribute_type = kind
        a.attribute_name = name
        return a.outputs["Fac"]

    style, half, mark = attr("fr_road_style"), attr("fr_road_half"), attr("fr_road_mark", "GEOMETRY")
    au = op("ABSOLUTE", u)
    centre_line = op("LESS_THAN", au, 0.06)
    dash = op("LESS_THAN", op("FRACT", op("DIVIDE", v, 9.0)), 0.3333)
    centre = op("MULTIPLY", op("MULTIPLY", centre_line, dash), op("GREATER_THAN", op("MODULO", style, 2.0), 0.5))
    edge_at = op("SUBTRACT", half, 0.30)
    edge_line = op("LESS_THAN", op("ABSOLUTE", op("SUBTRACT", au, edge_at)), 0.075)
    edges = op("MULTIPLY", op("MULTIPLY", edge_line, op("GREATER_THAN", style, 1.5)), op("GREATER_THAN", mark, 0.5))
    paint = op("MAXIMUM", centre, edges)
    # the asphalt: dark grey with patches and grain, a lighter wheel track
    tex = N.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 0.35
    tex.inputs["Detail"].default_value = 6.0
    grain = N.new("ShaderNodeTexNoise")
    grain.inputs["Scale"].default_value = 60.0
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.028, 0.028, 0.03, 1)
    ramp.color_ramp.elements[1].color = (0.075, 0.073, 0.07, 1)
    mixf = op("ADD", op("MULTIPLY", tex.outputs["Fac"], 0.7), op("MULTIPLY", grain.outputs["Fac"], 0.3))
    L.new(mixf, ramp.inputs[0])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(paint, mix.inputs["Factor"])
    L.new(ramp.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = (0.72, 0.72, 0.70, 1)
    L.new(mix.outputs[2], bsdf.inputs["Base Color"])
    rough = op("SUBTRACT", 0.88, op("MULTIPLY", paint, 0.25))
    L.new(rough, bsdf.inputs["Roughness"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.15
    L.new(grain.outputs["Fac"], bump.inputs["Height"])
    L.new(bump.outputs[0], bsdf.inputs["Normal"])


def _plain(colour, rough):
    def build(nt):
        b = nt.nodes["Principled BSDF"]
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 8.0
        r = nt.nodes.new("ShaderNodeValToRGB")
        r.color_ramp.elements[0].color = tuple(c * 0.85 for c in colour) + (1,)
        r.color_ramp.elements[1].color = tuple(min(1.0, c * 1.1) for c in colour) + (1,)
        nt.links.new(n.outputs["Fac"], r.inputs[0])
        nt.links.new(r.outputs[0], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
    return build


def materials():
    return [_mat("FR road asphalt", _asphalt), _mat("FR road kerb", _plain((0.55, 0.54, 0.52), 0.8)),
            _mat("FR road pavement", _plain((0.42, 0.40, 0.38), 0.85))]


# ---------------------------------------------------------------------------------------------------- ribbons

def _write(ob, m):
    me = ob.data
    me.clear_geometry()
    V, F = m["co"], m["faces"]
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(F) * 4)
    me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.arange(0, len(F) * 4, 4, dtype=np.int32))
    me.polygons.foreach_set("material_index", m["mat"].astype(np.int32))
    me.update()
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", m["uv"][F.ravel()].astype(np.float32).ravel())
    a = me.attributes.new("fr_road_mark", "FLOAT", "POINT")
    a.data.foreach_set("value", m["mark"].astype(np.float32))
    me.shade_smooth()


def write_roads(scene, ids=None) -> int:
    """Write the ribbons (all, or the ids given) from the terrain in memory; returns how many."""
    t = MT.current(scene)
    if t is None:
        return 0
    coll = _coll(scene)
    have = {ob.get(TAG): ob for ob in coll.objects}
    rds = R.roads(t)
    mats = materials()
    n = 0
    for r in rds:
        if ids is not None and r.id not in ids:
            continue
        m = R.mesh(r, rds, t)
        ob = have.pop(r.id, None)
        if m is None:
            continue
        if ob is None:
            me = bpy.data.meshes.new(f"FR road {r.id}")
            for mt in mats:
                me.materials.append(mt)
            ob = bpy.data.objects.new(f"FR road {r.id}", me)
            ob[TAG] = r.id
            ob.hide_select = True
            coll.objects.link(ob)
        ob["fr_road_style"] = float(STYLE[r.markings])
        ob["fr_road_half"] = float(r.half)
        _write(ob, m)
        n += 1
    if ids is None:
        for ob in have.values():
            bpy.data.objects.remove(ob)
    return n


# ---------------------------------------------------------------------------------------------------- holes

def _hole_group():
    g = bpy.data.node_groups.get(HOLE_GROUP)
    if g is not None:
        return g
    g = bpy.data.node_groups.new(HOLE_GROUP, "GeometryNodeTree")
    g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    gi = g.nodes.new("NodeGroupInput")
    go = g.nodes.new("NodeGroupOutput")
    na = g.nodes.new("GeometryNodeInputNamedAttribute")
    na.data_type = "BOOLEAN"
    na.inputs["Name"].default_value = HIDE
    dg = g.nodes.new("GeometryNodeDeleteGeometry")
    dg.domain = "FACE"
    g.links.new(gi.outputs[0], dg.inputs["Geometry"])
    g.links.new(na.outputs["Attribute"], dg.inputs["Selection"])
    g.links.new(dg.outputs[0], go.inputs[0])
    return g


def on_tiles(scene, ids) -> None:
    """``maker_terrain.AFTER_UPDATE``: the written tiles' hidden faces, then the ribbons that lie on them."""
    t = MT.current(scene)
    if t is None or not ids:
        return
    rds = [r for r in R.roads(t) if r.surface == "ribbon"]
    have = MT._tile_map(MT.collection(scene))
    g = _hole_group()
    for tid in ids:
        ob = have.get(tuple(tid))
        if ob is None:
            continue
        mask = R.hidden_faces(t, rds, *tid) if rds else np.zeros((64, 64), bool)
        me = ob.data
        a = me.attributes.get(HIDE)
        if a is None:
            if not mask.any():
                continue
            a = me.attributes.new(HIDE, "BOOLEAN", "FACE")
        a.data.foreach_set("value", mask.ravel())
        if ob.modifiers.get(HOLE_GROUP) is None:
            mod = ob.modifiers.new(HOLE_GROUP, "NODES")
            mod.node_group = g
        me.update()
    tiles = {tuple(i) for i in ids}
    step = t.step * 64
    hit = []
    for r in R.roads(t):
        for x0, y0, x1, y1 in r.areas():
            if any(x0 <= (tx + 1) * step and x1 >= tx * step and y0 <= (ty + 1) * step and y1 >= ty * step
                   for tx, ty in tiles):
                hit.append(r.id)
                break
    write_roads(scene, set(hit))


def register_hook():
    if on_tiles not in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.append(on_tiles)


# ---------------------------------------------------------------------------------------------------- the calls a page makes

def add(scene, kind, points, rid) -> R.Road:
    t = MT.current(scene)
    road = R.add(t, R.new(kind, points, id=rid))
    MT._put_meta(MT.collection(scene), t)
    MT.update(scene)
    return road


def join(scene, rid, end, main_id) -> None:
    t = MT.current(scene)
    R.join(t, rid, end, main_id)
    MT._put_meta(MT.collection(scene), t)
    MT.update(scene)
    write_roads(scene, {main_id, rid})
