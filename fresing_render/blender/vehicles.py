"""Vehicles made in code, in the scene (task 0836b). The shapes and choices: ``core/vehicles``; for whoever builds on it:
``tasks/0836/VEHICLE-API.md``.

**One vehicle = one object.** Its choices are one short text on it (``TEXT``). Its own mesh is the light shape; a Geometry Nodes
modifier "FR vehicle detail" shows the near, light, distant or far shape by how large the vehicle is in the camera's picture – as an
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
import zlib
from contextlib import contextmanager
from dataclasses import asdict

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector
from mathutils.bvhtree import BVHTree

from ..core import brand, vehicles as core
from ..core.lamps import Lamp, state_levels
from ..core.vehicles import bake, lettering, looks, modular, paint, spec as SP, truck_rig, words
from ..core.vehicles.spots import Spot, fits, points
from . import build, lamps, machine_wear, vehicle_marks, vehicle_paint, vehicle_pieces as pieces, vehicle_room
from .lamps import _N

TEXT = "fr_vehicle"                 # on a vehicle: its choices
SHAPE = "fr_vehicle_shape"          # on its meshes: the choices the shape was made from
PART = "fr_vehicle_part"            # on an object of a vehicle in parts: which one
LOGO = "fr_vehicle_logo"            # on a company logo
COLLECTION = "FR Vehicles"
GROUP = "FR vehicle detail"
LEVELS = {"AUTO": 0, "NEAR": 1, "LIGHT": 2, "FAR": 3, "DISTANT": 4}
DETAIL_VERSION = 10
DISTANT_FROM, DISTANT_TO = 70.0, 250.0
NEAR_TO, LIGHT_TO = 25.0, 120.0     # metres from a 35 mm camera up to which the near and the light shape are shown
VERSION = 9                         # of the materials: raise it when they change (a look's numbers: ``_made_as``)
PAINT = paint.NAMES                 # the properties fr_v_a …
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


def _grouped(b, ng):
    nd = b.new("ShaderNodeGroup")
    nd.node_tree = ng
    return nd


def _surface(b, col, rough, metal, coat, takes, normal=None, coat_normal=None, under=0.0, rusts=True):
    """A Principled surface under the vehicle's age and dirt. ``under`` = 1: what is under the vehicle (its frame, wheels, axles);
    ``rusts``: steel, painted or not."""
    if takes:
        g = _grouped(b, vehicle_paint.dirt_group())
        g.inputs["Frame"].default_value = under
        b.put(g.inputs["Zone"], b.attr("GEOMETRY", "zone"))
        age, rust = g.outputs["Age"], g.outputs["Rust"] if rusts else 0.0
        grey = b.new("ShaderNodeHueSaturation")
        grey.inputs["Saturation"].default_value, grey.inputs["Value"].default_value = .55, 1.12
        b.put(grey.inputs["Color"], col)
        col = _mix(b, b.m("MULTIPLY", age, .75, clamp=True), col, _mix(b, .16, grey.outputs[0], (.55, .54, .50)))
        col = _mix(b, rust, col, (.115, .040, .014))
        d = b.m("MULTIPLY", g.outputs["Dirt"], takes, clamp=True)
        col = _mix(b, d, col, g.outputs["Tone"])
        clean = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, d), b.m("SUBTRACT", 1.0, rust))
        rough = b.m("ADD", b.m("MULTIPLY", clean, b.m("ADD", rough, b.m("MULTIPLY", age, .15))), b.m("MULTIPLY", b.m("SUBTRACT", 1.0, clean), .92))
        metal = b.m("MULTIPLY", clean, metal) if metal else 0.0
        lost = b.m("ADD", b.m("MULTIPLY", b.m("SUBTRACT", 1.0, clean), 1.8), b.m("MULTIPLY", age, .75))
        coat = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, lost, clamp=True), coat) if coat else 0.0
    kw = {"Base Color": col, "Roughness": rough, "Metallic": metal, "Coat Weight": coat, "Coat Roughness": .03}
    if normal is not None:
        kw["Normal"] = normal
    if coat_normal is not None:
        kw["Coat Normal"] = coat_normal
    p = b.new("ShaderNodeBsdfPrincipled")
    for k, v in kw.items():
        b.put(p.inputs[k], v)
    return p.outputs[0]


def _painted(b, cloth=0.0):
    """The vehicle's paint at a part's own place in it."""
    g = _grouped(b, vehicle_paint.paint_group())
    b.put(g.inputs["Zone"], b.attr("GEOMETRY", "zone"))
    g.inputs["Cloth"].default_value = cloth
    return g.outputs


def _grain(b, scale, strength, distance, detail=1.0):
    no = b.new("ShaderNodeTexNoise")
    b.put(no.inputs["Vector"], b.attr("GEOMETRY", "rest", "Vector"))
    no.inputs["Scale"].default_value, no.inputs["Detail"].default_value = scale, detail
    bp = b.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = strength, distance
    b.put(bp.inputs["Height"], no.outputs[0])
    return bp.outputs[0]


def _signs(name="FR vehicle plate signs", picture=paint.glyph_picture):
    """The picture of the plates' letters and digits."""
    img = bpy.data.images.get(name)
    if img is None or img.get("fr_v") != VERSION:
        a = picture()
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


def _ink(b):
    """What one can read on the paint here: white, on a light one near black (where both stand out about as much: as ``vehicle_marks.ink`` picks the mark)."""
    return _mix(b, b.m("GREATER_THAN", b.v("DOT_PRODUCT", _painted(b)["Color"], (.2126, .7152, .0722)), .20), (.80, .80, .79), (.010, .011, .013))


def _number(b):
    """The vehicle's typed text on an empty strip (``core/vehicles/words.py``) -> its colour, how much of it is ink."""
    u, v, _ = b.split(b.new("ShaderNodeUVMap", uv_map="plate").outputs[0])
    from .vehicle_paint import _Calc
    k = _Calc(b)
    code = k.floor(v)
    up = k.fract(v)
    ink = k.sub(code, k.mul(k.floor(k.div(code, 4.0)), 4.0))
    left = k.sub(k.floor(k.div(code, 4.0)), k.mul(k.floor(k.div(code, 8.0)), 2.0))
    source = k.sub(k.floor(k.div(code, 8.0)), k.mul(k.floor(k.div(code, 32.0)), 4.0))
    room = k.floor(k.div(code, 32.0))
    val = [0.0] * 6
    for s, (one, two) in enumerate((("y1", "y2"), ("y3", "y4"), ("z1", "z2"), ("z3", "z4"))):
        on = b.m("COMPARE", source, float(s), .1)
        for j, c in enumerate((*b.split(_own(b, one)), *b.split(_own(b, two)))):
            val[j] = k.add(val[j], k.mul(c, on))
    long = val[5]
    tight = b.m("MINIMUM", 1.0, k.div(room, k.either(long, 1.0)))              # a text longer than its strip is made narrower
    t = k.add(k.div(u, tight), k.mul(k.no(left), long, .5))
    i = k.floor(t)
    word, four = k.floor(k.div(i, 4.0)), 0.0
    for j in range(5):
        four = k.add(four, k.mul(val[j], b.m("COMPARE", word, float(j), .1)))
    at, sign = k.sub(i, k.mul(word, 4.0)), 0.0
    for j in range(4):
        whole = float(words.BASE ** (3 - j))
        n = k.floor(k.div(four, whole))
        sign = k.add(sign, k.mul(k.sub(n, k.mul(k.floor(k.div(n, float(words.BASE))), float(words.BASE))), b.m("COMPARE", at, float(j), .1)))
    P = b.new("ShaderNodeCombineXYZ")
    b.put(P.inputs[0], k.div(k.add(sign, b.m("MINIMUM", k.either(k.fract(t), .02), .98)), float(words.BASE)))
    b.put(P.inputs[1], k.div(k.sub(up, .02), .96))
    tex = b.new("ShaderNodeTexImage", interpolation="Linear", extension="EXTEND")
    tex.image = _signs("FR vehicle number signs", words.signs_picture)
    b.put(tex.inputs[0], P.outputs[0])
    on = k.mul(b.step(tex.outputs[0], .44, .56), k.between(t, 0.0, long))
    col = _mix(b, k.gt(ink, .5), _ink(b), _mix(b, k.gt(ink, 1.5), (.80, .80, .79), (.010, .011, .013)))
    return col, on


