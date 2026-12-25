"""Ships and boats made in code, in the scene (task 0837c1). The shapes and choices: ``core/boats``; for whoever builds on it:
``tasks/0837/BOAT-API.md``.

A boat = an empty with her choices as one short text (``TEXT``) and an object per part that moves (``PART``), each about its own hinge or
axle. **Paint and wear** are numbers on the objects (``fr_ship_hull`` …, the names of 0837b) that the materials read: boats of every
colour share the materials, and a new colour builds nothing again.
"""
from __future__ import annotations

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import boats as core
from ..core.boats import bake, looks, spec as SP
from . import build, lamps
from .lamps import _N

TEXT = "fr_boat"                    # on a boat's empty: her choices
PART = "fr_boat_part"               # on an object of a boat: which part
COLLECTION = "FR Boats"
PAINT, WEAR = "fr_ship_", "fr_ship_wear"
UNDER_TO, BOOT_TO = .06, .24        # m over the water: the underwater paint ends, the boot-top ends
VERSION = 1                         # of the materials: raise it when they change


def _mix(b, f, x, y):
    nd = b.new("ShaderNodeMix", data_type="RGBA")
    b.put(nd.inputs[0], f)
    b.put(nd.inputs[6], x)
    b.put(nd.inputs[7], y)
    return nd.outputs[2]


def _noise(b, vec, scale, detail=3.0, rough=.6):
    nd = b.new("ShaderNodeTexNoise")
    for k, v in (("Vector", vec), ("Scale", scale), ("Detail", detail), ("Roughness", rough)):
        b.put(nd.inputs[k], v)
    return nd.outputs[0]


def _paint(b, key):
    return b.attr("INSTANCER", PAINT + key, "Vector")


def _bump(b, height, strength, distance):
    bp = b.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value, bp.inputs["Distance"].default_value = strength, distance
    b.put(bp.inputs["Height"], height)
    return bp.outputs[0]


def _surface(b, col, rough, metal=0.0, coat=0.0, normal=None):
    p = b.new("ShaderNodeBsdfPrincipled")
    for k, v in {"Base Color": col, "Roughness": rough, "Metallic": metal, "Coat Weight": coat, "Coat Roughness": .05}.items():
        b.put(p.inputs[k], v)
    if normal is not None:
        b.put(p.inputs["Normal"], normal)
    return p.outputs[0]


def material(key: str):
    """The boat material ``key`` (``core/boats/looks.KEYS``)."""
    name = "FR boat " + key
    m = bpy.data.materials.get(name)
    if m is not None and m.get("fr_v") == VERSION:
        return m
    m = m or bpy.data.materials.new(name)
    m["fr_v"] = VERSION
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    b = _N(nt)
    out = b.new("ShaderNodeOutputMaterial").inputs[0]
    m.diffuse_color = (.6, .6, .6, 1)
    if key in looks.GLASS:
        fr = b.new("ShaderNodeFresnel")
        back = b.new("ShaderNodeNewGeometry").outputs["Backfacing"]                     # a pane is thin: leaving it mirrors no more than entering it
        b.put(fr.inputs["IOR"], b.m("SUBTRACT", 1.52, b.m("MULTIPLY", back, 1.52 - 1 / 1.52)))
        gl = b.new("ShaderNodeBsdfAnisotropic")
        gl.inputs["Roughness"].default_value = 0.0
        t = b.new("ShaderNodeBsdfTransparent")
        b.put(t.inputs["Color"], looks.GLASS[key])
        mx = b.new("ShaderNodeMixShader")
        b.put(mx.inputs[0], b.m("MULTIPLY", fr.outputs[0], 1.8 if key == "glass" else 1.25, clamp=True))
        nt.links.new(t.outputs[0], mx.inputs[1])
        nt.links.new(gl.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out)
        m.diffuse_color = (.05, .06, .07, 1)
        return m
    if key not in looks.PAINT:
        c, rough, metal, coat = looks.PLAIN[key]
        m.diffuse_color = (*c, 1)
        rest = b.attr("GEOMETRY", "rest", "Vector")
        normal = _bump(b, _noise(b, rest, 60.0, 3.0), .12, .002) if key in ("rubber", "grit", "canvas", "rope") else None
        nt.links.new(_surface(b, c, rough, metal, coat, normal), out)
        return m
    # paint, with its wear: a dull film, rust that runs down, scuffs; all by the boat's own amount
    rest = b.attr("GEOMETRY", "rest", "Vector")
    x, y, z = b.split(rest)
    wear = b.attr("INSTANCER", WEAR)
    col = _paint(b, looks.PAINT[key])
    big, mid = _noise(b, rest, .55), _noise(b, rest, 3.1, 4.0, .65)
    streak = _noise(b, b.v("MULTIPLY", rest, (5.5, 5.5, .32)), 1.0, 4.0, .65)
    rough = .34
    if key == "hull":
        under, boot = b.m("LESS_THAN", z, UNDER_TO), b.m("LESS_THAN", z, BOOT_TO)
        col = _mix(b, boot, col, _paint(b, "boot"))
        col = _mix(b, under, col, _paint(b, "under"))
        # weed and salt where the water comes and goes
        wet = b.m("MULTIPLY", b.step(b.m("ADD", z, b.m("MULTIPLY", streak, -.75)), .30, -.35), wear)
        col = _mix(b, b.m("MULTIPLY", wet, .55), col, (.10, .11, .075))
        rough = b.m("ADD", .30, b.m("MULTIPLY", under, .35))
    if key in ("deck",):                                              # non-slip paint: grit, trodden and patched
        worn = b.m("MULTIPLY", b.step(b.m("ADD", b.m("MULTIPLY", mid, .6), b.m("MULTIPLY", big, .4)), .50, .66), wear)
        col = _mix(b, b.m("MULTIPLY", worn, .7), col, (.17, .165, .155))
        col = _mix(b, b.m("MULTIPLY", b.step(big, .35, .75), .30), col, b.v("MULTIPLY", col, (.62, .62, .62)))
        nt.links.new(_surface(b, col, .82, normal=_bump(b, _noise(b, rest, 260.0, 2.0), .35, .003)), out)
        return m
    rust = b.m("MULTIPLY", b.step(b.m("ADD", b.m("MULTIPLY", streak, .72), b.m("MULTIPLY", mid, .28)), .615, .73), wear)
    col = _mix(b, b.m("MULTIPLY", wear, b.m("MULTIPLY", big, .30)), col, (.42, .41, .39))
    col = _mix(b, b.m("MULTIPLY", rust, .85 if key != "tube" else 0.0), col, _mix(b, b.step(mid, .4, .6), (.13, .045, .016), (.27, .12, .045)))
    rough = b.m("ADD", rough, b.m("MULTIPLY", wear, b.m("ADD", .08, b.m("MULTIPLY", rust, .4))))
    normal = _bump(b, _noise(b, rest, 1.9, 1.0), .16, .012) if key == "hull" else None        # plate is never quite flat
    nt.links.new(_surface(b, col, rough, 0.0, .25, normal), out)
    return m


