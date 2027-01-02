"""Ships and boats made in code, in the scene (task 0837c1). The shapes and choices: ``core/boats``; for whoever builds on it:
``tasks/0837/BOAT-API.md``.

A boat = an empty with her choices as one short text (``TEXT``) and an object per part that moves (``PART``), each about its own hinge or
axle. **Paint and wear** are numbers on the objects (``fr_ship_hull`` …, the names of 0837b) that the materials read: boats of every
colour share the materials, and a new colour builds nothing again.
"""
from __future__ import annotations

import os
from contextlib import contextmanager

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import boats as core
from ..core.boats import bake, looks, spec as SP
from . import boat_pieces as pieces, build, lamps
from .lamps import _N

TEXT = "fr_boat"                    # on a boat's empty: her choices
PART = "fr_boat_part"               # on an object of a boat: which part
REST = "fr_boat_rest"               # on an object of a boat: where it stands at rest on the part it rides on
LEVEL = "fr_boat_level"             # on her empty: the level she shows
LEVELS = ("close", "near", "light", "far")
FOLDER = [None]                     # where shapes are kept; None = in the import cache's folder (tests: "")
COLLECTION = "FR Boats"
PAINT, WEAR = "fr_ship_", "fr_ship_wear"
UNDER_TO, BOOT_TO = .06, .24        # m over the water: the underwater paint ends, the boot-top ends
VERSION = 5                         # of the materials: raise it when they change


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


def _surface(b, col, rough, metal=0.0, coat=0.0, normal=None, shine=.5):
    p = b.new("ShaderNodeBsdfPrincipled")
    for k, v in {"Base Color": col, "Roughness": rough, "Metallic": metal, "Coat Weight": coat, "Coat Roughness": .05, "Specular IOR Level": shine}.items():
        b.put(p.inputs[k], v)
    if normal is not None:
        b.put(p.inputs["Normal"], normal)
    return p.outputs[0]


def _seam(b, x, every, half, first=0.0):
    """1 on a line across the plate every ``every`` metres, 0 beside it."""
    d = b.m("ABSOLUTE", b.m("SUBTRACT", b.m("PINGPONG", b.m("SUBTRACT", x, first - every / 2), every / 2), every / 2))
    return b.m("SUBTRACT", 1.0, b.step(d, half * .4, half))


