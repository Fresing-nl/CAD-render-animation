"""Roads in the scene (task 0629b; designed in prep 0629, ``tasks/0629_prep/DESIGN.md`` "Blender"). The numbers live in
``core/roads.py`` (``tasks/0629/ROADS-API.md``): a road is a stamp of the terrain, so its settings are saved in the
terrain's own store (``maker_terrain.META`` / ``STORE``) and an undo brings them back with the terrain's settings. This
file only draws them – **nothing here is a saved choice**.

- **Ribbons.** One object per road with ``surface`` "ribbon" ("FR road <id>", tag ``TAG`` = the road's id) in the
  collection "FR roads" (tag ``COLL_TAG``) inside the terrain's collection. Unselectable, no ``fr_kind`` / ``fr_env``
  (as the tiles): the part walks – clash check, Place the machine, Structure and the sorting, model updates – never
  meet them, and the travel check looks only at ``fr_lib`` datablocks. The mesh is ``core/roads.mesh`` draped on the
  ground as drawn (``height_fine`` + 5 mm), a side road 1 mm higher per tier (its mouth lies on the main road's
  carriageway), standing at a whole metre near the road's corner (32-bit points stay good far from the origin).
  Written in place (``clear_geometry`` + ``foreach_set``: CLAUDE.md 8, task 0682 – undo keeps or reads a mesh whole).
- **Crossings and roundabouts** (task 0629d, ``core/road_junctions.py``) are ribbons of their own beside the roads'
  (tag = the junction's id, four material slots: the fourth is the white of stop lines and give-way blocks, which are
  faces there); the roads' ribbons stop at their seams.
- **Markings** are drawn by the asphalt material from the ribbon's UVs (u = offset m, + = left of the drawn
  direction; v = station m) and its point attribute ``fr_road_mark`` (0 = no edge line: a mouth), the style from the
  object's ``fr_road_style`` (0 none, 1 centre, 2 edges, 3 edges + centre) and ``fr_road_half`` – Attribute nodes of
  type OBJECT / GEOMETRY, no texture, no driver. White, the centre line dashed 3 m in 9 m, edge lines 0.15 m wide 0.3 m
  in from the edge. 0633 replaces the looks, never the UVs or the attributes.
- **Holes in the ground.** The tiles' faces wholly under a ribbon (``core/roads.hidden_faces``) get the FACE attribute
  ``fr_hide``; ONE Geometry Nodes group "FR terrain hole" (Named Attribute → Delete Geometry) on each tile that has had
  a hidden face deletes them – else a kerb's 0.5 m ramp shows 12 cm into the carriageway.
- **Hooks.** ``on_tiles`` is in ``maker_terrain.AFTER_UPDATE`` (a brush, the pad, Grow, the refill after a save, a
  load): the written tiles' holes, then the ribbons that are empty or whose road (or a stamp over it) changed. A hook
  never makes a datablock (CLAUDE.md 8, task 0682); the page calls below make and remove ribbon objects – a user's
  change, before its undo step.
- **Saving.** ``save_pre`` empties every ribbon (derived, like the tiles); the terrain's refill (``save_post``, the
  safety timer, a load) calls the hook, which writes them again (``save_post`` / ``load_post`` write any still
  empty). An undo brings the ribbons back with the tiles (the meshes as they were at that step); one that came back
  empty is written again in place.
- **The page's calls** (0629c): ``add``, ``change``, ``drag_point``, ``insert_point``, ``delete_point``, ``join``,
  ``unjoin``, ``pin``, ``unpin``, ``remove``, ``fit_stale`` – each ONE change of the ground: the core's call, the
  terrain's settings kept, its tiles written, the ribbons written. A refusal is the core's ``TerrainError`` in words.
"""

from __future__ import annotations

import hashlib
import json
import math
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import road_decks as D
from ..core import road_interchange as I
from ..core import terrain_marks as GM
from ..core import road_junctions as J
from ..core import road_look as RL
from ..core import roads as R
from ..core import terrain as T
from ..core import workshop_site as WS
from . import maker_terrain as MT

COLL = "FR roads"
COLL_TAG = "fr_roads"            # on the roads' collection (inside the terrain's)
TAG = "fr_road"                  # on a ribbon: its road's id
STYLE = "fr_road_style"          # on a ribbon: the markings as a number (the asphalt material reads it)
KEY = "fr_road_key"              # on a ribbon: what it was written from (``_key``) – task 0629c: on the ribbon itself, so
#                                  an undo brings it back with the ribbon and nothing is written while a page draws
HALF = "fr_road_half"            # on a ribbon: half the carriageway (m)
CYCLE = "fr_road_cycle"          # on a ribbon: a cycle lane's width along both edges (m; 0 = none)
CHOSEN = "fr_road_country"       # on the scene: the page's country before there is a road
LINE = "fr_road_line"            # on a ribbon: 1 = a yellow centre line
COLOUR = "fr_road_colour"        # point attribute: the colour of a junction's signs and shrubs
MARK = "fr_road_mark"            # point attribute: 1 = an edge line may be drawn here, 0 = a mouth
WEAR = "fr_road_wear"            # point attribute: how much the wheels' tracks show (0 at a junction's seams)
RING = "fr_road_ring"            # on a ribbon: a roundabout's lane, m from its middle (0 = a road, its tracks along it)
WEAR_FADE = 9.0                  # m: the tracks come in over this from a junction or a mouth
HIDE = "fr_hide"                 # FACE attribute on a tile: the faces under a ribbon
HOLE_GROUP = "FR terrain hole"
HOLE_MOD = "FR terrain hole"
MAT_NAMES = ("FR road asphalt", "FR road kerb", "FR road pavement")
MAT_WHITE = "FR road white"      # a junction's fourth slot (``road_junctions.MAT_WHITE``)
STYLES = {"none": 0, "centre": 1, "edges": 2, "edges_centre": 3}
TIER_LIFT = 0.001                # m a side road lies above the road it joins, per tier (its mouth is on that road)
EDGE_LINE_IN = R.EDGE_LINE_IN
EDGE_LINE_W = R.EDGE_LINE_W
CENTRE_LINE_W = 0.12             # m
DASH, DASH_EVERY = 3.0, 9.0      # m: the centre line's dashes (owner 14 Dec, Q3)

DEEP = "fr_road_deep"            # point attribute: how deep in a pothole or a rut (0 … 1, task 0847d)

HIDERS: list = []                # task 0847d: fn(scene, t, tx, ty) -> more hidden squares of a tile (row = y), or None
TIMES: dict = {}                 # the last operations' times (s) – tests and the PC check read them
_PENDING: list = []              # inside a page call: the ribbons the hook found, written once at the call's end


# ---------------------------------------------------------------------------------------------------- finding things

def collection(scene):
    """The scene's roads collection (inside its terrain's), or None."""
    tc = MT.collection(scene)
    if tc is None:
        return None
    for c in tc.children:
        if c.get(COLL_TAG):
            return c
    return None


def _make_coll(scene):
    c = collection(scene)
    if c is not None:
        return c
    tc = MT.collection(scene)
    if tc is None:
        return None
    c = bpy.data.collections.new(COLL)
    c[COLL_TAG] = 1
    tc.children.link(c)
    return c


def ribbons(scene) -> list:
    """The scene's ribbon objects (none: [])."""
    c = collection(scene)
    return [ob for ob in c.objects if ob.get(TAG) is not None] if c is not None else []


def is_ribbon(ob) -> bool:
    return ob is not None and ob.get(TAG) is not None


def drawn(t: T.Terrain) -> list:
    """What has a ribbon: the roads that are not only painted, then the junctions of such roads (task 0629d)."""
    return [r for r in R.roads(t) if r.surface == "ribbon"] + [j for j in J.junctions(t) if j.ribbon] + I.interchanges(t)


def _ribbon_map(coll) -> dict:
    return {str(ob.get(TAG)): ob for ob in coll.objects if ob.get(TAG) is not None} if coll is not None else {}


def forget() -> None:
    """Nothing is kept outside the ribbons any more (task 0629c: ``KEY``); an operation half done is dropped."""
    _PENDING.clear()


# ---------------------------------------------------------------------------------------------------- materials

def _mat(name, build, new=True):
    m = bpy.data.materials.get(name)
    if m is None and new:
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        build(m.node_tree)
    return m


