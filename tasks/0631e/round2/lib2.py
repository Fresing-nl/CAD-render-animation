"""Task 0631e round 2, shared by both routes: the same site as round 1 (``../proto_falls.py`` ``site``), now with an
uneven rock face, stones on the lip and at the foot, wet rock, a boiling pool, the weir's concrete, one light and the
cameras; small helpers (noise, meshes, nodes). Prototype only."""
import math
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tasks", "0631e")]
import bpy                                    # noqa: E402
from mathutils import Vector                  # noqa: E402
from mathutils.bvhtree import BVHTree         # noqa: E402
import proto_falls as P1                      # noqa: E402

G = 9.81
X0 = P1.FALL_AT + 0.75                        # x of the lip
TOP, FOOT = P1.TOP, P1.FOOT
FPS = 25.0
LOOP = 3.0                                    # s: every drop comes back after this long
LIP = ((-1.25, 0.30), (0.28, 0.20), (1.42, 0.34))          # stones on the lip: across, half width
WX = P1.WEIR_AT


# ------------------------------------------------------------------------------------------------ noise

def _hash(i, j, k, seed):
    h = (i.astype(np.uint32) * np.uint32(374761393) + j.astype(np.uint32) * np.uint32(668265263)
         + k.astype(np.uint32) * np.uint32(2147483647) + np.uint32(seed * 1274126177 & 0xffffffff))
    h = (h ^ (h >> np.uint32(13))) * np.uint32(1274126177)
    return h ^ (h >> np.uint32(16))


def perlin(x, y, z, seed=0, pz=0):
    """Gradient noise about -1 … 1; ``pz`` > 0: comes back after pz cells in z (for the loop)."""
    x, y, z = np.broadcast_arrays(x, y, z)
    x0, y0, z0 = np.floor(x), np.floor(y), np.floor(z)
    fx, fy, fz = x - x0, y - y0, z - z0
    i, j, k = x0.astype(np.int64), y0.astype(np.int64), z0.astype(np.int64)
    u, v, w = (f * f * f * (f * (f * 6 - 15) + 10) for f in (fx, fy, fz))
    out = np.zeros(x.shape)
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                kk = (k + c) % pz if pz else k + c
                h = _hash((i + a) & 0xffff, (j + b) & 0xffff, kk & 0xffff, seed)
                th = (h & np.uint32(1023)) * (2 * math.pi / 1024)
                cz = ((h >> np.uint32(10)) & np.uint32(1023)) / 511.5 - 1.0
                r = np.sqrt(np.maximum(1 - cz * cz, 0))
                g = r * np.cos(th) * (fx - a) + r * np.sin(th) * (fy - b) + cz * (fz - c)
                out += g * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
    return out * 1.6


def fbm(x, y, z, oct=5, seed=0, gain=0.5):
    s, a = 0.0, 1.0
    for o in range(oct):
        s = s + a * perlin(x * 2 ** o, y * 2 ** o, z * 2 ** o, seed + o)
        a *= gain
    return s


def sstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# ------------------------------------------------------------------------------------------------ rock

def boulder(seed, size, squash=0.72, sub=5, chips=14):
    """A broken stone: a ball cut by random planes, its edges worn, with rough skin."""
    import bmesh
    rng = np.random.default_rng(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0)
    D = np.array([v.co[:] for v in bm.verts])
    F = np.array([[v.index for v in f.verts] for f in bm.faces])
    bm.free()
    D /= np.linalg.norm(D, axis=1)[:, None]
    n = rng.normal(size=(chips, 3))
    n /= np.linalg.norm(n, axis=1)[:, None]
    d = rng.uniform(0.62, 1.0, chips)
    c = np.maximum(D @ n.T, 1e-3) / d                       # 1 / distance to each plane
    r = 1.0 / (np.sum(c ** 14, 1) + 1.0) ** (1 / 14)        # a soft minimum: worn edges
    o = rng.uniform(0, 90, 3)
    V = D * r[:, None]
    q = V * 1.7 + o
    r2 = 1 + 0.10 * fbm(q[:, 0], q[:, 1], q[:, 2], 5, seed) + 0.03 * fbm(q[:, 0] * 5, q[:, 1] * 5, q[:, 2] * 5, 3, seed)
    V = V * r2[:, None] * np.array([1.0, rng.uniform(0.7, 1.0), squash]) * size
    a = rng.uniform(0, 2 * math.pi)
    R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    return V @ R.T, F


def lip_z(a):
    """The rock under the water at the lip: thick and thin places."""
    return TOP - 0.24 + 0.09 * perlin(a * 0.9 + 3.3, 0.5, 0.5, 5) + 0.05 * perlin(a * 2.7, 1.5, 0.5, 6)


def lip_s(a):
    return 0.22 * perlin(a * 0.55 + 1.7, 0.3, 0.7, 8) + 0.10 * perlin(a * 1.9, 0.3, 4.7, 9)