def _plate(b, key, rest, col, wear, streak, mid, big):
    """Task 0892b: painted steel plate -> (colour, roughness, normal). Weld seams, plate that sags a few millimetres between its frames, rust that
    starts at an edge and runs, salt and slime by the water; a deck with its patches, puddles and walked paths."""
    x, y, z = b.split(rest)
    fine = _noise(b, rest, 14.0, 4.0, .65)
    if key == "floor":
        lines = b.m("MAXIMUM", _seam(b, y, 1.52, .010), _seam(b, x, 3.05, .010))
        grit = _noise(b, rest, 330.0, 2.0)
        path = b.m("SUBTRACT", 1.0, b.step(b.m("ADD", b.m("ABSOLUTE", y), b.m("MULTIPLY", big, 1.3)), .7, 2.3))
        worn = b.m("MULTIPLY", b.step(b.m("ADD", b.m("MULTIPLY", mid, .62), b.m("ADD", b.m("MULTIPLY", fine, .30), b.m("MULTIPLY", path, .13))), .46, .64), b.m("MULTIPLY", wear, 1.5, clamp=True))
        bare = b.m("MULTIPLY", b.step(b.m("ADD", b.m("MULTIPLY", mid, .8), b.m("MULTIPLY", fine, .25)), .70, .725), b.m("MULTIPLY", wear, 1.6, clamp=True))
        wet = b.m("MULTIPLY", b.step(_noise(b, rest, .75, 2.0), .60, .70), .55)
        c = _mix(b, b.m("MULTIPLY", worn, .55), col, b.v("ADD", b.v("SCALE", col, scale=.45), (.10, .11, .105)))
        c = _mix(b, b.m("MULTIPLY", bare, .75), c, (.33, .33, .32))
        for turn, long in (((1.0, 9.0, 1.0), .705), ((7.0, 1.3, 1.0), .72)):                      # scratches of what was dragged over it
            cut = b.step(_noise(b, b.v("MULTIPLY", rest, turn), 1.5, 6.0, .62), long, long + .012)
            c = _mix(b, b.m("MULTIPLY", cut, b.m("MULTIPLY", wear, 1.7, clamp=True)), c, (.40, .41, .39))
        c = _mix(b, b.m("MULTIPLY", lines, .30), c, b.v("SCALE", c, scale=.45))
        c = _mix(b, wet, c, b.v("SCALE", c, scale=.55))
        rough = b.m("SUBTRACT", b.m("SUBTRACT", .86, b.m("MULTIPLY", bare, .3)), b.m("MULTIPLY", wet, .60))
        h = b.m("ADD", b.m("MULTIPLY", grit, b.m("SUBTRACT", .0011, b.m("MULTIPLY", wet, .0008))), b.m("MULTIPLY", lines, .0025))
        return c, rough, _bump(b, h, 1.0, 1.0)
    if key == "lift":                                                                     # a crane's paint: bleached above, grease and hand marks, chipped to the primer
        c = _mix(b, b.m("MULTIPLY", b.step(mid, .40, .70), b.m("MULTIPLY", wear, 1.2, clamp=True)), col, b.v("ADD", b.v("SCALE", col, scale=.50), (.030, .024, .012)))
        c = _mix(b, b.m("MULTIPLY", b.step(streak, .50, .68), wear), c, b.v("SCALE", c, scale=.45))
        chip = b.m("MULTIPLY", b.step(_noise(b, rest, 9.0, 6.0, .7), .610, .622), b.m("MULTIPLY", wear, 2.5, clamp=True))
        c = _mix(b, chip, c, _mix(b, b.step(fine, .45, .55), (.11, .10, .09), (.17, .06, .02)))
        return c, b.m("ADD", .36, b.m("MULTIPLY", mid, .25)), _bump(b, _noise(b, rest, 2.4, 2.0), .3, .006)
    along = x if key == "plating" else b.m("ADD", x, y)
    rib, row = (.50, .42) if key == "plating" else (.50, .60)
    sag = b.m("MULTIPLY", b.m("ABSOLUTE", b.m("SINE", b.m("MULTIPLY", along, 3.14159 / rib))), b.m("ABSOLUTE", b.m("SINE", b.m("MULTIPLY", z, 3.14159 / row))))
    deep = b.m("MULTIPLY", b.step(_noise(b, rest, .8, 2.0), .25, .75), .0105 if key == "plating" else .0050)
    seams = b.m("MAXIMUM", _seam(b, along, 6.1 if key == "plating" else 3.05, .013, 1.3), _seam(b, z, 1.45, .011, .78) if key == "plating" else 0.0)
    h = b.m("ADD", b.m("MULTIPLY", b.m("MULTIPLY", sag, deep), -1.0), b.m("ADD", b.m("MULTIPLY", seams, .0022), b.m("MULTIPLY", _noise(b, rest, 1.3, 1.0), .004)))
    normal = _bump(b, h, 1.0, 1.0)
    rough = {"plating": .30, "trim": .62}.get(key, .38)
    if key == "plating":
        r_, g_, b_ = b.split(col)
        dull = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, b.step(b.m("ADD", b.m("ADD", r_, g_), b_), .05, .25)), .20)                    # a black side is satin, it does not shine like metal
        under, boot = b.m("LESS_THAN", z, UNDER_TO), b.m("LESS_THAN", z, BOOT_TO)
        col = _mix(b, boot, _mix(b, b.m("MULTIPLY", b.step(big, .35, .7), .22), col, b.v("SCALE", col, scale=.72)), _paint(b, "boot"))
        col = _mix(b, under, col, _paint(b, "under"))
        rub = b.m("MULTIPLY", b.step(b.m("ADD", _noise(b, b.v("MULTIPLY", rest, (1.1, 1.1, 9.0)), 1.6, 5.0, .7), b.m("MULTIPLY", fine, .12)), .66, .74), wear)     # rubbed along a quay
        col = _mix(b, b.m("MULTIPLY", rub, .55), col, b.v("ADD", b.v("SCALE", col, scale=.5), (.10, .10, .10)))
        salt = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, b.step(b.m("SUBTRACT", z, b.m("MULTIPLY", streak, 1.2)), -.45, .55)), wear)
        col = _mix(b, b.m("MULTIPLY", salt, .50), col, (.23, .245, .23))
        slime = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, b.step(b.m("SUBTRACT", z, b.m("MULTIPLY", streak, .30)), -.12, .10)), b.m("MULTIPLY", wear, 1.8, clamp=True))
        col = _mix(b, b.m("MULTIPLY", slime, .60), col, (.045, .055, .025))
        rough = b.m("ADD", b.m("ADD", .27, dull), b.m("ADD", b.m("MULTIPLY", under, .35), b.m("MULTIPLY", b.m("MAXIMUM", rub, salt), .30)))
    rust = b.m("MULTIPLY", b.step(b.m("ADD", b.m("MULTIPLY", streak, .74), b.m("MULTIPLY", mid, .26)), .625, .71), wear)
    col = _mix(b, b.m("MULTIPLY", wear, b.m("MULTIPLY", b.step(streak, .42, .72), {"plating": .38, "trim": .15}.get(key, .62))), col, b.v("ADD", b.v("SCALE", col, scale=.62), (.03, .027, .02)))      # water runs
    if key == "walls":                                                                    # soot and salt in long runs, dirt along the foot of the house and round its low corners
        foot = b.m("MULTIPLY", b.m("SUBTRACT", 1.0, b.step(b.m("SUBTRACT", z, b.m("MULTIPLY", streak, 1.4)), 1.25, 2.35)), b.m("MULTIPLY", wear, 1.7, clamp=True))
        col = _mix(b, b.m("MULTIPLY", foot, 1.1, clamp=True), col, (.24, .225, .19))
        run = b.m("MULTIPLY", b.step(_noise(b, b.v("MULTIPLY", rest, (9.0, 9.0, .22)), 1.0, 5.0, .7), .49, .62), b.m("MULTIPLY", wear, 1.9, clamp=True))
        col = _mix(b, b.m("MULTIPLY", run, .75), col, (.34, .31, .25))
        rust = b.m("MAXIMUM", rust, b.m("MULTIPLY", b.step(_noise(b, b.v("MULTIPLY", rest, (13.0, 13.0, .9)), 1.0, 4.0, .7), .625, .68), b.m("MULTIPLY", wear, 2.2, clamp=True)))
    col = _mix(b, b.m("MULTIPLY", rust, .78), col, _mix(b, b.step(fine, .4, .6), (.12, .04, .014), (.30, .13, .045)))
    col = _mix(b, b.m("MULTIPLY", seams, .16), col, b.v("SCALE", col, scale=.5))
    return col, b.m("ADD", rough, b.m("MULTIPLY", rust, .4)), normal