def _made_as(key: str) -> int:
    """What a material was made with: ``VERSION`` and the look's own numbers, so that a look that gets better needs no other line changed."""
    more = vehicle_room.stamp(key)
    return zlib.crc32(repr((VERSION, looks.row(key), *([more] if more else []))).encode()) & 0x7fffffff


def material(key: str):
    """The vehicle material ``key`` (``core/vehicles/looks.KEYS``)."""
    name = "FR vehicle " + key
    m = bpy.data.materials.get(name)
    if m is not None and m.get("fr_v") == _made_as(key):
        return m
    m = m or bpy.data.materials.new(name)
    m["fr_v"] = _made_as(key)
    nt = m.node_tree
    nt.nodes.clear()
    b = _N(nt)
    out = b.new("ShaderNodeOutputMaterial").inputs[0]
    if key in vehicle_room.KINDS:                                  # what one sees from half a metre inside a car (task 0905h)
        nt.links.new(vehicle_room.surface(b, key), out)
        m.diffuse_color = (*(looks.GLASS.get(key) or looks.PLAIN[key][0]), 1)
        return m
    if key in looks.GLASS:
        m.diffuse_color = (.05, .06, .07, 1)
        fr = b.new("ShaderNodeFresnel")
        fr.inputs["IOR"].default_value = 1.52 if key in ("glass", "pane") else 1.45
        if key == "pane":                                          # seen from inside too: Cycles turns the IOR round on a back face, which made it a mirror and the cab dark
            back = b.new("ShaderNodeNewGeometry").outputs["Backfacing"]
            b.put(fr.inputs["IOR"], b.m("ADD", b.m("MULTIPLY", back, 1 / 1.52 - 1.52), 1.52))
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
    elif key in looks.COLOURED:
        g = _painted(b)
        lumps, grain = _grain(b, *looks.GRAIN[key]) if key in looks.GRAIN else None, _grain(b, 210.0, .035, .0015)
        got = _surface(b, g["Color"], g["Rough"], g["Metallic"], g["Coat"], 1.0, normal=lumps, coat_normal=lumps or grain)
        got = machine_wear.over(b, key, got, g["Color"], g["Rough"], g["Metallic"], g["Coat"], lumps or grain, lumps)
        m.diffuse_color = (.8, .8, .8, 1)
    elif key == "tarp":                                          # a curtain: the paint's colours on coated cloth
        g = _painted(b, 1.0)
        got = _surface(b, g["Color"], .46, 0.0, .12, 1.0, normal=_grain(b, 9.0, .05, .004, 3.0), rusts=False)
        m.diffuse_color = (.8, .8, .8, 1)
    elif key == "marking":
        got = _surface(b, _ink(b), .34, 0.0, .5, .8, rusts=False)
    elif key == "number":
        col, on = _number(b)
        mx = b.new("ShaderNodeMixShader")
        b.put(mx.inputs[0], on)
        nt.links.new(b.new("ShaderNodeBsdfTransparent").outputs[0], mx.inputs[1])
        nt.links.new(_surface(b, col, .34, 0.0, .5, .8, rusts=False), mx.inputs[2])
        got = mx.outputs[0]
        m.diffuse_color = (.8, .8, .8, 0)
    elif key == "plate":
        got = _surface(b, _plate(b), .32, 0.0, .3, .35)
        m.diffuse_color = (.8, .8, .78, 1)
    elif key == "rubber":
        grain = _grain(b, 60.0, .10, .001, 4.0)
        got = _surface(b, (.018, .018, .019), .72, 0.0, 0.0, .5, normal=grain, under=1.0, rusts=False)
        got = machine_wear.over(b, key, got, (.018, .018, .019), .72, 0.0, 0.0, normal=grain)
        m.diffuse_color = (.02, .02, .02, 1)
    else:
        c, rough, metal, coat, takes = looks.PLAIN[key]
        m.diffuse_color = (*c, 1)
        own = looks.OWN.get(key)
        if own:                                                   # the frame, the wheels, the body's edges: painted when the vehicle says so
            on, tone = vehicle_paint._tell(b, own)
            if own == "ce":
                on = b.m("MULTIPLY", on, b.m("COMPARE", b.attr("GEOMETRY", "zone"), 1.5, 1.0))
            c, metal = _mix(b, on, c, tone), b.m("MULTIPLY", b.m("SUBTRACT", 1.0, on), float(metal))
            coat = b.m("ADD", b.m("MULTIPLY", on, .6), b.m("MULTIPLY", b.m("SUBTRACT", 1.0, on), float(coat)))
        grain = _grain(b, *looks.GRAIN[key]) if key in looks.GRAIN else None
        got = _surface(b, c, rough, metal, coat, takes, normal=grain, under=float(key in looks.UNDER), rusts=key in looks.UNDER)
        if key in looks.EMIT:
            got.node.inputs["Emission Color"].default_value, got.node.inputs["Emission Strength"].default_value = (*c, 1), looks.EMIT[key]
        elif key in machine_wear.KEYS:
            got = machine_wear.over(b, key, got, c, rough, metal, coat, normal=grain)
        if key == "milk":                                        # a sheet has two faces: each lets two thirds on, half of it scattered
            for shader, share in (("ShaderNodeBsdfTranslucent", .33), ("ShaderNodeBsdfTransparent", .50)):
                s, mx = b.new(shader), b.new("ShaderNodeMixShader")
                b.put(s.inputs["Color"], tuple(min(1.0, q * 1.2) for q in c))
                b.put(mx.inputs[0], share)
                nt.links.new(got, mx.inputs[1])
                nt.links.new(s.outputs[0], mx.inputs[2])
                got = mx.outputs[0]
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
    g = _grouped(b, vehicle_paint.paint_group())
    b.put(g.inputs["Zone"], b.m("MULTIPLY", zone, 8.0))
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
    for i in range(3) if "tie" in a else ():                     # a cab's springs and hoses: how each point follows it (``vehicle_cab.py``)
        _attribute(me, f"tie{i}", "FLOAT_VECTOR", "POINT", a["tie"][:, i])
    if np.isin(a["mat"], [looks.KEYS.index("plate"), looks.KEYS.index("number")]).any():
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


KNOWN: dict = {}                     # shape key -> {level: object name}: where to look first (25,000 objects: 0.05 s less for each vehicle)
ON_WHEELS = " on wheels"           # ends the shape key of a transporter that drives (transporter.py)


def _made(sp, split=False) -> dict:
    """``_library`` as far as it is there: only looks (a mouse move, a drag)."""
    key = SP.shape_key(sp) + (" parts" if split else "")
    return {o[PART + "_level"]: o for o in bpy.data.objects if o.get(SHAPE) == key and o.library is None}


