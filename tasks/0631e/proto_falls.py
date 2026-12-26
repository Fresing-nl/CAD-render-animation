"""Task 0631e findings: a waterfall and a weir on a small test site, three looks of the falling water, rendered in
Cycles and EEVEE and timed against the same picture without the falls. Prototype only (the build goes into
``blender/maker_falls.py``). Blender 5.2.3 as a Python module (the venv's bpy). From the repository's root:

    ~/venv/bin/python tasks/0631e/proto_falls.py <engine> <look> [size]     engine CYCLES | EEVEE, look none | clear |
                                                                          white | spray ; size e.g. 960x540
    -> tasks/0631e/img/<view>_<engine>_<look>.jpg and a line in tasks/0631e/numbers.jsonl

Physics (sources in tasks/0631e/FINDINGS.md): the river's flow q per metre of width; at a free overfall the brink
depth is 0.715 x the critical depth yc = (q²/g)^(1/3) (Rouse 1936), so the water leaves the lip at vb = q / (0.715 yc)
and falls as a projectile (the nappe); its thickness = q / v. A broad-crested weir passes q = 1.705 H^1.5 (SI), so the
crest stands H below the water upstream.
"""
import json
import math
import os
import sys
import time

sys.path.insert(0, os.getcwd())
import bpy                                    # noqa: E402
import numpy as np                            # noqa: E402
from mathutils import Vector                  # noqa: E402

import fresing_render                         # noqa: E402,F401
from fresing_render.core import water as W    # noqa: E402
from fresing_render.blender import maker_terrain as MT   # noqa: E402
from fresing_render.blender import maker_water as MW     # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
G = 9.81
FALL_AT = -6.0       # x of the waterfall (a point clicked twice)
WEIR_AT = 16.0       # x of the weir
TOP, FOOT = 2.6, 0.55        # the waterfall's water above and below
WEIR_UP, WEIR_DOWN = 0.45, -0.55


# ---------------------------------------------------------------------------------------------------- the site

def site():
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    MT.forget()
    MW.forget()
    t = MT.make(sc, 80.0, 56.0, 0.5, centre=(0.0, 0.0))
    X, Y = t.grid(t._all())
    # a valley along x: a plateau upstream, a rock step at FALL_AT, a gentle reach, the weir, a lower reach
    z = np.where(X < FALL_AT, 3.4 - 0.01 * (X - FALL_AT), 1.35 - 0.02 * (X - FALL_AT))
    z = np.where(X > WEIR_AT, z - 0.6, z)
    z = z + 0.10 * np.abs(Y) + 0.004 * Y ** 2
    rng = np.random.default_rng(3)
    z = z + 0.08 * rng.standard_normal(z.shape)
    t.base += z.astype(np.float32)
    t._changed(t._all())
    for k in range(9):                                          # rock round the step
        t.paint_dab(5, FALL_AT + 0.6, -8.0 + 2.0 * k, 3.0, amount=1.0)
    MT.update(sc)
    r = W.River(id="river 1", points=((-38.0, 0.0), (FALL_AT, 0.0), (FALL_AT, 0.0), (WEIR_AT, 0.0), (WEIR_AT, 0.0),
                                      (38.0, 0.0)),
                levels=(2.85, TOP, FOOT, WEIR_UP, WEIR_DOWN, -0.85), width=5.0, depth=0.8)
    MW.add(sc, r)
    MW.refresh(sc)
    w = MW.water(sc)
    return sc, t, w


# ---------------------------------------------------------------------------------------------------- physics

def flow(width=5.0, depth=0.8, speed=1.0):
    """q (m²/s per m of width) of the river's parabola at its mean speed."""
    return speed * 2.0 / 3.0 * depth


def brink(q):
    yc = (q * q / G) ** (1 / 3)
    yb = 0.715 * yc
    return yb, q / yb


def weir_head(q):
    return (q / 1.705) ** (2 / 3)


# ---------------------------------------------------------------------------------------------------- meshes