def _gloss(b, key):
    """Paint on a smooth skin (a yacht, a sloop): it shines, no plate shows, no rust runs; a grey film where the water comes and goes."""
    rest = b.attr("GEOMETRY", "rest", "Vector")
    _x, _y, z = b.split(rest)
    wear, col = b.attr("INSTANCER", WEAR), _paint(b, looks.GLOSS[key])
    big, streak = _noise(b, rest, .7), _noise(b, b.v("MULTIPLY", rest, (5.5, 5.5, .32)), 1.0, 4.0, .65)
    if key == "gel_deck":                                                              # non-slip: fine grit, dirty where one walks
        col = _mix(b, b.m("MULTIPLY", b.step(_noise(b, rest, 2.6, 4.0, .65), .45, .70), b.m("MULTIPLY", wear, .45)), col, (.30, .29, .27))
        return _surface(b, col, .72, normal=_bump(b, _noise(b, rest, 300.0, 2.0), .3, .002))
    rough = b.m("ADD", .10, b.m("MULTIPLY", wear, b.m("MULTIPLY", big, .35)))
    if key == "gel":
        col = _mix(b, b.m("LESS_THAN", z, BOOT_TO * .55), col, _paint(b, "boot"))
        under = b.m("LESS_THAN", z, UNDER_TO * .5)
        col = _mix(b, under, col, _paint(b, "under"))
        rough = b.m("ADD", rough, b.m("MULTIPLY", under, .45))
        col = _mix(b, b.m("MULTIPLY", b.m("MULTIPLY", b.step(b.m("ADD", z, b.m("MULTIPLY", streak, -.35)), .10, -.15), wear), .5), col, (.16, .155, .11))
    col = _mix(b, b.m("MULTIPLY", wear, b.m("MULTIPLY", b.step(streak, .50, .80), .22)), col, (.33, .31, .26))
    return _surface(b, col, rough, 0.0, .45)


