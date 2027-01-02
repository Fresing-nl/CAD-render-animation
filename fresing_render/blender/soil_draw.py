"""The live ground drawn (task 0861b): the heights of ``core/soil.py`` as a pool of tile objects.

**Why it is made like this.** A mesh written anew makes Blender look at every object of the scene again (80–100 ms beside
11,500 parts, study 0795). A small picture does not: every tile object shares ONE mesh (41 x 41 points) and ONE node tree,
and has a float picture of its own (``.FR live ground 12``): height, two slopes, and what is there. The tree reads its own
object's size, so a change of ``scale.z`` by a 4-millionth makes Blender work out that one object again and nothing else –
2–3 ms for 20 tiles beside 11,500 parts. Write the pictures and nudge **before** the frame is worked out.

- ``Pool(scene)``: the objects of a scene, in its collection "FR live ground"; ``put`` = a tile's numbers into its object.
- Over a terrain a tile also has a picture of the terrain's own look there (``Look``), so what is not dug looks as before;
  the terrain gets a hole by a modifier that reads a picture too (its mesh is never changed).
- ``Bed``: the flat ground where there is no terrain, with its own hole; ``floor_holes`` = floors under it make room.
- The pictures are never saved: ``blank`` before a save, ``settle`` when nothing moves (Blender would ask at the end to
  save "modified images").
"""

from __future__ import annotations

import math

import bpy
import numpy as np

from ..core import soil as C
from ..core import soil_look as CL
from ..core import terrain as T
from ..core.wet_sand import ATTR as SHORE
from . import ground_looks as GL
from . import live_made
from .soil_look import material

COLL = "FR live ground"
FLOOR = "FR live ground floor"      # the bed's modifier: the ocean floor's look
TAG = "fr_soil"                    # on the collection: its scene's name; on its objects: what each one is
TILE_NAME = ".FR live ground"      # (a name with a dot stays out of Blender's lists)
N = C.TILE + 1                     # points along a tile's side: the last one is the next tile's first
RIM = 0.04                         # m: the edge that hangs down, so no light comes through where fine meets coarse
MOD = "FR live ground"
HOLE = "FR live ground hole"
CUT = "FR live ground cut"
NUDGE = 2.4e-7
VERSION = 6                        # of the trees in a project: raise it with every change of one (0842c saved 4, the slot's walls came with 5)
RIPPLES = 0.25                     # m the cut stands over a seabed: its ripples are up to 0.15 m high
BANDS = 3                          # a tile's picture: its heights, over them its marks (task 0861c), over those its slots' walls (0920)
ROWS = BANDS * N
WALL = 0.55                        # ``fr_soil`` on a slot's wall: cut, firm
BLOCKS = 7                         # of a look picture: fr_tz0, fr_tz1, fr_tt, fr_tv, wet, the faces' materials, fr_sw


# ---------------------------------------------------------------------------------------------------- the node trees

def _group(name: str, sockets, build):
    g = next((g for g in bpy.data.node_groups if g.get(TAG) == f"{name} {VERSION}" and g.library is None), None)
    if g is None:
        g = live_made.made("node_groups", bpy.data.node_groups.new(name, "GeometryNodeTree"))
        g[TAG] = f"{name} {VERSION}"
        g.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        for label, kind in sockets:
            g.interface.new_socket(label, in_out="INPUT", socket_type="NodeSocket" + kind)
        g.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        build(GL.Nodes(g))
    return g


def _ids(g) -> dict:
    return {i.name: i.identifier for i in g.interface.items_tree if i.item_type == "SOCKET" and i.in_out == "INPUT"}


def give(mod, g, values: dict) -> None:
    """The modifier's tree and inputs – only what differs is written (a write works the object out again)."""
    if mod.node_group != g:
        mod.node_group = g
    ids = _ids(g)
    for k, v in values.items():
        box = getattr(mod.properties.inputs, ids[k])
        now = box.value
        if hasattr(v, "bl_rna") or v is None:
            same = now == v
        elif isinstance(v, (tuple, list)):
            same = all(abs(a - b) < 1e-7 for a, b in zip(now, v))
        else:
            same = now == v
        if not same:
            box.value = v


def _named(b, name: str, kind: str = "FLOAT"):
    n = b.new("GeometryNodeInputNamedAttribute", 600)
    n.data_type = kind
    n.inputs["Name"].default_value = name
    return n.outputs["Attribute"]


def _own_size(b, ob=None):
    """0, worked out from the object's own size: what makes a nudge count."""
    info = b.new("GeometryNodeObjectInfo", 600)
    if ob is None:
        ob = b.new("GeometryNodeSelfObject", 600).outputs[0]
    b.links.new(ob, info.inputs["Object"])
    xyz = b.new("ShaderNodeSeparateXYZ", 600)
    b.links.new(info.outputs["Scale"], xyz.inputs[0])
    return b.math("MULTIPLY", xyz.outputs[2], 0.0)


def _picture(b, image, vector, how: str = "Closest"):
    t = b.new("GeometryNodeImageTexture", 600)
    t.interpolation = how
    t.extension = "EXTEND"
    b.links.new(image, t.inputs["Image"])
    b.put(t.inputs["Vector"], vector)
    return t


def _xyz(b, x, y, z):
    c = b.new("ShaderNodeCombineXYZ")
    for i, v in enumerate((x, y, z)):
        b.put(c.inputs[i], v)
    return c.outputs[0]


