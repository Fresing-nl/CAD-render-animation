"""Vehicles made in code, in the scene (task 0836b). The shapes and choices: ``core/vehicles``; for whoever builds on it:
``tasks/0836/VEHICLE-API.md``.

**One vehicle = one object.** Its choices are one short text on it (``TEXT``). Its own mesh is the light shape; a Geometry Nodes
modifier "FR vehicle detail" shows the near, light or far shape by how large the vehicle is in the camera's picture – as an
instance of a library object, so any number of equal vehicles cost one shape. Nothing runs in Python while playing or rendering.

**Paint, dirt, number plate** are numbers on the vehicle (``fr_v_…``) that the materials read from it, also through an instance:
vehicles of every colour share the same meshes and materials.

**For driving** (``add(..., parts=True)``): an empty with one object per part that moves, each about its own hinge or axle, and
``rig(root)`` = the text of ``core/vehicle_rig.py``.

**A better shape later** (a kind's ``version`` raised) changes no vehicle that stands somewhere: its text says which version it was
made with, and its meshes stay in the project. ``change`` – a click of the user – makes it anew.
"""
from __future__ import annotations

import json
import math
import os

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

from ..core import brand, vehicles as core
from ..core.lamps import Lamp
from ..core.vehicles import bake, looks, paint, spec as SP
from . import build, lamps, vehicle_pieces as pieces
from .lamps import _N

TEXT = "fr_vehicle"                 # on a vehicle: its choices
SHAPE = "fr_vehicle_shape"          # on its meshes: the choices the shape was made from
PART = "fr_vehicle_part"            # on an object of a vehicle in parts: which one
LOGO = "fr_vehicle_logo"            # on a company logo
COLLECTION = "FR Vehicles"
GROUP = "FR vehicle detail"
LEVELS = {"AUTO": 0, "NEAR": 1, "LIGHT": 2, "FAR": 3}
NEAR_TO, LIGHT_TO = 25.0, 120.0     # metres from a 35 mm camera up to which the near and the light shape are shown
VERSION = 3                         # of the materials and the node group: raise it when they change
PAINT = ("a", "b", "c", "d", "p", "q", "r")         # paint.numbers' names: the properties fr_v_a …
FOLDER = [None]                     # where shapes are kept; None = the import cache's folder (tests: "" = nowhere)


# ---------------------------------------------------------------------------
# materials
# ---------------------------------------------------------------------------

def _mix(b, f, x, y):
    nd = b.new("ShaderNodeMix", data_type="RGBA")
    b.put(nd.inputs[0], f)
    b.put(nd.inputs[6], x)
    b.put(nd.inputs[7], y)
    return nd.outputs[2]


def _own(b, name):
    return b.attr("INSTANCER", "fr_v_" + name, "Vector")


def _rest(b):
    """Where a point is on the whole vehicle, however it moves: its shape's own place, set where the shape stands (``vehicle_pieces.py``)."""
    turned = b.v("MULTIPLY", b.attr("GEOMETRY", "rest", "Vector"), b.v("ADD", (1.0, 1.0, 1.0), _own(b, "sg")))
    return b.v("ADD", turned, _own(b, "at"))


def _fans(b, rest):
    """The road's water behind the wheels of a vehicle put together: ``fr_v_w1`` = 100 + x of three axles (0 = none), ``fr_v_w2`` = the tyre's radius.
    The shapes of ``designs/`` carry it in themselves (``bake._spray``)."""
    x, _y, z = b.split(rest)
    r = b.m("MAXIMUM", b.split(_own(b, "w2"))[0], .1)
    out = 0.0
    for a in b.split(_own(b, "w1")):
        d = b.m("SUBTRACT", b.m("SUBTRACT", a, 100.0), x)
        back = b.m("MINIMUM", b.m("MAXIMUM", d, 0.0), 9.0)
        low = b.m("SUBTRACT", 1.0, b.m("DIVIDE", z, b.m("ADD", b.m("MULTIPLY", r, 1.1), b.m("MULTIPLY", back, .55))), clamp=True)
        on = b.m("MULTIPLY", b.m("GREATER_THAN", a, .5), b.m("GREATER_THAN", d, b.m("MULTIPLY", r, -.6)))
        out = b.m("ADD", out, b.m("MULTIPLY", on, b.m("MULTIPLY", b.m("POWER", 2.71828, b.m("DIVIDE", back, -.75)), low)))
    return out