#: looks with a pattern of their own that runs along the boat (task 0892f)
WOVEN = ("teak", "varnish", "plank", "sail", "net", "net_warm", "brick", "water", "leaf")


def _woven(b, key):
    c, rough, _metal, coat = looks.PLAIN[key]
    rest = b.attr("GEOMETRY", "rest", "Vector")
    x, y, z = b.split(rest)
    if key in ("teak", "varnish", "plank"):
        wide, half = {"teak": (.052, .0030), "varnish": (.105, .0010), "plank": (.14, .0035)}[key]
        across = b.m("ADD", y, b.m("MULTIPLY", z, 1.0))                                 # (a deck shows its planks side by side, a side one above the other)
        plank = b.m("FLOOR", b.m("DIVIDE", across, wide))
        cx = b.new("ShaderNodeCombineXYZ")
        b.put(cx.inputs[0], b.m("MULTIPLY", plank, 7.31))
        b.put(cx.inputs[1], b.m("FLOOR", b.m("ADD", b.m("DIVIDE", x, 2.1), b.m("MULTIPLY", plank, .37))))
        own = _noise(b, cx.outputs[0], 1.7, 0.0)
        grain = _noise(b, b.v("MULTIPLY", rest, (3.0, 60.0, 60.0)), 1.0, 4.0, .6)
        t = b.m("ADD", b.m("MULTIPLY", own, .9), b.m("MULTIPLY", grain, .6))
        col = _mix(b, b.step(t, .45, 1.05), tuple(v * .62 for v in c), tuple(min(1, v * 1.35) for v in c))
        if key != "varnish":                                                          # sun and salt turn it grey
            col = _mix(b, b.m("MULTIPLY", b.step(_noise(b, rest, 1.3, 4.0, .6), .40, .75), .55), col, (.30, .285, .255))
        seam = _seam(b, across, wide, half, 0.0)
        col = _mix(b, b.m("MULTIPLY", seam, 1.0 if key == "teak" else .75), col, (.012, .011, .010))
        return _surface(b, col, rough, 0.0, coat, _bump(b, b.m("SUBTRACT", b.m("MULTIPLY", grain, .15), seam), .25, .002) if key != "varnish" else None)
    if key == "sail":                                                                  # panels sewn together; light comes through
        seam = b.m("MAXIMUM", _seam(b, z, .92, .010, .3), b.m("MULTIPLY", _seam(b, b.m("ADD", b.m("MULTIPLY", z, .35), x), 3.1, .008), .6))
        col = _mix(b, b.m("MULTIPLY", seam, .35), c, (.42, .41, .38))
        n = _bump(b, b.m("ADD", _noise(b, b.v("MULTIPLY", rest, (1.2, 1.2, 2.4)), 1.1, 3.0), b.m("MULTIPLY", seam, .1)), .25, .05)
        t = b.new("ShaderNodeBsdfTranslucent")
        b.put(t.inputs["Color"], col)
        mx = b.new("ShaderNodeMixShader")
        mx.inputs[0].default_value = .38
        b.nt.links.new(_surface(b, col, rough, normal=n), mx.inputs[1])
        b.nt.links.new(t.outputs[0], mx.inputs[2])
        return mx.outputs[0]
    if key in ("net", "net_warm"):                                                     # knotted twine both ways, dark behind it
        q = b.m("ADD", b.m("ADD", x, y), b.m("MULTIPLY", z, .8))
        r = b.m("SUBTRACT", b.m("MULTIPLY", z, .8), b.m("ADD", x, b.m("MULTIPLY", y, -1.0)))
        line = b.m("MAXIMUM", _seam(b, q, .055, .013), _seam(b, r, .055, .013))
        col = _mix(b, line, tuple(v * .22 for v in c), c)
        col = _mix(b, b.m("MULTIPLY", b.step(_noise(b, rest, 2.4, 4.0, .7), .45, .75), .55), col, (.10, .095, .075))
        return _surface(b, col, rough, normal=_bump(b, b.m("ADD", line, b.m("MULTIPLY", _noise(b, rest, 5.0, 3.0), 2.0)), .6, .012))
    if key == "brick":
        row = b.m("FLOOR", b.m("DIVIDE", z, .065))
        s = b.m("ADD", b.m("ADD", x, y), b.m("MULTIPLY", b.m("PINGPONG", row, 1.0), .11))
        seam = b.m("MAXIMUM", _seam(b, z, .065, .005, 0.0), _seam(b, s, .22, .005, 0.0))
        col = _mix(b, _noise(b, rest, 7.0, 2.0), tuple(v * .6 for v in c), tuple(v * 1.4 for v in c))
        return _surface(b, _mix(b, seam, col, (.42, .40, .36)), rough, normal=_bump(b, seam, -.4, .004))
    if key == "water":                                                                 # a jet thrown through the air: white, full of holes
        t = b.new("ShaderNodeBsdfTransparent")
        mx = b.new("ShaderNodeMixShader")
        b.put(mx.inputs[0], b.m("MULTIPLY", b.step(_noise(b, rest, 5.0, 6.0, .75), .40, .62), .75))
        b.nt.links.new(t.outputs[0], mx.inputs[1])
        b.nt.links.new(_surface(b, (.80, .84, .86), .45), mx.inputs[2])
        return mx.outputs[0]
    n = _noise(b, rest, 26.0, 3.0, .7)                                                 # leaves
    return _surface(b, _mix(b, b.step(n, .35, .65), tuple(v * .35 for v in c), tuple(v * 2.0 for v in c)), rough, normal=_bump(b, n, .8, .03))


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
    if key in looks.SHIP:
        from . import ship_looks
        ship_looks.fill(b, key, out)
        return m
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
    if key in looks.GLOSS:
        nt.links.new(_gloss(b, key), out)
        return m
    if key in WOVEN:
        m.diffuse_color = (*looks.PLAIN[key][0], 1)
        nt.links.new(_woven(b, key), out)
        return m
    if key not in looks.PAINT and key not in looks.PLATED:
        c, rough, metal, coat = looks.PLAIN[key]
        m.diffuse_color = (*c, 1)
        rest = b.attr("GEOMETRY", "rest", "Vector")
        normal = _bump(b, _noise(b, rest, 60.0, 3.0), .12, .002) if key in ("rubber", "fender", "grit", "canvas", "rope", "rope_new") else None
        if key in ("coverall", "boat_cloth", "jacket"):                                                  # creases, sweat and grease
            fold = b.m("ADD", _noise(b, b.v("MULTIPLY", rest, (1.0, 1.0, 1.7)), 9.0, 2.0, .45), b.m("MULTIPLY", _noise(b, rest, 26.0, 2.0), .3))
            normal = _bump(b, fold, .35, .015)
            c = _mix(b, b.m("MULTIPLY", b.step(_noise(b, rest, 5.0, 4.0, .7), .48, .70), .45), c, tuple(v * .45 + .012 for v in c))
        if key == "rubber":                                                               # sun and salt make it grey, scuffs rub it dull
            c = _mix(b, b.m("MULTIPLY", b.step(_noise(b, rest, 2.4, 5.0, .7), .42, .68), .75), c, (.060, .060, .061))
        if key == "fender":                                                               # rubbed grey on its edges, smears of other boats' paint
            c = _mix(b, b.m("MULTIPLY", b.step(_noise(b, rest, 3.2, 6.0, .72), .50, .60), .55), c, (.018, .0205, .0235))
            c = _mix(b, b.m("MULTIPLY", b.step(_noise(b, b.v("MULTIPLY", rest, (2.0, .5, 5.0)), 2.6, 5.0, .7), .680, .705), .40), c, (.085, .092, .098))
            normal = _bump(b, b.m("ADD", _noise(b, rest, 3.0, 2.0), b.m("MULTIPLY", _noise(b, rest, 40.0, 3.0), .10)), .5, .022)
        if key == "ochre":                                                               # painted by hand on plate: dirt that ran down, chips, a little rust
            run = _noise(b, b.v("MULTIPLY", rest, (7.0, 7.0, .5)), 1.0, 5.0, .7)
            c = _mix(b, b.m("MULTIPLY", b.step(run, .50, .72), .26), c, tuple(v * .42 + .012 for v in c))
            chip = b.step(b.m("ADD", b.m("MULTIPLY", _noise(b, rest, 6.0, 6.0, .72), .75), b.m("MULTIPLY", run, .25)), .635, .650)
            c = _mix(b, chip, c, _mix(b, b.step(_noise(b, rest, 22.0), .42, .58), (.10, .085, .07), (.15, .05, .018)))
            normal = _bump(b, _noise(b, rest, 1.6, 2.0), .3, .012)
        if key == "signal":                                                               # paint that is walked on and knocked: chips to the grey under it, rust in them
            chip = b.step(_noise(b, rest, 13.0, 5.0, .68), .600, .612)
            c = _mix(b, b.m("MULTIPLY", b.step(_noise(b, rest, 2.2, 4.0, .65), .42, .68), .45), c, (.26, .17, .03))
            c = _mix(b, chip, c, _mix(b, b.step(_noise(b, rest, 30.0), .45, .6), (.10, .10, .10), (.16, .055, .018)))
        nt.links.new(_surface(b, c, rough, metal, coat, normal, .15 if key in ("fender", "rubber") else .5), out)
        return m
    # paint, with its wear: a dull film, rust that runs down, scuffs; all by the boat's own amount
    rest = b.attr("GEOMETRY", "rest", "Vector")
    x, y, z = b.split(rest)
    wear = b.attr("INSTANCER", WEAR)
    col = _paint(b, looks.PLATED.get(key) or looks.PAINT[key])
    big, mid = _noise(b, rest, .55), _noise(b, rest, 3.1, 4.0, .65)
    streak = _noise(b, b.v("MULTIPLY", rest, (5.5, 5.5, .32)), 1.0, 4.0, .65)
    if key in looks.PLATED:
        col, rough, normal = _plate(b, key, rest, col, wear, streak, mid, big)
        nt.links.new(_surface(b, col, rough, 0.0, {"floor": 0.0, "trim": 0.0, "lift": .12, "plating": .12}.get(key, .30), normal), out)
        return m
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
    return mesh_of(name, *bake.arrays(parts), all_lamps, at)