def _tile_nodes(look: bool, floor: bool = False):
    def build(b):
        gi = b.new("NodeGroupInput", -900)
        uv = _named(b, "fr_uv", "FLOAT_VECTOR")

        def band(k: int):
            return _picture(b, gi.outputs["Picture"], b.vec("MULTIPLY_ADD", uv, (1.0, 1.0 / BANDS, 1.0), (0.0, k / BANDS, 0.0)))
        t = band(0)
        rgb = b.new("FunctionNodeSeparateColor")
        b.links.new(t.outputs["Color"], rgb.inputs[0])
        what = t.outputs["Alpha"]
        gone = b.new("GeometryNodeDeleteGeometry")
        b.links.new(gi.outputs["Geometry"], gone.inputs["Geometry"])
        b.put(gone.inputs["Selection"], b.math("LESS_THAN", what, 0.5))
        z = b.math("ADD", rgb.outputs[0], _own_size(b))
        put = b.new("GeometryNodeSetPosition")
        b.links.new(gone.outputs[0], put.inputs["Geometry"])
        b.put(put.inputs["Offset"], _xyz(b, 0.0, 0.0, z))
        way = b.new("GeometryNodeSetMeshNormal")
        way.mode, way.domain = "FREE", "POINT"
        b.links.new(put.outputs[0], way.inputs["Mesh"])
        b.put(way.inputs["Custom Normal"], b.vec("NORMALIZE", _xyz(b, rgb.outputs[1], rgb.outputs[2], 1.0)))
        geo = way.outputs[0]
        # task 0920: a tile with a slot goes a longer way – its points on the wall, sharp edges, no step where a wall turns
        slots = band(2)
        wall = b.new("FunctionNodeSeparateColor")
        b.links.new(slots.outputs["Color"], wall.inputs[0])
        most = b.new("GeometryNodeAttributeStatistic")
        b.links.new(gi.outputs["Geometry"], most.inputs["Geometry"])
        b.put(most.inputs["Attribute"], slots.outputs["Alpha"])
        has = b.math("GREATER_THAN", most.outputs["Max"], 0.5)

        def either(plain, slotted):
            n = b.new("GeometryNodeSwitch")
            n.input_type = "GEOMETRY"
            b.put(n.inputs["Switch"], has)
            b.links.new(plain, n.inputs["False"])
            b.links.new(slotted, n.inputs["True"])
            return n.outputs[0]

        def on_face(value):
            n = b.new("GeometryNodeFieldOnDomain")
            n.data_type, n.domain = "FLOAT" if value is not None else "FLOAT_VECTOR", "FACE"
            if value is not None:
                b.put(n.inputs[0], value)
            else:
                true = b.new("GeometryNodeInputNormal")
                b.links.new(true.outputs["True Normal"], n.inputs[0])
            return n.outputs[0]
        inside = b.new("GeometryNodeStoreNamedAttribute")              # (kept on the points: a face asked itself would look at its middle)
        inside.data_type, inside.domain = "FLOAT", "POINT"
        inside.inputs["Name"].default_value = "fr_in"
        b.links.new(put.outputs[0], inside.inputs["Geometry"])
        b.put(inside.inputs["Value"], b.math("MAXIMUM", wall.outputs[2], 0.0))
        part = on_face(_named(b, "fr_in"))                             # how much of a face lies in the slot: a wall is some of each
        steep = b.math("MULTIPLY", b.math("GREATER_THAN", part, 0.01), b.math("LESS_THAN", part, 0.99))
        aside = b.new("GeometryNodeSetPosition")
        b.links.new(inside.outputs[0], aside.inputs["Geometry"])
        b.put(aside.inputs["Offset"], _xyz(b, wall.outputs[0], wall.outputs[1], 0.0))
        split = b.new("GeometryNodeTriangulate")
        b.links.new(aside.outputs[0], split.inputs[0])
        b.put(split.inputs["Selection"], steep)
        split.inputs["Quad Method"].default_value = "Shortest Diagonal"
        flat = b.new("GeometryNodeSetMeshNormal")
        flat.mode, flat.domain = "FREE", "CORNER"
        b.links.new(split.outputs[0], flat.inputs["Mesh"])
        which = b.new("GeometryNodeSwitch")
        which.input_type = "VECTOR"
        b.put(which.inputs["Switch"], steep)
        b.links.new(b.vec("NORMALIZE", _xyz(b, rgb.outputs[1], rgb.outputs[2], 1.0)), which.inputs["False"])
        b.links.new(on_face(None), which.inputs["True"])
        b.links.new(which.outputs[0], flat.inputs["Custom Normal"])

        def store(name, value, kind="FLOAT"):
            nonlocal geo
            s = b.new("GeometryNodeStoreNamedAttribute")
            s.data_type, s.domain = kind, "POINT"
            s.inputs["Name"].default_value = name
            b.links.new(geo, s.inputs["Geometry"])
            b.put(s.inputs["Value"], value)
            geo = s.outputs[0]
        dug = b.math("MULTIPLY_ADD", what, 0.5, -0.5, clamp=True)                   # 0 as it was, 0.5 … 1 dug (loose)
        store("fr_soil", dug)
        cut = flat.outputs[0]
        for name, value in (("fr_soil", b.mix("FLOAT", steep, dug, WALL)), ("fr_slot", steep)):
            s = b.new("GeometryNodeStoreNamedAttribute")
            s.data_type, s.domain = "FLOAT", "CORNER"                  # (a wall's own colour goes up to its edge and stops there)
            s.inputs["Name"].default_value = name
            b.links.new(cut, s.inputs["Geometry"])
            b.put(s.inputs["Value"], value)
            cut = s.outputs[0]
        geo = either(geo, cut)
        # Positive for a standing wall, negative for backfill. Both keep the wet strip.
        store("fr_trench", b.math("ABSOLUTE", wall.outputs[2]))
        # task 0861c: the print there (along, across, how clear; which) and how much of the soil came up from below the water
        m = band(1)
        sep = b.new("FunctionNodeSeparateColor")
        b.links.new(m.outputs["Color"], sep.inputs[0])
        which = b.math("FLOOR", b.math("MULTIPLY", sep.outputs[2], 0.5))
        store("fr_mark", _xyz(b, sep.outputs[0], sep.outputs[1], b.math("MULTIPLY_ADD", which, -2.0, sep.outputs[2])), "FLOAT_VECTOR")
        store("fr_tread", which)
        store("fr_damp", m.outputs["Alpha"])
        if look:
            pic = gi.outputs["Look"]
            info = b.new("GeometryNodeImageInfo")
            b.links.new(pic, info.inputs["Image"])
            wide = info.outputs["Width"]                               # K + 1 points along a side, as many per block
            k = b.math("SUBTRACT", wide, 1.0)
            at = b.new("ShaderNodeSeparateXYZ", -700)
            b.links.new(_named(b, "fr_at", "FLOAT_VECTOR"), at.inputs[0])

            def spot(x, y, block):
                return _xyz(b, b.math("DIVIDE", b.math("ADD", x, 0.5), wide),
                            b.math("DIVIDE", b.math("ADD", b.math("DIVIDE", b.math("ADD", y, 0.5), wide), float(block)),
                                   float(BLOCKS)), 0.0)
            x, y = b.math("MULTIPLY", at.outputs[0], k), b.math("MULTIPLY", at.outputs[1], k)
            for n, name in (*enumerate((*GL.LEVELS, GL.TINT, GL.VARY)), (6, SHORE)):
                p = _picture(b, pic, spot(x, y, n), "Linear")
                rest = b.new("FunctionNodeSeparateColor")
                b.links.new(p.outputs["Color"], rest.inputs[0])
                whole = b.new("FunctionNodeCombineColor")
                for i in range(3):
                    b.links.new(rest.outputs[i], whole.inputs[i])
                b.links.new(p.outputs["Alpha"], whole.inputs[3])
                store(name, whole.outputs[0], "FLOAT_COLOR")
            store(GL.WET, _picture(b, pic, spot(x, y, 4), "Linear").outputs["Alpha"])
            p = _picture(b, pic, spot(b.math("FLOOR", x), b.math("FLOOR", y), 5))
            slot = b.new("GeometryNodeSetMaterialIndex")
            b.links.new(geo, slot.inputs["Geometry"])
            index = b.new("GeometryNodeSwitch")                        # (worked out per face: any corner dug = soil)
            index.input_type = "FLOAT"
            b.put(index.inputs["Switch"], b.math("GREATER_THAN", _named(b, "fr_soil"), 0.01))
            b.links.new(p.outputs["Alpha"], index.inputs["False"])
            index.inputs["True"].default_value = 0.0
            whole = b.new("FunctionNodeFloatToInt")
            b.links.new(index.outputs[0], whole.inputs[0])
            b.links.new(whole.outputs[0], slot.inputs["Material Index"])
            geo = slot.outputs[0]
        else:
            slot = b.new("GeometryNodeSetMaterialIndex")
            b.links.new(geo, slot.inputs["Geometry"])
            b.put(slot.inputs["Selection"], b.math("GREATER_THAN", _named(b, "fr_soil"), 0.01))
            slot.inputs["Material Index"].default_value = 1
            geo = slot.outputs[0]
            if floor:                                                  # what is not dug has the ocean floor's patches and ripples
                from . import ocean_floor
                n = b.new("GeometryNodeGroup")
                n.node_tree = ocean_floor._live_tile_group()
                b.links.new(geo, n.inputs["Geometry"])
                for name in ("Shift", "Wide", *ocean_floor._PLACE_INS):
                    b.links.new(gi.outputs[name], n.inputs[name])
                geo = n.outputs[0]
        b.links.new(geo, b.new("NodeGroupOutput").inputs[0])
    return build


def _hole_nodes(b) -> None:
    gi = b.new("NodeGroupInput", -900)
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    uv = b.vec("DIVIDE", b.vec("SUBTRACT", pos, gi.outputs["Origin"]), gi.outputs["Size"])
    p = _picture(b, gi.outputs["Picture"], uv)                         # (asked per face: at its middle)
    p.extension = "CLIP"
    r = b.new("FunctionNodeSeparateColor")
    b.links.new(p.outputs["Color"], r.inputs[0])
    gone = b.new("GeometryNodeDeleteGeometry")
    gone.domain = "FACE"
    b.links.new(gi.outputs["Geometry"], gone.inputs["Geometry"])
    b.put(gone.inputs["Selection"], b.math("GREATER_THAN", b.math("ADD", r.outputs[0], _own_size(b, gi.outputs["Nudge"])), 0.5))
    b.links.new(gone.outputs[0], b.new("NodeGroupOutput").inputs[0])


