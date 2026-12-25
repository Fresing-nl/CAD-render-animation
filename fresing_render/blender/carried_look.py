"""The looks of what parts carry (task 0898b): one material per kind, its lumps, how rough its surface lies. All worked out from
numbers, no pictures and nobody else's work. A material reads ``fr_tex`` (a place that goes along with the material: on a bed
the part's own axes, in a stream the moment it left) and ``fr_deep`` (m over what it lies on: clear water)."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import soil as C
from . import ground_looks as GL
from . import live_made
from . import soil_draw as D

VERSION = 1
LUMPS = "FR carried lumps"


class Look:
    """How a kind looks. ``dark`` / ``light``: linear colours between its patches; ``grain``: patches a metre; ``rough``: roughness;
    ``bump``: how strong its small relief is; ``uneven``: m the surface goes up and down; ``lump``: m, its pieces (0 = none);
    ``share``: how many of the surface's points carry one; ``form``: their shape; ``bit``: m, the pieces that fall."""

    def __init__(self, dark, light, grain, rough, bump, uneven, lump, share, form, bit, wet=0.0):
        self.dark, self.light, self.grain, self.rough, self.bump = dark, light, grain, rough, bump
        self.uneven, self.lump, self.share, self.form, self.bit, self.wet = uneven, lump, share, form, bit, wet


LOOKS = {
    "Dry sand": Look((0.40, 0.29, 0.165), (0.62, 0.48, 0.31), 90, 0.95, 0.25, 0.012, 0.0, 0.0, "stone", 0.018),
    "Wet sand": Look((0.17, 0.115, 0.065), (0.30, 0.215, 0.13), 60, 0.75, 0.5, 0.035, 0.07, 0.25, "clod", 0.05),
    "Clay": Look((0.13, 0.078, 0.045), (0.25, 0.16, 0.10), 18, 0.62, 0.7, 0.06, 0.16, 0.45, "clod", 0.10),
    "Gravel": Look((0.13, 0.12, 0.11), (0.40, 0.375, 0.34), 30, 0.85, 1.0, 0.02, 0.055, 0.95, "stone", 0.045),
    "Mud": Look((0.055, 0.038, 0.025), (0.105, 0.074, 0.050), 9, 0.30, 0.35, 0.02, 0.0, 0.0, "clod", 0.03, 0.6),
    "Rubble": Look((0.17, 0.16, 0.15), (0.45, 0.43, 0.40), 14, 0.92, 0.9, 0.08, 0.26, 0.55, "block", 0.16),
    "Grain": Look((0.42, 0.25, 0.075), (0.70, 0.48, 0.19), 160, 0.70, 0.5, 0.006, 0.0, 0.0, "chip", 0.012),
    "Wood chips": Look((0.26, 0.145, 0.06), (0.58, 0.39, 0.20), 45, 0.88, 0.9, 0.03, 0.06, 0.95, "chip", 0.05),
    "Snow": Look((0.74, 0.79, 0.86), (0.90, 0.93, 0.97), 12, 0.60, 0.25, 0.05, 0.12, 0.25, "clod", 0.07),
    "Rubbish": Look((0.10, 0.10, 0.11), (0.42, 0.40, 0.36), 7, 0.65, 0.6, 0.10, 0.30, 0.75, "bag", 0.22),
    "Asphalt": Look((0.008, 0.008, 0.009), (0.045, 0.044, 0.043), 70, 0.55, 0.9, 0.025, 0.04, 0.60, "stone", 0.035, 0.2),
    "Fresh concrete": Look((0.20, 0.20, 0.195), (0.36, 0.355, 0.34), 26, 0.26, 0.22, 0.010, 0.0, 0.0, "stone", 0.02, 0.8),
    "Water": Look((0.010, 0.045, 0.050), (0.02, 0.10, 0.11), 3, 0.03, 0.05, 0.004, 0.0, 0.0, "drop", 0.018, 1.0),
}
BAGS = ((0.012, 0.013, 0.015), (0.55, 0.56, 0.56), (0.04, 0.10, 0.28), (0.36, 0.25, 0.14), (0.10, 0.22, 0.09), (0.45, 0.08, 0.05))


