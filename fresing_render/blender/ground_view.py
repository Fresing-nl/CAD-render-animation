"""The painted grounds in the plain (solid) 3D view without a staircase (task 0800).

The solid view draws a face in ONE colour, its material's. A terrain's faces are 0.5 m squares, so a border between two
grounds was a staircase of straight lines. Each tile has a Geometry Nodes modifier "FR ground view", **on in the 3D view
and off in renders**: the faces where grounds meet (the ones with a mixing material, ``maker_terrain._face_slots``) are cut
in ``2 ** CUTS`` along each side, and each small face takes the colour of the ground that stands highest there – the same
formula and the same noise as the material (``ground_looks.stand``), so the solid view shows the picture's own ragged
border. All other faces, and every other object of the view, stay as they are; the shape stays the same (the cuts lie in
the faces). Nothing else can do it: the solid view reads no nodes, and its Attribute colours would switch the colours of
every other object in the view."""

from __future__ import annotations

import json

import bpy

from ..core import ground_looks as G
from ..core import terrain as T
from . import ground_looks as GL

MOD = "FR ground view"
KEY = "fr_ground_view_key"
VERSION = 1
CUTS = 2                         # 0.5 m squares become 12.5 cm ones


def _attr(b, name: str):
    n = b.new("GeometryNodeInputNamedAttribute", 600)
    n.data_type = "FLOAT_COLOR"
    n.inputs["Name"].default_value = name
    return n.outputs["Attribute"]


def _build(ng, kinds: list) -> None:
    ng.nodes.clear()
    if not len(ng.interface.items_tree):
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    b = GL.Nodes(ng)
    gin = b.new("NodeGroupInput").outputs[0]
    mi = b.new("GeometryNodeInputMaterialIndex").outputs[0]
    sep = b.new("GeometryNodeSeparateGeometry")
    sep.domain = "FACE"
    b.links.new(gin, sep.inputs["Geometry"])
    b.put(sep.inputs["Selection"], b.math("LESS_THAN", mi, T.SLOTS - 0.5))
    cut = b.new("GeometryNodeSubdivideMesh")
    cut.inputs["Level"].default_value = CUTS
    b.links.new(sep.outputs["Selection"], cut.inputs["Mesh"])
    level = []
    for name in GL.LEVELS:
        s = b.new("FunctionNodeSeparateColor", 600)
        b.links.new(_attr(b, name), s.inputs[0])
        level += list(s.outputs)[:4]
    at = b.new("GeometryNodeObjectInfo")                    # the world position: a tile stands at its corner
    b.links.new(b.new("GeometryNodeSelfObject").outputs[0], at.inputs["Object"])
    pos = b.new("ShaderNodeVectorMath")
    pos.operation = "ADD"
    b.links.new(b.new("GeometryNodeInputPosition").outputs[0], pos.inputs[0])
    b.links.new(at.outputs["Location"], pos.inputs[1])
    high = GL.stand(b, level, [0.5] * T.SLOTS, GL.fray(b, pos.outputs[0]), list(enumerate(kinds)))
    top, idx = high[0], 0.0
    for k in range(1, T.SLOTS):
        idx = b.mix("FLOAT", b.math("GREATER_THAN", high[k], top), idx, float(k))
        top = b.math("MAXIMUM", top, high[k])
    put = b.new("GeometryNodeSetMaterialIndex")
    b.links.new(cut.outputs["Mesh"], put.inputs["Geometry"])
    whole = b.new("FunctionNodeFloatToInt")
    b.links.new(idx, whole.inputs[0])
    b.links.new(whole.outputs[0], put.inputs["Material Index"])
    join = b.new("GeometryNodeJoinGeometry")
    b.links.new(put.outputs[0], join.inputs[0])
    b.links.new(sep.outputs["Inverted"], join.inputs[0])
    b.links.new(join.outputs[0], b.new("NodeGroupOutput").inputs[0])


def group(t: T.Terrain, ng=None):
    """The modifier's node group for the terrain's kinds: ``ng`` (made again in place when a kind changed) or a new one."""
    kinds = [s.kind for s in t.slots]
    key = json.dumps([VERSION, GL.VERSION, G.VERSION, CUTS, kinds])
    if ng is None:
        ng = bpy.data.node_groups.new(MOD, "GeometryNodeTree")
    if ng.get(KEY) != key:
        _build(ng, kinds)
        ng[KEY] = key
    return ng


def group_of(obs):
    """The node group the tiles ``obs`` have (None: none has the modifier)."""
    for ob in obs:
        m = ob.modifiers.get(MOD)
        if m is not None:
            return m.node_group
    return None


def give(ob, ng) -> None:
    """The modifier on the tile ``ob`` (once), before any other: the roads' holes cut what it makes."""
    if ob.modifiers.get(MOD) is not None:
        return
    m = ob.modifiers.new(MOD, "NODES")
    m.node_group = ng
    m.show_render = False
    m.show_in_editmode = False
    m.show_expanded = False
    if len(ob.modifiers) > 1:
        ob.modifiers.move(len(ob.modifiers) - 1, 0)