def _cut_nodes(b, floor=None, gi=None) -> None:
    """A floor of any shape loses what lies in the box (one evaluation, when the box changes)."""
    gi = gi or b.new("NodeGroupInput", -900)
    cube = b.new("GeometryNodeMeshCube")
    cube.inputs["Size"].default_value = (1.0, 1.0, 1.0)
    put = b.new("GeometryNodeTransform")
    b.links.new(cube.outputs[0], put.inputs["Geometry"])
    b.links.new(gi.outputs["Middle"], put.inputs["Translation"])
    turn = b.new("FunctionNodeEulerToRotation")
    b.links.new(gi.outputs["Turn"], turn.inputs[0])
    b.links.new(turn.outputs[0], put.inputs["Rotation"])
    b.links.new(gi.outputs["Size"], put.inputs["Scale"])
    cut = b.new("GeometryNodeMeshBoolean")
    cut.operation, cut.solver = "DIFFERENCE", "FLOAT"
    b.links.new(floor or gi.outputs["Geometry"], cut.inputs[0])
    mark = b.new("GeometryNodeStoreNamedAttribute")
    mark.data_type, mark.domain = "BOOLEAN", "FACE"
    mark.inputs["Name"].default_value, mark.inputs["Value"].default_value = "fr_box", True
    b.links.new(put.outputs[0], mark.inputs["Geometry"])
    b.links.new(mark.outputs[0], cut.inputs[1])
    # an open sheet (a floor) has no inside: the box's own faces come along, on one side of it or the other – they go
    gone = b.new("GeometryNodeDeleteGeometry")
    gone.domain = "FACE"
    b.links.new(cut.outputs[0], gone.inputs["Geometry"])
    b.links.new(_named(b, "fr_box", "BOOLEAN"), gone.inputs["Selection"])
    b.links.new(gone.outputs[0], b.new("NodeGroupOutput").inputs[0])


def _trim_nodes(b) -> None:
    """The detailed ocean floor, a million small faces: those whose middle lies in the box go. It is flat there (a clear way),
    so what is left of a face at the edge lies just under the bed."""
    gi = b.new("NodeGroupInput", -900)
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    d = b.new("ShaderNodeSeparateXYZ")
    b.links.new(b.vec("ABSOLUTE", b.vec("DIVIDE", b.vec("SUBTRACT", pos, gi.outputs["Middle"]), gi.outputs["Size"])), d.inputs[0])
    inside = b.math("MULTIPLY", b.math("LESS_THAN", d.outputs[0], 0.5), b.math("LESS_THAN", d.outputs[1], 0.5))
    # faces and laid out things apart: "by face" also asks the faces of every stone, where they lie in the stone itself – with
    # the bed over the floor's origin (nearly always) all its pebbles, shells and stones were gone, also far from the bed
    parts, join = b.new("GeometryNodeSeparateComponents"), b.new("GeometryNodeJoinGeometry")
    b.links.new(gi.outputs["Geometry"], parts.inputs[0])
    for kind, domain in (("Mesh", "FACE"), ("Instances", "INSTANCE")):
        gone = b.new("GeometryNodeDeleteGeometry")
        gone.domain = domain
        b.links.new(parts.outputs[kind], gone.inputs["Geometry"])
        b.put(gone.inputs["Selection"], inside)
        b.links.new(gone.outputs[0], join.inputs[0])
    b.links.new(join.outputs[0], b.new("NodeGroupOutput").inputs[0])


def _level_nodes(b) -> None:
    """A rippled seabed runs flat towards the box (its last 2.5 m) before it is cut there: no ledge round the bed."""
    gi = b.new("NodeGroupInput", -900)
    pos = b.new("GeometryNodeInputPosition").outputs[0]
    d = b.new("ShaderNodeSeparateXYZ")
    half = b.vec("SCALE", gi.outputs["Size"], scale=0.5)
    b.links.new(b.vec("SUBTRACT", b.vec("ABSOLUTE", b.vec("SUBTRACT", pos, gi.outputs["Middle"])), half), d.inputs[0])
    away = b.new("ShaderNodeMapRange")
    away.interpolation_type = "SMOOTHSTEP"
    away.inputs["From Max"].default_value = 2.5
    b.links.new(b.math("MAXIMUM", d.outputs[0], d.outputs[1]), away.inputs["Value"])
    p, m, h = b.new("ShaderNodeSeparateXYZ"), b.new("ShaderNodeSeparateXYZ"), b.new("ShaderNodeSeparateXYZ")
    b.links.new(pos, p.inputs[0])
    b.links.new(gi.outputs["Middle"], m.inputs[0])
    b.links.new(half, h.inputs[0])
    level = b.math("SUBTRACT", b.math("ADD", m.outputs[2], h.outputs[2]), RIPPLES)
    z = b.math("ADD", level, b.math("MULTIPLY", b.math("SUBTRACT", p.outputs[2], level), away.outputs[0]))
    put = b.new("GeometryNodeSetPosition")
    b.links.new(gi.outputs["Geometry"], put.inputs["Geometry"])
    b.links.new(_xyz(b, p.outputs[0], p.outputs[1], z), put.inputs["Position"])
    _cut_nodes(b, put.outputs[0], gi)


def tile_group(look: bool, floor: bool = False):
    if floor:
        from . import ocean_floor
        return _group("FR live ground on the ocean floor", (("Picture", "Image"), ("Shift", "Vector"), ("Wide", "Float"),
                                                            *((n, "Float") for n in ocean_floor._PLACE_INS)),
                      _tile_nodes(False, True))
    if look:
        return _group("FR live ground on a terrain", (("Picture", "Image"), ("Look", "Image")), _tile_nodes(True))
    return _group("FR live ground tile", (("Picture", "Image"),), _tile_nodes(False))


def hole_group():
    return _group(HOLE, (("Picture", "Image"), ("Origin", "Vector"), ("Size", "Vector"), ("Nudge", "Object")), _hole_nodes)


def cut_group(fine: bool = False, seabed: bool = False):
    where = (("Middle", "Vector"), ("Size", "Vector"), ("Turn", "Vector"))
    if seabed and not fine:
        return _group(CUT + " (seabed)", where, _level_nodes)
    return _group(CUT + " (fine)", where, _trim_nodes) if fine else _group(CUT, where, _cut_nodes)


# ---------------------------------------------------------------------------------------------------- pictures

def picture(name: str, w: int, h: int):
    im = live_made.made("images", bpy.data.images.new(name, w, h, alpha=True, float_buffer=True))
    im.colorspace_settings.name = "Non-Color"
    im.alpha_mode = "CHANNEL_PACKED"
    im[TAG] = True
    wipe(im)
    return im


def wipe(im) -> None:
    """Empty, clean (Blender has nothing to save of it) and small in the file."""
    if len(im.packed_files):
        im.unpack(method="REMOVE")
    if im.source != "GENERATED":
        im.source = "GENERATED"
    im.generated_color = (0.0, 0.0, 0.0, 0.0)
    im.use_generated_float = True
    w, h = im.generated_width, im.generated_height
    im.generated_width = w                                             # (made anew: whatever was in it is gone)
    im.generated_height = h


def own(im):
    """The picture, when only one object shows it: a full copy of a scene copies the objects, not their pictures, and two
    grounds would be drawn into one. None = it needs one of its own."""
    return im if im is not None and im.users <= 1 else None


def fit(im, w: int, h: int) -> None:
    if tuple(im.size) != (w, h):
        wipe(im)
        im.generated_width, im.generated_height = w, h