def mesh_of(name, a, names, all_lamps, at=(0, 0, 0)):
    """The same from ``bake.arrays``."""
    from dataclasses import replace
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


def _helps(o) -> bool:
    return any(k in o for k in (lamps.GLOW, lamps.LIGHT, lamps.BEAM))


def _own(root) -> tuple:
    """(her parts, her lamps' glows and lights, what others hung on her or her parts): another boat on her deck, a truck, a machine is not hers."""
    parts, lights, others, todo = [], [], [], [root]
    while todo:
        for o in todo.pop().children:
            if PART in o and TEXT not in o:
                parts.append(o)
                todo.append(o)
            elif _helps(o):
                lights += lamps._family(o)
            else:
                others.append(o)
    return parts, lights, others


@contextmanager
def _alone(root):
    """While it lasts nothing of others hangs on her: her lamps' state is hers only."""
    held = [(o, o.parent, o.matrix_parent_inverse.copy(), o.matrix_basis.copy()) for o in _own(root)[2]]
    for o, *_ in held:
        o.parent = None
    try:
        yield
    finally:
        for o, up, inv, basis in held:
            o.parent = up
            o.matrix_parent_inverse, o.matrix_basis = inv, basis


def _clear(obs) -> None:
    """Objects out of the project, with their meshes and lights when nobody else uses them."""
    data = {o.data for o in obs if o.data is not None}
    if obs:
        bpy.data.batch_remove(list(obs))
    data = [d for d in data if d.users == 0]
    if data:
        bpy.data.batch_remove(data)


