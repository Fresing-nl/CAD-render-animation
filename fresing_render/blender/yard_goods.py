"""The things of ``core/yard_goods`` in the scene (task 0860h, round 2).

Every copy of one thing shares one mesh (``mesh(id, seed)``), so a full yard costs little more than its different shapes. They are props: they go and
come with "Props visible", stay out of the clash check and the machine, and lie in the props' collection. ``fr_yard_good`` on the object names it.
Materials: worked out from noise in the thing's own space, shifted by the object, so two of the same mesh do not wear the same stain; ``paint`` takes
the object's colour.
"""
from __future__ import annotations

import functools
import math

import bpy
import numpy as np

from ..core import yard_goods as Y

GOOD = "fr_yard_good"             # on an object: which thing
KIND = "YARD"                     # its prop kind (``surroundings.PROP_TAG``)
STAMP = "fr_yard_mat"             # on a mesh and a material: made by this version
VERSION = 1

# key -> (kind of surface, colour, roughness, metal)
LOOKS = {
    "paint": ("paint", None, .48, 0), **{k: ("paint", c, .5, 0) for k, c in Y.COLOURS.items()},
    "primer": ("paint", (.19, .055, .035), .75, 0), "pipe_green": ("paint", (.07, .16, .10), .5, 0), "wall": ("paint", (.58, .57, .52), .6, 0),
    "steel": ("metal", (.30, .30, .30), .42, .85), "galv": ("metal", (.47, .49, .50), .45, .8), "alu": ("metal", (.62, .63, .64), .35, .9), "chrome": ("plain", (.75, .75, .76), .08, 1),
    "tank": ("metal", (.55, .56, .56), .3, .75), "poly": ("plain", (.60, .63, .60), .38, 0), "rust": ("rust", (.22, .085, .035), .85, .1),
    "dark": ("plain", (.025, .026, .028), .55, 0), "rubber": ("dusty", (.022, .022, .022), .8, 0), "cable": ("dusty", (.016, .016, .018), .42, 0),
    "concrete": ("stone", (.36, .35, .32), .9, 0), "brick": ("stone", (.30, .10, .055), .9, 0), "paper": ("stone", (.55, .50, .42), .8, 0),
    "wood": ("wood", (.40, .25, .125), .8, 0), "wood2": ("wood", (.22, .165, .115), .9, 0), "bark": ("rough", (.085, .055, .035), .95, 0), "carton": ("stone", (.33, .19, .09), .85, 0),
    "tape": ("plain", (.30, .17, .06), .3, 0), "straw": ("rough", (.46, .33, .13), .95, 0), "leaf": ("rough", (.075, .13, .03), .8, 0), "rope": ("rough", (.36, .28, .17), .95, 0),
    "sand": ("ground", (.42, .30, .17), .95, 0), "gravel": ("ground", (.25, .24, .225), .95, 0), "soil": ("ground", (.10, .06, .035), .95, 0), "coal": ("ground", (.018, .018, .02), .6, 0),
    "tarp_blue": ("cloth", (.03, .10, .27), .45, 0), "tarp_green": ("cloth", (.03, .10, .05), .5, 0), "tarp_grey": ("cloth", (.24, .25, .25), .5, 0),
    "film": ("cloth", (.62, .66, .68), .18, 0), "blue_film": ("cloth", (.10, .25, .42), .3, 0), "film_green": ("cloth", (.20, .36, .16), .3, 0),
    "glass": ("plain", (.02, .03, .035), .05, 0), "glass_clear": ("clear", (.85, .92, .92), .05, 0), "glass_dark": ("clear", (.30, .34, .36), .1, 0),
    "lamp": ("plain", (.75, .75, .70), .2, 0), "reflex": ("plain", (.80, .80, .78), .3, 0), "water": ("plain", (.03, .04, .035), .04, 0), "bag": ("cloth", (.6, .58, .52), .7, 0),
}


def _in_own_space(t):
    """The thing's own metres, shifted by the object: the socket noise reads instead of the world's place."""
    co = t.n("TexCoord").outputs["Object"]
    info = t.n("ObjectInfo")
    v = t.n("VectorMath", operation="ADD")
    t.put(v.inputs[0], co)
    s = t.n("CombineXYZ")
    for i, k in enumerate((37.0, 91.0, 53.0)):
        t.put(s.inputs[i], t.m("MULTIPLY", info.outputs["Random"], k))
    t.put(v.inputs[1], s.outputs[0])
    return v.outputs[0], co, info