# ---------------------------------------------------------------------------------------------------- the pool

def _remove(obs) -> None:
    obs = [ob for ob in obs if ob is not None]
    datas = {ob.data for ob in obs if ob.data is not None}
    pics = set()
    for ob in obs:
        for m in ob.modifiers:
            if m.type == "NODES" and m.node_group is not None:
                for name, ident in _ids(m.node_group).items():
                    if name in ("Picture", "Look"):
                        v = getattr(m.properties.inputs, ident).value
                        if v is not None and v.get(TAG):
                            pics.add(v)
    if obs:
        bpy.data.batch_remove(obs)
    gone = [d for d in datas if d.users == 0] + [p for p in pics if p.users == 0]
    if gone:
        bpy.data.batch_remove(gone)


def home(scene, new: bool = True):
    """The scene's own collection. A copied scene shows its original's: it gets one of its own."""
    other = None
    for c in scene.collection.children:
        tag = c.get(TAG)
        if not isinstance(tag, str) or c.library is not None:
            continue
        if tag == scene.name:
            return c
        owner = bpy.data.scenes.get(tag)
        if owner is None or owner == scene or c.name not in owner.collection.children:
            c[TAG] = scene.name                                        # (the scene was renamed, its original deleted)
            return c
        other = c
    if not new:
        return None
    if other is not None:
        scene.collection.children.unlink(other)
    c = live_made.made("collections", bpy.data.collections.new(COLL))
    c[TAG] = scene.name
    c.color_tag = "COLOR_06"
    scene.collection.children.link(c)
    return c


def collections() -> list:
    return [c for c in bpy.data.collections if isinstance(c.get(TAG), str) and c.library is None]


def _faces() -> np.ndarray:
    j, i = np.mgrid[:N - 1, :N - 1]
    a = (j * N + i).ravel()
    top = np.stack([a, a + 1, a + N + 1, a + N], 1)
    edge = _edge()
    k = np.arange(len(edge))
    rim = np.stack([edge[k], N * N + k, N * N + (k + 1) % len(edge), edge[(k + 1) % len(edge)]], 1)
    return np.concatenate([top, rim]).astype(np.int32)


def _edge() -> np.ndarray:
    r = np.arange(N - 1)
    return np.concatenate([r, r * N + N - 1, (N - 1) * N + (N - 1) - r, ((N - 1) - r) * N])


def _tile_mesh(me, cell: float) -> None:
    y, x = np.mgrid[:N, :N]
    at = np.stack([x, y], -1).reshape(-1, 2)
    at = np.concatenate([at, at[_edge()]]).astype(np.float64)
    n = len(at)
    co = np.zeros((n, 3))
    co[:, :2] = at * cell
    co[N * N:, 2] = -max(RIM, 0.6 * cell)
    f = _faces()
    me.clear_geometry()
    me.vertices.add(n)
    me.attributes["position"].data.foreach_set("vector", co.astype(np.float32).ravel())
    me.loops.add(f.size)
    me.attributes[".corner_vert"].data.foreach_set("value", f.ravel())
    me.polygons.add(len(f))
    me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    for name, v in (("fr_uv", (at + 0.5) / N), ("fr_at", at / (N - 1))):
        a = me.attributes.new(name, "FLOAT_VECTOR", "POINT")
        a.data.foreach_set("vector", np.c_[v, np.zeros(n)].astype(np.float32).ravel())
    me[TAG] = float(cell)


def _floor_of(seabed) -> dict:
    """The numbers of the detailed ocean floor's look ({}: the seabed is a plain one, or there is none)."""
    from . import ocean_floor
    got = ocean_floor.values_of(seabed)
    return {n: got[n] for n in ocean_floor._PLACE_INS} if got else {}


def at_rest(ob):
    """Where an object stands in the world, without what it follows (a seabed that slides under a ship)."""
    M = ob.matrix_basis.copy()
    while ob.parent is not None:
        M = ob.parent.matrix_basis @ ob.matrix_parent_inverse @ M
        ob = ob.parent
    return M.translation


DRESS: list = []                   # fn(scene, objects): these got a new modifier of the live ground (task 0869b: the cut comes after)


def _dressed(scene, obs) -> None:
    for fn in DRESS if obs else ():
        fn(scene, obs)


class Pool:
    """The tile objects of a scene. ``of`` = tile -> object number; the numbers are the order they were made in."""

    def __init__(self, scene, cell: float, z0: float, kind: str, mats=(), seabed=None, sand: tuple = ()):
        self.seabed = seabed                       # (the seabed's object, when this is the seabed: not dug, it looks as that)
        self.floor, self.sand = _floor_of(seabed), sand                # (``soil_look.on_sand``)
        self.scene, self.cell, self.z0 = scene, float(cell), float(z0)
        self.look = bool(mats)
        self.coll = home(scene)
        self.of: dict = {}
        self.free: list = []
        self.obs: list = []
        self.pics: list = []
        self._pixels = np.empty(ROWS * N * 4, np.float32)
        self.looks: list = []
        self.mesh = None
        self.adopt()
        self._mesh(kind, mats)

    def adopt(self) -> None:
        """The objects that are there (a project just opened, an undo): in their order, all of them free."""
        rows = sorted((int(ob[TAG]), ob.name) for ob in self.coll.objects
                      if isinstance(ob.get(TAG), int) and ob.modifiers.get(MOD) is not None)
        self.obs = [bpy.data.objects[n] for _i, n in rows]
        self.of = {}
        self.free = list(range(len(self.obs)))[::-1]
        self.pics, self.looks = [], []
        for ob in self.obs:
            m = ob.modifiers[MOD]
            ids = _ids(m.node_group) if m.node_group is not None else {}
            p = getattr(m.properties.inputs, ids["Picture"]).value if "Picture" in ids else None
            q = getattr(m.properties.inputs, ids["Look"]).value if "Look" in ids else None
            self.pics.append(own(p) or picture(TILE_NAME, N, ROWS))
            fit(self.pics[-1], N, ROWS)
            self.looks.append(own(q))
        self.mesh = self.obs[0].data if self.obs else None

    def _mesh(self, kind: str, mats) -> None:
        if self.mesh is None:
            self.mesh = next((me for me in bpy.data.meshes if me.get(TAG) is not None and me.users == 0
                              and me.library is None), None)
        if self.mesh is None:
            self.mesh = live_made.made("meshes", bpy.data.meshes.new(COLL + " tile"))
        me = self.mesh
        if abs(float(me.get(TAG, 0.0)) - self.cell) > 1e-7 or len(me.vertices) != N * N + 4 * (N - 1):
            _tile_mesh(me, self.cell)
        self.materials(kind, mats)

    def materials(self, kind: str, mats) -> None:
        """Slot 0 the soil, then the terrain's (what is not dug keeps its look); on a bed slot 1 = where it is dug."""
        over = next((m for m in mats if GL.mixer(m) is not None), None) if self.look else None
        want = [material(kind, over=over, bed=self.seabed, sand=self.sand if over is not None else ()), *(mats if self.look else (material(kind, True, bed=self.seabed),))]
        me = self.mesh
        while len(me.materials) > len(want):
            me.materials.pop()
        for k, m in enumerate(want):
            if k >= len(me.materials):
                me.materials.append(m)
            elif me.materials[k] != m:
                me.materials[k] = m

    def ensure(self, n: int) -> bool:
        """At least ``n`` objects (in blocks: every new one makes Blender sort the whole scene again). True = made some."""
        if n <= len(self.obs):
            return False
        n, before = max(n, min(2 * len(self.obs), len(self.obs) + 256), 32), len(self.obs)
        g = tile_group(self.look, bool(self.floor))
        for i in range(len(self.obs), n):
            ob = live_made.made("objects", bpy.data.objects.new(f"{COLL} {i + 1}", self.mesh))
            ob[TAG] = i
            ob.hide_select = True
            m = ob.modifiers.new(MOD, "NODES")
            m.show_expanded = False
            im = picture(f"{TILE_NAME} {i + 1}", N, ROWS)
            self.obs.append(ob)
            self.pics.append(im)
            self.looks.append(picture(f"{TILE_NAME} look {i + 1}", 3, 3 * BLOCKS) if self.look else None)
            give(m, g, {"Picture": im, **({"Look": self.looks[i]} if self.look else {}), **self.floor})
            self.coll.objects.link(ob)
            self.free.insert(0, i)
        _dressed(self.scene, self.obs[-(n - before):])
        return True

    def fits(self) -> None:
        """Every object has the tree this ground wants (bed or terrain) and its pictures."""
        g = tile_group(self.look, bool(self.floor))
        for i, ob in enumerate(self.obs):
            m = ob.modifiers.get(MOD) or ob.modifiers.new(MOD, "NODES")
            if self.look and self.looks[i] is None:
                self.looks[i] = picture(f"{TILE_NAME} look {i + 1}", 3, 3 * BLOCKS)
            give(m, g, {"Picture": self.pics[i], **({"Look": self.looks[i]} if self.look else {}), **self.floor, **self._shift(ob)})

    def _shift(self, ob) -> dict:
        """Where the object stands on the ocean floor."""
        return {"Shift": tuple(ob.location - at_rest(self.seabed)), "Wide": C.TILE * self.cell} if self.floor else {}

    def on_floor(self, seabed) -> None:
        """The sea was made anew: another seabed under it, or another kind of floor."""
        self.seabed, self.floor = seabed, _floor_of(seabed)
        self.fits()

    def alive(self) -> bool:
        try:
            return self.mesh is not None and self.coll.name is not None and all(
                ob.name and ob.data == self.mesh for ob in self.obs) and all(p.name for p in self.pics)
        except (ReferenceError, AttributeError):
            return False

    def nudge(self, i: int) -> None:
        ob = self.obs[i]
        ob.scale.z = 1.0 if ob.scale.z != 1.0 else 1.0 + NUDGE

    def matches(self, tile, data) -> bool:
        """Compare every band with the image actually in this slot, even after a jump or undo.
        One scratch buffer for the pool. No copy of a previous frame to invalidate on save or reuse.
        """
        i = self.of.get(tile)
        if i is None:
            return False
        self.pics[i].pixels.foreach_get(self._pixels)
        return np.array_equal(self._pixels.view(np.uint32), data.ravel().view(np.uint32))

    def put(self, tile, data, look=None) -> bool:
        """A tile's picture (ROWS x N x 4, rows = y; ``numbers``). False: no object is free."""
        i = self.of.get(tile)
        if i is None:
            if not self.free:
                return False
            i = self.of[tile] = self.free.pop()
            s = C.TILE * self.cell
            ob = self.obs[i]
            ob.location = (tile[0] * s, tile[1] * s, self.z0)
            if self.floor:
                m = ob.modifiers[MOD]
                give(m, m.node_group, self._shift(ob))
            if look is not None:
                self.put_look(tile, look)
        self.pics[i].pixels.foreach_set(data.ravel())
        self.nudge(i)
        return True

    def put_look(self, tile, look) -> None:
        i = self.of[tile]
        im = self.looks[i]
        fit(im, look.shape[1], look.shape[0])
        im.pixels.foreach_set(look.ravel())

    def drop(self, tile) -> None:
        i = self.of.pop(tile, None)
        if i is not None:
            wipe(self.pics[i])
            self.nudge(i)
            self.free.append(i)

    def clear(self) -> None:
        for t in list(self.of):
            self.drop(t)