def _library(sp, split=False) -> dict:
    """The shape's objects, made once a project and in no scene: {"near", "light", "distant", "far"} – in parts {"near:<part>", …}. In full detail (``SP.is_full``)
    "near" is the shape of the level "Full"."""
    key = SP.shape_key(sp) + (" parts" if split else "")
    got = {level: bpy.data.objects.get(n) for level, n in KNOWN.get(key, {}).items()}
    if not got or not all(o is not None and o.get(SHAPE) == key and o.get(PART + "_level") == level for level, o in got.items()):
        got = _made(sp, split) or _make(sp, key, split)
    if not any(k.partition(":")[0] == "near" for k in got) and not SP.is_full(sp):     # opened with this one in full detail only: Blender saves what is in use
        got = {**got, **pieces.library(sp, key, split, got)}
    if SP.is_full(sp) and not any(k.partition(":")[0] == "full" for k in got):         # beside the others: the light and the far one stay in use
        got = {**got, **pieces.full_library(sp, key, split, got)}
    if SP.is_full(sp):
        got = {**got, **pieces.carried(key, got)}
    KNOWN[key] = {level: o.name for level, o in got.items()}
    return _best(sp, got)


def _best(sp, lib: dict) -> dict:
    """The library of a vehicle as it is to be shown (task 1017a): in full detail the shapes of "Full" stand for the near ones."""
    if not SP.is_full(sp):
        return {k: o for k, o in lib.items() if k.partition(":")[0] not in ("full", "carry")}
    out = {k: o for k, o in lib.items() if k.partition(":")[0] in ("light", "distant", "far")}
    for k, o in lib.items():
        if k.partition(":")[0] == "full":
            out[k.replace("full", "near", 1)] = o
    for k, o in lib.items():
        if k.partition(":")[0] == "carry":                                    # (a vehicle in one piece: its far shape is what its own object holds)
            out[k.replace("carry", "light", 1) if ":" in k else "carry"] = o
    return dict(sorted(out.items(), key=lambda q: not q[0].startswith("near")))   # (``meta_of`` asks the first)


def _make(sp, key, split) -> dict:
    if SP.design_of(sp).frame is not None:
        return pieces.library(sp, key, split)
    data = bake.cached(sp, _folder(), split)
    meta, title = data["meta"], SP.design_of(sp).title
    every, got = _lamps(meta), {}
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
    for name in (COLLECTION, lamps.COLLECTION):                        # the emptied ones of ``apart``
        top = bpy.data.collections.get(name)
        for c in list(top.children) if top is not None and top.library is None else ():
            if not c.objects and not c.children:
                bpy.data.collections.remove(c)
    used = {o.data.get(SHAPE) for o in bpy.data.objects if o.type == "MESH" and SHAPE not in o and o.data.get(SHAPE)}
    gone = [o for o in bpy.data.objects if SHAPE in o and o[SHAPE] not in used and o.library is None]
    rich = [o for o in bpy.data.objects if SHAPE in o and o not in gone and o.library is None and o[PART + "_level"].partition(":")[0] in ("full", "carry")]
    if rich:                                                           # full detail nobody shows any more (task 1017a): it is large
        shown = {_slot(o.modifiers[GROUP], "Near").value for o in bpy.data.objects if SHAPE not in o and o.type == "MESH" and o.modifiers.get(GROUP) is not None}
        worn = {o.data for o in bpy.data.objects if SHAPE not in o and o.type == "MESH"}
        gone += [o for o in rich if o not in shown and o.data not in worn]
    n, images = len({o[SHAPE] for o in gone}), set()
    meshes = {o.data for o in gone}
    glows = {bpy.data.meshes.get(str(me.get(lamps.GLOW, ""))) for me in meshes} - {None}
    mats = {m for me in meshes for m in me.materials if m is not None and " far" in m.name}
    if gone:
        bpy.data.batch_remove(gone)
        for what in (lambda: [d for d in meshes | glows if d.users == 0], lambda: [m for m in mats if m.users == 0]):
            went = what()
            if went:
                images |= {nd.image for m in went if m in mats for nd in m.node_tree.nodes if nd.bl_idname == "ShaderNodeTexImage"}
                bpy.data.batch_remove(went)
        went = [i for i in images if i is not None and i.users == 0]
        if went:
            bpy.data.batch_remove(went)
        pieces.tidy()
    return n


# ---------------------------------------------------------------------------
# which level is shown
# ---------------------------------------------------------------------------