def _paint_group():
    """The node group "FR vehicle paint": Zone -> Color, Metallic. ``core/vehicles/paint.numbers`` says what each number is."""
    name = "FR vehicle paint"
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get("fr_v") == VERSION:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
        ng.interface.new_socket("Zone", in_out="INPUT", socket_type="NodeSocketFloat")
        ng.interface.new_socket("Color", in_out="OUTPUT", socket_type="NodeSocketColor")
        ng.interface.new_socket("Metallic", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.nodes.clear()
    ng["fr_v"] = VERSION
    b = _N(ng)
    zone = b.new("NodeGroupInput").outputs[0]
    x, y, z = b.split(_rest(b))
    line, half, hatch = b.split(_own(b, "p"))
    s0, slope, wide = b.split(_own(b, "q"))
    wide = b.m("MULTIPLY", wide, b.m("LESS_THAN", b.m("ABSOLUTE", y), 1.29))            # (not over the mirrors)
    body = b.m("GREATER_THAN", zone, .4)
    col = _mix(b, body, _own(b, "a"), _own(b, "b"))
    col = _mix(b, b.m("LESS_THAN", z, line), col, _own(b, "c"))
    col = _mix(b, b.m("MULTIPLY", b.m("LESS_THAN", b.m("ABSOLUTE", b.m("SUBTRACT", z, line)), half), b.m("GREATER_THAN", half, 0.0)), col, _own(b, "d"))
    up = b.m("SUBTRACT", z, b.m("ADD", s0, b.m("MULTIPLY", x, slope)))          # two slanting stripes, a wide one and a narrow one above
    on = b.m("GREATER_THAN", wide, 0.0)
    col = _mix(b, b.m("MULTIPLY", on, b.m("LESS_THAN", b.m("ABSOLUTE", up), b.m("MULTIPLY", wide, .5))), col, _own(b, "c"))
    col = _mix(b, b.m("MULTIPLY", on, b.m("LESS_THAN", b.m("ABSOLUTE", b.m("SUBTRACT", up, b.m("MULTIPLY", wide, .85))), b.m("MULTIPLY", wide, .15))), col, _own(b, "d"))
    # the hatched rear: red and white bands, 45 degrees, down towards the outside
    f = b.m("FRACT", b.m("DIVIDE", b.m("ADD", b.m("ABSOLUTE", y), z), .40))
    bands = _mix(b, b.m("LESS_THAN", f, .5), (.80, .80, .78), (.52, .012, .012))
    rear = b.m("MULTIPLY", b.m("MULTIPLY", hatch, b.m("GREATER_THAN", zone, 1.5)), b.m("LESS_THAN", z, 1.95))
    col = _mix(b, rear, col, bands)
    out = b.new("NodeGroupOutput")
    b.put(out.inputs["Color"], col)
    b.put(out.inputs["Metallic"], b.m("MULTIPLY", b.split(_own(b, "r"))[1], b.m("SUBTRACT", 1.0, body)))
    return ng


def _dirt_group():
    """"FR vehicle dirt": 0 … 1 by the vehicle's own amount – thick low down, fans behind the wheels, dust on the back; broken up by noise."""
    name = "FR vehicle dirt"
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get("fr_v") == VERSION:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
        ng.interface.new_socket("Dirt", in_out="OUTPUT", socket_type="NodeSocketFloat")
    ng.nodes.clear()
    ng["fr_v"] = VERSION
    b = _N(ng)
    rest = _rest(b)

    def noise(scale, detail, rough, vec=rest):
        nd = b.new("ShaderNodeTexNoise")
        for k, v in (("Vector", vec), ("Scale", scale), ("Detail", detail), ("Roughness", rough)):
            b.put(nd.inputs[k], v)
        return nd.outputs[0]
    z = b.split(rest)[2]
    low = b.m("POWER", b.m("SUBTRACT", 1.0, b.m("DIVIDE", z, 1.35), clamp=True), 2.2)
    streak = noise(2.2, 6.0, .7, b.v("MULTIPLY", rest, (2.0, 14.0, 1.1)))
    fan = b.m("ADD", b.attr("GEOMETRY", "spray"), _fans(b, rest), clamp=True)
    m = b.m("ADD", b.m("MULTIPLY", low, 1.25), b.m("MULTIPLY", fan, .8))
    m = b.m("MULTIPLY", m, b.m("ADD", .25, b.m("MULTIPLY", b.m("ADD", noise(2.6, 5.0, .62), streak), .8)))
    m = b.m("MULTIPLY", b.m("ADD", m, .06), b.m("ADD", .55, b.m("MULTIPLY", noise(85.0, 3.0, .7), .9)))
    out = b.new("NodeGroupOutput")
    b.put(out.inputs[0], b.m("MULTIPLY", m, b.m("MULTIPLY", b.split(_own(b, "r"))[0], 1.9), clamp=True))
    return ng


def _grouped(b, ng):
    nd = b.new("ShaderNodeGroup")
    nd.node_tree = ng
    return nd


def _surface(b, col, rough, metal, coat, takes, normal=None, coat_normal=None):
    """A Principled surface under the vehicle's dirt."""
    if takes:
        d = b.m("MULTIPLY", _grouped(b, _dirt_group()).outputs[0], takes, clamp=True)
        col = _mix(b, d, col, (.20, .165, .125))
        clean = b.m("SUBTRACT", 1.0, d)
        rough = b.m("ADD", b.m("MULTIPLY", clean, rough), b.m("MULTIPLY", d, .92))
        metal = b.m("MULTIPLY", clean, metal) if metal else 0.0
        coat = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, b.m("MULTIPLY", d, 1.8), clamp=True), coat) if coat else 0.0
    kw = {"Base Color": col, "Roughness": rough, "Metallic": metal, "Coat Weight": coat, "Coat Roughness": .03}
    if normal is not None:
        kw["Normal"] = normal
    if coat_normal is not None:
        kw["Coat Normal"] = coat_normal
    p = b.new("ShaderNodeBsdfPrincipled")
    for k, v in kw.items():
        b.put(p.inputs[k], v)
    return p.outputs[0]


def _grain(b, scale, strength, distance, detail=1.0):
    no = b.new("ShaderNodeTexNoise")
    b.put(no.inputs["Vector"], b.attr("GEOMETRY", "rest", "Vector"))
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, detail
    bp = b.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = strength, distance
    b.put(bp.inputs["Height"], no.outputs[0])
    return bp.outputs[0]


def _signs():
    """The picture of the plates' letters and digits."""
    name = "FR vehicle plate signs"
    img = bpy.data.images.get(name)
    if img is None or img.get("fr_v") != VERSION:
        a = paint.glyph_picture()
        h, w = a.shape
        img = img or bpy.data.images.new(name, w, h, alpha=False, is_data=True)
        img.colorspace_settings.name = "Non-Color"
        img.pixels.foreach_set(np.dstack([a, a, a, np.ones_like(a)]).astype(np.float32).ravel())
        img["fr_v"] = VERSION
        img.update()
        img.pack()
    return img