def paint(root) -> None:
    """Her colours and wear on all her objects: no new mesh."""
    sp = spec(root)
    for ob in _own(root)[0]:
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


def _folder() -> str:
    """Where shapes are kept between projects; "" = not at all."""
    if FOLDER[0] is not None:
        return FOLDER[0]
    from . import ops_import
    return os.path.join(ops_import.cache_root(), "boats")


def _whole(sp, level) -> list:
    """The objects of a design that is drawn whole, without modules."""
    m = bake.model(sp, level)
    title = core.title(sp)
    out, todo = [], {n: m.moves[n].on if n in m.moves else "" for n in sorted({p.node for p in m.parts} | set(m.moves) | {"body"}, key=lambda n: n != "body")}
    while todo:
        for n in [n for n, on in todo.items() if on not in todo or on == n]:
            on = todo.pop(n)
            parts = [p for p in m.parts if p.node == n]
            at = tuple(m.moves[n].at) if n in m.moves else (0.0, 0.0, 0.0)
            out.append(pieces.Want(n, mesh(f"{title} {n}", parts, m.lamps, at) if parts else None, at, on if on in m.moves or on == "body" else "body" if n != "body" else ""))
    return out


def _put(scene, root, sp, level) -> None:
    """Her objects for these choices at this level. An object whose part is still there stays the same object – with what the user hung on it, and
    turned or moved as far from its rest as before."""
    d = SP.design_of(sp)
    want = pieces.wanted(d.frame.layout(sp), level, _folder()) if d.frame is not None else _whole(sp, level)
    title, col = core.title(sp), _collection(scene)
    have = {o[PART]: o for o in _own(root)[0]}
    here, made, old = {w.part for w in want}, {}, set()
    if level == "far":                                                     # what moves keeps its object, with nothing to see
        here |= set(have)
        for n, o in have.items():
            if n != "body" and o.type == "MESH":
                old.add(o.data)
                o.data = _nothing()
    for n in [n for n in have if n not in here]:
        _let_go(root, have.pop(n), old)
    place = {w.part: Vector(w.at) for w in want}
    for w in want:
        ob, mesh = have.get(w.part), w.mesh or _nothing()                  # (a small part that is thinned away at this level keeps its object too)
        if ob is not None and ob.type != "MESH":
            _let_go(root, ob, old)
            ob = None
        up = made.get(w.on, root) if w.on else root
        rest = place[w.part] - (place[w.on] if w.on in place else Vector())
        if ob is None:
            ob = bpy.data.objects.new(f"{title} {w.part}", mesh)
            ob[PART] = w.part
            col.objects.link(ob)
            ob.parent = up
            ob.location = rest
        else:
            old.add(ob.data)
            if ob.data != mesh:
                ob.data = mesh
            shift = rest - Vector(ob.get(REST, rest))
            if shift.length > 1e-6:
                from . import vehicles
                if vehicles._moves(ob, "location"):
                    ob.delta_location += shift
                else:
                    ob.location += shift
            if (ob.parent is None or PART in ob.parent or ob.parent == root) and ob.parent != up:
                ob.parent = up
                ob.matrix_parent_inverse = Matrix.Identity(4)
        ob[REST] = tuple(rest)
        if w.unit is not None:
            pieces.show(ob, w.unit)
        made[w.part] = ob
    root[LEVEL] = level
    gone = [m for m in old if isinstance(m, bpy.types.Mesh) and m.users == 0]
    if gone:
        bpy.data.batch_remove(gone)
    pieces.tidy()