def numbers(field, tile, slopes=None, marks=None, shapes: dict | None = None) -> np.ndarray:
    """A tile's picture. First N rows: height less ``z0`` (loose soil a little uneven: ``core/soil_look``), normal x and y (over z),
    and what lies there (``core/soil_look.covered``: 1 as it was, up to 2 a thin layer, 2 … 3 dug, how loose). The next N:
    ``marks(tile, heights)`` = metres along and across a print, 2 x which one + how clear, how much came up from the water. ``shapes``: takes the tile's (heights drawn, loose
    soil) for the crumbs. The last N (task 0920): metres in x and y onto a slot's standing wall, 1 in the open slot or -1 where filled, 1 = this tile has a wall."""
    n = C.TILE
    i0, j0 = tile[0] * n - 1, tile[1] * n - 1
    S, L = field.read(i0 - 2, j0 - 2, N + 6, N + 6)
    S, L = field.foot(i0 - 2, j0 - 2, S)[2:-2, 2:-2], CL.beside(L, field.cell)
    U = field.read_undug(i0, j0, N + 2, N + 2)
    out = np.zeros((ROWS, N, 4), np.float32)
    out[:N, :, 3] = CL.covered((S - U)[1:-1, 1:-1], L[1:-1, 1:-1])
    if marks is not None:
        marks(tile, S[1:-1, 1:-1], out[N:2 * N])
    S = S + CL.uneven(field.soil.name, L, i0, j0, field.cell)
    if shapes is not None:
        shapes[tile] = S, L
    D = S - U
    out[:N, :, 0] = S[1:-1, 1:-1]
    k = -0.5 / field.cell
    walls = field.walls(i0 + 1, j0 + 1, N, N) if field.slots else None
    if field.slots:
        bottom, _, _, standing, _, _ = field.read_slots(i0, j0, N + 2, N + 2)
        on = standing != 0
        out[2 * N:, :, 2] = np.where(on[1:-1, 1:-1], 1.0, np.where(np.isfinite(bottom[1:-1, 1:-1]), -1.0, 0.0))      # (never -0.0: 1006h compares the bits)
    if walls is None:
        out[:N, :, 1] = (D[1:-1, 2:] - D[1:-1, :-2]) * k
        out[:N, :, 2] = (D[2:, 1:-1] - D[:-2, 1:-1]) * k
    else:
        w = out[2 * N:]
        w[..., 0], w[..., 1], w[..., 3] = *walls, 1.0
        mid = (slice(1, -1), slice(1, -1))
        for c, a, z in ((1, (mid[0], slice(None, -2)), (mid[0], slice(2, None))), (2, (slice(None, -2), mid[1]), (slice(2, None), mid[1]))):
            sa, sz = on[a] == on[mid], on[z] == on[mid]                # (a slope is not taken across a wall)
            rise = np.where(sz, D[z] - D[mid], 0) + np.where(sa, D[mid] - D[a], 0)
            out[:N, :, c] = rise * np.where(sa & sz, k, 2 * k)
    if slopes is not None:
        out[:N, :, 1:3] += slopes
    return out


# ---------------------------------------------------------------------------------------------------- over a terrain