def material(key: str):
    name = f"FR yard {key}"
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get(STAMP) == VERSION:
        return mat
    from .maker_area import _Tree
    mat = mat or bpy.data.materials.new(name)
    kind, col, rough, metal = LOOKS[key]
    t = _Tree(mat)
    co, own, info = _in_own_space(t)

    def noise(scale, detail=4.0, r=.55, stretch=None):
        nd = t.n("TexNoise")
        c = co
        if stretch:
            mp = t.n("Mapping")
            mp.inputs["Scale"].default_value = stretch
            t.put(mp.inputs["Vector"], co)
            c = mp.outputs[0]
        t.put(nd.inputs["Vector"], c)
        nd.inputs["Scale"].default_value, nd.inputs["Detail"].default_value, nd.inputs["Roughness"].default_value = scale, detail, r
        return nd.outputs[0]

    def shade(c, f):
        return tuple(v * f for v in c)

    sep = t.n("SeparateXYZ")
    t.put(sep.inputs[0], own)
    low = t.rng(sep.outputs[2], 0.0, .55, .45, 0.0)                       # dirt splashed up from the ground
    DIRT = (.115, .095, .07)
    height, depth = None, .004
    if kind == "paint":
        base = info.outputs["Color"] if col is None else col
        n, f = noise(1.3, 4), noise(9.0, 6, .7)
        c = t.mix(t.rng(n, .35, .7, 0, .10), base, (.30, .29, .27))        # chalked by the sun
        streak = noise(5.0, 3, .6, (1, 1, .12))
        c = t.mix(t.rng(streak, .56, .75, 0, .30), c, DIRT)
        rust = t.rng(t.m("ADD", f, t.m("MULTIPLY", info.outputs["Random"], .06)), .70, .74)
        c = t.mix(rust, c, (.14, .05, .022))
        c = t.mix(t.m("MULTIPLY", low, t.rng(f, .3, .6)), c, DIRT)
        r = t.m("ADD", t.rng(n, .3, .7, rough - .1, rough + .15), t.m("MULTIPLY", rust, .3))
    elif kind == "rust":
        n, f = noise(2.2, 5, .65), noise(24, 5, .7)
        c = t.mix(t.rng(n, .35, .66), shade(col, .42), col)
        c = t.mix(t.rng(f, .52, .70, 0, .7), c, (.36, .16, .06))
        r, height, depth = rough, f, .002
    elif kind == "metal":
        n = noise(2.0, 4)
        c = t.mix(t.rng(n, .35, .7), shade(col, .72), col)
        c = t.mix(t.rng(noise(6, 5, .7), .66, .74, 0, .55), c, (.17, .10, .06))
        c = t.mix(t.m("MULTIPLY", low, .8), c, DIRT)
        r = t.rng(n, .3, .7, rough - .04, rough + .14)             # (fine speckles in the gloss look like granite)
    elif kind in ("stone", "ground", "rough"):
        big, mid, f = noise(1.1, 4), noise(7, 5, .65), noise({"stone": 60, "ground": 34, "rough": 40}[kind], 5, .7)
        c = t.mix(t.rng(big, .33, .7), shade(col, .62), shade(col, 1.12))
        c = t.mix(t.rng(mid, .5, .72, 0, .5), c, shade(col, .5))
        if kind == "ground":
            vo = t.n("TexVoronoi")
            t.put(vo.inputs["Vector"], co)
            vo.inputs["Scale"].default_value = 22
            c = t.mix(t.rng(vo.outputs["Distance"], .1, .6, .75, 0), c, shade(col, 1.45))
            height, depth = t.m("SUBTRACT", f, vo.outputs["Distance"]), .025
        else:
            height, depth = f, .003 if kind == "stone" else .012
        c = t.mix(t.m("MULTIPLY", low, .5), c, DIRT)
        r = rough
    elif kind == "wood":
        g = noise(9, 4, .6, (.35, 6, 6))
        n = noise(1.7, 3)
        tone = t.n("TexVoronoi")
        t.put(tone.inputs["Vector"], co)
        tone.inputs["Scale"].default_value = 1.9
        c = t.mix(t.rng(g, .3, .7), shade(col, .55), shade(col, 1.12))
        c = t.mix(t.rng(n, .38, .7, 0, .6), c, (.23, .205, .175))          # gone grey outdoors
        c = t.mix(t.rng(tone.outputs["Color"], .2, .8, 0, .25), c, shade(col, .45))
        r, height = rough, g
    elif kind == "cloth":
        n, w = noise(1.8, 3), noise(5.5, 3, .5, (1, 1, .5))
        c = t.mix(t.rng(n, .3, .7), shade(col, .72), shade(col, 1.12))
        c = t.mix(t.m("MULTIPLY", low, .7), c, DIRT)
        r, height, depth = rough, w, .05
    elif kind == "dusty":
        c = t.mix(t.rng(noise(3, 4), .4, .75, 0, .55), col, (.12, .105, .09))
        r = rough
    else:
        c, r = col, rough
    b = t.bsdf(c, r, metal, height, depth)
    if kind == "clear":
        cl = t.n("BsdfTransparent")
        t.put(cl.inputs[0], col)
        fr = t.n("Fresnel")
        mx = t.n("MixShader")
        t.put(mx.inputs[0], t.m("ADD", fr.outputs[0], .08))
        t.put(mx.inputs[1], cl.outputs[0])
        t.put(mx.inputs[2], b)
        b = mx.outputs[0]
    t.put(t.out.inputs[0], b)
    mat.diffuse_color = (*(col or (.3, .33, .36)), 1.0)
    mat[STAMP] = VERSION
    return mat