def mesh(name, parts, all_lamps, at=(0, 0, 0)):
    """One mesh of the parts, its points counted from ``at``; ``rest`` = where they are on the boat."""
    from dataclasses import replace
    a, names = bake.arrays(parts)
    me = build._new_mesh(name, a["V"] - np.asarray(at, "f4"), a["N"], a["T"])
    me.materials.clear()
    have, slot = np.unique(a["mat"], return_inverse=True)
    for i in have:
        me.materials.append(material(looks.KEYS[i]))
    me.polygons.foreach_set("material_index", slot.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(a["T"]), bool))
    me.attributes.new("rest", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", a["V"].ravel())
    if names:
        mine = {k.rpartition(":")[0] for k in names}
        lamps.dress(me, [replace(p, at=tuple(c - d for c, d in zip(p.at, at))) for p in all_lamps if p.name in mine], [names[i - 1] if i else "" for i in a["lamp"].tolist()])
    return me


def paint(root) -> None:
    """Her colours and wear on all her objects: no new mesh."""
    sp = spec(root)
    for ob in [o for o in root.children_recursive if PART in o]:
        for k, c in SP.colours(sp).items():
            ob[PAINT + k] = tuple(c)
        ob[WEAR] = float(sp["dirt"])
        ob.update_tag()


def spec(root) -> dict:
    return SP.read(root.get(TEXT, ""))


def _collection(scene):
    col = next((c for c in scene.collection.children if c.name.startswith(COLLECTION)), None)
    if col is None:
        col = bpy.data.collections.new(COLLECTION)
        scene.collection.children.link(col)
    return col


def add(scene, sp: dict, at=(0, 0, 0), heading=0.0, level="near", lights=True):
    """Put a boat there: ``at`` = the middle of her length on the water, ``heading`` in radians from +X. -> her empty"""
    bad = core.problems(sp)
    if bad:
        raise ValueError(bad[0])
    m = bake.model(sp, level)
    col = _collection(scene)
    title = core.title(sp)
    root = bpy.data.objects.new(title, None)
    root.empty_display_size = 1.0
    root[TEXT] = SP.write(sp)
    root.matrix_world = Matrix.Translation(Vector(at)) @ Matrix.Rotation(heading, 4, "Z")
    col.objects.link(root)
    made, place = {}, {}
    nodes = sorted({p.node for p in m.parts} | set(m.moves), key=lambda n: n != "body")
    for n in nodes:
        parts = [p for p in m.parts if p.node == n]
        at_ = m.moves[n].at if n in m.moves else (0, 0, 0)
        ob = bpy.data.objects.new(f"{title} {n}", mesh(f"{title} {n}", parts, m.lamps, at_) if parts else None)
        ob[PART] = n
        col.objects.link(ob)
        made[n], place[n] = ob, Vector(at_)
    for n, ob in made.items():
        on = m.moves[n].on if n in m.moves else "body"
        up = made.get(on) if n != "body" else root
        ob.parent = up
        ob.location = place[n] - (place[on] if up is not root else Vector())
    paint(root)
    lamps.add(scene, root, sp["state"] if sp["state"] != "AUTO" else "UNDER_WAY", sea=True, seed=(sp["seed"] % 97) / 97, lights=lights)
    return root


def remove(scene, root) -> None:
    for ob in [*root.children_recursive, root]:
        me = ob.data
        bpy.data.objects.remove(ob)
        if isinstance(me, bpy.types.Mesh) and not me.users:
            bpy.data.meshes.remove(me)