def _plate(b):
    """White, a plain blue strip at the left (no country's letters), the vehicle's own number in black."""
    uv = b.new("ShaderNodeUVMap", uv_map="plate").outputs[0]
    u, v, _ = b.split(uv)
    t = b.m("MULTIPLY", b.m("DIVIDE", b.m("SUBTRACT", u, .078), .905), float(paint.PLATE_LONG))
    i = b.m("FLOOR", t)
    code = 0.0
    for w in range(3):
        for k, c in enumerate(b.split(_own(b, f"t{w + 1}"))):
            code = b.m("ADD", code, b.m("MULTIPLY", c, b.m("COMPARE", i, float(3 * w + k), .1)))
    n = len(paint.GLYPHS) + 1
    inside = b.m("MINIMUM", b.m("MAXIMUM", b.m("FRACT", t), .03), .97)
    at = b.new("ShaderNodeCombineXYZ")
    b.put(at.inputs[0], b.m("DIVIDE", b.m("ADD", code, inside), float(n)))
    b.put(at.inputs[1], b.m("DIVIDE", b.m("SUBTRACT", v, .065), .87))
    tex = b.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")
    tex.image = _signs()
    b.put(tex.inputs[0], at.outputs[0])
    ink = b.m("MULTIPLY", b.step(tex.outputs[0], .46, .54), b.m("MULTIPLY", b.m("GREATER_THAN", t, 0.0), b.m("LESS_THAN", t, float(paint.PLATE_LONG))))
    col = _mix(b, ink, (.78, .78, .76), (.008, .008, .010))
    return _mix(b, b.m("LESS_THAN", u, .066), col, (.005, .035, .30))


def material(key: str):
    """The vehicle material ``key`` (``core/vehicles/looks.KEYS``)."""
    name = "FR vehicle " + key
    m = bpy.data.materials.get(name)
    if m is not None and m.get("fr_v") == VERSION:
        return m
    m = m or bpy.data.materials.new(name)
    m["fr_v"] = VERSION
    nt = m.node_tree
    nt.nodes.clear()
    b = _N(nt)
    out = b.new("ShaderNodeOutputMaterial").inputs[0]
    if key in looks.GLASS:
        m.diffuse_color = (.05, .06, .07, 1)
        fr = b.new("ShaderNodeFresnel")
        fr.inputs["IOR"].default_value = 1.52 if key in ("glass", "pane") else 1.45
        gl = b.new("ShaderNodeBsdfAnisotropic")
        gl.inputs["Roughness"].default_value = 0.0
        t = b.new("ShaderNodeBsdfTransparent")
        b.put(t.inputs["Color"], looks.GLASS[key])
        mx = b.new("ShaderNodeMixShader")                           # both faces of a pane mirror: more than one face's share
        b.put(mx.inputs[0], b.m("MULTIPLY", fr.outputs[0], 1.7 if key in ("glass", "pane") else 1.25, clamp=True))
        nt.links.new(t.outputs[0], mx.inputs[1])
        nt.links.new(gl.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out)
        return m
    if key == "mirror":
        got = _surface(b, (.82, .85, .86), .0, 1.0, 0.0, 0.0)
        m.diffuse_color = (.6, .65, .7, 1)
    elif key == "body":
        g = _grouped(b, _paint_group())
        b.put(g.inputs["Zone"], b.attr("GEOMETRY", "zone"))
        got = _surface(b, g.outputs["Color"], .38, g.outputs["Metallic"], 1.0, 1.0, coat_normal=_grain(b, 210.0, .035, .0015))
        m.diffuse_color = (.8, .8, .8, 1)
    elif key == "tarp":                                          # a curtain: the paint's colours on coated cloth
        g = _grouped(b, _paint_group())
        b.put(g.inputs["Zone"], b.attr("GEOMETRY", "zone"))
        got = _surface(b, g.outputs["Color"], .46, 0.0, .12, 1.0, normal=_grain(b, 9.0, .05, .004, 3.0))
        m.diffuse_color = (.8, .8, .8, 1)
    elif key == "plate":
        got = _surface(b, _plate(b), .32, 0.0, .3, .35)
        m.diffuse_color = (.8, .8, .78, 1)
    elif key == "rubber":
        got = _surface(b, (.018, .018, .019), .72, 0.0, 0.0, .5, normal=_grain(b, 60.0, .10, .001, 4.0))
        m.diffuse_color = (.02, .02, .02, 1)
    else:
        c, rough, metal, coat, takes = looks.PLAIN[key]
        got = _surface(b, c, rough, metal, coat, takes, normal=_grain(b, 700.0, .18, .0008) if key in ("black", "interior", "seat") else None)
        m.diffuse_color = (*c, 1)
    nt.links.new(got, out)
    return m


def _far_material(name, col, msk):
    """The far shape's own picture under the vehicle's own paint."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    nt.nodes.clear()
    b = _N(nt)
    out = b.new("ShaderNodeOutputMaterial").inputs[0]
    uv = b.new("ShaderNodeUVMap", uv_map="far").outputs[0]
    px = []
    for tail, a, space in (("colour", col, "sRGB"), ("mask", msk, "Non-Color")):
        h, w = a.shape[:2]
        img = bpy.data.images.new(f"{name} {tail}", w, h, alpha=False, is_data=space != "sRGB")
        img.colorspace_settings.name = space
        img.pixels.foreach_set(np.dstack([a / 255.0, np.ones((h, w))]).astype(np.float32).ravel())
        img.update()
        img.pack()
        tex = b.new("ShaderNodeTexImage", extension="EXTEND")
        tex.image = img
        b.put(tex.inputs[0], uv)
        px.append(tex.outputs[0])
    sep = b.new("ShaderNodeSeparateColor")
    b.put(sep.inputs[0], px[1])
    painted, gloss, zone = sep.outputs
    g = _grouped(b, _paint_group())
    b.put(g.inputs["Zone"], b.m("MULTIPLY", zone, 2.0))
    got = _surface(b, _mix(b, painted, px[0], g.outputs["Color"]), .45, 0.0, b.m("MULTIPLY", gloss, .8), 1.0)
    nt.links.new(got, out)
    m.diffuse_color = (.5, .5, .5, 1)
    return m


# ---------------------------------------------------------------------------
# meshes: one per shape and level, shared
# ---------------------------------------------------------------------------

def _folder() -> str:
    if FOLDER[0] is not None:
        return FOLDER[0]
    from . import ops_import
    return os.path.join(ops_import.cache_root(), "vehicles")


def _lamps(meta) -> list:
    return [Lamp(**{k: tuple(v) if isinstance(v, list) else v for k, v in d.items()}) for d in meta["lamps"]]


def _attribute(me, name, kind, domain, a):
    me.attributes.new(name, kind, domain).data.foreach_set("vector" if kind == "FLOAT_VECTOR" else "value", np.ascontiguousarray(a, np.float32).ravel())


def _mesh(name, a, names, all_lamps, at=None):
    """A mesh from ``bake``'s arrays: materials, the paint's and the dirt's numbers, its lamps."""
    me = build._new_mesh(name, a["V"], a["N"], a["T"])
    me.materials.clear()
    have, slot = np.unique(a["mat"], return_inverse=True)
    for i in have:
        me.materials.append(material(looks.KEYS[i]))
    me.polygons.foreach_set("material_index", slot.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(a["T"]), bool))
    _attribute(me, "rest", "FLOAT_VECTOR", "POINT", a["rest"])
    _attribute(me, "spray", "FLOAT", "POINT", a["spray"])
    _attribute(me, "zone", "FLOAT", "FACE", a["zone"])
    if (a["mat"] == looks.KEYS.index("plate")).any():
        me.uv_layers.new(name="plate").data.foreach_set("uv", a["uv"][a["T"].ravel()].ravel())
    _dress(me, [names[i - 1] if i else "" for i in a["lamp"].tolist()], all_lamps, at)
    return me