def _asphalt(nt):
    """Dark asphalt with grain and patches; white markings from the UVs and the ribbon's attributes."""
    N, L = nt.nodes, nt.links
    bsdf = N["Principled BSDF"]
    uv = N.new("ShaderNodeUVMap")
    uv.uv_map = "UVMap"
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(uv.outputs[0], sep.inputs[0])
    u, v = sep.outputs[0], sep.outputs[1]

    def op(kind, a, b=None):
        n = N.new("ShaderNodeMath")
        n.operation = kind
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

    style, half, mark = attr(STYLE), attr(HALF), attr(MARK, "GEOMETRY")
    au = op("ABSOLUTE", u)
    centre_line = op("LESS_THAN", au, CENTRE_LINE_W / 2)
    dash = op("LESS_THAN", op("FRACT", op("DIVIDE", v, DASH_EVERY)), DASH / DASH_EVERY)
    has_centre = op("GREATER_THAN", op("MODULO", style, 2.0), 0.5)            # 1 and 3
    centre = op("MULTIPLY", op("MULTIPLY", centre_line, dash), has_centre)
    edge_at = op("SUBTRACT", half, EDGE_LINE_IN)
    edge_line = op("LESS_THAN", op("ABSOLUTE", op("SUBTRACT", au, edge_at)), EDGE_LINE_W / 2)
    has_edges = op("GREATER_THAN", style, 1.5)                                  # 2 and 3
    edges = op("MULTIPLY", op("MULTIPLY", edge_line, has_edges), op("GREATER_THAN", mark, 0.5))
    # task 0629d: cycle lanes – red along both edges, a white dashed line on their inner side
    lane = attr(CYCLE)
    inner = op("SUBTRACT", half, lane)
    has_lane = op("GREATER_THAN", lane, 0.1)
    red = op("MULTIPLY", op("MULTIPLY", has_lane, op("GREATER_THAN", au, inner)), op("GREATER_THAN", mark, 0.5))
    ldash = op("LESS_THAN", op("FRACT", op("DIVIDE", v, 2.0)), 0.5)
    lane_line = op("LESS_THAN", op("ABSOLUTE", op("SUBTRACT", au, inner)), 0.06)
    lanes = op("MULTIPLY", op("MULTIPLY", op("MULTIPLY", lane_line, ldash), has_lane), op("GREATER_THAN", mark, 0.5))
    paint = op("MAXIMUM", op("MAXIMUM", centre, edges), lanes)
    place = N.new("ShaderNodeNewGeometry").outputs["Position"]   # task 0629d: all wear in the world's metres – a road
    age, grain, crack, chips = _wear(nt, place)                   # and the crossing it meets have the same

    # the wheels' tracks: two smooth bands per lane, along the road or round a roundabout's ring
    ring = attr(RING)
    rad = op("SQRT", op("ADD", op("MULTIPLY", u, u), op("MULTIPLY", v, v)))
    lane_at = op("MULTIPLY", op("MULTIPLY", inner, 0.5), op("GREATER_THAN", inner, 2.4))   # (a narrow road: one lane)
    along = op("ABSOLUTE", op("SUBTRACT", au, lane_at))
    round_ = op("ABSOLUTE", op("SUBTRACT", rad, ring))
    is_ring = op("GREATER_THAN", ring, 0.1)
    off = op("ADD", op("MULTIPLY", round_, is_ring), op("MULTIPLY", along, op("SUBTRACT", 1.0, is_ring)))
    wide = op("ADD", 0.30, op("MULTIPLY", is_ring, 0.22))
    q = op("DIVIDE", op("SUBTRACT", off, 0.80), wide)
    track = op("EXPONENT", op("MULTIPLY", op("MULTIPLY", q, q), -1.0))
    track = op("MULTIPLY", op("MULTIPLY", track, attr(WEAR, "GEOMETRY")),       # (uneven; weaker round the ring)
               op("MULTIPLY", op("MAXIMUM", op("SUBTRACT", op("MULTIPLY", age, 2.6), 0.55), 0.0),
                  op("SUBTRACT", 1.0, op("MULTIPLY", is_ring, 0.35))))

    ramp = N.new("ShaderNodeValToRGB")
    for el, c, at in zip(ramp.color_ramp.elements, ASPHALT, (0.28, 0.72)):
        el.color, el.position = c + (1,), at
    L.new(op("ADD", op("MULTIPLY", age, 0.62), op("MULTIPLY", grain, 0.38)), ramp.inputs[0])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    paint = op("MULTIPLY", paint, op("SUBTRACT", 1.0, chips))
    L.new(paint, mix.inputs["Factor"])
    rr = N.new("ShaderNodeValToRGB")
    for el, c, at in zip(rr.color_ramp.elements, RED, (0.3, 0.7)):
        el.color, el.position = c + (1,), at
    L.new(ramp.inputs[0].links[0].from_socket, rr.inputs[0])
    base = N.new("ShaderNodeMix")
    base.data_type = "RGBA"
    L.new(red, base.inputs["Factor"])
    L.new(ramp.outputs[0], base.inputs[6])
    L.new(rr.outputs[0], base.inputs[7])
    dark = N.new("ShaderNodeMix")                        # tracks, cracks filled with bitumen
    dark.data_type = "RGBA"
    dark.blend_type = "MULTIPLY"
    dark.inputs["Factor"].default_value = 1.0
    L.new(base.outputs[2], dark.inputs[6])
    track = op("MINIMUM", track, 1.85)
    shade = op("MULTIPLY", op("SUBTRACT", 1.0, op("MULTIPLY", track, 0.34)), op("SUBTRACT", 1.0, op("MULTIPLY", crack, 0.6)))
    grey = N.new("ShaderNodeCombineColor")
    for k in range(3):
        L.new(shade, grey.inputs[k])
    L.new(grey.outputs[0], dark.inputs[7])
    L.new(dark.outputs[2], mix.inputs[6])
    yellow = N.new("ShaderNodeMix")                      # the centre line's colour (yellow in the United States)
    yellow.data_type = "RGBA"
    L.new(op("MULTIPLY", centre, attr(LINE)), yellow.inputs["Factor"])
    yellow.inputs[6].default_value = WHITE + (1,)
    yellow.inputs[7].default_value = RL.YELLOW + (1,)
    L.new(yellow.outputs[2], mix.inputs[7])
    L.new(mix.outputs[2], bsdf.inputs["Base Color"])
    L.new(op("SUBTRACT", 0.90, op("ADD", op("MULTIPLY", paint, 0.25), op("MULTIPLY", track, 0.22))),
          bsdf.inputs["Roughness"])
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.006
    L.new(grain, bump.inputs["Height"])
    L.new(bump.outputs[0], bsdf.inputs["Normal"])