def node_group(film=False):
    """"FR vehicle detail": Near, Light, Distant or Far by how large the vehicle is in the camera's picture, or as ``Level`` says."""
    name = GROUP + " film" if film else GROUP
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get("fr_version") == DETAIL_VERSION:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        for n in ("Near", "Light", "Far"):
            ng.interface.new_socket(n, in_out="INPUT", socket_type="NodeSocketObject")
        ng.interface.new_socket("Level", in_out="INPUT", socket_type="NodeSocketInt")
        for n, v in (("Near to", NEAR_TO), ("Light to", LIGHT_TO)):
            ng.interface.new_socket(n, in_out="INPUT", socket_type="NodeSocketFloat").default_value = v
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    # Append only. Existing modifiers have no Distant, and retain their 120 m switch.
    if "Distant" not in ng.interface.items_tree:
        ng.interface.new_socket("Distant", in_out="INPUT", socket_type="NodeSocketObject")
        ng.interface.new_socket("Distant to", in_out="INPUT", socket_type="NodeSocketFloat")
        ng.interface.new_socket("Film", in_out="INPUT", socket_type="NodeSocketInt")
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
    if film:
        # No camera dependency while playing. Parked vehicles need no
        # geometry update just because the camera moved.
        auto = gi["Film"]
    else:
        cam = n("GeometryNodeInputActiveCamera").outputs[0]
        at = n("GeometryNodeObjectInfo", {"Object": cam}, transform_space="RELATIVE").outputs["Location"]
        dist = n("ShaderNodeVectorMath", {0: at}, operation="LENGTH").outputs["Value"]
        proj = n("GeometryNodeCameraInfo", {"Camera": cam}).outputs["Projection Matrix"]
        px = math_("ABSOLUTE", n("FunctionNodeSeparateMatrix", {0: proj}).outputs[0])
        # a long lens brings it nearer: metres as a 35 mm lens would see them
        seen = math_("DIVIDE", math_("MULTIPLY", dist, 2 * 35.0 / 36.0), math_("MAXIMUM", px, 1e-3))
        auto = math_("ADD", 1.0, math_("ADD", math_("GREATER_THAN", seen, gi["Near to"]), math_("GREATER_THAN", seen, gi["Light to"])))
        between = math_("MULTIPLY", math_("GREATER_THAN", seen, gi["Light to"]), math_("LESS_THAN", seen, gi["Distant to"]))
        auto = math_("ADD", auto, between)  # 4 = Distant, 3 stays Far
    fixed = math_("GREATER_THAN", gi["Level"], .5)
    level = math_("ADD", math_("MULTIPLY", fixed, gi["Level"]), math_("MULTIPLY", math_("SUBTRACT", 1.0, fixed), auto))
    shown = gi["Geometry"]
    for name, k in (("Near", 1.0), ("Light", 2.0), ("Far", 3.0), ("Distant", 4.0)):
        oi = n("GeometryNodeObjectInfo", {"Object": gi[name], "As Instance": True}, transform_space="ORIGINAL")
        shown = n("GeometryNodeSwitch", {0: n("ShaderNodeMath", {0: level, 1: k, 2: .1}, operation="COMPARE").outputs[0], 1: shown, 2: oi.outputs["Geometry"]}, input_type="GEOMETRY").outputs[0]
    n("NodeGroupOutput", {0: shown})
    for i, nd in enumerate(N):
        nd.location = (190 * (i % 8), -160 * (i // 8))
    ng["fr_version"] = DETAIL_VERSION
    return ng


def _slot(mod, name):
    it = next(i for i in mod.node_group.interface.items_tree if i.name == name and getattr(i, "in_out", "") == "INPUT")
    return getattr(mod.properties.inputs, it.identifier)


def _show(ob, near, light, far, distant=None) -> None:
    mod = ob.modifiers.get(GROUP) or ob.modifiers.new(GROUP, "NODES")
    film = mod.node_group and mod.node_group.get("fr_version") == DETAIL_VERSION and _slot(mod, "Film").value
    mod.node_group = node_group(film=bool(film))
    if film:
        _slot(mod, "Film").value = LEVELS["NEAR"]  # new dimensions, measured at the next Build
    for name, o in (("Near", near), ("Light", light), ("Far", far)):
        _slot(mod, name).value = o
    _slot(mod, "Distant").value = distant
    _slot(mod, "Distant to").value = DISTANT_TO if distant else 0
    _slot(mod, "Light to").value = DISTANT_FROM if distant else LIGHT_TO
    mod.show_expanded = False


def set_level(root, level: str = "AUTO") -> None:
    """Which shape is drawn: "AUTO" by size in the picture, or always "NEAR", "LIGHT", "DISTANT", "FAR"."""
    for ob in _own_objects(root):
        mod = ob.modifiers.get(GROUP)
        if mod is not None:
            choice = LEVELS[level]
            if level == "DISTANT" and (mod.node_group.get("fr_version") != DETAIL_VERSION or not _slot(mod, "Distant").value):
                choice = LEVELS["NEAR"]
            if level == "FAR" and PART in ob:
                choice = LEVELS["LIGHT"]
            _slot(mod, "Level").value = choice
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
        keys: dict = {}
        for o in lib:
            keys.setdefault((o[SHAPE], o[PART + "_level"].partition(":")[2]), []).append(o)      # (near and light – and full)
        for v in vehicles(scene):
            for o in _own_objects(v):
                if any(pieces.stands_at(ob, at, c, o) for c in keys.get((o.data.get(SHAPE), o.get(PART, "")), ())):
                    return v
        from . import transporter
        return transporter.of_hit(scene, ob, matrix)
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


LOOSE: dict = {}                     # "col": where new vehicles go while many are made


@contextmanager
def apart(scene, name: str = ""):
    """While many vehicles are made: they and their lamps go into collections of their own that no scene shows yet, and come into the scene
    in one go at the end. (Each object put into a shown collection makes Blender look at the whole scene: 2.5 ms in a model of 25,000 parts,
    and a vehicle is eight objects.)"""
    a, b = (bpy.data.collections.new(f"{c} {name}".strip()) for c in (COLLECTION, lamps.COLLECTION))
    top, under = _collection(scene), lamps._collection(scene)
    LOOSE["col"], lamps.LOOSE["col"] = a, b
    try:
        yield
    finally:
        LOOSE.clear()
        lamps.LOOSE.clear()
        for col, to in ((a, top), (b, under)):
            if col.objects:
                to.children.link(col)
            else:
                bpy.data.collections.remove(col)


def solid(ob, levels=("light", "near")) -> list | None:
    """[(library object, 4 x 4 in ``ob``'s own coordinates)] of the shapes this vehicle or part of one shows, its light level: what stands, drives and is
    in the way (an instance has no mesh of its own to ask). None = ``ob`` is no such object. ``levels``: the first there is of these."""
    if ob.type != "MESH" or ob.data is None or not ob.data.get(SHAPE) or ob.modifiers.get(GROUP) is None:
        return None
    if ON_WHEELS in ob.data[SHAPE]:                                        # a transporter that drives: the plain slabs and drums it carries itself
        return [(ob, np.eye(4))]
    sp = spec(of(ob))
    lib, part = _made(sp, PART in ob), ob.get(PART, "")
    c = next((lib[k] for k in (f"{n}:{part}" if part else n for n in levels) if k in lib), None)
    if c is None:
        return []
    if pieces.ROWS not in c:
        return [(c, np.eye(4))]
    lv = c[PART + "_level"].partition(":")[0]
    have = {o[pieces.PIECE]: o for o in bpy.data.objects if o.get(pieces.PIECE) and o.library is None and o.get(PART + "_level") == {"full": "near"}.get(lv, lv)}
    return [(have[key], P) for key, P in pieces.places(c) if key in have]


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
            for level in ("near", "light", "distant", "full"):
                for shape, P in solid(o, (level,)) or []:
                    if shape == ob:
                        off = float(np.abs(W @ P - M).max())
                        if best is None or off < best[0]:
                            best = (off, o)
    if best is not None and best[0] < 1e-3:
        return best[1]
    if pieces.PIECE not in ob:
        return None
    top = of_hit(scene, ob, matrix)                                        # a transporter that drives: its wheels stand where its table says
    return next((o for o in _own_objects(top) if o.get(PART) == "body"), None) if top is not None else None


def _collection(scene):
    if LOOSE:
        return LOOSE["col"]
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
    state_levels(sp["state"])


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
        _show(root, lib["near"], lib["light"], lib["far"], lib.get("distant"))
    root.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z")
    _paint(root, sp, lib)
    lamps.add(scene, root, sp["state"], seed=SP.draw(sp["seed"], "flash", name), lights=lights,
              family=None if parts else [root])
    _logo(scene, root, sp, lib, new=True)
    root[TEXT] = SP.write(sp)
    if sp.get("crane_pose") == "moving":
        from . import loader_crane
        loader_crane.follow(scene, root)
    return root


def _own_mesh(lib):
    """The mesh the vehicle's object carries itself: the light shape, or the far one of a vehicle put together."""
    return (lib.get("carry") or lib["far" if pieces.ROWS in lib["near"] else "light"]).data


def turned(how: str | tuple | list, far: float, share: float) -> tuple:
    """The angles of a part that is ``share`` open about its hinge, as ``core/vehicles/parts.opened`` turns it."""
    if how == "spin":
        return tuple(Matrix.Rotation(2 * math.pi * far[0] * share, 3, Vector(far[1:])).to_euler())
    a = math.radians(far) * share
    if not isinstance(how, str):
        return tuple(Matrix.Rotation(a, 3, Vector(how)).to_euler())
    return {"x": (a, 0.0, 0.0), "y": (0.0, -a, 0.0)}.get(how, (0.0, 0.0, a))


def _hung(sp, lib) -> dict:
    """{part: (the part it hangs on, "" = the vehicle itself; its place there; how it is turned)} as the choices say."""
    meta = meta_of(lib)
    pivots, doors, at = meta["pivots"], meta["doors"], SP.trait(sp, "pose")
    nodes = sorted(k[5:] for k in lib if k.startswith("near:"))
    above = {**{n: d.get("on") for n, d in doors.items()}, **meta.get("on", {})}      # a tailgate goes along with the body it hangs on, a wheel with its half of the bus
    out = {}
    for n in nodes:
        d, share, on = doors.get(n, {}), at.get(n, 0), above.get(n) if above.get(n) in nodes else ""
        loc, turn = Vector(pivots[n]) - Vector(pivots[on] if on else (0, 0, 0)), (0.0, 0.0, 0.0)
        if d and share:                                                               # legs up, body tipped: turned or moved, the shape is at rest
            if d["how"] == "slide":
                loc += Vector(d["far"]) * share
            else:
                turn = turned(d["how"], d["far"], share)
        out[n] = on, loc, turn
    return out


def _add_parts(scene, sp, lib, col, name):
    root = bpy.data.objects.new(name, None)
    root.empty_display_size = .5
    col.objects.link(root)
    root[build.PROP_KIND], root[build.PROP_UID] = "assembly", f"vehicle {root.name}"
    _fit_parts(root, sp, lib, col, {}, {})
    return root


def _moves(o, what: str) -> bool:
    """Is its "location" or "rotation" keyed or driven?"""
    ad = o.animation_data
    if ad is None:
        return False
    if any(c.data_path.startswith(what) for c in (*lamps._curves(o), *ad.drivers)):
        return True
    from bpy_extras import anim_utils

    def moves(strips):
        for strip in strips:
            if strip.type == "META" and moves(strip.strips):
                return True
            if strip.action is not None:
                bag = anim_utils.action_get_channelbag_for_slot(strip.action, strip.action_slot)
                if bag and any(c.data_path.startswith(what) for c in bag.fcurves):
                    return True
        return False

    return any(moves(t.strips) for t in ad.nla_tracks)


def _show_all(rows, level):
    """Connect all detail levels before swapping meshes. A refused connection restores even the earlier parts."""
    previous = []
    try:
        for ob, near, light, far, distant in rows:
            mod = ob.modifiers.get(GROUP)
            if mod is not None:
                keys = ("Near", "Light", "Far", "Level", "Light to")
                if mod.node_group.get("fr_version") == DETAIL_VERSION:
                    keys += ("Distant", "Distant to", "Film")
                previous.append((mod, mod.node_group, {k: _slot(mod, k).value for k in keys}))
            _show(ob, near, light, far, distant)
            choice = LEVELS["NEAR"] if level == LEVELS["DISTANT"] and not distant else level
            _slot(ob.modifiers[GROUP], "Level").value = choice
    except Exception:
        for mod, group, slots in previous:
            mod.node_group = group
            for k, v in slots.items():
                _slot(mod, k).value = v
        raise


def _fit_parts(root, sp, lib, col, have: dict, was: dict) -> None:
    """The parts of the shape under ``root``. ``have``: {part: object} that stay the same thing and get the new shape – their keys, drivers and what
    hangs on them stay with them (task 0968); ``was``: where ``_hung`` had them, so a part turned by hand stays turned."""
    obs, hung = {}, _hung(sp, lib)
    if not hung:
        raise ValueError("The new vehicle has no parts")
    level = next((_slot(o.modifiers[GROUP], "Level").value for o in have.values() if o.modifiers.get(GROUP) is not None), 0)
    rows, added = [], []
    try:
        for node in hung:
            near = lib["near:" + node]
            light = lib.get("light:" + node) or near
            ob = have.get(node)
            if ob is None:
                ob = bpy.data.objects.new(f"{root.name} {node}", light.data)
                added.append(ob)
                col.objects.link(ob)
            obs[node] = ob
            shown = None if node == "cab_links" else light             # (in traffic nobody looks under a cab)
            rows.append((ob, near, shown, shown, lib.get("distant:" + node)))
        _show_all(rows, level)
    except Exception:
        if added:
            bpy.data.batch_remove(added)
        raise
    for node, (ob, near, light, _far, _distant) in zip(hung, rows):
        ob.data = (light or near).data
        ob[PART], ob[build.PROP_KIND], ob[build.PROP_UID] = node, "part", f"vehicle {root.name} {node}"
    for node, (on, loc, turn) in hung.items():
        ob, new = obs[node], node not in have
        on = obs[on] if on else root
        if ob.parent != on:
            ob.parent = on
            ob.matrix_parent_inverse = Matrix.Identity(4)
        if build.PROP_CAD_BASIS in ob:                                                  # (else a joint taken off later puts it where the old shape had it)
            build.set_mat(ob, build.PROP_CAD_BASIS, Matrix.Translation(loc) @ Euler(turn).to_matrix().to_4x4())
        if new or node not in was:
            ob.location, ob.rotation_euler = loc, turn
            continue
        _on0, loc0, turn0 = was[node]
        if (loc - loc0).length > 1e-6:
            if _moves(ob, "location"):                                                  # (its keys count from where it hung)
                ob.delta_location = Vector(ob.delta_location) + loc - loc0
            else:
                ob.location = Vector(ob.location) + loc - loc0
        if max(abs(a - b) for a, b in zip(turn, turn0)) > 1e-6 and not _moves(ob, "rotation"):
            q = Euler(turn).to_quaternion() @ Euler(turn0).to_quaternion().inverted() @ ob.matrix_basis.to_quaternion()
            mode, ob.rotation_mode = ob.rotation_mode, "QUATERNION"
            ob.rotation_quaternion = q
            ob.rotation_mode = mode
        if build.PROP_REST_BASIS in ob:
            build.set_mat(ob, build.PROP_REST_BASIS, Matrix.Translation(loc) @ Euler(turn).to_matrix().to_4x4())
    if "cab_links" in obs and "cab" in obs:                            # its springs, dampers and hoses follow the cab (task 0886)
        from . import vehicle_cab
        pivots = meta_of(lib)["pivots"]
        vehicle_cab.tie(obs["cab_links"], obs["cab"], [a - b for a, b in zip(pivots["cab"], pivots["cab_links"])])


def _other_parts(scene, root, old: dict, sp: dict, lib) -> None:
    """A vehicle in parts gets another shape: a part both have stays the same object."""
    from . import vehicle_loads
    own, _others = vehicle_loads.split(root)
    was = _made(old, True)                                             # (its shape stands in the project; a design that is gone is not made again)
    was = _hung(old, _best(old, was)) if was else {}
    have = {o[PART]: o for o in own if PART in o and "near:" + o[PART] in lib}
    gone = [o for o in own if o != root and have.get(o.get(PART)) != o]
    _fit_parts(root, sp, lib, _collection(scene), have, was)
    if gone:
        bpy.data.batch_remove(gone)


def _nodes(sp: dict) -> set:
    """The names of the parts the vehicle ``sp`` has, without making anything in the project."""
    d = SP.design_of(sp)
    if d.frame is None:
        return {k[5:] for k in bake.cached(sp, _folder(), True) if k.startswith("near:")}
    from ..core.vehicles import assembly
    lay, top = d.frame.layout(sp), SP.FULL if SP.is_full(sp) else "near"
    w = assembly.put_together(modular.pieces_at(d.frame.drawn(sp, True), top), lay.axle_list(), lay.size(), *d.frame.limits, _folder(), True, top)
    return set(w.rows)


def lost(jobs) -> list:
    """What cannot be carried over when each ``root`` of ``jobs`` = [(root, spec)] becomes that vehicle, a line for each: a part that is keyed, driven or
    carries something, and that the new shape has not. Its shape must be on the disk (``vehicle_ahead``)."""
    from . import vehicle_loads
    out, rows = [], []
    for root, sp in jobs:
        if root.type == "MESH" or (SP.shape_key(sp), SP.is_full(sp)) == (SP.shape_key(spec(root)), SP.is_full(spec(root))):
            continue
        own, others = vehicle_loads.split(root)
        parts = {o: o[PART] for o in own if PART in o}
        rows.append((root, sp, parts, {parts[o.parent] for o in others if o.parent in parts}))
    ties = [c.target for _o, c in vehicle_loads.held({o for r in rows for o in r[2]})] if rows else []
    links = {}
    if rows:
        # Blender knows which IDs point here, including drivers on data blocks outside the scene.
        targets = {o for _, _, parts, _ in rows for o in parts}
        for target, owners in bpy.data.user_map(subset=targets).items():
            for owner in owners:
                if isinstance(owner, bpy.types.Camera) and owner.dof.focus_object == target:
                    links.setdefault(target, set()).add(f"camera '{owner.name}' loses its focus object")
                ad = getattr(owner, "animation_data", None)
                if ad and any(t.id == target for c in ad.drivers for v in c.driver.variables for t in v.targets):
                    links.setdefault(target, set()).add(f"a driver on '{owner.name}' loses its target")
    for root, sp, parts, hung in rows:
        incoming = {n: sorted(links[o]) for o, n in parts.items() if o in links}
        hung = hung | {parts[t] for t in ties if t in parts}
        keyed = {n for o, n in parts.items() if _moves(o, "")}
        affected = hung | keyed | incoming.keys()
        if not affected:
            continue
        gone = affected - _nodes(sp)
        for n in sorted(gone):
            out.append(f"'{root.name}' will have no part '{n.replace('_', ' ')}': " + " and ".join(
                [t for t, on in (("its movement goes", n in keyed), ("what is on it hangs on the vehicle from then on", n in hung)) if on] + incoming.get(n, [])))
    return out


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
    return become(scene, root, sp)


def become(scene, root, sp: dict, last: bool = True) -> dict:
    """The vehicle turned into another one, of whatever kind: its place and its top object stay (task 0836g). ``last`` False: call
    ``lamps.refresh(scene, <all their carriers>)`` and ``tidy()`` after the last of many. Returns its whole text of choices."""
    old = spec(root)
    _check(sp)
    same = SP.shape_key(sp) == SP.shape_key(old) and SP.is_full(sp) == SP.is_full(old)
    if any(o.get(PART) == "wheels" for o in lamps._family(root)):
        from . import transporter
        if not same and sp["kind"] == old["kind"]:
            # The moving bed uses a separate builder. Resolve its parts and hinges before it releases the old ones.
            _nodes(sp)
            transporter.machine({TEXT: SP.write(sp)})
        return transporter.become(scene, root, sp)
    split = root.type != "MESH"
    if SP.shape_key(sp) != SP.shape_key(old) and split and any(o.get(build.PROP_KIND) in build.JOINT_KINDS for o in lamps._family(root)):
        raise ValueError("Remove this vehicle's joints first: its parts are made anew")
    # Finish every mesh (including the last logo) and resolve the choices before touching the old objects.
    lib = _library(sp, split)
    text, vals = SP.write(sp), numbers(sp, lib)
    kit = sp["paint"].get("kit")
    sent = getattr(kit, "picture", None) is not None
    marks = sent or not same or any(sp.get(k) != old.get(k) for k in ("paint", "mark", "word"))
    kept = None
    if marks and kit and not sent and kit == old["paint"].get("kit") and vehicle_marks.choice(old) in (None, "logo"):
        kept = _packed_logo(root)
    logos = list(_logo_shapes(sp, lib, kept)) if marks else []
    if not same and split:
        _other_parts(scene, root, old, sp, lib)
    elif not same:
        level = _slot(root.modifiers[GROUP], "Level").value
        _show_all([(root, lib["near"], lib["light"], lib["far"], lib.get("distant"))], level)
        root.data = _own_mesh(lib)
    _apply_paint(root, vals)
    if not same:
        family, gone = lamps._family(root), []
        for i in range(len(family) - 1, -1, -1):
            if any(k in family[i] for k in (lamps.GLOW, lamps.LIGHT, lamps.BEAM)):
                gone.append(family.pop(i))
        if gone:
            bpy.data.batch_remove(gone)
        lamps.add(scene, root, sp["state"], seed=SP.draw(sp["seed"], "flash", root.name), lights=last, family=family)
    elif sp["state"] != old["state"]:
        lamps.set_state(root, sp["state"])
    if marks:
        _put_logos(scene, root, logos)
    root[TEXT] = text
    if "moving" in (old.get("crane_pose"), sp.get("crane_pose")):
        from . import loader_crane
        loader_crane.follow(scene, root)
    if last:
        tidy()
    return sp


def remove(scene, *roots, shapes: bool = True) -> None:
    """Take vehicles with their lamps' lights and logos out of the project; a shape goes when nobody else uses it (``shapes`` False: call
    ``tidy()`` once the next ones stand there, they may use the same). What the user put on them stays where it stands, let loose, and one line
    names it (task 0931)."""
    from . import vehicle_loads
    gone, loose = vehicle_loads.let_go(scene, roots)
    if not gone:
        return
    bpy.data.batch_remove(gone)
    if shapes:
        tidy()
    vehicle_loads.tell(loose)


def set_state(root, state: str) -> None:
    """Its lamps: one of ``core.STATES``. Keeps it in the vehicle's text."""
    lamps.set_state(root, state)
    root[TEXT] = SP.write({**spec(root), "state": state})


def numbers(sp: dict, lib: dict | None = None) -> dict:
    """{property: value} of the paint, the letters, the dirt and the number plate: what a vehicle – or a point that puts one down – carries.
    ``lib`` = its shape (``_library``), which knows where letters have room; without it there are none."""
    out = {"fr_v_" + k: tuple(float(c) for c in v) for k, v in paint.numbers(sp, meta_of(lib).get("places", ()) if lib else ()).items()}
    t = paint.plate_codes(sp.get("plate", ""))
    d = SP.design_of(sp)
    if d is not None and d.frame is not None and d.frame.sprays:       # (a train's wheels throw none up) the wheels that throw up dirt: the first, the first driven, the last (a trailer: the middle one)
        axles = d.frame.layout(sp).axle_list()
        xs = sorted({axles[0].x, next((a.x for a in axles[1:] if a.driven), axles[len(axles) // 2].x), axles[-1].x}, reverse=True)
        out["fr_v_w1"], out["fr_v_w2"] = tuple(100.0 + x for x in xs) + (0.0,) * (3 - len(xs)), (axles[0].r, 0.0, 0.0)
    out.update({"fr_v_" + k: v for k, v in words.numbers(sp).items()})
    return {**out, **{f"fr_v_t{i + 1}": tuple(t[3 * i:3 * i + 3]) for i in range(3)}}


def _paint(root, sp, lib) -> None:
    _apply_paint(root, numbers(sp, lib))


def _apply_paint(root, vals):
    for ob in _own_objects(root):
        for k, v in vals.items():
            ob[k] = v
        ob.update_tag()


# ---------------------------------------------------------------------------
# the company's logo
# ---------------------------------------------------------------------------

def _logo(scene, root, sp, lib, new: bool = False) -> None:
    """The user's own company: the brand kit's logo – without one its name in letters – on a vehicle in any paint that names a ``kit``. ``paint["logo_at"]`` = one or more
    of "side", "cab", "rear" ("side") and what ``core/vehicles/spots.py`` knows (a drum, a tank, the mud flaps), ``paint["logo_size"]`` = 1 as large as suits the place, up to 2."""
    _put_logos(scene, root, list(_logo_shapes(sp, lib)), new)


def _put_logos(scene, root, logos, new=False):
    old = [] if new else [o for o in lamps._family(root) if LOGO in o]
    if old:
        bpy.data.batch_remove(old)
    if logos:
        by = {o.get(PART, "body"): o for o in _own_objects(root)}
        for node, me, at in logos:
            ob = bpy.data.objects.new(f"{root.name} logo", me)
            ob[LOGO], ob["fr_kind"], ob.hide_select = 1, lamps.HELPER_KIND, True
            _collection(scene).objects.link(ob)
            ob.parent, ob.location = by[node], at


def _packed_logo(root):
    """The actual picture on this vehicle, even after its department file is gone.
    A generated name has no file and must be drawn again in the new paint colour."""
    from . import vehicle_loads
    for ob in vehicle_loads.split(root)[0]:
        if LOGO not in ob:
            continue
        for mat in ob.data.materials:
            if mat and mat.node_tree:
                for node in mat.node_tree.nodes:
                    if node.type == "TEX_IMAGE" and node.image and node.image.filepath and node.image.packed_file:
                        return node.image
    return None


def _logo_shapes(sp, lib, kept=None):
    """The parts that will carry the logos, their meshes and positions, even before those parts stand in the scene."""
    pt = sp.get("paint") or {}
    mark = vehicle_marks.choice(sp)
    if mark is not None:                                             # a train: the Fr emblem, a word, the own logo with any paint
        places = meta_of(lib)["logo"]
        if not places:
            return
        img = kept if mark == "logo" and kept else vehicle_marks.picture(sp, places[0])
        pt = {**pt, "logo_at": "side"}
    elif not pt.get("kit"):
        return
    else:
        img = kept or _company_picture(pt["kit"], paint.name_colour(sp))
    if img is None:
        return
    aspect, size = img.size[0] / max(1, img.size[1]), min(2.0, max(.2, float(pt.get("logo_size", 1.0))))
    meta, whole = meta_of(lib), lib.get("near") or lib["near:body"]
    want = pt.get("logo_at") or ("side",)
    want = (want,) if isinstance(want, str) else tuple(want)
    yield from _on_spots(lib, img, aspect, size, [Spot(**q) for q in meta.get("spots", ())], want, meta["pivots"])
    for row in lettering.logo_rows(meta):
        what, side, x, z, _w, _h, y, *where = row
        if what not in want:
            continue
        at, shape = (0.0, 0.0, 0.0), whole
        if where:
            shape, at = pieces.of_key(where[0]), where[1]
        fit = lettering.logo_size(row, aspect, size)
        me = _logo_mesh(shape, img, side, x - (at[0] if side is not None else 0), z - at[2], fit, fit / aspect, y if side is not None else y - at[0])
        if me is not None and where and str(where[0]).startswith("cab") and "near:cab" in lib:       # letters on a cab that moves go along
            yield "cab", me, tuple(a - b for a, b in zip(at, meta["pivots"]["cab"]))
        elif me is not None:
            yield "body", me, at


def _on_spots(lib, img, aspect, size, rows, want, pivots):
    """The logo where a shape names a place for it: it goes with the part it is on."""
    if "side" in want:
        want = (*want, "drum")
    last = min((s.at[0] for s in rows if s.on == "flaps"), default=0.0) + .05                       # only behind the last wheels
    for s in rows:
        if s.on not in want or s.on == "flaps" and s.at[0] > last:
            continue
        on, mid = "body", (0.0, 0.0, 0.0)
        if "near:" + s.node in lib:
            on, mid = s.node, pivots.get(s.node, mid)
        s = Spot(**{**asdict(s), "at": tuple(a - b for a, b in zip(s.at, mid))})
        w, h = fits(s, aspect, size)
        key = f"{img.name} {asdict(s)} {w:.3f}"
        me = next((m for m in bpy.data.meshes if m.get(LOGO) == key), None)
        if me is None:
            me = _grid_mesh(f"FR vehicle logo {img.name} {s.on}", *points(s, w, h), 12, 8, img)
            me[LOGO] = key
        yield on, me, (0.0, 0.0, 0.0)


def logo_file(kit_name: str) -> str:
    """The picture file of a brand kit's logo – no such kit: of the logo in one of the user's own vehicles' files –, "" = there is none."""
    from . import locations, ops_truck_page
    sent = ops_truck_page.sent_logo(kit_name)
    if sent:
        return sent
    for folder in locations.paths("brand_kits"):
        kit = brand.load_kit(folder, kit_name)
        path = brand.logo_path(folder, kit) if kit is not None else ""
        if path and os.path.isfile(path):
            return path
    return ""


def name_art(name: str, colour: str) -> tuple:
    """(ink 0 … 1, rows top to bottom; its colour as seen) of a name in letters, drawn as the text decals are."""
    from ..core import decal_art, ral
    from .decals import glyph_source
    ink = decal_art.text_art(glyph_source(), name, 160, 2048).masks[..., decal_art.INK].astype(np.float32)
    return ink / 255.0 if ink.max() > 1.5 else ink, (ral.parse_colour(colour) or ral.parse_colour("RAL 5010"))[1]


def _company_picture(kit_name: str, colour: str):
    """The logo of the user's brand kit; no kit or no logo in it: the name in letters of this colour."""
    path = logo_file(kit_name)
    if path:
        img = bpy.data.images.load(path, check_existing=True)
        if not img.packed_file:
            img.pack()
        return img
    name = f"FR vehicle name {kit_name} {colour}"
    img = bpy.data.images.get(name[:63])
    if img is None:
        ink, rgb = name_art(kit_name, colour)
        h, w = ink.shape
        img = bpy.data.images.new(name[:63], w, h, alpha=True)
        px = np.dstack([np.broadcast_to(np.array(rgb, np.float32), (h, w, 3)), ink])[::-1]
        img.pixels.foreach_set(px.astype(np.float32).ravel())
        img.update()
        img.pack()
    return img


def over(ys, mx, mz, most=.012):
    """A grid of ``ys``'s every ``mx``-th / ``mz``-th value, each raised where the skin between the points would stand in front of it."""
    g = ys[::mz, ::mx].copy()
    nz, nx = g.shape[0] - 1, g.shape[1] - 1
    b, a = np.arange(ys.shape[0]) / mz, np.arange(ys.shape[1]) / mx
    j, i = np.minimum(b.astype(int), nz - 1), np.minimum(a.astype(int), nx - 1)
    t, u = (b - j)[:, None], (a - i)[None, :]
    J, K = j[:, None], i[None, :]
    flat = (g[J, K] * (1 - u) + g[J, K + 1] * u) * (1 - t) + (g[J + 1, K] * (1 - u) + g[J + 1, K + 1] * u) * t
    more, up = np.clip(ys - flat, 0, most), np.zeros_like(g)
    J, K = np.broadcast_to(J, ys.shape), np.broadcast_to(K, ys.shape)
    for q, r in ((0, 0), (0, 1), (1, 0), (1, 1)):
        np.maximum.at(up, (J + q, K + r), more)
    return g + up


def _logo_mesh(near, img, side, x, z, w, h, y):
    """A grid laid on the vehicle's side, 2 mm off its skin; ``side`` None: a flat one at the rear, its middle at y = ``x``, at x = ``y``. Equal ones are shared."""
    name = f"FR vehicle logo {img.name} {near.get(SHAPE) or near[pieces.PIECE]} {side} {w:.3f}"
    key = f"{name} {x} {z}"
    for me in bpy.data.meshes:
        if me.get(LOGO) == key:
            return me
    nx, nz = (24, 8) if y is None else (1, 1)
    u, v = (a.ravel() for a in np.meshgrid(np.linspace(0, 1, nx + 1), np.linspace(0, 1, nz + 1)))
    if side is None:
        P = np.stack([np.full(len(u), y - .004), x + (.5 - u) * w, z + (v - .5) * h], 1)
    else:
        P = np.stack([x + (u - .5) * w * -side, np.full(len(u), (y or 0) * side + .002 * side), z + (v - .5) * h], 1)
    if side is not None and y is None:
        me = near.data
        V, T = np.empty(3 * len(me.vertices), np.float32), np.empty(3 * len(me.polygons), np.int32)
        me.vertices.foreach_get("co", V)
        me.loops.foreach_get("vertex_index", T)
        slot = np.empty(len(me.polygons), np.int32)                      # on the paintwork, not over a handle or a grab bar
        me.polygons.foreach_get("material_index", slot)
        T = T.reshape(-1, 3)[np.isin(slot, [me.materials.find("FR vehicle body"), me.materials.find("FR vehicle tarp")])]
        cast = BVHTree.FromPolygons(V.reshape(-1, 3).tolist(), T.tolist()).ray_cast
        fine = [np.linspace(q.min(), q.max(), n * m + 1) for q, n, m in ((P[:, 0], nx, 2), (P[:, 2], nz, 4))]       # between the grid's points too: an edge of a coarse round barrel must not come through
        fine[0] = fine[0][::-side]                                       # from left to right as one looks at it, like the picture
        hit = [cast(Vector((a, 3.0 * side, b)), Vector((0, -side, 0)))[0] for b in fine[1].tolist() for a in fine[0].tolist()]
        ys = np.array([q.y * side if q is not None and q.y * side > .5 else np.nan for q in hit]).reshape(4 * nz + 1, 2 * nx + 1)
        if np.isfinite(ys).mean() < .5:                                  # its door stands open: there is no side to put it on
            return None
        mid = np.nanmedian(ys)
        ys = np.where(np.isfinite(ys) & (np.abs(ys - mid) < .12), ys, mid)
        P[:, 1] = (over(ys, 2, 4) + .002).ravel() * side
    me = _grid_mesh(name, P, u, v, nx, nz, img)
    me[LOGO] = key
    return me


def _grid_mesh(name, P, u, v, nx, nz, img):
    me = bpy.data.meshes.new(name[:60])
    k = nx + 1
    F = [(a, a + 1, a + k + 1, a + k) for j in range(nz) for a in range(j * k, j * k + nx)]
    me.from_pydata(P.tolist(), [], F)
    ix = np.array([i for f in me.polygons for i in f.vertices])
    me.uv_layers.new(name="logo").data.foreach_set("uv", np.stack([u, v], 1)[ix].astype(np.float32).ravel())
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.materials.append(_logo_material(img))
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
    if any(not a["wheels"] for a in meta_of(_library(spec(root), True))["axles"]):
        raise ValueError("This machine goes on tracks: it has no wheels to drive on")
    sp = spec(root)
    lib = _library(sp, True)
    meta = meta_of(lib)
    uid = {o[PART]: o[build.PROP_UID] for o in _own_objects(root)}
    axles, more = [], truck_rig.suspension(sp, uid)
    own = [a for a in meta["axles"] if not set(a["wheels"].values()) & set(meta.get("on", {}))]      # (a bus that bends: its front half; the others follow, ``bus_frame.for_drive``)
    for i, a in enumerate(own):
        sides = {s: {"wheel": {"parts": [uid[w]], "at": [a["x"], a["y"] if s == "L" else -a["y"], a.get("up") or a["r"]], "r": a["r"], "w": a["w"], "axis": [0, 1, 0], "twin": a["twin"]}}
                 for s, w in a["wheels"].items()}
        axles.append({"name": "Front" if i == 0 else "Rear" if len(own) == 2 else f"Axle {i + 1}", "steered": a["steered"], "suspension": "SIMPLE", "sides": sides})
        if more:                                                      # a truck put together from modules: its axles, knuckles, dampers
            truck_rig.onto(axles[-1], more[i])
    _steering_rods(sp, own, axles, uid)
    out = {"format": 1, "name": root.name, "max_steer": math.radians(40), "axles": axles}
    racks = [p for m in more for p in m.get("rack", [])]
    if racks:                                                         # independent front wheels: the rack slides in its boots
        out["rack"] = {"parts": racks}
    plate = truck_rig.plate(sp, uid)
    if plate:                                                         # the fifth wheel rocks on its pins
        out["plate"] = plate
    if meta["steer"] and "steer" in uid:
        out["steering_wheel"] = {"parts": [uid["steer"]], "at": list(meta["steer"][0]), "axis": list(meta["steer"][1]), "ratio": 16}
    if meta.get("springs") and {"cab", "cab_links"} <= set(uid):       # (a truck from before task 0886 has its cab on the frame, and keeps it)
        out["cab"] = _cab_rig(meta, uid)
    for how, at in SP.trait(sp, "couplings").items():
        out["coupling"] = {"kind": HANGS[how], "at": list(at), "part": uid["body"]}
    hitch = SP.trait(sp, "hitch")
    if hitch is not None:
        out["hitch"] = {"at": list(hitch[1]), "part": uid["body"], "kind": HANGS[hitch[0]]}
        _trailer_rig(out, sp, meta, uid)
    return out


def _steering_rods(sp, own: list, axles: list, uid: dict) -> None:
    """A machine's steering (task 0891d): the arm beside each steered wheel (``knuckle_fl`` …) turns with it and does not roll, the rod across the axle and its tie rods go along."""
    d = SP.design_of(sp)
    lay = d.frame.layout(sp) if d is not None and d.frame is not None else None
    rig = getattr(lay, "rig", None)
    if rig is None:
        return
    rods = dict(getattr(lay, "rods", None) or {})
    if "yoke_l" in rig.nodes and "steer_rod_f" in rig.nodes:          # a scissor or mast lift: its front wheels sit in yokes
        rods["f"] = {"rack": "steer_rod_f", **{s: _yoke_rod(rig, n) for s, n in (("L", "steer_link_fl"), ("R", "steer_link_fr"))}}
    for a, axle in zip(own, axles):
        for s, w in a["wheels"].items():
            mark = w.partition("_")[2]                                # wheel_fl -> fl
            hub = next((k for k in (f"knuckle_{mark}", f"yoke_{mark[1:]}" if mark[0] == "f" else "") if k in rig.nodes), "")
            if hub in uid:
                axle["sides"][s]["knuckle"] = [uid[hub]]
            for q in rig.rams if hub else ():                         # a cylinder for this wheel alone
                if q.b[0] == hub and q.part(0) in uid and q.part(-1) in uid:
                    axle["sides"][s].update(ram_barrel=[uid[q.part(0)]], ram_rod=[uid[q.part(-1)]])
                    axle["sides"][s].setdefault("points", {}).update(ram_in=[float(x) for x in q.a[1]], ram_out=[float(x) for x in q.b[1]])
            r = rods.get(mark[:-1])
            if r and r[s]["tie_rod"] in uid:
                axle["sides"][s]["tie_rod"] = [uid[r[s]["tie_rod"]]]
                axle["sides"][s].setdefault("points", {}).update({k: [float(x) for x in r[s][k]] for k in ("tie_in", "tie_out")})
                axle["rack"] = {"parts": [uid[r["rack"]]], "linked": True}


def _yoke_rod(rig, node: str) -> dict:
    """The tie rod on ``node`` from the rod across the chassis to the ball on a yoke (``machine_parts/scissor_steer.py``)."""
    q = next(p for p in rig.puts if p.on == node and p.shape == "scissor_steer_tie")
    x, y, z = rig.nodes[node].at
    side = 1 if y > 0 else -1
    return {"tie_rod": node, "tie_in": (x, y, z), "tie_out": (x + q.v["ahead"], y + side * math.sqrt(q.v["long"] ** 2 - q.v["ahead"] ** 2), z)}


def _cab_rig(meta, uid) -> dict:
    """The cab on its springs, in the rig's text (task 0886): metres and radians."""
    q, at, doors = meta["springs"], meta["pivots"], meta["doors"]
    out = {"parts": [uid["cab"]], "links": [uid["cab_links"]], "kind": q["kind"], "at": q["mid"], "pivot": at["cab"], "up": q["up"],
           **{k: round(math.radians(q[k]), 6) for k in ("nod", "lean", "tilt")}}
    if "hatch" in uid:
        out["hatch"] = {"parts": [uid["hatch"]], "at": at["hatch"], "far": round(math.radians(doors["hatch"]["far"]), 6)}
    mirrors = {s: {"parts": [uid[n]], "at": at[n], "on": uid[doors[n]["on"]]} for s, n in (("L", "mirror_l"), ("R", "mirror_r")) if n in uid}
    return {**out, **({"mirrors": mirrors} if mirrors else {})}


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