def mesh_object(name, V, F, attrs=None, coll=None):
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", np.asarray(V, np.float32).ravel())
    F = [list(map(int, f)) for f in F]
    flat = np.array([i for f in F for i in f], np.int32)
    tot = np.array([len(f) for f in F], np.int32)
    me.loops.add(len(flat))
    me.loops.foreach_set("vertex_index", flat)
    me.polygons.add(len(F))
    me.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(tot)[:-1]]).astype(np.int32))
    me.polygons.foreach_set("loop_total", tot)
    me.update()
    for k, a in (attrs or {}).items():
        a = np.asarray(a, np.float32)
        at = me.attributes.new(k, "FLOAT_VECTOR" if a.ndim == 2 else "FLOAT", "POINT")
        if a.ndim == 2:
            a3 = np.zeros((len(a), 3), np.float32)
            a3[:, :a.shape[1]] = a
            at.data.foreach_set("vector", a3.ravel())
        else:
            at.data.foreach_set("value", a)
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def grid_faces(nr, nc):
    i = np.arange(nr - 1)[:, None] * nc + np.arange(nc - 1)[None, :]
    i = i.ravel()
    return np.stack([i, i + 1, i + 1 + nc, i + nc], 1)


def nappe(x0, y0, top, bottom, width, toward, q, rows=28, cols=24, wobble=True):
    """The falling sheet: a thin solid from the lip at (x0, y0, top) down to 0.15 m under ``bottom``. Points carry
    ``fr_fall`` = (m down along the sheet, m across from its middle, 0 … 1 down) – the material reads it."""
    yb, vb = brink(q)
    d = np.array([math.cos(math.radians(toward)), math.sin(math.radians(toward)), 0.0])
    n = np.array([-d[1], d[0], 0.0])
    T = math.sqrt(2.0 * (top - bottom + 0.15) / G)
    tt = np.linspace(0.0, T, rows) ** 1.0
    u = tt / T
    a = np.linspace(-width / 2, width / 2, cols)
    # the jet: x = vb t, z = top - g t²/2 (the upper surface); its thickness q / v shrinks as it speeds up
    v = np.sqrt(vb ** 2 + (G * tt) ** 2)
    th = np.clip(q / v, 0.03, yb)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(vb * tt), np.diff(0.5 * G * tt ** 2)))])
    # sides draw in a little as the sheet falls (it narrows), a slow wobble along the lip
    shrink = 1.0 - 0.06 * u
    rng = np.random.default_rng(7)
    wob = (0.04 * np.sin(a * 2.1 + 1.0) + 0.03 * np.sin(a * 5.3)) if wobble else 0.0 * a
    Vs, A = [], []
    for side, off in ((0, 0.0), (1, 1.0)):
        for i in range(rows):
            z = top - 0.5 * G * tt[i] ** 2 - off * th[i]
            for j in range(cols):
                along = vb * tt[i] + (wob[j] if np.ndim(wob) else 0.0) * u[i]
                p = np.array([x0, y0, 0.0]) + d * along + n * a[j] * shrink[i]
                p[2] = z
                Vs.append(p)
                A.append((s[i], a[j] * shrink[i], u[i]))
    Vs = np.array(Vs)
    A = np.array(A)
    F = grid_faces(rows, cols)
    F2 = F[:, ::-1] + rows * cols
    m = rows * cols
    # close the lip, the sides
    lip = [[j, j + m, j + 1 + m, j + 1] for j in range(cols - 1)]
    left = [[i * cols, (i + 1) * cols, (i + 1) * cols + m, i * cols + m] for i in range(rows - 1)]
    right = [[i * cols + cols - 1 + m, (i + 1) * cols + cols - 1 + m, (i + 1) * cols + cols - 1, i * cols + cols - 1]
             for i in range(rows - 1)]
    F = np.concatenate([F, F2, np.array(lip), np.array(left), np.array(right)])
    land = np.array([x0, y0]) + d[:2] * vb * T
    return Vs, F, A, land, T, vb