def of(kind: str) -> Look:
    return LOOKS[kind]


def material(kind: str):
    name = f"FR carried – {kind.lower()}"
    m = bpy.data.materials.get(name)
    if m is not None and m.library is None and m.get(D.TAG) == VERSION:
        return m
    if m is None or m.library is not None:
        m = live_made.made("materials", bpy.data.materials.new(name))
    m[D.TAG] = VERSION
    k = LOOKS[kind]
    m.diffuse_color = (*(0.5 * (a + b) for a, b in zip(k.dark, k.light)), 1.0)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    b = GL.Nodes(m.node_tree)
    tex = b.attribute("fr_tex").outputs["Vector"]

    def noise(scale, detail, rough=0.5):
        n = b.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        b.links.new(tex, n.inputs["Vector"])
        return n.outputs[0]
    fine, wide = noise(k.grain, 4.0, 0.6), noise(max(k.grain / 25.0, 1.3), 3.0)
    chance = b.new("ShaderNodeObjectInfo").outputs["Random"]                # (a lump's own; one number for the rest)
    tone = b.math("MULTIPLY_ADD", fine, 1.5, -0.55)
    tone = b.math("ADD", b.math("MULTIPLY", tone, 0.6), b.math("MULTIPLY_ADD", wide, 1.0, -0.3))
    lump = b.attribute("fr_lump").outputs["Fac"]
    tone = b.math("ADD", tone, b.math("MULTIPLY", lump, b.math("MULTIPLY_ADD", chance, 0.7, -0.35)), clamp=True)
    col = b.mix("RGBA", tone, (*k.dark, 1.0), (*k.light, 1.0))
    if k.form == "bag":
        ramp = b.new("ShaderNodeValToRGB")
        ramp.color_ramp.interpolation = "CONSTANT"
        el = ramp.color_ramp.elements
        while len(el) < len(BAGS):
            el.new(0.5)
        for i, c in enumerate(BAGS):
            el[i].position = (0.0, 0.34, 0.52, 0.64, 0.86, 0.94)[i]
        for i, c in enumerate(BAGS):
            el[i].color = (*c, 1.0)
        b.links.new(chance, ramp.inputs[0])
        col = b.mix("RGBA", lump, col, ramp.outputs[0])
    sh = b.new("ShaderNodeBsdfPrincipled")
    b.links.new(col, sh.inputs["Base Color"])
    rough = b.math("ADD", k.rough, b.math("MULTIPLY_ADD", fine, 0.24, -0.12), clamp=True) if k.rough > 0.1 else k.rough
    b.put(sh.inputs["Roughness"], rough)
    sh.inputs["Specular IOR Level"].default_value = 0.25 + 0.35 * k.wet
    if kind == "Fresh concrete":
        sh.inputs["Coat Weight"].default_value = 0.55
        sh.inputs["Coat Roughness"].default_value = 0.10
    if kind == "Snow":
        sh.inputs["Subsurface Weight"].default_value = 0.25
        sh.inputs["Subsurface Radius"].default_value = (0.03, 0.04, 0.05)
    bm = b.new("ShaderNodeBump")
    bm.inputs["Strength"].default_value = k.bump
    bm.inputs["Distance"].default_value = 0.35 / k.grain
    b.links.new(fine, bm.inputs["Height"])
    b.links.new(bm.outputs[0], sh.inputs["Normal"])
    out = sh.outputs[0]
    if kind == "Water":                                                      # clear where it is thin, dark where it is deep
        deep = b.attribute("fr_deep").outputs["Fac"]
        sh.inputs["Specular IOR Level"].default_value = 0.5
        thin = b.new("ShaderNodeBsdfTransparent")
        thin.inputs[0].default_value = (0.80, 0.93, 0.93, 1.0)
        shine = b.new("ShaderNodeBsdfGlossy")
        shine.inputs["Roughness"].default_value = 0.03
        b.links.new(bm.outputs[0], shine.inputs["Normal"])
        edge = b.new("ShaderNodeFresnel")
        edge.inputs["IOR"].default_value = 1.33
        b.links.new(bm.outputs[0], edge.inputs["Normal"])
        clear = b.new("ShaderNodeMixShader")
        b.links.new(edge.outputs[0], clear.inputs[0])
        b.links.new(thin.outputs[0], clear.inputs[1])
        b.links.new(shine.outputs[0], clear.inputs[2])
        body = b.new("ShaderNodeMixShader")
        b.put(body.inputs[0], b.math("SUBTRACT", 1.0, b.math("EXPONENT", b.math("MULTIPLY", deep, -2.2)), clamp=True))
        b.links.new(clear.outputs[0], body.inputs[1])
        b.links.new(sh.outputs[0], body.inputs[2])
        out = body.outputs[0]
        m.surface_render_method = "BLENDED"
    b.links.new(out, b.new("ShaderNodeOutputMaterial").inputs[0])
    return m