def wall():
    """The rock face: bed upstream, the lip, a broken face with ledges, and both banks."""
    na, nb, nf = 420, 60, 230
    a = np.linspace(-6.5, 6.5, na)
    bank = sstep(2.25, 3.3, np.abs(a))
    top = lip_z(a) + bank * (0.55 + 0.20 * np.abs(a) + 0.45 * perlin(a * 0.9, 2.2, 0.4, 21))
    sl = lip_s(a) + 0.25 * bank
    V = np.zeros((na, nb + nf, 3))
    for j in range(nb):
        f = j / (nb - 1)
        s = -3.0 + f * (sl + 3.0)
        V[:, j] = np.stack([s, a, top - 0.10 * (1 - f)], 1)
    for j in range(nf):
        f = (j + 1) / nf
        z = top + f * (FOOT - 1.0 - top)
        drop = np.clip((top - z) / (TOP - FOOT), 0, 1.6)
        # ledges: the face steps out as it goes down, at heights that wander along the wall
        led = 0.0
        for h, w, sd in ((0.30, 0.10, 31), (0.62, 0.17, 32), (0.86, 0.16, 33)):
            hh = h + 0.10 * perlin(a * 0.8, sd * 1.0, 0.2, sd)
            led = led + w * (0.6 + 0.8 * perlin(a * 0.6, 7.7, sd * 1.0, sd)) * sstep(hh - 0.035, hh + 0.035, drop)
        s = sl - 0.06 * sstep(0, 0.15, drop) + led
        V[:, nb + j] = np.stack([s, a, z], 1)
    X, Y, Z = V[..., 0], V[..., 1], V[..., 2]
    # blocks: joints in the rock, then rough skin
    q = 3.2 * perlin(Y * 1.1 + 0.25 * fbm(Y * 3, Z * 3, 0.1, 3, 45), Z * 1.6, 0.3 + 0 * X, 41)
    blk = (np.floor(q) + sstep(0.35, 0.65, q - np.floor(q))) / 2
    amp = np.ones(nb + nf)
    amp[:nb] = np.linspace(0.3, 0.6, nb)
    d = 0.09 * blk + 0.15 * fbm(X * 1.2, Y * 1.2, Z * 1.6, 6, 42, 0.46) + 0.012 * fbm(X * 8, Y * 8, Z * 10, 3, 47)
    d = d * amp
    face = np.zeros(nb + nf)
    face[nb:] = 1.0
    face[nb - 6:nb + 8] = np.linspace(0, 1, 14)
    V[..., 0] += d * face
    V[..., 2] += d * 0.55 * (1 - face) * (0.35 + 0.65 * sstep(2.2, 2.8, np.abs(Y))) + 0.05 * d
    V[..., 0] += X0
    F = P1.grid_faces(na, nb + nf)
    return V.reshape(-1, 3), F[:, ::-1]


# ------------------------------------------------------------------------------------------------ Blender helpers

def obj(name, V, F, attrs=None, mat=None, smooth=True):
    ob = P1.mesh_object(name, V, F, attrs)
    if not smooth:
        ob.data.shade_flat()
    if mat is not None:
        ob.data.materials.append(mat)
    return ob