def ellipse(cx, cy, z, ra, rb, toward, rings=10, segs=48):
    """A flat disc (foam at the foot): ``fr_fall`` = (m from the middle along, across, 0 middle … 1 edge)."""
    d = np.array([math.cos(math.radians(toward)), math.sin(math.radians(toward))])
    n = np.array([-d[1], d[0]])
    V = [(cx, cy, z)]
    A = [(0.0, 0.0, 0.0)]
    for r in range(1, rings + 1):
        f = r / rings
        for k in range(segs):
            ang = 2 * math.pi * k / segs
            al, ac = ra * f * math.cos(ang), rb * f * math.sin(ang)
            p = np.array([cx, cy]) + d * al + n * ac
            V.append((p[0], p[1], z))
            A.append((al, ac, f))
    F = []
    for k in range(segs):
        F.append((0, 1 + k, 1 + (k + 1) % segs, 1 + (k + 1) % segs))
    for r in range(1, rings):
        b0, b1 = 1 + (r - 1) * segs, 1 + r * segs
        for k in range(segs):
            F.append((b0 + k, b1 + k, b1 + (k + 1) % segs, b0 + (k + 1) % segs))
    F = np.array(F)
    return np.array(V), F, np.array(A)


def weir_body(x0, y0, crest, bed, width, toward, gate=False):
    """The weir: a concrete sill across the channel (upstream face, a 0.4 m crest, a 1 : 1.5 glacis, a 2.5 m apron)
    and wing walls into the banks. Returns the objects' (V, F) and the glacis' profile for the water over it."""
    d = np.array([math.cos(math.radians(toward)), math.sin(math.radians(toward)), 0.0])
    n = np.array([-d[1], d[0], 0.0])
    o = np.array([x0, y0, 0.0])
    toe = bed + 0.05
    run = 1.5 * (crest - toe)
    prof = [(-0.6, bed - 0.4), (-0.6, crest), (0.0, crest), (run, toe), (run + 2.5, toe), (run + 2.5, bed - 0.4)]
    half = width / 2 + 1.0
    V = []
    for side in (-half, half):
        for (a, z) in prof:
            p = o + d * a + n * side
            V.append((p[0], p[1], z))
    k = len(prof)
    F = [list(range(k))[::-1], list(range(k, 2 * k))]
    for i in range(k):
        j = (i + 1) % k
        F.append([i, j, j + k, i + k])
    parts = [(np.array(V), F)]
    # wing walls: 0.4 m thick, from 1.5 m upstream to the apron's end, 0.6 m over the crest
    wall_top = crest + 0.9
    for side in (-1, 1):
        c = side * (width / 2 + 0.2)
        ends = (-1.5, run + 2.5)
        V = []
        for a in ends:
            for cc in (c - 0.2, c + 0.2):
                for z in (bed - 0.4, wall_top):
                    p = o + d * a + n * cc
                    V.append((p[0], p[1], z))
        F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3], [0, 2, 6, 4]]
        parts.append((np.array(V), F))
    if gate:
        # a plain lifting gate, raised: two steel posts on the walls, a beam, the gate leaf up in its frame
        for side in (-1, 1):
            c = side * (width / 2 + 0.2)
            V = []
            for a in (-0.25, 0.05):
                for cc in (c - 0.12, c + 0.12):
                    for z in (wall_top, wall_top + 2.2):
                        p = o + d * a + n * cc
                        V.append((p[0], p[1], z))
            parts.append((np.array(V), [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3],
                                        [0, 2, 6, 4]]))
        for (a0, a1, z0, z1, w2) in ((-0.3, 0.1, wall_top + 2.2, wall_top + 2.5, width / 2 + 0.35),
                                     (-0.18, -0.06, wall_top + 0.5, wall_top + 1.9, width / 2 + 0.05)):
            V = []
            for a in (a0, a1):
                for cc in (-w2, w2):
                    for z in (z0, z1):
                        p = o + d * a + n * cc
                        V.append((p[0], p[1], z))
            parts.append((np.array(V), [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [1, 5, 7, 3],
                                        [0, 2, 6, 4]]))
    return parts, run, toe