# ---------------------------------------------------------------------------------------------------- the lumps' shapes

def _ball(level: int = 1) -> tuple:
    import bmesh
    bm = bmesh.new()
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=level, radius=0.5)
        bm.verts.index_update()
        v = np.array([p.co for p in bm.verts], np.float64)
        f = [[p.index for p in q.verts] for q in bm.faces]
    finally:
        bm.free()
    return v, f


def _box() -> tuple:
    v = np.array([(x, y, z) for z in (-0.5, 0.5) for y in (-0.5, 0.5) for x in (-0.5, 0.5)], np.float64)
    return v, [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3], [0, 4, 6, 2], [1, 3, 7, 5]]


def _piece(form: str, n: int) -> tuple:
    """(points, faces) of one lump about 1 m across: number ``n`` of its form, always the same."""
    def chance(k, seed):
        return C.noise(np.arange(k), np.full(k, n * 7 + 3), seed + 11 * len(form)).astype(np.float64)
    if form in ("block", "chip"):
        v, f = _box()
        v = v * ((1.0, 0.72, 0.5) if form == "block" else (1.0, 0.45, 0.10))
        v += (np.stack([chance(8, s) for s in (1, 2, 3)], 1) - 0.5) * ((0.34, 0.30, 0.26) if form == "block" else (0.25, 0.25, 0.04))
        return v, f
    v, f = _ball(2 if form in ("bag", "drop") else 1)
    if form == "drop":
        return v, f
    r = {"stone": 0.45, "clod": 0.6, "bag": 0.35}[form]
    v = v * (1.0 - r / 2 + r * chance(len(v), 4))[:, None]
    v *= {"stone": (1.0, 0.8, 0.65), "clod": (1.0, 0.9, 0.7), "bag": (1.0, 0.8, 0.55)}[form]
    return v, f


def lumps(form: str):
    """The collection with a form's four lumps (in no scene: only the node trees take them)."""
    name = f"{LUMPS} {form}"
    c = next((c for c in bpy.data.collections if c.get(LUMPS) == f"{form} {VERSION}" and c.library is None), None)
    if c is not None and len(c.objects) == 4:
        return c
    if c is None:
        c = live_made.made("collections", bpy.data.collections.new("." + name))
        c[LUMPS] = f"{form} {VERSION}"
    for n in range(len(c.objects), 4):
        v, f = _piece(form, n)
        me = live_made.made("meshes", bpy.data.meshes.new(f".{name} {n + 1}"))
        me.from_pydata([tuple(p) for p in v], [], f)
        if form not in ("block", "chip", "stone"):
            me.shade_smooth()
        ob = live_made.made("objects", bpy.data.objects.new(f".{name} {n + 1}", me))
        ob[D.TAG] = "lump"
        c.objects.link(ob)
    return c