def _broken(m) -> None:
    """Task 0847d: in a pothole the asphalt is gone – broken stone and dirt show (``DEEP``); once per material."""
    nt = m.node_tree
    if any(n.type == "ATTRIBUTE" and n.attribute_name == DEEP for n in nt.nodes):
        return
    N, L = nt.nodes, nt.links
    bsdf = N.get("Principled BSDF")
    if bsdf is None or not bsdf.inputs["Base Color"].is_linked:
        return
    deep = N.new("ShaderNodeAttribute")
    deep.attribute_name = DEEP
    stones = N.new("ShaderNodeTexVoronoi")
    stones.inputs["Scale"].default_value = 28.0
    L.new(N.new("ShaderNodeNewGeometry").outputs["Position"], stones.inputs["Vector"])
    grey = N.new("ShaderNodeSeparateColor")
    L.new(stones.outputs["Color"], grey.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    for el, c in zip(ramp.color_ramp.elements, ((0.035, 0.028, 0.021, 1), (0.165, 0.14, 0.11, 1))):
        el.color = c
    L.new(grey.outputs[0], ramp.inputs[0])
    edge = N.new("ShaderNodeMapRange")
    edge.interpolation_type = "SMOOTHSTEP"
    edge.inputs["From Min"].default_value, edge.inputs["From Max"].default_value = 0.12, 0.65
    L.new(deep.outputs["Fac"], edge.inputs["Value"])
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(edge.outputs["Result"], mix.inputs["Factor"])
    L.new(bsdf.inputs["Base Color"].links[0].from_socket, mix.inputs[6])
    L.new(ramp.outputs[0], mix.inputs[7])
    L.new(mix.outputs[2], bsdf.inputs["Base Color"])


def _wear(nt, place) -> tuple:
    """What years of traffic and weather do to a road, in the world's metres, the same on asphalt, coloured asphalt and
    paint: (age: broad patches, grain, crack: thin lines here and there, chips: where paint is worn off)."""
    N, L = nt.nodes, nt.links

    def noise(scale, detail, rough=0.55):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        L.new(place, n.inputs["Vector"])
        return n

    def ramp(x, lo, hi):
        r = N.new("ShaderNodeMapRange")
        r.interpolation_type = "SMOOTHSTEP"
        L.new(x, r.inputs["Value"])
        r.inputs["From Min"].default_value, r.inputs["From Max"].default_value = lo, hi
        return r.outputs["Result"]

    def times(a, b):
        m = N.new("ShaderNodeMath")
        m.operation = "MULTIPLY"
        L.new(a, m.inputs[0])
        L.new(b, m.inputs[1])
        return m.outputs[0]

    age, grain = noise(0.22, 7.0, 0.62), noise(38.0, 3.0, 0.7)
    bend = N.new("ShaderNodeVectorMath")                 # the cracks: the edges of big cells, bent, only in some places
    bend.operation = "MULTIPLY_ADD"
    L.new(noise(0.9, 4.0).outputs["Color"], bend.inputs[0])
    bend.inputs[1].default_value = (1.6, 1.6, 0.0)
    L.new(place, bend.inputs[2])
    flat = N.new("ShaderNodeVectorMath")
    flat.operation = "MULTIPLY"
    flat.inputs[1].default_value = (1.0, 1.0, 0.0)
    L.new(bend.outputs[0], flat.inputs[0])
    cell = N.new("ShaderNodeTexVoronoi")
    cell.feature = "DISTANCE_TO_EDGE"
    cell.inputs["Scale"].default_value = 0.16
    L.new(flat.outputs[0], cell.inputs["Vector"])
    crack = times(ramp(cell.outputs["Distance"], 0.0045, 0.002), ramp(noise(0.13, 2.0).outputs["Fac"], 0.50, 0.58))
    chips = times(ramp(noise(9.0, 9.0, 0.72).outputs["Fac"], 0.52, 0.66), ramp(noise(0.8, 3.0).outputs["Fac"], 0.25, 0.75))
    return age.outputs["Fac"], grain.outputs["Fac"], crack, chips


def _marking(nt):
    """White paint on asphalt, worn through here and there."""
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    place = N.new("ShaderNodeNewGeometry").outputs["Position"]
    age, grain, _crack, chips = _wear(nt, place)
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(chips, mix.inputs["Factor"])
    mix.inputs[6].default_value = WHITE + (1,)
    mix.inputs[7].default_value = tuple(0.5 * (a + c) for a, c in zip(*ASPHALT)) + (1,)
    soil = N.new("ShaderNodeMix")                        # and dirty in broad patches
    soil.data_type = "RGBA"
    soil.blend_type = "MULTIPLY"
    soil.inputs["Factor"].default_value = 0.35
    L.new(mix.outputs[2], soil.inputs[6])
    L.new(age, soil.inputs[7])
    L.new(soil.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.66
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = 0.2
    bp.inputs["Distance"].default_value = 0.004
    L.new(grain, bp.inputs["Height"])
    L.new(bp.outputs[0], b.inputs["Normal"])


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


def _stone(colour, rough):
    """Kerb stones: concrete, weathered in patches, every stone (1 m) a little different, dark specks."""
    def build(nt):
        N, L = nt.nodes, nt.links
        b = N["Principled BSDF"]
        place = N.new("ShaderNodeNewGeometry").outputs["Position"]
        cell = N.new("ShaderNodeTexVoronoi")
        cell.inputs["Scale"].default_value = 1.0
        L.new(place, cell.inputs["Vector"])
        bw = N.new("ShaderNodeSeparateColor")
        L.new(cell.outputs["Color"], bw.inputs[0])
        last = bw.outputs[0]
        for scale, share in ((3.0, 0.6), (45.0, 0.35)):
            n = N.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, 5.0
            L.new(place, n.inputs["Vector"])
            m = N.new("ShaderNodeMix")
            m.inputs["Factor"].default_value = share
            L.new(last, m.inputs[2])
            L.new(n.outputs["Fac"], m.inputs[3])
            last = m.outputs[0]
        r = N.new("ShaderNodeValToRGB")
        for el, f, at in zip(r.color_ramp.elements, (0.62, 1.22), (0.3, 0.72)):
            el.color, el.position = tuple(c * f for c in colour) + (1,), at
        L.new(last, r.inputs[0])
        L.new(r.outputs[0], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
    return build


def _tiles(c1, c2, joint, wide, high, bump, rough=0.85, offset=0.5):
    """Paving laid in rows, in the world's metres (seen from above)."""
    def build(nt):
        N, L = nt.nodes, nt.links
        b = N["Principled BSDF"]
        place = N.new("ShaderNodeNewGeometry")
        t = N.new("ShaderNodeTexBrick")
        t.offset = offset
        t.inputs["Color1"].default_value = c1 + (1,)
        t.inputs["Color2"].default_value = c2 + (1,)
        t.inputs["Mortar"].default_value = joint + (1,)
        t.inputs["Scale"].default_value = 1.0
        t.inputs["Brick Width"].default_value = wide
        t.inputs["Row Height"].default_value = high
        t.inputs["Mortar Size"].default_value = 0.006 if high > 0.15 else 0.008
        t.inputs["Mortar Smooth"].default_value = 0.2
        L.new(place.outputs["Position"], t.inputs["Vector"])
        n = N.new("ShaderNodeTexNoise")                  # weathering, a few metres wide
        n.inputs["Scale"].default_value = 0.6
        n.inputs["Detail"].default_value = 5.0
        L.new(place.outputs["Position"], n.inputs["Vector"])
        m = N.new("ShaderNodeMix")
        m.data_type = "RGBA"
        m.blend_type = "MULTIPLY"
        m.inputs["Factor"].default_value = 0.45
        L.new(t.outputs["Color"], m.inputs[6])
        L.new(n.outputs["Fac"], m.inputs[7])
        L.new(m.outputs[2], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
        bp = N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.004
        bp.invert = True
        L.new(t.outputs["Fac"], bp.inputs["Height"])
        L.new(bp.outputs[0], b.inputs["Normal"])
    return build


def _speckled(lo, hi, scale, big, rough):
    """Two colours mixed by fine and coarse noise in the world's metres: red asphalt, mown grass."""
    def build(nt):
        N, L = nt.nodes, nt.links
        b = N["Principled BSDF"]
        place = N.new("ShaderNodeNewGeometry")
        mix = N.new("ShaderNodeMix")
        mix.inputs["Factor"].default_value = 0.45
        for k, sc in ((2, scale), (3, big)):
            n = N.new("ShaderNodeTexNoise")
            n.inputs["Scale"].default_value = sc
            n.inputs["Detail"].default_value = 5.0
            L.new(place.outputs["Position"], n.inputs["Vector"])
            L.new(n.outputs["Fac"], mix.inputs[k])
        r = N.new("ShaderNodeValToRGB")
        for el, c, at in zip(r.color_ramp.elements, (lo, hi), (0.3, 0.7)):
            el.color, el.position = c + (1,), at
        L.new(mix.outputs[0], r.inputs[0])
        L.new(r.outputs[0], b.inputs["Base Color"])
        b.inputs["Roughness"].default_value = rough
        bp = N.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = 0.2
        bp.inputs["Distance"].default_value = 0.01
        L.new(mix.outputs[0], bp.inputs["Height"])
        L.new(bp.outputs[0], b.inputs["Normal"])
    return build


def _painted(nt):
    """Signs, lamps, shrubs: the colour of each corner."""
    a = nt.nodes.new("ShaderNodeAttribute")
    a.attribute_name = COLOUR
    b = nt.nodes["Principled BSDF"]
    nt.links.new(a.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.5


ASPHALT = ((0.034, 0.034, 0.036), (0.112, 0.110, 0.106))   # dark … bleached
RED = ((0.115, 0.027, 0.020), (0.235, 0.062, 0.044))  # red asphalt, coloured through
KERB = (0.36, 0.35, 0.33)
WALK = (0.29, 0.28, 0.265)
WHITE = (0.72, 0.72, 0.70)       # the markings (``_asphalt``'s own white)


def materials(new: bool = True) -> list:
    """The three road materials (slot 0 asphalt, 1 kerb, 2 pavement – ``core/roads.MAT_*``); made when missing."""
    out = [_mat(MAT_NAMES[0], _asphalt, new), _mat(MAT_NAMES[1], _stone(KERB, 0.85), new),
           _mat(MAT_NAMES[2], _tiles((0.27, 0.262, 0.25), (0.37, 0.36, 0.34), (0.10, 0.097, 0.09), 0.3, 0.3, 0.35), new)]
    if new and out[0] is not None:
        _broken(out[0])
    for m, c in zip(out[1:], (KERB, WALK)):
        if m is not None and tuple(m.diffuse_color)[:3] != c:
            m.diffuse_color = c + (1.0,)                 # the solid view's colour
    if out[0] is not None and out[0].diffuse_color[0] > 0.2:
        out[0].diffuse_color = (0.06, 0.06, 0.06, 1.0)
    return out


def white_material(new: bool = True):
    """The white of a junction's stop lines and blocks; made when missing."""
    m = _mat(MAT_WHITE, _marking, new)
    if m is not None and tuple(m.diffuse_color)[:3] != WHITE:
        m.diffuse_color = WHITE + (1.0,)
    return m


# what a country's junction adds (slots 4 … of ``core/road_look``): name, nodes, the solid view's colour
LOOKS = (("FR road cycle path", _speckled(*RED, 60.0, 0.35, 0.88), RED[1]),
         ("FR road setts", _tiles((0.20, 0.19, 0.18), (0.30, 0.29, 0.27), (0.07, 0.065, 0.06), 0.16, 0.11, 0.6),
          (0.25, 0.24, 0.22)),
         ("FR road brick", _tiles((0.26, 0.085, 0.055), (0.33, 0.12, 0.075), (0.11, 0.09, 0.08), 0.21, 0.105, 0.4),
          (0.30, 0.10, 0.065)),
         ("FR road verge", _speckled((0.075, 0.125, 0.032), (0.15, 0.215, 0.066), 14.0, 0.8, 0.95), (0.11, 0.17, 0.05)),
         ("FR road signs", _painted, (0.5, 0.5, 0.5)))


def _concrete(nt):
    """A bridge's concrete: pale grey, weathered in patches, darker streaks down its faces."""
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    place = N.new("ShaderNodeNewGeometry").outputs["Position"]
    long = N.new("ShaderNodeVectorMath")                 # (streaks: the noise pulled out along z)
    long.operation = "MULTIPLY"
    long.inputs[1].default_value = (1.0, 1.0, 0.12)
    L.new(place, long.inputs[0])
    last = None
    for vec, scale, detail, share in ((place, 0.35, 6.0, 0.0), (long.outputs[0], 2.2, 5.0, 0.45), (place, 30.0, 3.0, 0.22)):
        n = N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = scale, detail
        L.new(vec, n.inputs["Vector"])
        if last is not None:
            m = N.new("ShaderNodeMix")
            m.inputs["Factor"].default_value = share
            L.new(last, m.inputs[2])
            L.new(n.outputs["Fac"], m.inputs[3])
            last = m.outputs[0]
        else:
            last = n.outputs["Fac"]
    r = N.new("ShaderNodeValToRGB")
    for el, f, at in zip(r.color_ramp.elements, (0.66, 1.18), (0.32, 0.68)):
        el.color, el.position = tuple(c * f for c in D.CONCRETE) + (1,), at
    L.new(last, r.inputs[0])
    L.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.88
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = 0.15, 0.01
    L.new(last, bp.inputs["Height"])
    L.new(bp.outputs[0], b.inputs["Normal"])


MAT_CONCRETE = "FR road concrete"


def concrete_material(new: bool = True):
    m = _mat(MAT_CONCRETE, _concrete, new)
    if m is not None and tuple(m.diffuse_color)[:3] != D.CONCRETE:
        m.diffuse_color = D.CONCRETE + (1.0,)
    return m


def whole(road) -> bool:
    """Task 0629e: drawn with guard rails, bridges and lines of its own: it needs every slot (``D.MAT_CONCRETE`` the last)."""
    return isinstance(road, I.Interchange) or (isinstance(road, R.Road) and (road.kind == R.MOTORWAY or bool(road.decks)))


def look_materials(new: bool = True) -> list:
    out = []
    for name, build, colour in LOOKS:
        m = _mat(name, build, new)
        if m is not None and any(abs(a - b) > 1e-6 for a, b in zip(m.diffuse_color, colour)):
            m.diffuse_color = colour + (1.0,)
        out.append(m)
    return out


# ---------------------------------------------------------------------------------------------------- ribbons

def _origin(road) -> tuple:
    x0, y0, _x1, _y1 = road.bounds()
    return (float(math.floor(x0)), float(math.floor(y0)), 0.0)


def _fill(ob, m: dict, lift: float) -> None:
    """The ribbon's mesh written in place (the same datablock): points relative to the object, quads (and a junction's
    triangles), slots, UVs, the edge-line attribute."""
    me = ob.data
    me.clear_geometry()
    o = np.array(ob.location, float)
    V = (m["co"] - o + (0.0, 0.0, lift)).astype(np.float32)
    F = m["faces"].astype(np.int32)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    tris = m.get("tris")
    loops, starts, mats = F.ravel(), np.arange(0, len(F) * 4, 4, dtype=np.int32), m["mat"].astype(np.int32)
    if tris is not None and len(tris):
        starts = np.concatenate([starts, len(loops) + np.arange(0, len(tris) * 3, 3, dtype=np.int32)])
        loops = np.concatenate([loops, tris.astype(np.int32).ravel()])
        mats = np.concatenate([mats, m["tri_mat"].astype(np.int32)])
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(starts))
    me.polygons.foreach_set("loop_start", starts)
    me.polygons.foreach_set("material_index", mats)
    me.update(calc_edges=True)
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", m["uv"][loops].astype(np.float32).ravel())
    a = me.attributes.get(MARK) or me.attributes.new(MARK, "FLOAT", "POINT")
    a.data.foreach_set("value", m["mark"].astype(np.float32))
    a = me.attributes.get(WEAR) or me.attributes.new(WEAR, "FLOAT", "POINT")
    a.data.foreach_set("value", m["wear"].astype(np.float32))
    if m.get("deep") is not None:
        a = me.attributes.get(DEEP) or me.attributes.new(DEEP, "FLOAT", "POINT")
        a.data.foreach_set("value", m["deep"].astype(np.float32))
    if m.get("colour") is not None:                      # a country's signs and shrubs
        c = me.attributes.get(COLOUR) or me.attributes.new(COLOUR, "FLOAT_COLOR", "POINT")
        c.data.foreach_set("color", np.column_stack([m["colour"], np.ones(len(V))]).astype(np.float32).ravel())
    # task 0629d: a kerb's face is flat – smoothed into the road it drew a dark band beside every kerb, which stopped
    # short at a crossing
    a, b = V[F[:, 2]] - V[F[:, 0]], V[F[:, 3]] - V[F[:, 1]]
    n = np.cross(a, b)
    smooth = np.ones(len(starts), bool)
    if tris is not None and len(tris):
        smooth[len(F):] = (m["tri_mat"] != RL.MAT_PAINT) & (m["tri_mat"] != D.MAT_CONCRETE)
    smooth[:len(F)] = np.abs(n[:, 2]) > 0.5 * np.sqrt((n * n).sum(axis=1))
    smooth[:len(F)] &= m["mat"] != D.MAT_CONCRETE
    me.polygons.foreach_set("use_smooth", smooth)


def _key(t: T.Terrain, road) -> str:
    """What a ribbon is drawn from: the road's settings and every stamp worked out after it that meets it (a side
    road's mouth, the machine's pad). The corridor's heights never depend on the brushed ground (``Road.shape``)."""
    x0, y0, x1, y1 = road.bounds()
    parts = [road.to_data()]
    if isinstance(road, J.Junction):
        parts.append(road.key())                       # (the roads on it)
    if isinstance(road, R.Road) and road.over:         # task 0629e: the roads its bridges pass over
        parts += [st.to_data() for st in t.stamps if st.id in road.over]
    from ..core.place_neighbours import stamps
    for st in stamps(t, (x0, y0, x1, y1)):
        if st is road or st.order <= road.order:
            continue
        if st.KIND == "rails":                         # task 0904c: only the tracks near it
            from ..core import rail_ways
            near = rail_ways.near_key(st, (x0, y0, x1, y1))
            parts += [near] if near else []
            continue
        a0, b0, a1, b1 = st.bounds()
        if a1 >= x0 and a0 <= x1 and b1 >= y0 and b0 <= y1:
            parts.append(st.to_data())
    return hashlib.sha1(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()


def _tracks(road, uv: np.ndarray) -> np.ndarray:
    """How much the wheels' tracks show at a road ribbon's points (``uv``: offset, station): they fade out towards its
    junctions and the road it ends on."""
    s, L = uv[:, 1], road.line().length
    out = np.ones(len(s))
    for i, _z, _gx, _gy, back, ahead, _fb, _fa in road.nodes:
        d = s - R._pin_s(road, int(i))
        out = np.minimum(out, T.smoothstep(0.0, WEAR_FADE, np.where(d < 0, -d - back, d - ahead)))
    for k, d in enumerate((s, L - s)):
        if road.joins[k]:
            out = np.minimum(out, T.smoothstep(0.0, WEAR_FADE, d))
    # Braking on the last approach, scuffing through bends. No dark cut across a join.
    if road.kind in ("yard", "lane", "road", "street"):
        turn = np.clip(np.abs(np.interp(s, road.line().s, road.line().k)) * 14., 0, 1)
        brake = 4 * out * (1 - out)
        out *= 1 + .65 * turn + .85 * brake
    return out


def worked_out(t, road, rds):
    """A ribbon's numbers (``_write_one`` takes them as ``m``) – no Blender, so a thread may work them out (task 0863c)."""
    return J.mesh(t, road) if isinstance(road, J.Junction) else D.drawn(t, road, rds)


def _write_one(ob, t, road, rds, m=None) -> bool:
    junction, big = isinstance(road, J.Junction), whole(road)
    m = worked_out(t, road, rds) if m is None else m
    if m is None:
        return False
    WS.over_ground(t, road, m)                           # task 0834i: beside or under a building or a yard
    loc = _origin(road)
    if tuple(ob.location) != loc:
        ob.location = loc
    if big and len(ob.data.materials) <= D.MAT_CONCRETE:
        for mt in ([white_material(False)] + look_materials(False) + [concrete_material(False)])[
                len(ob.data.materials) - len(MAT_NAMES):]:
            ob.data.materials.append(mt)
    own = isinstance(road, I.Interchange) or getattr(road, "kind", "") == R.MOTORWAY      # (its lines are faces)
    ob[STYLE] = 0.0 if junction or own else float(STYLES.get(road.markings, 0))
    ob[HALF] = float(2.0 * D.TRACK_AT if own else road.radius if junction else road.half)
    ob[RING] = float(road.radius - 0.5 * road.ring) if junction and road.kind == "roundabout" else 0.0
    if junction:
        m.update(wear=np.full(len(m["uv"]), 1.0 if ob[RING] else 0.0))
    elif not own:                                        # (what a bridge adds lies behind the ribbon's points)
        wear = m.get("wear", np.ones(len(m["uv"])))
        n = len(wear) if not big else int(m.get("ribbon", len(wear)))
        m.update(wear=np.concatenate([_tracks(road, m["uv"][:n]), wear[n:]]))
    c = RL.country(road.country)
    ob[LINE] = 1.0 if not junction and c is not None and c.line == "yellow" else 0.0
    ob[CYCLE] = float(RL.CYCLE_W if isinstance(road, R.Road) and not own and road.cycle else 0.0)
    if t.stamp("rails") is not None:                     # task 0904c: a railway track lies on it
        from ..core import rail_ways
        m = rail_ways.clip(t.stamp("rails"), m)
    m = GM.refine(m, t)                                # cut marks into the road left beside the rails
    _fill(ob, m, TIER_LIFT * road.tier if isinstance(road, R.Road) else 0.0)
    return True


def _new_ribbon(coll, road, mats):
    name = f"FR road {road.id}"
    me = bpy.data.meshes.new(name)
    for mt in mats + ([white_material()] + look_materials() if isinstance(road, J.Junction) or whole(road) else []) \
            + ([concrete_material()] if whole(road) else []):
        me.materials.append(mt)
    ob = bpy.data.objects.new(name, me)
    ob[TAG] = road.id
    ob.hide_select = True
    ob.location = _origin(road)
    coll.objects.link(ob)
    return ob


def write(scene, ids=None, new: bool = True) -> int:
    """Write the ribbons of the roads ``ids`` (None: every ribbon road) from the terrain in memory; returns how many.
    ``new``: ribbon objects are made for roads that have none, and taken away for roads that are gone or painted –
    only a user's change does that (a hook never makes or removes a datablock)."""
    t = MT.current(scene)
    if t is None:
        return 0
    t0 = time.perf_counter()
    rds = R.roads(t)
    coll = _make_coll(scene) if new else collection(scene)
    if coll is None:
        return 0
    have = _ribbon_map(coll)
    mats = materials() if new else None
    n = 0
    show = drawn(t)
    for r in show:
        if ids is not None and r.id not in ids:
            continue
        ob = have.get(r.id)
        if new and whole(r) and MAT_CONCRETE not in bpy.data.materials:
            white_material(), look_materials(), concrete_material()
        if ob is None:
            if not new:
                continue
            ob = _new_ribbon(coll, r, mats)
        if _write_one(ob, t, r, rds):
            ob[KEY] = _key(t, r)
            n += 1
    if new:
        keep = {r.id for r in show}
        gone = [ob for rid, ob in have.items() if rid not in keep]
        if gone:
            MT._remove_objects(gone)
    TIMES["write"] = time.perf_counter() - t0
    return n


def _empty(ob) -> bool:
    return ob.data is None or len(ob.data.vertices) == 0


# ---------------------------------------------------------------------------------------------------- holes

def _hole_group(new: bool = True):
    g = bpy.data.node_groups.get(HOLE_GROUP)
    if g is not None or not new:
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


def hole_inputs(t, coll, ribbons):
    """One batch on a fixed terrain. No Blender references survive the batch."""
    from ..core.place_neighbours import Boxes
    return MT._tile_map(coll), ribbons, Boxes([r.bounds() for r in ribbons])


def holes(scene, ids, t=None, *, batch=None) -> int:
    """The tiles ``ids``' faces under a ribbon marked ``fr_hide`` (the modifier put on a tile the first time it has
    one); returns how many faces are hidden on them."""
    t = t or MT.current(scene)
    coll = MT.collection(scene)
    if t is None or coll is None:
        return 0
    have, rds, index = batch or (MT._tile_map(coll), drawn(t), None)
    g = None
    n = 0
    step = t.step * T.TILE
    for tid in ids:
        tid = (int(tid[0]), int(tid[1]))
        ob = have.get(tid)
        if ob is None or not MT._full(ob):
            continue
        tx, ty = tid
        box = (tx * step - 1.0, ty * step - 1.0, (tx + 1) * step + 1.0, (ty + 1) * step + 1.0)
        candidates = rds if index is None else (rds[i] for i in index.near(box))
        near = [r for r in candidates if r.meets(box)]
        mask = R.hidden_faces(t, [r for r in near if isinstance(r, R.Road)], tx, ty) if near else None
        if mask is not None and mask.any() and t.stamp("rails") is not None:       # task 0904c
            from ..core import rail_ways
            mask = rail_ways.uncover(t, t.stamp("rails"), mask, tx, ty)
        if t.stamp("rails") is not None:                   # task 0904g: a railway tunnel's mouth is open
            from ..core import rail_works
            mouth = rail_works.mouth_faces(t, tx, ty)
            mask = mouth if mask is None else mask if mouth is None else mask | mouth
        for fn in HIDERS:
            more = fn(scene, t, tx, ty)
            if more is not None:
                mask = more if mask is None else mask | more
        me = ob.data
        a = me.attributes.get(HIDE)
        if mask is None or not mask.any():
            if a is not None:
                a.data.foreach_set("value", np.zeros(len(me.polygons), bool))
            continue
        if a is None or a.domain != "FACE" or a.data_type != "BOOLEAN":
            if a is not None:
                me.attributes.remove(a)
            a = me.attributes.new(HIDE, "BOOLEAN", "FACE")
        a.data.foreach_set("value", mask.ravel())
        n += int(mask.sum())
        if ob.modifiers.get(HOLE_MOD) is None:
            g = g or _hole_group()
            mod = ob.modifiers.new(HOLE_MOD, "NODES")
            mod.node_group = g
            mod.show_in_editmode = False
        me.update()
    return n


def hidden_count(scene) -> int:
    """How many ground faces the ribbons hide now (every tile)."""
    n = 0
    for ob in MT.tiles(scene):
        a = ob.data.attributes.get(HIDE) if ob.data is not None else None
        if a is None or a.domain != "FACE" or len(ob.data.polygons) == 0:
            continue
        v = np.zeros(len(ob.data.polygons), bool)
        a.data.foreach_get("value", v)
        n += int(v.sum())
    return n


# ---------------------------------------------------------------------------------------------------- the hook

def _meets(road, tiles, step) -> bool:
    for x0, y0, x1, y1 in road.areas():
        for tx, ty in tiles:
            if x0 <= (tx + 1) * step and x1 >= tx * step and y0 <= (ty + 1) * step and y1 >= ty * step:
                return True
    return False


def _drop_orphans() -> None:
    """The terrain was taken away (Remove, or Make made a new one): its roads' collection and ribbons go with it."""
    gone = [c for c in bpy.data.collections if c.get(COLL_TAG) and c.users == 0]
    for c in gone:
        obs = [ob for ob in c.objects if ob.get(TAG) is not None]
        if obs:
            MT._remove_objects(obs)
        bpy.data.collections.remove(c)


def on_tiles(scene, ids) -> None:
    """``maker_terrain.AFTER_UPDATE``: the written tiles' holes, then the ribbons on them that are empty or whose road
    changed (inside a page call: kept for its end)."""
    t = MT.current(scene)
    if t is None:
        _drop_orphans()
        return
    if not ids:
        return
    t0 = time.perf_counter()
    holes(scene, ids, t)
    coll = collection(scene)
    if coll is None:
        TIMES["hook"] = time.perf_counter() - t0
        return
    tiles = {(int(i[0]), int(i[1])) for i in ids}
    step = t.step * T.TILE
    have = _ribbon_map(coll)
    want = set()
    for r in drawn(t):
        ob = have.get(r.id)
        if ob is None:
            continue
        if _empty(ob) or (ob.get(KEY) != _key(t, r) and _meets(r, tiles, step)):
            want.add(r.id)
    if _PENDING:
        _PENDING[-1].update(want)
    elif want:
        write(scene, want, new=False)
    TIMES["hook"] = time.perf_counter() - t0


def stroke_end(scene) -> None:
    """``ops_maker_terrain.STROKE_END`` (task 0629c): the roads with "Follow the ground" a stroke met fitted again,
    inside the stroke's undo step and before the water and the open ground look at the new ground."""
    fit_stale(scene)


def register_hook() -> None:
    if on_tiles not in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.append(on_tiles)
    from . import ops_maker_terrain
    if stroke_end not in ops_maker_terrain.STROKE_END:
        ops_maker_terrain.STROKE_END.insert(0, stroke_end)


# ---------------------------------------------------------------------------------------------------- the page's calls

def _change(scene, fn, ids=()):
    """ONE change of the ground: ``fn(t)`` (the core's call), the terrain's settings kept, its tiles written, the
    ribbons written (the roads ``ids``, every road whose ribbon the change touched, new ones made, gone ones taken
    away). Returns ``fn``'s answer; a refusal raises the core's ``TerrainError`` and changes nothing."""
    t = MT.current(scene)
    if t is None:
        raise T.TerrainError("There is no ground to put a road on: make the terrain first")
    t0 = time.perf_counter()
    with R._change(t):
        was = {id(j): j.kind for j in J.junctions(t)}
        out, _less = J.make_room(t, lambda: fn(t))
        new = {j.id for j in J.junctions(t) if was.get(id(j)) != j.kind}
        if new and J.country_of(t):                      # task 0629d: a new crossing looks like its country's
            J.dress(t, J.country_of(t), new)
    MT._put_meta(MT.collection(scene), t)
    _PENDING.append(set(ids))
    try:
        MT.update(scene)
    finally:
        want = _PENDING.pop()
    keep = {r.id for r in drawn(t)}
    write(scene, {i for i in want if i in keep} | {r.id for r in drawn(t) if (collection(scene) is None or
                                                    r.id not in _ribbon_map(collection(scene)))})
    TIMES["change"] = time.perf_counter() - t0
    return out


def new_id(scene, kind: str = "road") -> str:
    """A free road name: "<Kind words> 1", "… 2" …"""
    t = MT.current(scene)
    used = {st.id for st in t.stamps} if t is not None else set()
    words = R.KINDS[kind].words.split(" with ")[0] if kind in R.KINDS else "Road"
    k = 1
    while f"{words} {k}" in used:
        k += 1
    return f"{words} {k}"


def country(scene) -> str:
    """The country whose lines, signs and islands the roads have ("" = plain): the roads' own, before there are any the
    page's choice."""
    t = MT.current(scene)
    got = J.country_of(t) if t is not None else None
    return str(scene.get(CHOSEN, "NL")) if got is None else got


def set_country(scene, cid: str) -> list:
    """All roads, crossings and roundabouts look like the country ``cid``'s; returns the junctions that had no room for all
    of it."""
    if cid and cid not in RL.COUNTRIES:
        raise T.TerrainError(f"There is no look for the country '{cid}'")
    t = MT.current(scene)
    short = []
    mine = R.roads(t) + J.junctions(t) + I.interchanges(t) if t is not None else []
    if mine:
        short = _change(scene, lambda t: J.dress(t, cid), {st.id for st in mine})
    if scene.get(CHOSEN) != cid:
        scene[CHOSEN] = cid
    return short


def add(scene, kind: str, points, rid: str | None = None, cross: bool = False, **settings):
    """A new road of ``kind`` through ``points`` ((x, y), …) on the scene's terrain; returns it. ``cross``: where it
    crosses another road a crossing is made (else that is refused)."""
    rid = rid or new_id(scene, kind)
    return _change(scene, lambda t: R.add(t, R.new(kind, points, id=rid, **settings), cross=cross), {rid})


def change(scene, rid: str, refit=None, cross: bool = False, **settings) -> None:
    """Change a road's settings (``core/roads.move``)."""
    _change(scene, lambda t: R.move(t, rid, refit=refit, cross=cross, **settings), {rid})


def redress(scene, rid: str, **settings) -> None:
    """``change`` for what a road's look hangs on (its kind, its kerbs): its country's lines and cycle lanes come with it,
    and the cycle paths of the junctions it is on."""
    def fn(t):
        R.move(t, rid, **settings)
        if J.country_of(t):
            J.redress(t, rid)
    _change(scene, fn, {rid})


def drag_point(scene, rid: str, i: int, xy, cross: bool = False) -> None:
    _change(scene, lambda t: R.drag_point(t, rid, i, xy, cross=cross), {rid})


def insert_point(scene, rid: str, i: int, xy, cross: bool = False) -> None:
    _change(scene, lambda t: R.insert_point(t, rid, i, xy, cross=cross), {rid})


def add_junction(scene, kind: str, at, jid: str | None = None, **settings):
    """Task 0629d: a "crossing" or "roundabout" with its middle at ``at`` (``road_junctions.add``); returns it."""
    return _change(scene, lambda t: J.add(t, kind, at, id=jid, **settings))


def change_junction(scene, jid: str, **settings):
    """Change a junction (``road_junctions.move``: ``at``, ``kind``, ``radius``, ``z`` …); returns it."""
    return _change(scene, lambda t: J.move(t, jid, **settings), {jid})


def remove_junction(scene, jid: str) -> None:
    """A roundabout away: a crossing again when its roads can make one, else gone."""
    _change(scene, lambda t: J.remove(t, jid), {jid})


def to_bridge(scene, jid: str, top: str | None = None) -> tuple:
    """Task 0629e: a crossing becomes a bridge (``road_junctions.to_bridge``); returns (the road above, the road below)."""
    return _change(scene, lambda t: J.to_bridge(t, jid, top), {r.id for r in roads(scene)})


def swap_bridge(scene, up: str, down: str) -> None:
    _change(scene, lambda t: J.swap_bridge(t, up, down), {up, down})


def to_crossing(scene, up: str, down: str) -> list:
    return _change(scene, lambda t: J.to_crossing(t, up, down), {up, down})


def add_interchange(scene, form: str, at, iid: str | None = None, **settings):
    """Task 0629e: a motorway interchange with its middle ``at`` (``road_interchange.add``); returns it."""
    return _change(scene, lambda t: I.add(t, form, at, id=iid, **settings))


def change_interchange(scene, iid: str, **settings):
    return _change(scene, lambda t: I.move(t, iid, **settings), {iid})


def set_lanes(scene, rid: str, n: int) -> None:
    """Task 0629f: lanes each way on a motorway and on through its interchanges."""
    _change(scene, lambda t: I.lanes(t, rid, n))


def remove_interchange(scene, iid: str) -> None:
    _change(scene, lambda t: I.remove(t, iid))


def interchanges(scene) -> list:
    t = MT.current(scene)
    return I.interchanges(t) if t is not None else []


def junctions(scene) -> list:
    """The scene's crossings and roundabouts (``road_junctions.Junction``), in the order added."""
    t = MT.current(scene)
    return J.junctions(t) if t is not None else []


def delete_point(scene, rid: str, i: int) -> None:
    _change(scene, lambda t: R.delete_point(t, rid, i), {rid})


def join(scene, rid: str, end: int, main_id: str) -> None:
    """A T-junction: the road's end 0 / -1 onto ``main_id`` (its kerb opens at the mouth)."""
    _change(scene, lambda t: R.join(t, rid, end, main_id), {rid, main_id})


def unjoin(scene, rid: str, end: int) -> None:
    t = MT.current(scene)
    r = t.stamp(rid) if t is not None else None
    was = set(r.joins) - {""} if r is not None and getattr(r, "KIND", "") == "road" else set()
    _change(scene, lambda t: R.unjoin(t, rid, end), {rid} | was)


def pin(scene, rid: str, i: int, z: float) -> None:
    _change(scene, lambda t: R.pin(t, rid, i, z), {rid})


def unpin(scene, rid: str, i: int) -> None:
    _change(scene, lambda t: R.unpin(t, rid, i), {rid})


def remove(scene, rid: str) -> None:
    """Take a road away (its ribbon too; side roads joined to it let go)."""
    _change(scene, lambda t: R.remove(t, rid))


def fit_stale(scene) -> list:
    """After a brush stroke (0629c's ``STROKE_END`` hook, inside the stroke's undo step): the roads with "Follow the
    ground" the stroke met fitted again; returns their ids."""
    t = MT.current(scene)
    if t is None or not any(getattr(r, "_stale", False) for r in R.roads(t) + J.junctions(t) + I.interchanges(t)):
        return []
    return _change(scene, lambda t: R.fit_stale(t))


def roads(scene) -> list:
    """The scene's roads (``core/roads.Road``), in the order added; [] without a terrain."""
    t = MT.current(scene)
    return R.roads(t) if t is not None else []


# ---------------------------------------------------------------------------------------------------- saving

@persistent
def save_pre(*_args) -> None:
    """Every ribbon emptied (derived: the terrain's refill writes it again through the hook)."""
    found = MT._terrains()
    if MT._keep_full():
        return
    if not found or MT._blocked():                  # no terrain: ask nothing (as the terrain's own save_pre: blocked()
        return                                      # takes a newer stamp in memory as look-only)
    for sc, coll in found:
        rc = next((c for c in coll.children if c.get(COLL_TAG)), None)
        if rc is None:
            continue
        for ob in rc.objects:
            if ob.get(TAG) is not None and ob.data is not None and len(ob.data.vertices):
                ob.data.clear_geometry()


@persistent
def save_post(*_args) -> None:
    """Ribbons still empty after the terrain's refill written again."""
    _refill()


def _refill() -> None:
    for sc, coll in MT._terrains():
        rc = next((c for c in coll.children if c.get(COLL_TAG)), None)
        if rc is None:
            continue
        empty = {str(ob.get(TAG)) for ob in rc.objects if ob.get(TAG) is not None and _empty(ob)}
        if empty and MT.current(sc) is not None:
            write(sc, empty, new=False)


@persistent
def load_post(*_args) -> None:
    forget()
    _refill()                                       # (the terrain's own load_post has filled the tiles: the hook)


@persistent
def undo_post(*_args) -> None:
    """Undo brought the ribbons back with the tiles: what was kept of them is dropped, and a ribbon that came back
    empty is written again in place (undo is over: no new datablock, task 0682)."""
    forget()
    _refill()


redo_post = undo_post

_HANDLERS = (("save_pre", save_pre), ("save_post", save_post), ("load_post", load_post), ("undo_post", undo_post),
             ("redo_post", redo_post))


def register() -> None:
    register_hook()
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    while on_tiles in MT.AFTER_UPDATE:
        MT.AFTER_UPDATE.remove(on_tiles)
    from . import ops_maker_terrain
    while stroke_end in ops_maker_terrain.STROKE_END:
        ops_maker_terrain.STROKE_END.remove(stroke_end)
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    forget()


# ---------------------------------------------------------------------------------------------------- tour / PC check

def _rel(t: T.Terrain, pts) -> list:
    st = t.stamp(MT.PAD)
    x0, y0, x1, y1 = st.rect if st is not None else t.rect
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    return [(cx + x, cy + y) for x, y in pts]


STREET = ((-54.0, -20.0), (-30.0, -25.0), (0.0, -23.0), (30.0, -27.0), (54.0, -22.0))
SIDE = ((6.0, -54.0), (5.0, -45.0), (2.0, -24.0))
COUNTRY = ((-54.0, 46.0), (-20.0, 52.0), (20.0, 47.0), (54.0, 51.0))


def set_up_test(scene) -> list:
    """The tour's / PC check's roads on the test terrain (``maker_terrain.set_up_test``): a street with kerbs and
    pavements south of the crane, a side street joined to it, a country road with edge lines north of it (over the
    raised mound). Returns the roads."""
    t = MT.current(scene) or MT.set_up_test(scene)
    add(scene, "street", _rel(t, STREET), rid="Street")
    add(scene, "street", _rel(t, SIDE), rid="Side street")
    join(scene, "Side street", -1, "Street")
    add(scene, "road", _rel(t, COUNTRY), rid="Country road")
    return roads(scene)


# task 0629d: a street, a second one across it (a crossing), a third over it (made a roundabout), as in the Netherlands
J_STREET = ((-63.0, -31.0), (-36.0, -33.0), (29.0, -31.0), (63.0, -33.0))
J_CROSS = ((-39.0, -63.0), (-36.0, -33.0), (-39.0, -4.0), (-43.0, 40.0))
J_ROAD = ((28.0, -64.0), (29.0, -31.0), (34.0, 0.0), (37.0, 40.0))
J_ROUND = (29.0, -31.0)


def set_up_junctions(scene, country: str = "NL") -> list:
    """The tour's / PC check's crossing and roundabout (task 0629d) on the test terrain, south of the crane: the page's
    own functions – a street drawn over a street (the crossing makes itself), a third one over it and that crossing made
    a roundabout, both at one height. Returns the two."""
    from . import ops_maker_roads as OR
    t = MT.current(scene) or MT.set_up_test(scene)
    OR.set_country(scene, country)
    for pts in (J_STREET, J_CROSS, J_ROAD):
        OR.draw(scene, "street", _rel(t, pts))
    jid = OR.place_roundabout(scene, _rel(t, (J_ROUND,))[0])
    a = next(j for j in junctions(scene) if j.kind == "crossing")
    OR.change_junction(scene, jid, z=a.z)
    return junctions(scene)


def junction_view(scene) -> np.ndarray:
    """The points a camera frames to show the two (tour, PC check)."""
    t = MT.current(scene)
    p = _rel(t, ((-58.0, -58.0), (54.0, -58.0), (-58.0, -8.0), (54.0, -8.0)))
    z = float(np.mean(t.height_fine(np.array([q[0] for q in p]), np.array([q[1] for q in p]))))
    return np.array([(x, y, z) for x, y in p] + [(p[0][0], p[0][1], z + 2.0)])


def seam_step(scene) -> float:
    """The largest step (mm) in the ground across any seam between a road and its crossing or roundabout."""
    t = MT.current(scene)
    worst = 0.0
    for j in junctions(scene):
        for a in j.geo().arms:
            w = a.half + a.prof.outer + 1.0
            o = np.linspace(-w, w, 401)
            p, q = (a.place(np.full(o.shape, a.m + e), o) for e in (-1e-6, 1e-6))
            worst = max(worst, float(np.abs(t.height_fine(p[:, 0], p[:, 1]) - t.height_fine(q[:, 0], q[:, 1])).max()))
    return round(worst * 1000.0, 3)


def check_junctions(scene) -> str:
    """The tour stop's number: what stands there, in words; raises in words when something is wrong."""
    from ..core.words import plural
    js = junctions(scene)
    kinds = sorted(j.kind for j in js)
    if kinds != ["crossing", "roundabout"]:
        raise RuntimeError(f"there are {plural(len(js), 'junction')} ({', '.join(kinds) or 'none'}) instead of a crossing "
                           "and a roundabout")
    have = _ribbon_map(collection(scene))
    faces = []
    for j in js:
        ob = have.get(j.id)
        if ob is None or _empty(ob):
            raise RuntimeError(f"{j.id} is not drawn")
        faces.append(f"{j.id}: {len(j.geo().arms)} arms, {len(ob.data.polygons):,} faces")
    return "; ".join(faces) + f"; largest step at a seam {seam_step(scene):.2f} mm"


# task 0629e: a diamond on a motorway beside the test crane, its side road drawn on to the crane, a lane over the motorway
M_AT = (-120.0, -200.0)


def set_up_interchange(scene, form: str = "diamond", speed: int = 80, lane: bool = True) -> list:
    """The tour's / PC check's interchange on the test terrain, beside the crane: the page's own functions – the shape put
    down (the ground grows for it), a road drawn on from one of its ends. Returns the interchanges."""
    from . import ops_maker_roads as OR
    t = MT.current(scene) or MT.set_up_test(scene)
    OR.set_country(scene, "NL")
    x, y = _rel(t, (M_AT,))[0]
    iid, _did = OR.place_interchange(scene, form, (x, y), 0.0, speed)
    if lane:
        iv = OR.interchange(scene, iid)
        p = min((p for p in iv.ports() if not p.motorway), key=lambda p: -p.at[1], default=None)
        if p is not None:
            OR.draw(scene, "road", [p.at, (p.at[0] + 6.0 * p.out[0] + 30.0, p.at[1] + 60.0 * p.out[1])], iid)
    return interchanges(scene)


# task 0629f: two motorways that cross beside the test crane, and one of the shapes "What fits here" names put on them
CROSS_AT, CROSS = (0.0, -420.0), 78.0


def set_up_crossing(scene, form: str = "half_across", big: bool = False, step: float = 0.0) -> tuple:
    """The tour's / PC check's crossing on the test terrain made larger: a motorway, and over it a country road (``big``: a second
    motorway) at 78 degrees, drawn with the page's own functions; then what fits there, and ``form`` put on the two. Returns
    (the interchange, the rows of "What fits here")."""
    from . import ops_maker_interchange as OI, ops_maker_roads as OR
    MT.current(scene) or MT.set_up_test(scene)
    OR.set_country(scene, "NL")
    x, y = _rel(MT.current(scene), (CROSS_AT,))[0]
    c, s = math.cos(math.radians(CROSS)), math.sin(math.radians(CROSS))
    half = 1100.0 if big else 860.0
    MT.make_room(scene, (x - half, y - (half if big else 520.0), x + half, y + (half if big else 520.0)),
                 step=step or (2.0 if big else 1.0))
    long = half - 12.0
    OR.draw(scene, "motorway", [(x - long, y), (x + long, y)])
    long = long if big else 500.0
    OR.draw(scene, "motorway" if big else "road", [(x - long * c, y - long * s), (x + long * c, y + long * s)])
    rows = OI.look(scene, (x, y))
    d = next((d for d in rows if d["form"] == form and d["why"] is None), None)
    if d is None:
        raise RuntimeError(f"{I.SHAPES[form]} is not among what fits: {[(d['form'], d['why']) for d in rows]}")
    iid, _did = OR.place_interchange(scene, form, OI.FITS["at"], OI.FITS["turn"], 80)
    return OR.interchange(scene, iid), rows


def interchange_view(scene, wide: float = 130.0) -> np.ndarray:
    """The points a camera frames to show the middle of the interchange (tour, PC check)."""
    iv = interchanges(scene)[0]
    lay = iv.layout()
    P = [lay.world(u, v) for u in (-wide, wide) for v in (-0.8 * wide, 0.8 * wide)]
    return np.array([(float(p[0]), float(p[1]), float(iv.plane(p[0], p[1])) + h) for p in P for h in (0.0, 8.0)])


def check_interchange(scene) -> str:
    """The tour stop's number: what stands there, in words; raises in words when something is wrong."""
    t = MT.current(scene)
    ivs = interchanges(scene)
    if len(ivs) != 1:
        raise RuntimeError(f"there are {len(ivs)} interchanges instead of 1")
    iv = ivs[0]
    ob = _ribbon_map(collection(scene)).get(iv.id)
    if ob is None or _empty(ob):
        raise RuntimeError(f"{iv.id} is not drawn")
    on = [r for r in roads(scene) if iv.id in r.joins]
    miss, up = ground_missing(scene, most=1500), ground_through(scene, 1500)
    if miss:
        raise RuntimeError(f"{miss} of 1,500 places under the roads have neither ground nor road")
    if up >= (0.0 if t.step <= 1.0 else 15.0):                     # (a point every 2 m: its faces cut the edges' corners)
        raise RuntimeError(f"the ground comes {up:.1f} mm above a road")
    words = I.problems(t, iv)
    from ..core.words import plural
    return (f"{I.SHAPES[iv.form]}: {len(iv.ports())} ends, {plural(len(on), 'road')} drawn on; {len(ob.data.polygons):,} faces; "
            f"{plural(len(words), 'problem line')}")


def ground_through(scene, per_road: int = 4000, seed: int = 7) -> float:
    """How far (mm) the ground as drawn – the tiles after their holes – comes above a ribbon anywhere under it: rays
    straight down at ``per_road`` random points on each ribbon (inside its edge by 5 cm, and 1.5 cells in from a
    free end, where a ground face across the end stays), the ground's first hit against the ribbon's. Below 0:
    never seen through."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    t = MT.current(scene)
    if t is None:
        return 0.0
    dg = bpy.context.evaluated_depsgraph_get()
    tiles = MT._tile_map(MT.collection(scene))
    step = t.step * T.TILE
    trees: dict = {}
    rng = np.random.default_rng(seed)
    have = _ribbon_map(collection(scene))
    worst = -1e9

    def fall(rt, ro, X, Y):
        """Rays straight down at the points: the ground's first hit against the ribbon's."""
        nonlocal worst
        for x, y in zip(X, Y):
            tid = (int(math.floor(x / step)), int(math.floor(y / step)))
            tob = tiles.get(tid)
            if tob is None:
                continue
            if tid not in trees:
                trees[tid] = (BVHTree.FromObject(tob, dg), Vector(tob.location))
            tt, to = trees[tid]
            top = Vector((x, y, 1e4))
            down = Vector((0.0, 0.0, -1.0))
            hr = rt.ray_cast(top - ro, down)
            hg = tt.ray_cast(top - to, down)
            if hr[0] is None or hg[0] is None:
                continue
            worst = max(worst, (hg[0].z + to.z) - (hr[0].z + ro.z))

    for r in R.roads(t):
        ob = have.get(r.id)
        if ob is None or _empty(ob):
            continue
        rt = BVHTree.FromObject(ob, dg)
        ro = Vector(ob.location)
        L = r.line().length
        # a free end: a ground face across the ribbon's end stays (else a hole) – start a cell's diagonal in
        free = t.step * 1.5
        s0 = 0.0 if len(r.ends[0]) else free
        s1 = L - (0.0 if len(r.ends[1]) else free)
        s = rng.uniform(s0, s1, per_road)
        o = rng.uniform(-(r.edge - 0.05), r.edge - 0.05, per_road)
        xy, tg, _k = r.line().at(s)
        X, Y = xy[:, 0] - tg[:, 1] * o, xy[:, 1] + tg[:, 0] * o
        fall(rt, ro, X, Y)
    for j in J.junctions(t):                             # task 0629d: all over a junction's ribbon
        ob, g = have.get(j.id), j._try()
        if ob is None or g is None or _empty(ob):
            continue
        X = g.C[0] + rng.uniform(-g.core, g.core, per_road)
        Y = g.C[1] + rng.uniform(-g.core, g.core, per_road)
        on = g.cover(X, Y, 0.05)
        fall(BVHTree.FromObject(ob, dg), Vector(ob.location), X[on], Y[on])
    for iv in I.interchanges(t):                         # task 0629e: beside its bridges and guard rails too
        ob = have.get(iv.id)
        if ob is None or _empty(ob):
            continue
        rt, ro = BVHTree.FromObject(ob, dg), Vector(ob.location)
        lay = iv.layout()
        for s in lay.strips:
            n = max(20, int(per_road * (s.span[1] - s.span[0]) / 6000.0))
            q = rng.uniform(s.span[0] + 0.05, s.span[1] - (free_end(iv, s) * t.step * 1.5 + 0.05), n)
            q = np.maximum(q, s.span[0] + free_end(iv, s) * t.step * 1.5)
            w = rng.uniform(-1.0, 1.0, n)
            o = np.where(w >= 0, w * (s.of("left", q) - 0.05), w * (s.of("right", q) - 0.05))
            P = s.place(q, o)
            on = iv.cover(P[:, 0], P[:, 1], 0.05)
            fall(rt, ro, P[on, 0], P[on, 1])
    return round(worst * 1000.0, 1) if worst > -1e9 else -1e9


def free_end(iv, s) -> float:
    """1 for a strip that ends at one of the interchange's own ends (a ground face across it stays when no road goes on)."""
    return 1.0 if s.kind != "slip" else 0.0


def ground_missing(scene, inset: float = 0.02, most: int = 0) -> int:
    """How many rays find no ribbon over a hidden ground face (a hole in the ground): straight down at every hidden
    face's middle and ``inset`` m in from each of its corners, against every ribbon. 0 = nothing missing. ``most``: that
    many faces picked evenly out of all hidden ones (a big ground)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    rib = [(BVHTree.FromObject(ob, dg), Vector(ob.location)) for ob in ribbons(scene) if not _empty(ob)]
    down = Vector((0.0, 0.0, -1.0))
    miss = 0
    every = max(1, hidden_count(scene) // most) if most else 1
    seen = 0
    for tob in MT.tiles(scene):
        me = tob.data
        a = me.attributes.get(HIDE) if me is not None else None
        if a is None or a.domain != "FACE" or not len(me.polygons):
            continue
        v = np.zeros(len(me.polygons), bool)
        a.data.foreach_get("value", v)
        to = Vector(tob.location)
        hid = np.nonzero(v)[0]
        first, seen = (-seen) % every, seen + len(hid)
        for fi in hid[first::every]:
            poly = me.polygons[int(fi)]
            c = poly.center
            pts = [c] + [c + (me.vertices[vi].co - c) * (1.0 - inset / max((me.vertices[vi].co - c).length, 1e-9))
                         for vi in poly.vertices]
            for p in pts:
                top = Vector((p.x + to.x, p.y + to.y, 1e4))
                if not any(tr.ray_cast(top - ro, down)[0] is not None for tr, ro in rib):
                    miss += 1
    return miss


def check_test(scene) -> tuple:
    """Plain numbers of the test roads (the same build gives the same numbers): ribbons, their faces, the ground
    faces hidden, the roads' lengths (dm)."""
    rds = roads(scene)
    obs = ribbons(scene)
    faces = sum(len(ob.data.polygons) for ob in obs)
    return (len(obs), faces, hidden_count(scene)) + tuple(int(round(r.line().length * 10)) for r in rds)


def check_text(scene) -> str:
    got = check_test(scene)
    if not got or not got[0]:
        raise RuntimeError("there are no road ribbons on the ground")
    from ..core.words import plural
    probs = sum(len(R.problems(MT.current(scene), r)) for r in roads(scene))
    lengths = ", ".join(f"{v / 10:g} m" for v in got[3:])
    hid = f"{got[2]:,} ground face{'' if got[2] == 1 else 's'}"
    return (f"{plural(got[0], 'ribbon')} ({got[1]:,} faces), {hid} hidden under them; "
            f"roads {lengths}; {plural(probs, 'problem line')}")