class N:
    """A node tree written as calls: ``n('ShaderNodeMath', a, b, operation='ADD')`` gives the first output."""

    def __init__(self, nt):
        self.nt, self.k = nt, 0

    def node(self, kind, *args, **kw):
        nd = self.nt.nodes.new(kind)
        nd.location = ((self.k % 12) * 180, -(self.k // 12) * 260)
        self.k += 1
        ins = {k[1:].replace("_", " "): v for k, v in kw.items() if k.startswith("i")
               and k[1:2].isupper()}
        for k, v in kw.items():
            if not (k.startswith("i") and k[1:2].isupper()):
                setattr(nd, k, v)
        for i, a in enumerate(args):
            if a is not None:
                self.put(nd.inputs[i], a)
        for k, a in ins.items():
            self.put(nd.inputs[k], a)
        return nd

    def put(self, sock, a):
        if isinstance(a, bpy.types.NodeSocket):
            self.nt.links.new(a, sock)
        else:
            sock.default_value = a

    def __call__(self, kind, *args, **kw):
        return self.node(kind, *args, **kw).outputs[0]

    def m(self, op, *a):
        return self(self.P + "Math" if self.P == "ShaderNode" else "ShaderNodeMath", *a, operation=op)

    P = "ShaderNode"

    def v(self, op, *a):
        nd = self.node("ShaderNodeVectorMath", *a, operation=op)
        return nd.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else nd.outputs[0]

    def scale(self, a, f):
        nd = self.node("ShaderNodeVectorMath", a, operation="SCALE")
        self.put(nd.inputs["Scale"], f)
        return nd.outputs[0]

    def ramp(self, x, a, b, c=0.0, d=1.0, smooth=True):
        nd = self.node("ShaderNodeMapRange", interpolation_type="SMOOTHSTEP" if smooth else "LINEAR")
        for i, q in enumerate((x, a, b, c, d)):
            self.put(nd.inputs[i], q)
        return nd.outputs[0]

    def noise(self, vec, scale, detail=4.0, rough=0.55, w=None, dist=0.0):
        nd = self.node("ShaderNodeTexNoise", noise_dimensions="4D" if w is not None else "3D")
        self.put(nd.inputs["Vector"], vec)
        for k, q in (("Scale", scale), ("Detail", detail), ("Roughness", rough), ("Distortion", dist)):
            self.put(nd.inputs[k], q)
        if w is not None:
            self.put(nd.inputs["W"], w)
        return nd.outputs[0]

    def xyz(self, v):
        nd = self.node("ShaderNodeSeparateXYZ", v)
        return nd.outputs[0], nd.outputs[1], nd.outputs[2]

    def vec(self, x, y, z):
        return self("ShaderNodeCombineXYZ", x, y, z)

    def attr(self, name, obj=False):
        nd = self.node("ShaderNodeAttribute", attribute_name=name, attribute_type="OBJECT" if obj else "GEOMETRY")
        return nd

    def mix(self, f, a, b):
        nd = self.node("ShaderNodeMix", data_type="RGBA")
        self.put(nd.inputs[0], f)
        self.put(nd.inputs[6], a)
        self.put(nd.inputs[7], b)
        return nd.outputs[2]


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes.clear()
    m.surface_render_method = "DITHERED"
    n = N(m.node_tree)
    out = n.node("ShaderNodeOutputMaterial")
    return m, n, out


def secs(n):
    """Seconds, from the object's fr_t (a simple-expression driver)."""
    return n.attr("fr_t", obj=True).outputs["Fac"]


timed = P1.timed


# ------------------------------------------------------------------------------------------------ looks

def mat_rock():
    """Grey-brown rock with cracks, moss on tops; dark and shiny where wet: near the falling water, under it and just
    over the pool (attribute ``wet`` 0 … 1)."""
    m, n, out = material("FR2 rock")
    geo = n.node("ShaderNodeNewGeometry")
    pos = geo.outputs["Position"]
    nz = n.xyz(geo.outputs["Normal"])[2]
    big, mid, fine = n.noise(pos, 1.1, 4), n.noise(pos, 5.0, 6, 0.65), n.noise(pos, 34.0, 5, 0.7)
    strata = n.noise(n.v("MULTIPLY", pos, (0.6, 0.6, 7.0)), 1.6, 5, 0.6, dist=0.6)
    vor = n.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    n.put(vor.inputs["Vector"], n.v("ADD", pos, n.scale(n.node("ShaderNodeTexNoise", iVector=pos, iScale=3.0, iDetail=5.0).outputs[1], 0.8)))
    n.put(vor.inputs["Scale"], 1.1)
    crack = n.m("MULTIPLY", n.ramp(vor.outputs[0], 0.0, 0.022, 1.0, 0.0), n.ramp(n.noise(pos, 1.9, 3), 0.50, 0.62))
    col = n.mix(n.ramp(big, 0.35, 0.65), (0.105, 0.092, 0.078, 1), (0.215, 0.195, 0.170, 1))
    col = n.mix(n.m("MULTIPLY", n.ramp(strata, 0.42, 0.62), 0.6), col, (0.075, 0.068, 0.062, 1))
    col = n.mix(n.m("MULTIPLY", n.ramp(mid, 0.50, 0.72), 0.55), col, (0.30, 0.275, 0.24, 1))
    col = n.mix(n.m("MULTIPLY", crack, 0.55), col, (0.022, 0.020, 0.018, 1))
    wet = n.attr("wet").outputs["Fac"]
    moss = n.m("MULTIPLY", n.ramp(nz, 0.45, 0.85), n.ramp(n.noise(pos, 2.6, 6, 0.7), 0.47, 0.60))
    mosscol = n.mix(fine, (0.020, 0.036, 0.008, 1), (0.085, 0.115, 0.022, 1))
    col = n.mix(n.m("MULTIPLY", moss, 0.85), col, mosscol)
    wetn = n.ramp(n.m("ADD", wet, n.m("MULTIPLY", n.m("SUBTRACT", mid, 0.5), 0.5)), 0.25, 0.6)
    col = n.mix(wetn, col, n.mix(0.62, col, (0.004, 0.004, 0.004, 1)))
    rough = n.m("SUBTRACT", n.ramp(fine, 0.3, 0.7, 0.72, 0.95), n.m("MULTIPLY", wetn, 0.60))
    h = n.m("ADD", n.m("MULTIPLY", mid, 0.05), n.m("MULTIPLY", fine, 0.012))
    h = n.m("SUBTRACT", h, n.m("MULTIPLY", crack, 0.02))
    h = n.m("ADD", h, n.m("MULTIPLY", strata, 0.03))
    bump = n("ShaderNodeBump", iHeight=h, iDistance=1.0, iStrength=0.75)
    b = n("ShaderNodeBsdfPrincipled", iBase_Color=col, iRoughness=rough, iNormal=bump)
    n.put(out.inputs[0], b)
    return m


def mat_drops(name, white=0.9, clear=0.0):
    """Falling water as drops: light comes through and bounces off; ``clear`` = the see-through share."""
    m, n, out = material(name)
    d = n("ShaderNodeBsdfDiffuse", (white, white * 1.005, white * 1.01, 1))
    t = n("ShaderNodeBsdfTranslucent", (white, white, white, 1))
    g = n("ShaderNodeBsdfGlossy", (1, 1, 1, 1), 0.08)
    s = n("ShaderNodeMixShader", 0.42, d, t)
    s = n("ShaderNodeMixShader", 0.12, s, g)
    if clear:
        s = n("ShaderNodeMixShader", clear, s, n("ShaderNodeBsdfTransparent"))
    n.put(out.inputs[0], s)
    return m


def mat_mist(alpha=0.20):
    """One soft puff on a card: thin at its rim, torn by noise of its own, fading in and out (attribute ``fade``)."""
    m, n, out = material("FR2 mist")
    uv = n.attr("card").outputs["Vector"]
    fade = n.attr("fade").outputs["Fac"]
    rnd = n.attr("rnd").outputs["Fac"]
    r = n.v("LENGTH", uv)
    tex = n.noise(n.v("ADD", uv, n.vec(n.m("MULTIPLY", rnd, 91.0), n.m("MULTIPLY", rnd, 37.0), secs(n))), 1.5, 5, 0.6)
    a = n.m("MULTIPLY", n.ramp(r, 1.0, 0.0), n.ramp(tex, 0.36, 0.72))
    a = n.m("MULTIPLY", n.m("MULTIPLY", a, fade), alpha)
    s = n("ShaderNodeMixShader", 0.5, n("ShaderNodeBsdfDiffuse", (0.95, 0.96, 0.97, 1)),
          n("ShaderNodeBsdfTranslucent", (0.95, 0.96, 0.97, 1)))
    n.put(out.inputs[0], n("ShaderNodeMixShader", a, n("ShaderNodeBsdfTransparent"), s))
    return m


def mat_pool():
    """The pool: dark clear water with a sky reflection; white, lumpy and matt where the water boils (``boil`` 0 … 1),
    torn into rafts and lines that drift off with the river, fading into the river's own water (``edge``)."""
    m, n, out = material("FR2 pool")
    pos = n.node("ShaderNodeNewGeometry").outputs["Position"]
    t = secs(n)
    boil = n.attr("boil").outputs["Fac"]
    edge = n.attr("edge").outputs["Fac"]
    U = n.m("MULTIPLY", t, 0.55)
    x, y, z = n.xyz(pos)
    drift = n.vec(n.m("SUBTRACT", x, U), y, n.m("MULTIPLY", t, 0.12))
    warp = n.node("ShaderNodeTexNoise", iVector=drift, iScale=1.3, iDetail=3.0).outputs[1]
    w = n.v("ADD", drift, n.scale(n.v("SUBTRACT", warp, (0.5, 0.5, 0.5)), 0.9))
    vor = n.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE", iVector=n.v("MULTIPLY", w, (1.0, 1.5, 1.0)), iScale=5.0)
    holes = n.ramp(vor.outputs[0], 0.05, 0.34)              # round holes in thin foam: thick near the fall, torn further off
    clot = n.noise(w, 1.7, 7, 0.68)
    fine = n.noise(drift, 38.0, 4, 0.7)
    raft = n.ramp(n.noise(w, 0.55, 3, 0.5), 0.42, 0.62)     # rafts, with open dark water between them
    thin = n.m("SUBTRACT", 1.0, n.ramp(boil, 0.25, 0.75))
    cover = n.m("ADD", n.m("MULTIPLY", boil, 1.35), n.m("MULTIPLY", n.m("SUBTRACT", clot, 0.56), 2.4))
    cover = n.m("SUBTRACT", cover, n.m("MULTIPLY", thin, n.m("SUBTRACT", 0.42, n.m("MULTIPLY", raft, 0.42))))
    cover = n.m("SUBTRACT", cover, n.m("MULTIPLY", n.m("MULTIPLY", holes, thin), 0.34))
    foam = n.ramp(n.m("ADD", cover, n.m("MULTIPLY", n.m("SUBTRACT", fine, 0.5), 0.75)), 0.28, 0.95)
    under = n.ramp(cover, -0.15, 0.55)                       # air under the surface: milky green round the foam
    h = n.m("ADD", n.m("MULTIPLY", n.noise(drift, 7.0, 5, 0.6, dist=0.4), 0.020), n.m("MULTIPLY", foam, n.m("MULTIPLY", fine, 0.03)))
    bump = n("ShaderNodeBump", iHeight=h, iDistance=1.0, iStrength=0.8)
    col = n.mix(under, (0.010, 0.017, 0.012, 1), (0.16, 0.235, 0.205, 1))
    wat = n("ShaderNodeBsdfPrincipled", iBase_Color=col, iRoughness=0.06, iIOR=1.33, iNormal=bump)
    wh = n("ShaderNodeBsdfPrincipled", iBase_Color=(0.86, 0.88, 0.88, 1), iRoughness=0.75, iNormal=bump)
    s = n("ShaderNodeMixShader", foam, wat, wh)
    n.put(out.inputs[0], n("ShaderNodeMixShader", edge, n("ShaderNodeBsdfTransparent"), s))
    return m


def mat_sheet(torn=1.0, streak=(3.2, 5.0)):
    """The unbroken water at the lip: a thin see-through skin that mirrors the sky (no refraction: the same in EEVEE,
    never black), white threads growing on the way down, holes tearing open. Reads ``fr_s`` = (across m, s since the
    lip, water there 0 … 1)."""
    m, n, out = material("FR2 sheet")
    a, tau, q = n.xyz(n.attr("fr_s").outputs["Vector"])
    t0 = n.m("SUBTRACT", tau, secs(n))
    c = n.vec(n.m("MULTIPLY", a, streak[0]), n.m("MULTIPLY", t0, streak[1]), 0.0)
    c2 = n.vec(n.m("MULTIPLY", a, streak[0] * 5), n.m("MULTIPLY", t0, streak[1] * 1.6), 3.0)
    n1, n2 = n.noise(c, 1.0, 5, 0.6, dist=0.3), n.noise(c2, 1.0, 5, 0.65)
    mixn = n.m("ADD", n.m("MULTIPLY", n1, 0.55), n.m("MULTIPLY", n2, 0.45))
    age = n.ramp(tau, 0.02, 0.36, 0.0, 1.0, smooth=False)
    white = n.ramp(n.m("ADD", mixn, n.m("MULTIPLY", age, 0.38)), 0.52, 0.80)
    hole = n.m("SUBTRACT", n.m("ADD", mixn, n.m("MULTIPLY", q, 0.35)), n.m("MULTIPLY", age, 0.50 * torn))
    al = n.m("MULTIPLY", n.ramp(hole, 0.36, 0.52), n.ramp(q, 0.05, 0.3))
    bump = n("ShaderNodeBump", iHeight=mixn, iDistance=0.05, iStrength=0.9)
    fres = n.node("ShaderNodeFresnel", 1.33, bump).outputs[0]
    thin = n("ShaderNodeMixShader", n.m("ADD", n.m("MULTIPLY", fres, 0.6), 0.02), n("ShaderNodeBsdfTransparent", (0.60, 0.72, 0.66, 1)),
             n("ShaderNodeBsdfGlossy", (1, 1, 1, 1), 0.05, iNormal=bump))
    wh = n("ShaderNodeMixShader", 0.45, n("ShaderNodeBsdfDiffuse", (0.88, 0.89, 0.90, 1), iNormal=bump),
           n("ShaderNodeBsdfTranslucent", (0.88, 0.89, 0.90, 1)))
    s = n("ShaderNodeMixShader", white, thin, wh)
    n.put(out.inputs[0], n("ShaderNodeMixShader", al, n("ShaderNodeBsdfTransparent"), s))
    return m


def mat_concrete():
    """Weathered concrete, form-board lines, dark, green and shiny where water runs (``wet``)."""
    m, n, out = material("FR2 concrete")
    pos = n.node("ShaderNodeNewGeometry").outputs["Position"]
    x, y, z = n.xyz(pos)
    big, fine = n.noise(pos, 1.3, 6, 0.65), n.noise(pos, 45.0, 4, 0.7)
    run = n.noise(n.v("MULTIPLY", pos, (5.0, 5.0, 0.5)), 1.0, 5, 0.6)
    col = n.mix(n.ramp(big, 0.3, 0.7), (0.20, 0.19, 0.17, 1), (0.36, 0.345, 0.315, 1))
    col = n.mix(n.m("MULTIPLY", n.ramp(run, 0.48, 0.68), 0.55), col, (0.09, 0.085, 0.072, 1))
    board = n.ramp(n.m("ABSOLUTE", n.m("SUBTRACT", n.m("FRACT", n.m("MULTIPLY", z, 5.0)), 0.5)), 0.46, 0.5)
    wet = n.attr("wet").outputs["Fac"]
    wetn = n.ramp(n.m("ADD", wet, n.m("MULTIPLY", n.m("SUBTRACT", run, 0.5), 0.6)), 0.3, 0.6)
    col = n.mix(wetn, col, n.mix(0.55, col, (0.010, 0.014, 0.005, 1)))
    h = n.m("SUBTRACT", n.m("MULTIPLY", fine, 0.006), n.m("MULTIPLY", board, 0.006))
    bump = n("ShaderNodeBump", iHeight=h, iDistance=1.0, iStrength=0.7)
    n.put(out.inputs[0], n("ShaderNodeBsdfPrincipled", iBase_Color=col, iNormal=bump,
                           iRoughness=n.m("SUBTRACT", 0.88, n.m("MULTIPLY", wetn, 0.6))))
    return m


# ------------------------------------------------------------------------------------------------ the scene

def tris(V, F):
    F = np.asarray(F)
    return F if F.shape[1] == 3 else np.concatenate([F[:, :3], F[:, [0, 2, 3]]])


def grass(t, bvhless, n=15000, seed=8):
    """Tufts of grass on the banks and in the rock's tops (one mesh)."""
    tree = BVHTree.FromPolygons(bvhless[0].tolist(), bvhless[1].tolist())
    rng = np.random.default_rng(seed)
    V, F, U = [], [], []
    k = 0
    for _ in range(n):
        x = X0 - 3.5 + rng.uniform(0, 1) ** 1.2 * 27
        y = (-1 if rng.uniform() < 0.5 else 1) * (2.75 + rng.uniform(0, 1) ** 1.6 * 6.5)
        if perlin(np.array(x * 0.9), np.array(y * 0.9), np.array(0.3), 77) < rng.uniform(-0.6, 0.35):
            continue
        z = float(t.height(x, y))
        h = tree.ray_cast(Vector((x, y, 8.0)), Vector((0, 0, -1)), 12.0)
        if h[0] is not None and h[0].z > z:
            if h[1].z < 0.72 or rng.uniform() < 0.72:
                continue
            z = h[0].z
        if z < FOOT + 0.10 and x < WX or z < P1.WEIR_DOWN + 0.10:
            continue
        size = float(np.clip(rng.lognormal(-1.35, 0.4), 0.10, 0.60))
        for _b in range(int(rng.integers(12, 26))):
            ang, lean = rng.uniform(0, 2 * math.pi), rng.uniform(0.15, 1.0)
            L_ = size * rng.uniform(0.55, 1.15)
            d = np.array([math.cos(ang), math.sin(ang), 0])
            w = np.array([-d[1], d[0], 0]) * rng.uniform(0.0022, 0.0050)
            b0 = np.array([x, y, z - 0.02]) + rng.normal(0, 0.05, 3) * (1, 1, 0)
            for i in range(5):
                f = i / 4
                c = b0 + d * L_ * lean * 0.75 * f ** 1.8 + np.array([0, 0, L_ * (f - 0.42 * lean * f ** 2.4)])
                V += [c - w * (1 - f * 0.93), c + w * (1 - f * 0.93)]
                U += [f, f]
            F += [[k + 2 * i, k + 2 * i + 1, k + 2 * i + 3, k + 2 * i + 2] for i in range(4)]
            k += 10
    m, nn, out = material("FR2 grass")
    f = nn.attr("up").outputs["Fac"]
    pos = nn.node("ShaderNodeNewGeometry").outputs["Position"]
    tone = nn.ramp(nn.noise(pos, 1.4, 4), 0.35, 0.65)
    c = nn.mix(tone, (0.085, 0.150, 0.030, 1), (0.230, 0.235, 0.075, 1))
    c = nn.mix(f, nn.mix(0.6, c, (0.02, 0.02, 0.008, 1)), c)
    s = nn("ShaderNodeMixShader", 0.4, nn("ShaderNodeBsdfPrincipled", iBase_Color=c, iRoughness=0.55), nn("ShaderNodeBsdfTranslucent", c))
    nn.put(out.inputs[0], s)
    obj("FR2 grass", np.array(V), F, {"up": np.array(U)}, m)


def weir_numbers(q):
    H = P1.weir_head(q)
    crest = P1.WEIR_UP - H
    bed = P1.WEIR_DOWN - 0.8
    toe = bed + 0.05
    return dict(H=H, crest=crest, bed=bed, toe=toe, run=1.5 * (crest - toe), down=P1.WEIR_DOWN, up=P1.WEIR_UP)


def earth(m):
    """The test site's ground less like plastic: duller, with darker and drier patches (only for these pictures)."""
    n = N(m.node_tree)
    for b in [b for b in m.node_tree.nodes if b.type == "BSDF_PRINCIPLED"]:
        k = b.inputs["Base Color"]
        src = k.links[0].from_socket if k.links else tuple(k.default_value)
        pos = n.node("ShaderNodeNewGeometry").outputs["Position"]
        a = n.mix(n.ramp(n.noise(pos, 0.9, 6, 0.65), 0.35, 0.65), (0.40, 0.34, 0.30, 1), (0.95, 0.72, 0.62, 1))
        mul = n.node("ShaderNodeMix", data_type="RGBA", blend_type="MULTIPLY")
        mul.inputs[0].default_value = 1.0
        n.put(mul.inputs[6], src)
        n.put(mul.inputs[7], a)
        n.put(k, mul.outputs[2])


def scene2(q=0.533):
    """The site with rock, stones and the weir; returns (scene, the rocks as one BVH, the stones, weir numbers)."""
    sc, t, w = P1.site()
    from fresing_render.blender import maker_water as MW
    river = next(iter(MW.objects(sc).values()))
    me = river.data                                  # the river's "wall of water" at each step taken out
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bad = [f for f in bm.faces if f.normal.z < 0.93 or WX - 2.4 < f.calc_center_median().x < WX + 6.2 or X0 < f.calc_center_median().x < X0 + 6.8]
    bmesh.ops.delete(bm, geom=bad, context="FACES")
    bm.to_mesh(me)
    bm.free()
    rock, conc = mat_rock(), mat_concrete()
    for m in {s.material for o in sc.objects if o.name.startswith("FR terrain") for s in o.material_slots if s.material}:
        earth(m)
    allV, allF, off = [], [], 0

    def add(name, V, F, wet, mat=rock):
        nonlocal off
        ob = obj(name, V, F, {"wet": wet}, mat)
        T = tris(V, F)
        allV.append(V)
        allF.append(T + off)
        off += len(V)
        return ob

    def wetness(V):
        dx, ay, z = V[:, 0] - X0, np.abs(V[:, 1]), V[:, 2]
        fall = sstep(3.6, 2.3, ay) * sstep(3.2, 0.6, dx) * sstep(TOP + 0.35, TOP - 0.1, z)
        line = sstep(FOOT + 0.32, FOOT + 0.10, z) * (z > FOOT - 3) * (V[:, 0] > X0 - 0.5) * (V[:, 0] < WX - 1)
        return np.maximum(fall, line)

    V, F = wall()
    add("FR2 wall", V, F, wetness(V))
    stones = []
    for k, (c, hw) in enumerate(LIP):                              # on the lip: the flow splits round them
        V, F = boulder(100 + k, hw * 1.45, 0.95)
        V = V + (X0 - 0.12 + lip_s(np.array([c]))[0], c, TOP - 0.10 + 0.05 * k)
        add(f"FR2 lip stone {k}", V, F, np.maximum(wetness(V), 0.75))
    foot = ((0.95, -1.75, 0.55), (1.55, -0.75, 0.42), (1.00, 0.55, 0.62), (1.75, 1.55, 0.50), (0.75, 2.25, 0.60),
            (0.70, -2.55, 0.72), (2.6, -1.9, 0.36), (2.9, 1.0, 0.30), (2.1, 2.45, 0.62), (2.3, 0.3, 0.24))
    for k, (dx, c, r) in enumerate(foot):
        V, F = boulder(200 + k, r, 0.72)
        V = V + (X0 + dx, c, FOOT - 0.10 + 0.12 * r)
        stones.append((X0 + dx, c, r))
        add(f"FR2 foot stone {k}", V, F, np.maximum(wetness(V), 0.55))
    rng = np.random.default_rng(12)                                # banks: stones at both water lines
    for k in range(120):
        side = -1 if k % 2 else 1
        x = X0 + 0.2 + rng.uniform(0, 1) ** 1.3 * 17.0
        y = side * (2.45 + abs(rng.normal(0, 0.55)))
        if WX - 2.6 < x < WX + 5.0:
            continue
        r = float(np.clip(rng.lognormal(-1.55, 0.55), 0.09, 0.62))
        V, F = boulder(300 + k, r, rng.uniform(0.55, 0.8), sub=4)
        V = V + (x, y, max(float(t.height(x, y)), FOOT - 0.25) + 0.15 * r)
        add(f"FR2 bank stone {k}", V, F, wetness(V))
    for k, (dx, y, r) in enumerate(((0.5, -3.5, 0.95), (0.4, 3.6, 1.05), (1.7, -3.6, 0.75), (1.9, 3.8, 0.8), (-0.6, -3.0, 0.6),
                                    (-0.7, 3.1, 0.62))):
        V, F = boulder(500 + k, r, 0.85)
        V = V + (X0 + dx, y, float(t.height(X0 + dx, y)) + 0.1)
        add(f"FR2 big stone {k}", V, F, wetness(V))
    grass(t, bvhless=(np.concatenate(allV), np.concatenate(allF)))
    # the weir
    wn = weir_numbers(q)
    parts, run, toe = P1.weir_body(WX, 0.0, wn["crest"], wn["bed"], 5.0, 0.0)
    for k, (V, F) in enumerate(parts):
        ob = P1.mesh_object(f"FR2 weir {k}", V, F)
        import bmesh as B
        bm = B.new()
        bm.from_mesh(ob.data)
        B.ops.recalc_face_normals(bm, faces=bm.faces)
        B.ops.triangulate(bm, faces=bm.faces)
        for _ in range(6):
            long = [e for e in bm.edges if e.calc_length() > 0.25]
            if not long:
                break
            B.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=False)
            B.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.shade_flat()
        ob.data.materials.append(conc)
        me = ob.data
        co = np.zeros(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)
        lvl = np.where(co[:, 0] < WX, wn["up"], np.maximum(wn["down"], wn["up"] - (co[:, 0] - WX) * 0.9))
        wet = sstep(0.42, 0.12, co[:, 2] - lvl) if k else np.ones(len(co))
        at = me.attributes.new("wet", "FLOAT", "POINT")
        at.data.foreach_set("value", wet.astype(np.float32))
        Fk = np.zeros(len(me.polygons) * 3, np.int32)
        me.polygons.foreach_get("vertices", Fk)
        allV.append(co.astype(float))
        allF.append(Fk.reshape(-1, 3) + off)
        off += len(co)
    VV, FF = np.concatenate(allV), np.concatenate(allF)
    bvh = BVHTree.FromPolygons(VV.tolist(), FF.tolist())
    return sc, bvh, stones, wn, (VV, FF)


def light2(sc, engine="CYCLES", size=(1600, 900), samples=64):
    P1.light(sc, engine, size, samples)
    sun = bpy.data.objects["Sun"]
    sun.data.energy = 4.8
    sun.data.color = (1.0, 0.93, 0.83)
    sun.data.angle = 0.03
    # the sun from the left front, half high: the threads and drops throw small shadows, the wet rock shines
    d = Vector((-0.50, 0.55, -0.80))
    sun.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.14
    sky = next(n for n in sc.world.node_tree.nodes if n.type == "TEX_SKY")
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.03
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.transparent_max_bounces = 256
    sc.render.use_motion_blur = True
    sc.render.motion_blur_shutter = 0.45
    sc.render.fps = 25
    sc.view_settings.exposure = -0.55
    sc.frame_start, sc.frame_end = 1, int(LOOP * FPS)


VIEWS = {"fall": ((X0 + 8.2, -2.6, 2.25), (X0 + 0.55, 0.05, 1.45), 34.0),
         "foot": ((X0 + 4.3, -2.1, 1.35), (X0 + 0.9, 0.15, 0.95), 40.0),
         "weir": ((WX + 7.2, -2.1, 1.35), (WX + 1.0, 0.15, -0.25), 32.0)}


def look_at(sc, view):
    P1.camera(sc, *VIEWS[view])
    sc.camera.data.clip_start = 0.05


# ------------------------------------------------------------------------------------------------ played points

def play_tree(name, card=False):
    """THE node tree of route 1: each point's place from the time alone. Point attributes: p (start), v (speed),
    k = (birth s, life s, comes back every s), r = (radius m, share of gravity, slowing 0 … 1), rnd.
    place = p + v·age·(1 - slow·age / 2 life) + g·age² / 2; points not alive are taken out."""
    ng = bpy.data.node_groups.get(name)
    if ng:
        return ng
    ng = bpy.data.node_groups.new(name, "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Material", in_out="INPUT", socket_type="NodeSocketMaterial")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = N(ng)
    gi, go = n.node("NodeGroupInput"), n.node("NodeGroupOutput")

    def at(nm, ty):
        nd = n.node("GeometryNodeInputNamedAttribute", data_type=ty)
        nd.inputs["Name"].default_value = nm
        return nd.outputs[0]
    t = n.node("GeometryNodeInputSceneTime").outputs["Seconds"]
    t0, life, per = n.xyz(at("k", "FLOAT_VECTOR"))
    rad, gf, slow = n.xyz(at("r", "FLOAT_VECTOR"))
    age = n.m("FLOORED_MODULO", n.m("SUBTRACT", t, t0), per)
    f = n.m("DIVIDE", age, life)
    geo = n.node("GeometryNodeDeleteGeometry", gi.outputs[0], n.node("FunctionNodeCompare", age, life, data_type="FLOAT",
                                                                    operation="GREATER_THAN").outputs[0]).outputs[0]
    p, v = at("p", "FLOAT_VECTOR"), at("v", "FLOAT_VECTOR")
    trav = n.m("MULTIPLY", age, n.m("SUBTRACT", 1.0, n.m("MULTIPLY", n.m("MULTIPLY", slow, f), 0.5)))
    gz = n.m("MULTIPLY", gf, -G)
    pos = n.v("ADD", n.v("ADD", p, n.scale(v, trav)), n.vec(0.0, 0.0, n.m("MULTIPLY", gz, n.m("MULTIPLY", n.m("MULTIPLY", age, age), 0.5))))
    vel = n.v("ADD", n.scale(v, n.m("SUBTRACT", 1.0, n.m("MULTIPLY", slow, f))), n.vec(0.0, 0.0, n.m("MULTIPLY", gz, age)))
    if card:
        env = n.m("MULTIPLY", n.ramp(f, 0.0, 0.25), n.ramp(f, 1.0, 0.45))
        size = n.m("MULTIPLY", rad, n.m("ADD", 0.35, n.m("MULTIPLY", f, 0.9)))
    else:
        env = n.m("MULTIPLY", n.ramp(f, 0.0, 0.06, 0.35, 1.0), n.ramp(f, 1.0, 0.92, 0.3, 1.0))
        size = n.m("MULTIPLY", rad, env)

    def store(g, nm, val, ty="FLOAT"):
        nd = n.node("GeometryNodeStoreNamedAttribute", data_type=ty, domain="POINT")
        n.put(nd.inputs["Geometry"], g)
        nd.inputs["Name"].default_value = nm
        n.put(nd.inputs["Value"], val)
        return nd.outputs[0]
    geo = store(geo, "velocity", vel, "FLOAT_VECTOR")
    if card:
        geo = store(geo, "fade", env)
        geo = store(geo, "size", size)
        pts = n.node("GeometryNodeMeshToPoints", geo, None, pos, 0.01).outputs[0]
        quad = n.node("GeometryNodeMeshGrid", 2.0, 2.0, 2, 2).outputs[0]
        quad = store(quad, "card", n.node("GeometryNodeInputPosition").outputs[0], "FLOAT_VECTOR")
        cam = n.node("GeometryNodeObjectInfo", n.node("GeometryNodeInputActiveCamera").outputs[0], transform_space="ORIGINAL")
        ins = n.node("GeometryNodeInstanceOnPoints", pts)
        n.put(ins.inputs["Instance"], quad)
        n.put(ins.inputs["Rotation"], cam.outputs["Rotation"])
        n.put(ins.inputs["Scale"], at("size", "FLOAT"))
        geo = n.node("GeometryNodeRealizeInstances", ins.outputs[0]).outputs[0]
    else:
        geo = n.node("GeometryNodeMeshToPoints", geo, None, pos, size).outputs[0]
    sm = n.node("GeometryNodeSetMaterial", geo)
    n.put(sm.inputs["Material"], gi.outputs[1])
    n.put(go.inputs[0], sm.outputs[0])
    return ng


def points(name, d, mat, card=False):
    """d = dict(p, v (n, 3), t0, life, per, rad, g, slow, rnd): an object whose points are played by ``play_tree``."""
    k = len(d["p"])
    me = bpy.data.meshes.new(name)
    me.vertices.add(k)
    me.vertices.foreach_set("co", np.asarray(d["p"], np.float32).ravel())

    def put(nm, a, ty="FLOAT_VECTOR"):
        at = me.attributes.new(nm, ty, "POINT")
        at.data.foreach_set("vector" if ty == "FLOAT_VECTOR" else "value", np.asarray(a, np.float32).ravel())
    one = np.ones(k)
    put("p", d["p"])
    put("v", d["v"])
    put("k", np.stack([d["t0"] * one, d["life"] * one, d.get("per", LOOP) * one], 1))
    put("r", np.stack([d["rad"] * one, d.get("g", 1.0) * one, d.get("slow", 0.0) * one], 1))
    put("rnd", np.random.default_rng(1).uniform(size=k), "FLOAT")
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    md = ob.modifiers.new("FR2 play", "NODES")
    md.node_group = play_tree("FR2 play cards" if card else "FR2 play drops", card)
    for it in md.node_group.interface.items_tree:
        if it.name == "Material":
            getattr(md.properties.inputs, it.identifier).value = mat
    timed(ob)
    return ob