def over_weir(x0, y0, crest, head, toe, run, width, toward, below, rows=30, cols=20):
    """The water over the weir: from 1 m upstream at crest + head, thinning over the crest (critical depth ~ 2/3 H),
    a thin sheet down the glacis, into the water below at the toe. ``fr_fall`` as the nappe's."""
    d = np.array([math.cos(math.radians(toward)), math.sin(math.radians(toward)), 0.0])
    n = np.array([-d[1], d[0], 0.0])
    o = np.array([x0, y0, 0.0])
    a_s = np.concatenate([np.linspace(-1.2, 0.0, 8), np.linspace(0.0, run + 0.6, rows - 8)[1:]])
    z = []
    for a in a_s:
        if a <= 0.0:
            f = (a + 1.2) / 1.2
            z.append(crest + head * (1.0 - 0.33 * f * f))
        elif a <= run:
            g = crest - (crest - toe) * (a / run)
            z.append(max(g + 0.06, below))
        else:
            z.append(below + 0.02)
    z = np.array(z)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(a_s), np.diff(z)))])
    u = np.clip(a_s / max(run, 0.1), 0.0, 1.0)
    acr = np.linspace(-width / 2 - 0.05, width / 2 + 0.05, cols)
    V, A = [], []
    for i in range(len(a_s)):
        for j in range(cols):
            p = o + d * a_s[i] + n * acr[j]
            V.append((p[0], p[1], z[i]))
            A.append((s[i] - s[8], acr[j], u[i]))
    return np.array(V), grid_faces(len(a_s), cols), np.array(A)


# ---------------------------------------------------------------------------------------------------- materials

def _n(nt, kind, loc, **inputs):
    nd = nt.nodes.new(kind)
    nd.location = loc
    for k, v in inputs.items():
        nd.inputs[k].default_value = v
    return nd