def _dress(me, keys, all_lamps, at=None):
    if not any(keys):
        return
    if at is not None:                                          # a part's mesh counts from its own hinge
        from dataclasses import replace
        all_lamps = [replace(p, at=tuple(float(c - d) for c, d in zip(p.at, at))) for p in all_lamps]
        here = {k.rpartition(":")[0] for k in keys if k}
        all_lamps = [p for p in all_lamps if p.name in here]
    lamps.dress(me, all_lamps, keys)


def _far_mesh(name, a, names, all_lamps):
    V = np.concatenate([a["V"], a["lamp_V"]]).astype("f4")
    n, k = len(a["V"]), len(a["lamp_T"])
    T = np.concatenate([np.arange(n).reshape(-1, 3), a["lamp_T"] + n]).astype("i4")
    me = build._new_mesh(name, V, np.concatenate([a["N"], np.tile([0, 0, 1.0], (len(a["lamp_V"]), 1))]), T)
    me.materials.clear()
    me.materials.append(_far_material(name, a["colour"], a["mask"]))
    uv = np.concatenate([a["uv"], np.zeros((len(a["lamp_V"]), 2))]).astype("f4")
    me.uv_layers.new(name="far").data.foreach_set("uv", uv[T.ravel()].ravel())
    _attribute(me, "rest", "FLOAT_VECTOR", "POINT", V)
    _attribute(me, "spray", "FLOAT", "POINT", np.zeros(len(V)))
    _dress(me, [""] * (n // 3) + [names[i - 1] for i in a["lamp"].tolist()][:k], all_lamps)
    return me


def _made(sp, split=False) -> dict:
    """``_library`` as far as it is there: only looks (a mouse move, a drag)."""
    key = SP.shape_key(sp) + (" parts" if split else "")
    return {o[PART + "_level"]: o for o in bpy.data.objects if o.get(SHAPE) == key and o.library is None}


def _library(sp, split=False) -> dict:
    """The shape's objects, made once a project and in no scene: {"near", "light", "far"} – in parts {"near:<part>", …}."""
    got = _made(sp, split)
    if got:
        return got
    key = SP.shape_key(sp) + (" parts" if split else "")
    if SP.design_of(sp).frame is not None:
        return pieces.library(sp, key, split)
    data = bake.cached(sp, _folder(), split)
    meta, title = data["meta"], SP.design_of(sp).title
    every = _lamps(meta)
    for level, a in data.items():
        if level == "meta":
            continue
        name = f"FR {title} {level}"
        if level == "far":
            me = _far_mesh(name, a, meta["names"][level], every)
        else:
            me = _mesh(name, a, meta["names"][level], every, meta["pivots"].get(level.partition(":")[2]) if split else None)
        me[SHAPE] = key
        ob = bpy.data.objects.new(name, me)
        ob[SHAPE], ob[PART + "_level"] = key, level
        ob["fr_vehicle_meta"] = json.dumps({k: v for k, v in meta.items() if k not in ("lamps", "names")})
        got[level] = ob
    return got


def meta_of(lib: dict) -> dict:
    """What the shape says of itself: size, axles, doors, places for a logo, where each part turns."""
    return json.loads(next(iter(lib.values()))["fr_vehicle_meta"])


def shapes() -> list:
    """The keys of the shapes in this project: one per combination of choices."""
    return sorted({o[SHAPE] for o in bpy.data.objects if SHAPE in o and o.library is None})


def tidy() -> int:
    """Take shapes no vehicle uses out of the project. Returns how many."""
    used = {o.data.get(SHAPE) for o in bpy.data.objects if o.type == "MESH" and SHAPE not in o and o.data.get(SHAPE)}
    gone = [o for o in bpy.data.objects if SHAPE in o and o[SHAPE] not in used and o.library is None]
    n = len({o[SHAPE] for o in gone})
    meshes = {o.data for o in gone}
    glows = {bpy.data.meshes.get(str(me.get(lamps.GLOW, ""))) for me in meshes} - {None}
    mats = {m for me in meshes for m in me.materials if m is not None and " far" in m.name}
    if gone:
        bpy.data.batch_remove(gone)
        bpy.data.batch_remove([d for d in meshes | glows if d.users == 0])
        images = {nd.image for m in mats if m.users == 0 for nd in m.node_tree.nodes if nd.bl_idname == "ShaderNodeTexImage"}
        bpy.data.batch_remove([m for m in mats if m.users == 0])
        bpy.data.batch_remove([i for i in images if i is not None and i.users == 0])
        pieces.tidy()
    return n


# ---------------------------------------------------------------------------
# which level is shown
# ---------------------------------------------------------------------------

def node_group():
    """"FR vehicle detail": Near, Light or Far by how large the vehicle is in the camera's picture, or as ``Level`` says."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.get("fr_version") == VERSION:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(GROUP, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        for n in ("Near", "Light", "Far"):
            ng.interface.new_socket(n, in_out="INPUT", socket_type="NodeSocketObject")
        ng.interface.new_socket("Level", in_out="INPUT", socket_type="NodeSocketInt")
        for n, v in (("Near to", NEAR_TO), ("Light to", LIGHT_TO)):
            ng.interface.new_socket(n, in_out="INPUT", socket_type="NodeSocketFloat").default_value = v
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    ng.nodes.clear()
    N, L = ng.nodes, ng.links

    def n(kind, ins=None, **kw):
        nd = N.new(kind)
        for k, v in kw.items():
            setattr(nd, k, v)
        for k, v in (ins or {}).items():
            if hasattr(v, "node"):
                L.new(v, nd.inputs[k])
            else:
                nd.inputs[k].default_value = v
        return nd

    def math_(op, a, b=0.0):
        return n("ShaderNodeMath", {0: a, 1: b}, operation=op).outputs[0]
    gi = n("NodeGroupInput").outputs
    cam = n("GeometryNodeInputActiveCamera").outputs[0]
    at = n("GeometryNodeObjectInfo", {"Object": cam}, transform_space="RELATIVE").outputs["Location"]
    dist = n("ShaderNodeVectorMath", {0: at}, operation="LENGTH").outputs["Value"]
    proj = n("GeometryNodeCameraInfo", {"Camera": cam}).outputs["Projection Matrix"]
    px = math_("ABSOLUTE", n("FunctionNodeSeparateMatrix", {0: proj}).outputs[0])
    # a long lens brings it nearer: metres as a 35 mm lens would see them
    seen = math_("DIVIDE", math_("MULTIPLY", dist, 2 * 35.0 / 36.0), math_("MAXIMUM", px, 1e-3))
    auto = math_("ADD", 1.0, math_("ADD", math_("GREATER_THAN", seen, gi["Near to"]), math_("GREATER_THAN", seen, gi["Light to"])))
    fixed = math_("GREATER_THAN", gi["Level"], .5)
    level = math_("ADD", math_("MULTIPLY", fixed, gi["Level"]), math_("MULTIPLY", math_("SUBTRACT", 1.0, fixed), auto))
    shown = gi["Geometry"]
    for name, k in (("Near", 1.0), ("Light", 2.0), ("Far", 3.0)):
        oi = n("GeometryNodeObjectInfo", {"Object": gi[name], "As Instance": True}, transform_space="ORIGINAL")
        shown = n("GeometryNodeSwitch", {0: n("ShaderNodeMath", {0: level, 1: k, 2: .1}, operation="COMPARE").outputs[0], 1: shown, 2: oi.outputs["Geometry"]}, input_type="GEOMETRY").outputs[0]
    n("NodeGroupOutput", {0: shown})
    for i, nd in enumerate(N):
        nd.location = (190 * (i % 8), -160 * (i // 8))
    ng["fr_version"] = VERSION
    return ng


def _slot(mod, name):
    it = next(i for i in mod.node_group.interface.items_tree if i.name == name and getattr(i, "in_out", "") == "INPUT")
    return getattr(mod.properties.inputs, it.identifier)


def _show(ob, near, light, far) -> None:
    mod = ob.modifiers.get(GROUP) or ob.modifiers.new(GROUP, "NODES")
    mod.node_group = node_group()
    for name, o in (("Near", near), ("Light", light), ("Far", far)):
        _slot(mod, name).value = o
    mod.show_expanded = False


def set_level(root, level: str = "AUTO") -> None:
    """Which shape is drawn: "AUTO" by size in the picture, or always "NEAR", "LIGHT", "FAR"."""
    for ob in _own_objects(root):
        mod = ob.modifiers.get(GROUP)
        if mod is not None:
            _slot(mod, "Level").value = min(LEVELS[level], 3 if PART not in ob else 2)
            ob.update_tag()


# ---------------------------------------------------------------------------
# vehicles
# ---------------------------------------------------------------------------

def is_vehicle(ob) -> bool:
    return ob is not None and TEXT in ob


def vehicles(scene) -> list:
    """Every vehicle in the scene (its top object)."""
    return [o for o in scene.objects if TEXT in o]


def of(ob):
    """The vehicle an object belongs to (a part, a lamp's glow, the logo), or None."""
    while ob is not None and TEXT not in ob:
        ob = ob.parent
    return ob


def of_hit(scene, ob, matrix):
    """The vehicle a ray met: ``scene.ray_cast`` answers with the shared shape and where it stands."""
    if ob is None or SHAPE not in ob and pieces.PIECE not in ob:
        return of(ob)
    at = np.array(matrix)
    if pieces.PIECE in ob:
        lib = [o for o in bpy.data.objects if pieces.ROWS in o and f'"{ob[pieces.PIECE]}"' in o[pieces.ROWS]]
        keys = {(o[SHAPE], o[PART + "_level"].partition(":")[2]): o for o in lib}
        for v in vehicles(scene):
            for o in _own_objects(v):
                c = keys.get((o.data.get(SHAPE), o.get(PART, "")))
                if c is not None and pieces.stands_at(ob, at, c, o):
                    return v
        return None
    for v in vehicles(scene):
        for o in _own_objects(v):
            if o.data is not None and o.data.get(SHAPE) == ob[SHAPE] and np.allclose(np.array(o.matrix_world), at, atol=1e-3):
                return v
    return None


def spec(root) -> dict:
    """The vehicle's choices."""
    got = SP.read(root.get(TEXT, ""))
    if got is None:
        raise ValueError(f"'{root.name}' is no vehicle")
    return got


def _own_objects(root) -> list:
    """The vehicle's shapes: itself, or the objects of its parts."""
    if root.type == "MESH":
        return [root]
    return [o for o in lamps._family(root) if PART in o and o.type == "MESH"]


def solid(ob, levels=("light", "near")) -> list | None:
    """[(library object, 4 x 4 in ``ob``'s own coordinates)] of the shapes this vehicle or part of one shows, its light level: what stands, drives and is
    in the way (an instance has no mesh of its own to ask). None = ``ob`` is no such object. ``levels``: the first there is of these."""
    if ob.type != "MESH" or ob.data is None or not ob.data.get(SHAPE) or ob.modifiers.get(GROUP) is None:
        return None
    sp = spec(of(ob))
    lib, part = _made(sp, PART in ob), ob.get(PART, "")
    c = next((lib[k] for k in (f"{n}:{part}" if part else n for n in levels) if k in lib), None)
    if c is None:
        return []
    if pieces.ROWS not in c:
        return [(c, np.eye(4))]
    have = {o[pieces.PIECE]: o for o in bpy.data.objects if o.get(pieces.PIECE) and o.library is None and o.get(PART + "_level") == c[PART + "_level"].partition(":")[0]}
    out = []
    for key, at, turn, _first in json.loads(c[pieces.ROWS]):
        P = np.diag([turn[0], turn[1], 1.0, 1.0])
        P[:3, 3] = at
        if key in have:
            out.append((have[key], P))
    return out


def met(scene, ob, matrix):
    """The vehicle, or part of one, that a ray met when Blender answers with the library shape ``ob`` drawn at ``matrix`` (task 0884c); None = ``ob`` is
    no such shape."""
    if ob is None or not (PART + "_level" in ob or ob.get(pieces.PIECE)):
        return None
    M, best = np.array(matrix), None
    for top in vehicles(scene):
        for o in [top, *top.children_recursive]:
            if o.type != "MESH" or o.data is None or not o.data.get(SHAPE):
                continue
            W = np.array(o.matrix_world)
            for level in ("near", "light"):
                for shape, P in solid(o, (level,)) or []:
                    if shape == ob:
                        off = float(np.abs(W @ P - M).max())
                        if best is None or off < best[0]:
                            best = (off, o)
    return best[1] if best is not None and best[0] < 1e-3 else None


def _collection(scene):
    col = bpy.data.collections.get(COLLECTION)
    if col is None or col.library is not None:
        col = bpy.data.collections.new(COLLECTION)
    if col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col


def _check(sp) -> None:
    bad = SP.problems(sp)
    if bad:
        raise ValueError(bad[0])


def add(scene, sp: dict, at=(0.0, 0.0, 0.0), heading: float = 0.0, name: str = "", parts: bool = False, lights: bool = True):
    """Put a vehicle in the scene: its front axle's middle on the ground at ``at``, driving towards ``heading`` (radians from +X).
    ``parts``: as moving parts, ready for ``rig``. ``lights`` False: call ``lamps.refresh(scene)`` after the last of many. A
    ``ValueError`` in plain words when the choices do not go together. Returns its top object."""
    _check(sp)
    lib, col = _library(sp, parts), _collection(scene)
    name = name or SP.title(sp)
    if parts:
        root = _add_parts(scene, sp, lib, col, name)
    else:
        root = bpy.data.objects.new(name, _own_mesh(lib))
        col.objects.link(root)
        _show(root, lib["near"], lib["light"], lib["far"])
    root.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z")
    _paint(root, sp)
    lamps.add(scene, root, sp["state"], seed=SP.draw(sp["seed"], "flash", name), lights=lights)
    _logo(scene, root, sp, lib)
    root[TEXT] = SP.write(sp)
    return root


def _own_mesh(lib):
    """The mesh the vehicle's object carries itself: the light shape, or the far one of a vehicle put together."""
    return lib["far" if pieces.ROWS in lib["near"] else "light"].data


def _add_parts(scene, sp, lib, col, name):
    root = bpy.data.objects.new(name, None)
    root.empty_display_size = .5
    col.objects.link(root)
    root[build.PROP_KIND], root[build.PROP_UID] = "assembly", f"vehicle {root.name}"
    meta, obs = meta_of(lib), {}
    pivots, doors, at = meta["pivots"], meta["doors"], SP.get(sp["kind"]).pose(sp)
    for level in sorted(k for k in lib if k.startswith("near:")):
        node = level[5:]
        near, light = lib[level], lib.get("light:" + node)
        ob = bpy.data.objects.new(f"{root.name} {node}", (light or near).data)
        ob[PART], ob[build.PROP_KIND], ob[build.PROP_UID] = node, "part", f"vehicle {root.name} {node}"
        col.objects.link(ob)
        ob.parent = root
        ob.location, obs[node] = pivots[node], ob
        _show(ob, near, light or near, light or near)
        if at.get(node) and node in doors:                                             # legs up, body tipped: turned or moved, the shape is at rest
            how, far = doors[node]["how"], doors[node]["far"]
            if how == "slide":
                ob.location = Vector(pivots[node]) + Vector(far) * at[node]
            else:
                ob.rotation_euler = (0.0, -math.radians(far) * at[node], 0.0) if how == "y" else (0.0, 0.0, math.radians(far) * at[node])
    for node, d in doors.items():                                                      # a tailgate goes along with the body it hangs on
        if d.get("on") in obs and node in obs:
            obs[node].parent = obs[d["on"]]
            obs[node].location = Vector(pivots[node]) - Vector(pivots[d["on"]])
    return root


def change(scene, root, **choices) -> dict:
    """Make the vehicle anew with these choices (``core.change``: what no longer fits gives way); it stays where it is. No choices: its
    design's newest shape. Returns the whole text of choices."""
    old = spec(root)
    k = SP.get(old["kind"])
    if k is None or not (SP.design_of(old) or "design" in choices):
        raise ValueError(SP.problems(old)[0])
    sp = SP.change(old, **choices)
    if "design" in choices or any(f.shape for f in map(lambda n: SP.field_of(sp, n), choices) if f is not None) or not choices:
        sp["made"] = SP.version_now(sp)
    _check(sp)
    same = SP.shape_key(sp) == SP.shape_key(old)
    if not same and root.type == "MESH":
        lib = _library(sp)
        level = _slot(root.modifiers[GROUP], "Level").value
        root.data = _own_mesh(lib)
        _show(root, lib["near"], lib["light"], lib["far"])
        _slot(root.modifiers[GROUP], "Level").value = level
    elif not same:
        if any(o.get(build.PROP_KIND) in build.JOINT_KINDS for o in lamps._family(root)):
            raise ValueError("Remove this vehicle's joints first: its parts are made anew")
        bpy.data.batch_remove([o for o in lamps._family(root) if o != root])
        lib = _library(sp, True)
        got = _add_parts(scene, sp, lib, _collection(scene), root.name)
        for o in [o for o in lamps._family(got) if o != got]:
            o.parent = root if o.parent == got else o.parent
            o[build.PROP_UID] = f"vehicle {root.name} {o[PART]}"
        bpy.data.objects.remove(got)
    _paint(root, sp)
    if not same:
        bpy.data.batch_remove([o for o in lamps._family(root) if lamps.GLOW in o or lamps.LIGHT in o or lamps.BEAM in o])
        lamps.add(scene, root, sp["state"], seed=SP.draw(sp["seed"], "flash", root.name))
    elif sp["state"] != old["state"]:
        lamps.set_state(root, sp["state"])
    if not same or sp["paint"] != old["paint"]:
        _logo(scene, root, sp, _library(sp, root.type != "MESH"))
    root[TEXT] = SP.write(sp)
    tidy()
    return sp


def remove(scene, root) -> None:
    """Take the vehicle with its lamps' lights and its logo out of the project; its shape goes when nobody else uses it."""
    bpy.data.batch_remove(lamps._family(root))
    tidy()


def set_state(root, state: str) -> None:
    """Its lamps: one of ``core.STATES``. Keeps it in the vehicle's text."""
    lamps.set_state(root, state)
    root[TEXT] = SP.write({**spec(root), "state": state})


def numbers(sp: dict) -> dict:
    """{property: value} of the paint, the dirt and the number plate: what a vehicle – or a point that puts one down – carries."""
    out = {"fr_v_" + k: tuple(float(c) for c in v) for k, v in paint.numbers(sp).items()}
    t = paint.plate_codes(sp.get("plate", ""))
    d = SP.design_of(sp)
    if d is not None and d.frame is not None:                          # the wheels that throw up dirt: the first, the first driven (a trailer: the middle one), the last
        axles = d.frame.layout(sp).axle_list()
        xs = sorted({axles[0].x, next((a.x for a in axles[1:] if a.driven), axles[len(axles) // 2].x), axles[-1].x}, reverse=True)
        out["fr_v_w1"], out["fr_v_w2"] = tuple(100.0 + x for x in xs) + (0.0,) * (3 - len(xs)), (axles[0].r, 0.0, 0.0)
    return {**out, **{f"fr_v_t{i + 1}": tuple(t[3 * i:3 * i + 3]) for i in range(3)}}


def _paint(root, sp) -> None:
    vals = numbers(sp)
    for ob in _own_objects(root):
        for k, v in vals.items():
            ob[k] = v
        ob.update_tag()


# ---------------------------------------------------------------------------
# the company's logo
# ---------------------------------------------------------------------------

def _logo(scene, root, sp, lib) -> None:
    """The brand kit's logo on both sides of a vehicle in company colours."""
    bpy.data.batch_remove([o for o in lamps._family(root) if LOGO in o])
    pt = sp.get("paint") or {}
    if pt.get("scheme") != "company" or not pt.get("kit"):
        return
    from . import locations
    path = ""
    for folder in locations.paths("brand_kits"):
        kit = brand.load_kit(folder, pt["kit"])
        path = brand.logo_path(folder, kit) if kit is not None else ""
        if path:
            break
    if not path or not os.path.isfile(path):
        return
    img = bpy.data.images.load(path, check_existing=True)
    if not img.packed_file:
        img.pack()
    aspect = img.size[0] / max(1, img.size[1])
    carrier = next(iter(o for o in _own_objects(root) if o.get(PART, "body") == "body"))
    places = meta_of(lib)["logo"]
    shape = lib.get("near") or lib["near:body"]
    if pieces.ROWS in shape:                                          # on the body when it has a place for one, else on the cab
        places = [q for q in places if q[6].startswith("body/")] or places
    for i, (side, x, z, w, h, y, *where) in enumerate(places):
        at = (0.0, 0.0, 0.0)
        if where:
            shape, at = pieces.of_key(where[0]), where[1]
        me = _logo_mesh(shape, img, side, x - at[0], z - at[2], min(w, h * aspect), min(h, w / aspect), y)
        if me is None:
            continue
        ob = bpy.data.objects.new(f"{root.name} logo", me)
        ob[LOGO], ob["fr_kind"], ob.hide_select = 1, lamps.HELPER_KIND, True
        _collection(scene).objects.link(ob)
        ob.parent, ob.location = carrier, at


def _logo_mesh(near, img, side, x, z, w, h, y):
    """A grid laid on the vehicle's side, 2 mm off its skin. Equal ones are shared."""
    name = f"FR vehicle logo {img.name} {near.get(SHAPE) or near[pieces.PIECE]} {side} {w:.3f}"
    key = f"{name} {x} {z}"
    for me in bpy.data.meshes:
        if me.get(LOGO) == key:
            return me
    nx, nz = (24, 8) if y is None else (1, 1)
    u, v = (a.ravel() for a in np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, nz + 1)))
    P = np.stack([x + (u - .5) * w * -side, np.full(len(u), (y or 0) * side + .002 * side), z + (v - .5) * h], 1)
    if y is None:
        me = near.data
        V, T = np.empty(3 * len(me.vertices), np.float32), np.empty(3 * len(me.polygons), np.int32)
        me.vertices.foreach_get("co", V)
        me.loops.foreach_get("vertex_index", T)
        slot = np.empty(len(me.polygons), np.int32)                      # on the paintwork, not over a handle or a grab bar
        me.polygons.foreach_get("material_index", slot)
        T = T.reshape(-1, 3)[slot == me.materials.find("FR vehicle body")]
        cast = BVHTree.FromPolygons(V.reshape(-1, 3).tolist(), T.tolist()).ray_cast
        hit = [cast(Vector((p[0], 3.0 * side, p[2])), Vector((0, -side, 0)))[0] for p in P.tolist()]
        ys = np.array([q.y if q is not None and q.y * side > .5 else np.nan for q in hit])
        if np.isfinite(ys).mean() < .5:                                  # its door stands open: there is no side to put it on
            return None
        mid = np.nanmedian(ys)
        ys = np.where(np.isfinite(ys) & (np.abs(ys - mid) < .12), ys, mid)
        P[:, 1] = ys + .002 * side
    me = bpy.data.meshes.new(name[:60])
    k = nx + 1
    F = [(a, a + 1, a + k + 1, a + k) for j in range(nz) for a in range(j * k, j * k + nx)]
    me.from_pydata(P.tolist(), [], F)
    ix = np.array([i for f in me.polygons for i in f.vertices])
    me.uv_layers.new(name="logo").data.foreach_set("uv", np.stack([u, v], 1)[ix].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(_logo_material(img))
    me[LOGO] = key
    return me


def _logo_material(img):
    name = f"FR vehicle logo {img.name}"
    m = bpy.data.materials.get(name)
    if m is not None and m.get("fr_v") == VERSION:
        return m
    m = m or bpy.data.materials.new(name)
    m["fr_v"] = VERSION
    nt = m.node_tree
    nt.nodes.clear()
    b = _N(nt)
    tex = b.new("ShaderNodeTexImage", extension="CLIP")
    tex.image = img
    b.put(tex.inputs[0], b.new("ShaderNodeUVMap", uv_map="logo").outputs[0])
    p = _surface(b, tex.outputs[0], .3, 0.0, .8, 0.0)
    mx = b.new("ShaderNodeMixShader")
    b.put(mx.inputs[0], tex.outputs[1])
    nt.links.new(b.new("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1])
    nt.links.new(p, mx.inputs[2])
    nt.links.new(mx.outputs[0], b.new("ShaderNodeOutputMaterial").inputs[0])
    return m


# ---------------------------------------------------------------------------
# ready to drive
# ---------------------------------------------------------------------------

HANGS = {"fifth_wheel": "FIFTH_WHEEL", "ball": "TOW_BALL", "drawbar": "EYE"}         # a design's word -> the rig text's


def rig(root) -> dict:
    """The text of ``core/vehicle_rig.py`` (``tasks/0847/RIG-API.md``) for a vehicle in parts: ``vehicle_rig.set_up(scene, root, rig(root))``."""
    if root.type == "MESH":
        raise ValueError("Only a vehicle in parts can drive on its wheels: add it with parts=True")
    sp = spec(root)
    lib = _library(sp, True)
    meta = meta_of(lib)
    uid = {o[PART]: o[build.PROP_UID] for o in _own_objects(root)}
    axles = []
    for i, a in enumerate(meta["axles"]):
        sides = {s: {"wheel": {"parts": [uid[w]], "at": [a["x"], a["y"] if s == "L" else -a["y"], a["r"]], "r": a["r"], "w": a["w"], "axis": [0, 1, 0], "twin": a["twin"]}}
                 for s, w in a["wheels"].items()}
        axles.append({"name": "Front" if i == 0 else "Rear" if len(meta["axles"]) == 2 else f"Axle {i + 1}", "steered": a["steered"], "suspension": "SIMPLE", "sides": sides})
    out = {"format": 1, "name": root.name, "max_steer": math.radians(40), "axles": axles}
    if meta["steer"] and "steer" in uid:
        out["steering_wheel"] = {"parts": [uid["steer"]], "at": list(meta["steer"][0]), "axis": list(meta["steer"][1]), "ratio": 16}
    for how, at in SP.trait(sp, "couplings").items():
        out["coupling"] = {"kind": HANGS[how], "at": list(at), "part": uid["body"]}
    hitch = SP.trait(sp, "hitch")
    if hitch is not None:
        out["hitch"] = {"at": list(hitch[1]), "part": uid["body"], "kind": HANGS[hitch[0]]}
        _trailer_rig(out, sp, meta, uid)
    return out


def _trailer_rig(out, sp, meta, uid) -> None:
    """What a trailer has more (task 0884c): the line it turns about, its drawbar's turning front, its landing legs."""
    from ..core import vehicle_combos
    d = SP.design_of(sp)
    lay = d.frame.layout(sp) if d is not None and d.frame is not None and hasattr(d.frame.layout(sp), "drive") else None
    if lay is None:
        return
    q = vehicle_combos.trailer(lay.drive())
    base = out["hitch"]["at"][0] - (q.bar if q.kind == "drawbar" else 0.0)      # x of the drive's zero
    if q.steering is not None:
        out["max_steer"] = max(a.steer for a in q.axles)
        out["turns_about"] = round(base + vehicle_combos.line_of(q), 5)
    pivots, doors, now = meta["pivots"], meta["doors"], SP.get(sp["kind"]).pose(sp)
    if "dolly" in uid:
        n = len(meta["axles"]) - len(q.axles)
        out["dolly"] = {"parts": [uid["dolly"]], "at": [round(base, 5), 0.0, 0.0], "axles": list(range(n)), "most": q.fold}
        for a in out["axles"][:n]:
            a["steered"] = False
    if "legs" in uid and doors.get("legs", {}).get("how") == "slide":
        out["legs"] = {"parts": [uid["legs"]], "at": list(pivots["legs"]), "way": list(doors["legs"]["far"]), "now": float(now.get("legs", 0.0))}


# ---------------------------------------------------------------------------
# the 3D page
# ---------------------------------------------------------------------------

def web_left_out(scene) -> list:
    """Said under Export: the 3D page does not show these vehicles yet (task 0836h)."""
    from ..core.words import plural
    n = sum(1 for o in vehicles(scene) if o.type == "MESH" and not o.hide_render)
    return [plural(n, "vehicle")] if n else []


WEB_LEFT = web_left_out