class Look:
    """The terrain's own numbers for the soil's tiles: its slopes at every point, its look on its own points."""

    def __init__(self, scene, t, cell: float):
        self.scene, self.t, self.size = scene, t, C.TILE * cell
        self.cell = cell
        self.k = max(1, min(20, int(round(self.size / t.step))))
        self.kept: dict = {}
        self.obs = None

    def tile(self, tid):
        """A terrain tile's drawn numbers, as its mesh holds them: {name: (65, 65, n)}, None when it is not there."""
        if tid in self.kept:
            return self.kept[tid]
        from . import maker_terrain as MT
        if self.obs is None:
            self.obs = MT._tile_map(MT.collection(self.scene))
        ob = self.obs.get(tid)
        got = None
        if MT._full(ob):
            me, n = ob.data, T.TILE + 1
            got = {}
            for name, prop, wide in ((GL.LEVELS[0], "color", 4), (GL.LEVELS[1], "color", 4), (GL.TINT, "color", 4),
                                     (GL.VARY, "color", 4), (GL.WET, "value", 1), (SHORE, "color", 4)):
                a = me.attributes.get(name)
                v = np.zeros(n * n * wide, np.float32)
                if a is not None and len(a.data) == n * n:
                    a.data.foreach_get(prop, v)
                got[name] = v.reshape(n, n, wide)
            # (never ``attributes["custom_normal"].data``: asking for it makes Blender 5.2.3 move the numbers while the normals it keeps for the
            # mesh still point at the old place – black patches in renders later, whatever lies in memory there: task 0879b)
            v = np.zeros(n * n * 3, np.float32)
            me.vertex_normals.foreach_get("vector", v)
            got["custom_normal"] = v.reshape(n, n, 3)
            v = np.zeros(T.TILE * T.TILE, np.int32)
            me.polygons.foreach_get("material_index", v)
            got["face"] = v.reshape(T.TILE, T.TILE)
        self.kept[tid] = got
        return got

    def read(self, x, y, names) -> dict:
        """The terrain's numbers at world points (any shape), between its own points as Blender draws them."""
        t = self.t
        fx, fy = x / t.step, y / t.step
        tx = np.clip(np.floor(fx / T.TILE), t.tiles[0], t.tiles[2] - 1).astype(int)
        ty = np.clip(np.floor(fy / T.TILE), t.tiles[1], t.tiles[3] - 1).astype(int)
        u, v = np.clip(fx - tx * T.TILE, 0, T.TILE), np.clip(fy - ty * T.TILE, 0, T.TILE)
        i, j = np.minimum(u.astype(int), T.TILE - 1), np.minimum(v.astype(int), T.TILE - 1)
        out = {}
        for key in {(int(a), int(b)) for a, b in zip(tx.ravel(), ty.ravel())}:
            got = self.tile(key)
            if got is None:
                continue
            m = (tx == key[0]) & (ty == key[1])
            a, b = (u - i)[m][:, None], (v - j)[m][:, None]
            p, q = i[m], j[m]
            for name in names:
                A = got[name]
                if name == "face":
                    val = A[q, p]
                else:
                    val = (A[q, p] * (1 - a) + A[q, p + 1] * a) * (1 - b) + (A[q + 1, p] * (1 - a) + A[q + 1, p + 1] * a) * b
                if name not in out:
                    out[name] = np.zeros((*x.shape, *val.shape[1:]), np.float32)
                out[name][m] = val
        return out

    def slopes(self, tile) -> np.ndarray:
        """The normal's x and y over its z at a soil tile's points: the terrain's own smooth shading."""
        a = np.arange(N) * self.cell
        x, y = np.meshgrid(a + tile[0] * self.size, a + tile[1] * self.size)
        n = self.read(x, y, ("custom_normal",)).get("custom_normal")
        if n is None:
            return np.zeros((N, N, 2), np.float32)
        return (n[..., :2] / np.maximum(n[..., 2:], 0.05)).astype(np.float32)

    def picture(self, tile) -> np.ndarray:
        k = self.k
        out = np.zeros((BLOCKS * (k + 1), k + 1, 4), np.float32)
        a = np.arange(k + 1) * self.size / k
        x, y = np.meshgrid(a + tile[0] * self.size, a + tile[1] * self.size)
        got = self.read(x, y, (*GL.LEVELS, GL.TINT, GL.VARY, GL.WET, SHORE))
        for n, name in enumerate((*GL.LEVELS, GL.TINT, GL.VARY)):
            if name in got:
                out[n * (k + 1):(n + 1) * (k + 1)] = got[name]
        if GL.WET in got:
            out[4 * (k + 1):5 * (k + 1), :, 3] = got[GL.WET][..., 0]
        if SHORE in got:
            out[6 * (k + 1):] = got[SHORE]
        half = 0.5 * self.size / k
        f = self.read(x[:-1, :-1] + half, y[:-1, :-1] + half, ("face",)).get("face")
        if f is not None:
            out[5 * (k + 1):6 * (k + 1) - 1, :-1, 3] = f + 1.0           # (slot 0 is the soil)
        return out

    def forget(self) -> None:
        self.kept.clear()
        self.obs = None