def white_water(name, look, speed=4.0, foam_base=0.0, foam_gain=1.0, holes=True):
    """The falling water's material. ``look`` "clear": a glassy sheet with streaks; "white": aerated – white streaks
    that grow downwards, broken (see-through gaps) near the bottom. The streaks run down by the object's ``fr_t`` (a
    simple-expression driver: seconds) – no Python driver, no Scene Time in a node tree."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _n(nt, "ShaderNodeOutputMaterial", (1400, 0))
    at = _n(nt, "ShaderNodeAttribute", (-1200, 0))
    at.attribute_name = "fr_fall"
    tim = _n(nt, "ShaderNodeAttribute", (-1200, -250))
    tim.attribute_type = "OBJECT"
    tim.attribute_name = "fr_t"
    sep = _n(nt, "ShaderNodeSeparateXYZ", (-1000, 0))
    nt.links.new(at.outputs["Vector"], sep.inputs[0])
    mul = _n(nt, "ShaderNodeMath", (-1000, -250))
    mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = speed
    nt.links.new(tim.outputs["Fac"], mul.inputs[0])
    sub = _n(nt, "ShaderNodeMath", (-800, 0))
    sub.operation = "SUBTRACT"
    nt.links.new(sep.outputs[0], sub.inputs[0])
    nt.links.new(mul.outputs[0], sub.inputs[1])
    # streak coordinates: across fine, along coarse (stretched streaks)
    comb = _n(nt, "ShaderNodeCombineXYZ", (-600, 0))
    sx = _n(nt, "ShaderNodeMath", (-800, 150))
    sx.operation = "MULTIPLY"
    sx.inputs[1].default_value = 9.0
    nt.links.new(sep.outputs[1], sx.inputs[0])
    sy = _n(nt, "ShaderNodeMath", (-800, -120))
    sy.operation = "MULTIPLY"
    sy.inputs[1].default_value = 0.55
    nt.links.new(sub.outputs[0], sy.inputs[0])
    nt.links.new(sx.outputs[0], comb.inputs[0])
    nt.links.new(sy.outputs[0], comb.inputs[1])
    noise = _n(nt, "ShaderNodeTexNoise", (-400, 0))
    noise.inputs["Scale"].default_value = 1.6
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    nt.links.new(comb.outputs[0], noise.inputs["Vector"])
    # aeration: grows down the sheet (u), plus the streaks
    aer = _n(nt, "ShaderNodeMapRange", (-200, 200))
    aer.inputs["From Min"].default_value = 0.0
    aer.inputs["From Max"].default_value = 1.0
    aer.inputs["To Min"].default_value = foam_base
    aer.inputs["To Max"].default_value = foam_base + foam_gain
    nt.links.new(sep.outputs[2], aer.inputs["Value"])
    add = _n(nt, "ShaderNodeMath", (0, 100))
    add.operation = "ADD"
    nt.links.new(aer.outputs[0], add.inputs[0])
    nt.links.new(noise.outputs["Fac"], add.inputs[1])
    foam = _n(nt, "ShaderNodeMapRange", (200, 100))
    foam.inputs["From Min"].default_value = 0.75 if look == "clear" else 0.55
    foam.inputs["From Max"].default_value = 1.15 if look == "clear" else 0.95
    nt.links.new(add.outputs[0], foam.inputs["Value"])
    bump = _n(nt, "ShaderNodeBump", (200, -250))
    bump.inputs["Strength"].default_value = 0.35
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    wat = _n(nt, "ShaderNodeBsdfPrincipled", (500, 300))
    wat.inputs["Base Color"].default_value = (0.75, 0.85, 0.82, 1)
    wat.inputs["Roughness"].default_value = 0.04
    wat.inputs["IOR"].default_value = 1.33
    wat.inputs["Transmission Weight"].default_value = 1.0
    nt.links.new(bump.outputs[0], wat.inputs["Normal"])
    wht = _n(nt, "ShaderNodeBsdfPrincipled", (500, -200))
    wht.inputs["Base Color"].default_value = (0.82, 0.86, 0.88, 1)
    wht.inputs["Roughness"].default_value = 0.5
    nt.links.new(bump.outputs[0], wht.inputs["Normal"])
    mix = _n(nt, "ShaderNodeMixShader", (800, 100))
    nt.links.new(foam.outputs[0], mix.inputs[0])
    nt.links.new(wat.outputs[0], mix.inputs[1])
    nt.links.new(wht.outputs[0], mix.inputs[2])
    last = mix
    if holes and look != "clear":
        # broken water near the bottom and at the sides: see-through gaps where the streaks thin out
        hole = _n(nt, "ShaderNodeMapRange", (800, -250))
        hole.inputs["From Min"].default_value = 0.18
        hole.inputs["From Max"].default_value = 0.42
        nt.links.new(noise.outputs["Fac"], hole.inputs["Value"])
        tr = _n(nt, "ShaderNodeBsdfTransparent", (800, -400))
        mix2 = _n(nt, "ShaderNodeMixShader", (1100, 0))
        nt.links.new(hole.outputs[0], mix2.inputs[0])
        nt.links.new(tr.outputs[0], mix2.inputs[1])
        nt.links.new(mix.outputs[0], mix2.inputs[2])
        last = mix2
    nt.links.new(last.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "DITHERED"
    return m


def foot_foam(name, look):
    """Foam on the pool at the foot: white patches that thin out to the edge (``fr_fall`` z = 0 middle … 1 edge),
    drifting outwards by ``fr_t``; transparent between the patches."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _n(nt, "ShaderNodeOutputMaterial", (1200, 0))
    at = _n(nt, "ShaderNodeAttribute", (-1000, 0))
    at.attribute_name = "fr_fall"
    tim = _n(nt, "ShaderNodeAttribute", (-1000, -250))
    tim.attribute_type = "OBJECT"
    tim.attribute_name = "fr_t"
    sep = _n(nt, "ShaderNodeSeparateXYZ", (-800, 0))
    nt.links.new(at.outputs["Vector"], sep.inputs[0])
    sh = _n(nt, "ShaderNodeMath", (-600, 100))
    sh.operation = "MULTIPLY_ADD"
    sh.inputs[1].default_value = -0.4
    nt.links.new(tim.outputs["Fac"], sh.inputs[0])
    nt.links.new(sep.outputs[0], sh.inputs[2])
    comb = _n(nt, "ShaderNodeCombineXYZ", (-400, 0))
    nt.links.new(sh.outputs[0], comb.inputs[0])
    nt.links.new(sep.outputs[1], comb.inputs[1])
    nt.links.new(tim.outputs["Fac"], comb.inputs[2])
    vor = _n(nt, "ShaderNodeTexVoronoi", (-200, 200))
    vor.feature = "DISTANCE_TO_EDGE"
    vor.inputs["Scale"].default_value = 12.0
    nt.links.new(comb.outputs[0], vor.inputs["Vector"])
    noise = _n(nt, "ShaderNodeTexNoise", (-200, -100))
    noise.inputs["Scale"].default_value = 0.9
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(comb.outputs[0], noise.inputs["Vector"])
    # foam = (lace of the cells' edges + noise) fading to the edge
    lace = _n(nt, "ShaderNodeMapRange", (0, 200))
    lace.inputs["From Min"].default_value = 0.06
    lace.inputs["From Max"].default_value = 0.0
    nt.links.new(vor.outputs["Distance"], lace.inputs["Value"])
    fade = _n(nt, "ShaderNodeMapRange", (0, -150))
    fade.inputs["From Min"].default_value = 1.0
    fade.inputs["From Max"].default_value = 0.25
    nt.links.new(sep.outputs[2], fade.inputs["Value"])
    a1 = _n(nt, "ShaderNodeMath", (200, 100))
    a1.operation = "MULTIPLY_ADD"
    a1.inputs[2].default_value = 0.0
    a1.inputs[1].default_value = 0.0
    nt.links.new(lace.outputs[0], a1.inputs[0])
    nt.links.new(noise.outputs["Fac"], a1.inputs[2])
    a2 = _n(nt, "ShaderNodeMath", (400, 0))
    a2.operation = "MULTIPLY"
    nt.links.new(a1.outputs[0], a2.inputs[0])
    nt.links.new(fade.outputs[0], a2.inputs[1])
    cov = _n(nt, "ShaderNodeMapRange", (600, 0))
    cov.inputs["From Min"].default_value = 0.30 if look != "clear" else 0.45
    cov.inputs["From Max"].default_value = 0.55 if look != "clear" else 0.75
    nt.links.new(a2.outputs[0], cov.inputs["Value"])
    wht = _n(nt, "ShaderNodeBsdfPrincipled", (600, -250))
    wht.inputs["Base Color"].default_value = (0.8, 0.84, 0.85, 1)
    wht.inputs["Roughness"].default_value = 0.6
    tr = _n(nt, "ShaderNodeBsdfTransparent", (600, -450))
    mix = _n(nt, "ShaderNodeMixShader", (900, 0))
    # small dark bubble lines through the foam (the cells' edges)
    bub = _n(nt, "ShaderNodeMath", (750, 200))
    bub.operation = "MULTIPLY_ADD"
    bub.inputs[1].default_value = -0.45
    bub.inputs[2].default_value = 1.0
    nt.links.new(lace.outputs[0], bub.inputs[0])
    cb = _n(nt, "ShaderNodeMath", (850, 100))
    cb.operation = "MULTIPLY"
    nt.links.new(cov.outputs[0], cb.inputs[0])
    nt.links.new(bub.outputs[0], cb.inputs[1])
    nt.links.new(cb.outputs[0], mix.inputs[0])
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(wht.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.surface_render_method = "DITHERED"
    return m


def spray_material(name):
    """Mist at the foot: a thin white scattering volume, densest low in the middle (Object coordinates of a unit
    sphere), broken by noise."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = _n(nt, "ShaderNodeOutputMaterial", (800, 0))
    tc = _n(nt, "ShaderNodeTexCoord", (-800, 0))
    ln = _n(nt, "ShaderNodeVectorMath", (-600, 100))
    ln.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    fall = _n(nt, "ShaderNodeMapRange", (-400, 100))
    fall.inputs["From Min"].default_value = 1.0
    fall.inputs["From Max"].default_value = 0.2
    nt.links.new(ln.outputs["Value"], fall.inputs["Value"])
    noise = _n(nt, "ShaderNodeTexNoise", (-400, -150))
    noise.inputs["Scale"].default_value = 3.0
    noise.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    mu = _n(nt, "ShaderNodeMath", (-200, 0))
    mu.operation = "MULTIPLY"
    nt.links.new(fall.outputs[0], mu.inputs[0])
    nt.links.new(noise.outputs["Fac"], mu.inputs[1])
    den = _n(nt, "ShaderNodeMath", (0, 0))
    den.operation = "MULTIPLY"
    den.inputs[1].default_value = 2.5
    nt.links.new(mu.outputs[0], den.inputs[0])
    vol = _n(nt, "ShaderNodeVolumePrincipled", (300, 0))
    vol.inputs["Color"].default_value = (0.95, 0.97, 1.0, 1)
    nt.links.new(den.outputs[0], vol.inputs["Density"])
    nt.links.new(vol.outputs[0], out.inputs["Volume"])
    return m


def concrete(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    noise = _n(nt, "ShaderNodeTexNoise", (-600, 200))
    noise.inputs["Scale"].default_value = 0.7
    noise.inputs["Detail"].default_value = 4.0
    ramp = _n(nt, "ShaderNodeMapRange", (-300, 200))
    ramp.data_type = "FLOAT_VECTOR" if False else "FLOAT"
    ramp.inputs["To Min"].default_value = 0.26
    ramp.inputs["To Max"].default_value = 0.40
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    comb = _n(nt, "ShaderNodeCombineColor", (-100, 200))
    for k in range(3):
        nt.links.new(ramp.outputs[0], comb.inputs[k])
    nt.links.new(comb.outputs[0], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.85
    return m


def steel(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (0.08, 0.16, 0.24, 1)
    p.inputs["Roughness"].default_value = 0.45
    p.inputs["Metallic"].default_value = 0.3
    return m


def timed(ob):
    """``fr_t`` = seconds, by a simple-expression driver (works with scripts off)."""
    ob["fr_t"] = 0.0
    fc = ob.driver_add('["fr_t"]')
    fc.driver.type = "SCRIPTED"
    fc.driver.expression = "frame / 25.0"
    assert fc.driver.is_simple_expression


# ---------------------------------------------------------------------------------------------------- the falls

def build(sc, t, w, look, gate=False):
    coll = bpy.data.collections.new("FR falls (proto)")
    sc.collection.children.link(coll)
    r = t.stamp("river 1")
    q = flow(r.width, r.depth, 1.0)
    falls = w.falls
    made = {}
    for f in falls:
        if abs(f.x - FALL_AT) < 1.0:                             # the waterfall
            V, F, A, land, T, vb = nappe(f.x + 0.05, f.y, f.top, f.bottom, f.width * 0.92, f.toward, q)
            ob = mesh_object("FR fall sheet", V, F, {"fr_fall": A}, coll)
            ob.data.materials.append(white_water("FR fall water", look, foam_base=-0.25, foam_gain=1.0))
            timed(ob)
            V, F, A = ellipse(land[0] + 0.8, land[1], f.bottom + 0.015, max(2.2, 1.2 * f.height), f.width * 0.65,
                              f.toward)
            fo = mesh_object("FR fall foam", V, F, {"fr_fall": A}, coll)
            fo.data.materials.append(foot_foam("FR fall foam", look))
            timed(fo)
            made["fall"] = dict(height=round(f.height, 2), throw=round(vb * T, 2), lip_speed=round(vb, 2),
                                q=round(q, 3))
            if look == "spray":
                bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=1.0,
                                                     location=(land[0] + 0.4, land[1], f.bottom + 0.2))
                sp = bpy.context.active_object
                sp.name = "FR fall spray"
                sp.scale = (1.6, f.width * 0.55, 0.9 * f.height * 0.6)
                for c in sp.users_collection:
                    c.objects.unlink(sp)
                coll.objects.link(sp)
                sp.data.materials.append(spray_material("FR fall spray"))
        elif abs(f.x - WEIR_AT) < 1.0:                           # the weir
            H = weir_head(q)
            crest = f.top - H
            bed = f.bottom - r.depth
            parts, run, toe = weir_body(f.x, f.y, crest, bed, f.width, f.toward, gate=gate)
            cm, sm = concrete("FR weir concrete"), steel("FR weir steel")
            for k, (V, F) in enumerate(parts):
                ob = mesh_object(f"FR weir {k}", V, F, None, coll)
                ob.data.materials.append(cm if k < 3 else sm)
                for p in ob.data.polygons:
                    p.use_smooth = False
            V, F, A = over_weir(f.x, f.y, crest, H, toe, run, f.width, f.toward, f.bottom)
            ob = mesh_object("FR weir water", V, F, {"fr_fall": A}, coll)
            ob.data.materials.append(white_water("FR weir water", look, speed=2.5, foam_base=-0.3, foam_gain=1.2))
            timed(ob)
            d = np.array([math.cos(math.radians(f.toward)), math.sin(math.radians(f.toward))])
            c = np.array([f.x, f.y]) + d * (run + 1.0)
            V, F, A = ellipse(c[0], c[1], f.bottom + 0.015, 1.8, f.width * 0.6, f.toward)
            fo = mesh_object("FR weir foam", V, F, {"fr_fall": A}, coll)
            fo.data.materials.append(foot_foam("FR weir foam", look))
            timed(fo)
            made["weir"] = dict(head=round(H, 3), crest=round(crest, 2), drop=round(f.height, 2), q=round(q, 3))
    return coll, made


# ---------------------------------------------------------------------------------------------------- render

def light(sc, engine, size, samples):
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.data.angle = 0.02
    sun.rotation_euler = (0.9, 0.2, 2.2)
    sc.collection.objects.link(sun)
    wd = bpy.data.worlds.new("World")
    wd.use_nodes = True
    nt = wd.node_tree
    sky = nt.nodes.new("ShaderNodeTexSky")
    bg = nt.nodes["Background"]
    nt.links.new(sky.outputs[0], bg.inputs[0])
    bg.inputs[1].default_value = 0.12
    sc.world = wd
    rr = sc.render
    rr.engine = "CYCLES" if engine == "CYCLES" else "BLENDER_EEVEE"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = samples > 20
    sc.cycles.transparent_max_bounces = 16
    sc.eevee.taa_render_samples = 32
    rr.resolution_x, rr.resolution_y, rr.resolution_percentage = size[0], size[1], 100
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = -0.6
    sc.frame_set(30)


VIEWS = {
    "fall": ((FALL_AT + 12.0, -3.2, 2.4), (FALL_AT, 0.3, 1.5), 32.0),
    "weir": ((WEIR_AT + 9.5, -3.6, 1.5), (WEIR_AT, 0.4, -0.1), 30.0),
}


def camera(sc, eye, at, lens):
    cam = sc.camera
    if cam is None:
        cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
        sc.collection.objects.link(cam)
        sc.camera = cam
    cam.data.lens = lens
    cam.data.clip_end = 2000.0
    eye, at = Vector(eye), Vector(at)
    cam.matrix_world = (eye - at).to_track_quat("Z", "Y").to_matrix().to_4x4()
    cam.location = eye


def main():
    engine, look = sys.argv[1], sys.argv[2]
    size = tuple(int(v) for v in (sys.argv[3] if len(sys.argv) > 3 else "960x540").split("x"))
    samples = int(sys.argv[4]) if len(sys.argv) > 4 else 32
    gate = "gate" in sys.argv[5:]
    sc, t, w = site()
    made = {}
    coll = None
    if look != "none":
        coll, made = build(sc, t, w, look, gate=gate)
    light(sc, engine, size, samples)
    os.makedirs(os.path.join(HERE, "img"), exist_ok=True)
    res = {"engine": engine, "look": look, "size": size, "samples": samples, "gate": gate, "made": made,
           "falls": [dict(x=round(f.x, 2), top=round(f.top, 2), bottom=round(f.bottom, 2), h=round(f.height, 2),
                          width=f.width, length=round(f.length, 2)) for f in w.falls]}
    for view, (eye, at, lens) in VIEWS.items():
        camera(sc, eye, at, lens)
        bpy.ops.render.render()                                     # warm-up (shaders, BVH)
        best = []
        for _ in range(2):
            a = time.perf_counter()
            bpy.ops.render.render()
            best.append(time.perf_counter() - a)
        tag = f"{view}_{engine.lower()}_{look}{'_gate' if gate else ''}"
        sc.render.filepath = os.path.join(HERE, "img", tag + ".jpg")
        sc.render.image_settings.file_format = "JPEG"
        sc.render.image_settings.quality = 88
        bpy.ops.render.render(write_still=True)
        res[view + "_s"] = round(min(best), 2)
    with open(os.path.join(HERE, "numbers.jsonl"), "a") as fh:
        fh.write(json.dumps(res) + "\n")
    print("RESULT", json.dumps(res))


if __name__ == "__main__":
    main()