def _nothing():
    return bpy.data.meshes.get("FR boat nothing") or bpy.data.meshes.new("FR boat nothing")


def _hang(ob, up) -> None:
    """Hang a thing of the user's on ``up`` (None = on nothing) where it is now. Its own numbers stay as they are, so its keys mean the same as before."""
    from . import vehicle_loads as VL
    W = ob.matrix_world.copy()
    M = ob.parent.matrix_world @ ob.matrix_parent_inverse if ob.parent_type == "OBJECT" and ob.parent is not None else None
    if M is not None and up is not None:
        ob.parent = up
        ob.matrix_parent_inverse = up.matrix_world.inverted() @ M
    elif M is not None and VL._keyed(ob):
        VL._on_a_stand(ob, M)
    else:
        ob.parent = up
        ob.matrix_world = W


def _let_go(root, ob, old) -> None:
    """Take a part away; what the user hung on it stays where it is, on the boat."""
    for c in list(ob.children):
        if PART in c and TEXT not in c:
            c.parent = root
        elif not _helps(c):
            _hang(c, root)
    if ob.data is not None:
        old.add(ob.data)
    _clear([o for c in ob.children for o in lamps._family(c)])
    bpy.data.objects.remove(ob)


def _light_up(scene, root, sp, state="", lights=True) -> None:
    _clear(_own(root)[1])
    with _alone(root):
        lamps.add(scene, root, state or (sp["state"] if sp["state"] != "AUTO" else "UNDER_WAY"), sea=True, seed=(sp["seed"] % 97) / 97, lights=lights)