class Holes:
    """The hole in the terrain where the live ground lies: a picture per terrain tile, one point a face."""

    def __init__(self, scene, t, size: float):
        self.scene, self.t, self.size = scene, t, size
        self.dark: dict = {}                       # terrain tile -> (picture, numbers)

    def nudger(self):
        c = home(self.scene)
        ob = next((o for o in c.objects if o.get(TAG) == "nudge"), None)
        if ob is None:
            ob = live_made.made("objects", bpy.data.objects.new(COLL + " hole", None))
            ob[TAG] = "nudge"
            ob.empty_display_size = 0.01
            ob.hide_select = True
            c.objects.link(ob)
        return ob

    def group(self) -> int:
        """How many soil tiles along a side cover a terrain face (2 m between points: a 1 m tile is a quarter of one)."""
        return max(1, int(round(self.t.step / self.size)))

    def faces(self, tile) -> tuple:
        """(first, last + 1) terrain face numbers along x and y that a soil tile covers."""
        s, st = self.size, self.t.step
        return (int(math.floor(tile[0] * s / st + 1e-6)), int(math.ceil((tile[0] + 1) * s / st - 1e-6)),
                int(math.floor(tile[1] * s / st + 1e-6)), int(math.ceil((tile[1] + 1) * s / st - 1e-6)))

    def reach(self, tiles) -> set:
        out = set()
        for tile in tiles:
            a, b, c, d = self.faces(tile)
            for tx in range(a // T.TILE, (b - 1) // T.TILE + 1):
                for ty in range(c // T.TILE, (d - 1) // T.TILE + 1):
                    out.add((tx, ty))
        return out

    def prepare(self, tids) -> None:
        """The modifier on these terrain tiles (one change for Blender, before the first picture)."""
        from . import maker_terrain as MT
        coll = MT.collection(self.scene)
        have = MT._tile_map(coll) if coll is not None else {}
        g = nud = None
        new = []
        for tid in tids:
            ob = have.get(tid)
            if ob is None:
                continue
            m = ob.modifiers.get(HOLE)
            if tid in self.dark and m is not None:
                continue
            g, nud = g or hole_group(), nud or self.nudger()
            if m is None:
                m = ob.modifiers.new(HOLE, "NODES")
                m.show_expanded = False
                new.append(ob)
            ids = _ids(m.node_group) if m.node_group == g else {}
            im = own(getattr(m.properties.inputs, ids["Picture"]).value) if ids else None
            if im is None:
                im = picture(f"{TILE_NAME} hole {tid[0]} {tid[1]}", T.TILE, T.TILE)
            w = T.TILE * self.t.step
            give(m, g, {"Picture": im, "Origin": (0.0, 0.0, 0.0), "Size": (w, w, 1.0), "Nudge": nud})
            if tid not in self.dark:
                self.dark[tid] = (im, np.zeros((T.TILE, T.TILE, 4), np.float32))
            else:
                self.dark[tid] = (im, self.dark[tid][1])
        _dressed(self.scene, new)

    def show(self, tiles, again: bool = False) -> None:
        """The faces under ``tiles`` are gone, all others are there. ``again``: written whatever was there."""
        want = {}
        for tile in tiles:
            a, b, c, d = self.faces(tile)
            for tid in self.reach([tile]):
                m = want.setdefault(tid, np.zeros((T.TILE, T.TILE), bool))
                x, y = tid[0] * T.TILE, tid[1] * T.TILE
                m[max(c - y, 0):max(d - y, 0), max(a - x, 0):max(b - x, 0)] = True
        self.write(want, again)

    def show_box(self, box) -> None:
        """A bed of its own lies on this terrain: the faces wholly inside ``box`` (x0, x1, y0, y1) are gone; None: none."""
        from . import maker_terrain as MT
        coll = MT.collection(self.scene)
        want = {tid: np.zeros((T.TILE, T.TILE), bool) for tid, ob in (MT._tile_map(coll) if coll is not None else {}).items()
                if ob.modifiers.get(HOLE) is not None}
        if box is not None:
            st = self.t.step
            a, c = (int(math.ceil(v / st - 1e-6)) for v in (box[0], box[2]))
            b, d = (int(math.floor(v / st + 1e-6)) for v in (box[1], box[3]))
            for tx in range(a // T.TILE, (b - 1) // T.TILE + 1) if b > a and d > c else ():
                for ty in range(c // T.TILE, (d - 1) // T.TILE + 1):
                    m = want.setdefault((tx, ty), np.zeros((T.TILE, T.TILE), bool))
                    x, y = tx * T.TILE, ty * T.TILE
                    m[max(c - y, 0):max(d - y, 0), max(a - x, 0):max(b - x, 0)] = True
        self.write(want)

    def write(self, want, again: bool = False) -> None:
        if any(t not in self.dark for t in want):
            self.prepare(want)
        wrote = False
        for tid, (im, px) in self.dark.items():
            m = want.get(tid)
            new = np.zeros((T.TILE, T.TILE), bool) if m is None else m
            if again or not np.array_equal(new, px[..., 0] > 0.5):
                px[..., 0] = new
                px[..., 3] = 1.0
                im.pixels.foreach_set(px.ravel())
                wrote = True
        if wrote:
            nud = self.nudger()
            nud.scale.z = 1.0 if nud.scale.z != 1.0 else 1.0 + NUDGE

    def remove(self) -> None:
        from . import maker_terrain as MT
        coll = MT.collection(self.scene)
        for ob in (coll.objects if coll is not None else ()):
            m = ob.modifiers.get(HOLE)
            if m is not None:
                ob.modifiers.remove(m)
        self.dark.clear()


# ---------------------------------------------------------------------------------------------------- a bed

class Bed:
    """The flat ground under the machine where there is no terrain: one face a tile, sloping down at its edges, a hole
    where tiles are drawn. ``rect`` = (first, last + 1) tiles along x and y."""

    def __init__(self, scene, size: float, z: float, kind: str, seabed=None):
        self.scene, self.size, self.z, self.seabed = scene, size, z, seabed
        self.floor = _floor_of(seabed)
        self.rect = None
        self.px = None
        c = home(scene)
        self.ob = next((o for o in c.objects if o.get(TAG) == "bed"), None)
        if self.ob is None:
            me = live_made.made("meshes", bpy.data.meshes.new(COLL + " bed"))
            self.ob = live_made.made("objects", bpy.data.objects.new(COLL + " bed", me))
            self.ob[TAG] = "bed"
            self.ob.hide_select = True
            c.objects.link(self.ob)
        self.holes = Holes(scene, None, size)
        m = self.ob.modifiers.get(HOLE)
        g = hole_group()
        if m is None:
            m = self.ob.modifiers.new(HOLE, "NODES")
            m.show_expanded = False
        im = own(getattr(m.properties.inputs, _ids(g)["Picture"]).value) if m.node_group == g else None
        self.im = im if im is not None else picture(TILE_NAME + " bed hole", 8, 8)
        self.mod = m
        self.materials(kind)

    def materials(self, kind: str) -> None:
        me, m = self.ob.data, material(kind, bed=self.seabed)
        if not len(me.materials):
            me.materials.append(m)
        elif me.materials[0] != m:
            me.materials[0] = m

    def cover(self, rect, down: float) -> bool:
        """The bed over ``rect``; ``down`` = how far its edge slopes down (to the floor under it)."""
        # on the detailed ocean floor it has points enough for that floor's patches (a very long bed fewer)
        fine = 1 if not self.floor else max(1, min(4, int((40000 / max((rect[1] - rect[0]) * (rect[3] - rect[2]), 1)) ** 0.5)))
        key = (*rect, round(down, 4), fine)
        if self.rect == key and len(self.ob.data.vertices):
            return False
        a, b, c, d = rect
        nx, ny, s = (b - a) * fine, (d - c) * fine, self.size / fine
        y, x = np.mgrid[:ny + 1, :nx + 1]
        co = np.c_[x.ravel() * s, y.ravel() * s, np.zeros(x.size)]
        n = nx + 1
        j, i = np.mgrid[:ny, :nx]
        p = (j * n + i).ravel()
        f = np.stack([p, p + 1, p + n + 1, p + n], 1)
        edge = np.concatenate([np.arange(nx), np.arange(ny) * n + nx, ny * n + nx - np.arange(nx), (ny - np.arange(ny)) * n])
        out = np.concatenate([np.c_[np.zeros(nx), -np.ones(nx)], np.c_[np.ones(ny), np.zeros(ny)],
                              np.c_[np.zeros(nx), np.ones(nx)], np.c_[-np.ones(ny), np.zeros(ny)]])
        out[0], out[nx], out[nx + ny], out[2 * nx + ny] = (-1, -1), (1, -1), (1, 1), (-1, 1)
        foot = co[edge].copy()
        foot[:, :2] += out * (1.6 * down)
        foot[:, 2] -= down
        k = np.arange(len(edge))
        rim = np.stack([edge[k], len(co) + k, len(co) + (k + 1) % len(edge), edge[(k + 1) % len(edge)]], 1)
        co, f = np.concatenate([co, foot]), np.concatenate([f, rim]).astype(np.int32)
        me = self.ob.data
        mats = list(me.materials)
        me.clear_geometry()
        me.vertices.add(len(co))
        me.attributes["position"].data.foreach_set("vector", co.astype(np.float32).ravel())
        me.loops.add(f.size)
        me.attributes[".corner_vert"].data.foreach_set("value", f.ravel())
        me.polygons.add(len(f))
        me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
        me.update(calc_edges=True)
        for k, m in enumerate(mats):
            if k >= len(me.materials):
                me.materials.append(m)
        # (flat faces: smoothed with its sloping foot, the bed's last metre was shaded darker or lighter – a line on the seabed)
        sharp = me.attributes.get("sharp_face") or me.attributes.new("sharp_face", "BOOLEAN", "FACE")
        sharp.data.foreach_set("value", np.ones(len(f), bool))
        if self.seabed is not None:                               # (its few mm of foot over the seabed take the light as the seabed does)
            me.normals_split_custom_set([(0.0, 0.0, 1.0)] * f.size)
        rim_ = me.attributes.new("fr_rim", "FLOAT", "POINT")               # 1 at the foot: there it thins out (soil_look)
        rim_.data.foreach_set("value", np.r_[np.zeros(len(co) - len(edge)), np.ones(len(edge))].astype(np.float32))
        s = self.size
        self.ob.location = (a * s, c * s, self.z)
        self.rect = key
        w, h = max(b - a, 1), max(d - c, 1)
        fit(self.im, w, h)
        self.px = np.zeros((h, w, 4), np.float32)
        give(self.mod, hole_group(), {"Picture": self.im, "Origin": (0.0, 0.0, 0.0), "Size": (w * s, h * s, 1.0),
                                      "Nudge": self.holes.nudger()})
        self.looks()
        _dressed(self.scene, [self.ob])
        return True

    def looks(self) -> None:
        """The ocean floor's patches and ripples on the bed."""
        from . import ocean_floor
        m = self.ob.modifiers.get(FLOOR)
        if not self.floor:
            if m is not None:
                self.ob.modifiers.remove(m)
            return
        if m is None:
            m = self.ob.modifiers.new(FLOOR, "NODES")
            m.show_expanded = False
        give(m, ocean_floor._live_look_group(), {**self.floor, "Shift": tuple(self.ob.location - at_rest(self.seabed))})

    def on_floor(self, seabed) -> None:
        """The sea was made anew: another seabed under it, or another kind of floor."""
        self.seabed, self.floor = seabed, _floor_of(seabed)
        if self.rect is not None:
            self.cover(self.rect[:4], self.rect[4])
            self.looks()
            _dressed(self.scene, [self.ob])

    def alive(self) -> bool:
        try:
            return bool(self.ob.name) and self.ob.data is not None and bool(self.im.name)
        except ReferenceError:
            return False

    def show(self, tiles, again: bool = False) -> None:
        if self.rect is None:                                 # (nothing was drawn yet)
            return
        a, _b, c, _d = self.rect[:4]
        new = np.zeros(self.px.shape[:2], bool)
        h, w = new.shape
        for tx, ty in tiles:
            if 0 <= tx - a < w and 0 <= ty - c < h:
                new[ty - c, tx - a] = True
        if again or not np.array_equal(new, self.px[..., 0] > 0.5):
            self.px[..., 0] = new
            self.px[..., 3] = 1.0
            self.im.pixels.foreach_set(self.px.ravel())
            nud = self.holes.nudger()
            nud.scale.z = 1.0 if nud.scale.z != 1.0 else 1.0 + NUDGE


# ---------------------------------------------------------------------------------------------------- floors make room

UNDER = 50.0                       # m under the bed that are cut free
NOT_FLOOR = {"sea", "sea_cut", "hull_foam", "spray", "fast_spray", "photo_dome", "soil", "lights", "root", "floor_ways"}


def _floors(scene) -> list:
    """What may lie under a bed: the studio's floor, the surroundings, the workshop."""
    from . import maker_workshop, surroundings, world
    out = [bpy.data.objects.get(world.FLOOR_NAME)]
    c = bpy.data.collections.get(surroundings.COLLECTION)
    out += [ob for ob in c.objects if ob.get(surroundings.TAG) not in NOT_FLOOR] if c is not None else []
    try:
        c = maker_workshop.collection(scene, make=False)
    except Exception:  # noqa: BLE001 – no workshop in this scene
        c = None
    out += [ob for ob in c.objects if ob.get("fr_ws_part")] if c is not None else []
    return [ob for ob in out if ob is not None and ob.type == "MESH" and scene.objects.get(ob.name) == ob
            and not ob.get("fr_uw_role")]                             # (task 0841's haze and wall under water: no ground)


def _is_seabed(ob) -> bool:
    from . import surroundings
    return ob.get(surroundings.TAG) == "seabed"


def _is_stones(ob) -> bool:
    """The plain seabed's stones, one mesh: those on the bed would hang over a trench."""
    from . import surroundings
    return ob.get(surroundings.TAG) == "stones"


def _stands(ob) -> np.ndarray:
    """Where a floor lies, from the numbers stored: one made a moment ago has no ``matrix_world`` yet, and a seabed that
    slides (a constraint) is asked for where it lies before it slides – as the bed on it."""
    M = np.eye(4)
    while ob is not None:
        M = np.array(ob.matrix_parent_inverse) @ np.array(ob.matrix_basis) @ M
        ob = ob.parent
    return M


def make_room(scene, rect, level: float) -> int:
    """The floors under the bed lose what lies inside ``rect`` (x0, x1, y0, y1; None: they are whole again). How many do.
    The box is written in each floor's own coordinates: a seabed that slides (its bed along with it) is not cut anew."""
    if home(scene, new=False) is None:
        return 0
    n = 0
    for ob in _floors(scene):
        m = ob.modifiers.get(CUT)
        M = _stands(ob)
        stones = _is_stones(ob)
        fine = stones or any(k.type == "NODES" and k.name != CUT for k in ob.modifiers)
        hit = False
        if rect is not None:
            b = np.array([tuple(q) for q in ob.bound_box]) @ M[:3, :3].T + M[:3, 3]
            lo, hi = b.min(0), b.max(0)
            hit = (lo[0] < rect[1] and hi[0] > rect[0] and lo[1] < rect[3] and hi[1] > rect[2]
                   and lo[2] < level + 0.05 and hi[2] > level - UNDER)
        if hit:
            from mathutils import Matrix, Vector
            inset = 0.25 if fine and not stones else 0.01
            over = RIPPLES if fine or _is_seabed(ob) else 0.05         # (a seabed's ripples stand up to 0.15 m over the bed)
            size = Vector((max(rect[1] - rect[0] - 2 * inset, 0.01), max(rect[3] - rect[2] - 2 * inset, 0.01), UNDER + 2 * over))
            mid = Vector(((rect[0] + rect[1]) / 2, (rect[2] + rect[3]) / 2, level - UNDER / 2))
            own = Matrix(M.tolist()).inverted_safe() @ Matrix.LocRotScale(mid, None, size)
            at, turn, big = own.decompose()
            if m is None:
                m = ob.modifiers.new(CUT, "NODES")
                m.show_expanded = False
            give(m, cut_group(fine, _is_seabed(ob)), {"Middle": tuple(at), "Size": tuple(big), "Turn": tuple(turn.to_euler())})
            _dressed(scene, [ob])
            n += 1
        elif m is not None:
            ob.modifiers.remove(m)
    return n


def bed_rect(scene):
    """(x0, y0, x1, y1) of the scene's bed, or None: what else lies on the seabed keeps off it."""
    c = home(scene, new=False)
    bed = next((ob for ob in c.objects if ob.get(TAG) == "bed" and not ob.hide_render), None) if c is not None else None
    if bed is None or not len(bed.data.vertices):
        return None
    v = np.empty(len(bed.data.vertices) * 3, np.float32)
    bed.data.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    lo, hi = v.min(0) + bed.location[:], v.max(0) + bed.location[:]
    return float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1])


def floor_ways(scene, Way) -> list:
    """The bed on the ocean floor (``ocean_floor.refresh_ways``): flat there, nothing stands on it."""
    got = bed_rect(scene)
    if got is None:
        return []
    x0, y0, x1, y1 = got
    return [Way(((x0 - 0.5, y0 - 0.5), (x1 + 0.5, y0 - 0.5), (x1 + 0.5, y1 + 0.5), (x0 - 0.5, y1 + 0.5)))]


# ---------------------------------------------------------------------------------------------------- the solid view

OUTLINES = "fr_soil_outlines"      # on a screen: this module switched its object outlines off


def outlines(scene, hidden: bool) -> None:
    """The solid view draws a line round every object, so round every tile too: off while the ground is shown, on again
    after it. Once per window: who switches them on again keeps them."""
    wm = bpy.context.window_manager
    for w in wm.windows if wm is not None and not bpy.app.background else ():
        sc = w.screen
        if w.scene != scene or bool(sc.get(OUTLINES)) == hidden:
            continue
        for a in sc.areas:
            if a.type == "VIEW_3D" and a.spaces.active.shading.type == "SOLID" and a.spaces.active.shading.show_object_outline == hidden:
                a.spaces.active.shading.show_object_outline = not hidden
        if hidden:
            sc[OUTLINES] = True
        else:
            del sc[OUTLINES]


# ---------------------------------------------------------------------------------------------------- saving, quiet

def pictures() -> list:
    return [im for im in bpy.data.images if im.get(TAG) and im.library is None]


def settle(limit: int = 60) -> int:
    """Pictures written since are packed (in memory): Blender then has no "modified images" to ask about at the end.
    ``limit`` at a time; returns how many are left."""
    left = [im for im in pictures() if im.is_dirty]
    for im in left[:limit]:
        im.pack()
    return max(0, len(left) - limit)


def blank() -> None:
    for im in pictures():
        wipe(im)


def remove(scene) -> None:
    """Everything of the scene's live ground."""
    c = home(scene, new=False)
    if c is not None:
        if any(sc != scene and c.name in sc.collection.children for sc in bpy.data.scenes):
            scene.collection.children.unlink(c)
        else:
            _remove(list(c.objects))
            bpy.data.collections.remove(c)
    from . import maker_terrain as MT
    if MT.collection(scene) is not None:
        Holes(scene, None, 1.0).remove()
    for im in pictures():
        if im.users == 0:
            bpy.data.images.remove(im)