@functools.lru_cache(maxsize=512)
def _drawn(i: str, seed: int) -> tuple:
    """What was drawn once since the app started: Again takes many of them out of here."""
    return tuple(Y.draw(i, seed))


def mesh(i: str, seed: int = 0):
    """The one mesh of this thing, made once and kept while something shows it."""
    g = Y.GOODS[i]
    seed %= g.seeds
    name = f"FR yard {i} {seed}"
    me = bpy.data.meshes.get(name)
    if me is not None and me.get(STAMP) == VERSION and len(me.polygons):
        return me
    return mesh_of(name, _drawn(i, seed), me)


def mesh_of(name: str, parts, me=None):
    """A mesh of these parts (``core/vehicles/kit``) with the materials of ``LOOKS``."""
    keys = list(dict.fromkeys(p.mat for p in parts))
    V = np.concatenate([p.V for p in parts])
    at = np.cumsum([0] + [len(p.V) for p in parts])
    T = np.concatenate([p.T + at[k] for k, p in enumerate(parts)])
    N = np.concatenate([np.asarray(p.N, float).reshape(-1, 3) for p in parts])
    slot = np.concatenate([np.full(len(p.T), keys.index(p.mat)) for p in parts])
    me = me or bpy.data.meshes.new(name)
    me.clear_geometry()
    me.materials.clear()
    for k in keys:
        me.materials.append(material(k))
    n = len(T)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(3 * n)
    me.loops.foreach_set("vertex_index", T.astype(np.int32).ravel())
    me.polygons.add(n)
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * n, 3, dtype=np.int32))
    me.polygons.foreach_set("material_index", slot.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(n, bool))
    me.update(calc_edges=True)
    if len(N) == 3 * n:
        ln = np.linalg.norm(N, axis=1)
        N[ln < .5] = (0, 0, 1)
        me.normals_split_custom_set(N.astype(np.float32))
    elif len(N) == len(V):
        me.normals_split_custom_set_from_vertices(N.astype(np.float32))
    me[STAMP] = VERSION
    return me


def add(coll, i: str, x: float, y: float, z: float, turn: float = 0.0, seed: int = 0, look: str = "", show: bool = True):
    """One of them at its place, turned by ``turn`` degrees; ``look``: its paint, a word of ``Y.COLOURS``."""
    from . import surroundings as SU
    g = Y.GOODS[i]
    ob = bpy.data.objects.new(g.label, mesh(i, seed))
    coll.objects.link(ob)
    ob[SU.PROP_TAG] = KIND
    ob[GOOD] = i
    c = Y.COLOURS.get(look) or (.33, .35, .36)
    ob.color = (*c, 1.0)
    ob.location = (x, y, z)
    ob.rotation_euler = (0.0, 0.0, math.radians(turn))
    ob.hide_render = ob.hide_viewport = not show
    return ob


def tidy() -> None:
    """Shapes and materials nothing shows any more go out of the project."""
    for lib in (bpy.data.meshes, bpy.data.materials):
        bpy.data.batch_remove([d for d in lib if d.users == 0 and d.library is None and d.get(STAMP)])