def set_state(root, state: str) -> None:
    """Her lamps: under way, at anchor … (``core/lamps.SEA_STATES``)."""
    with _alone(root):
        lamps.set_state(root, state if state != "AUTO" else "UNDER_WAY", sea=True)


def add(scene, sp: dict, at=(0, 0, 0), heading=0.0, level="near", lights=True):
    """Put a boat there: ``at`` = the middle of her length on the water, ``heading`` in radians from +X. -> her empty"""
    bad = core.problems(sp)
    if bad:
        raise ValueError(bad[0])
    root = bpy.data.objects.new(core.title(sp), None)
    root.empty_display_size = 1.0
    root[TEXT] = SP.write(sp)
    root.matrix_world = Matrix.Translation(Vector(at)) @ Matrix.Rotation(heading, 4, "Z")
    _collection(scene).objects.link(root)
    try:
        _put(scene, root, sp, level)
        paint(root)
        _light_up(scene, root, sp, lights=lights)
    except Exception:                                                      # never half a ship
        remove(scene, root)
        raise
    return root


def change(scene, root, lights=True, **choices) -> list:
    """The boat with these choices (``core.boats.change_said``) where she is: her parts keep what was hung on them and how far they are turned.
    -> what gave way, in sentences. ``ValueError`` with a sentence when it cannot be: she is as she was."""
    old = spec(root)
    sp, said = core.change_said(old, **choices)
    bad = core.problems(sp)
    if bad:
        raise ValueError(bad[0])
    plain = {**sp, "paint": 0, "dirt": 0, "state": 0} == {**old, "paint": 0, "dirt": 0, "state": 0}
    if not plain:
        _put(scene, root, sp, root.get(LEVEL, "near"))
    if core.title(sp) != core.title(old) and root.name.startswith(core.title(old)):
        root.name = core.title(sp)
    root[TEXT] = SP.write(sp)
    paint(root)
    if not plain:
        _light_up(scene, root, sp, "" if sp["state"] != old["state"] else lamps.state_of(root), lights)
    elif sp["state"] != old["state"]:
        set_state(root, sp["state"])
    return said


def set_level(scene, root, level: str, lights=True) -> None:
    """Show her as "full", "close", "near", "light" or "far"; her place, her parts and their pose stay."""
    if level not in (*LEVELS, "full"):
        raise ValueError(f"no level '{level}'")
    if level == root.get(LEVEL):
        return
    sp = spec(root)
    state = lamps.state_of(root)
    _put(scene, root, sp, level)
    paint(root)
    _light_up(scene, root, sp, state, lights)


def remove(scene, root) -> None:
    """Take her out of the project. What others hung on her – a machine on deck, a boat – stays where it is."""
    parts, lights, others = _own(root)
    for o in others:
        _hang(o, root.parent)
    _clear([*lights, *parts, root])
    pieces.tidy()
