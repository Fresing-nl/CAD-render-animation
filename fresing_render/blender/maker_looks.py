"""The workshop maker's looks in Blender (prep P0621 – prototype on ``prep/0621-workshop-looks``, never merged as it is).

``core/workshop_looks.resolve`` says which look a face gets; this module builds one material per key (``FR_ws <key>``)
from its recipe and puts the materials in a part's slots (``apply``). Every pattern is drawn on the faces' UVs, which
``core/workshop.py`` gives in metres (u along a wall / the ridge, v up); big-scale dirt and tone use the object's own
coordinates (the workshop's objects sit at the origin), so two walls do not repeat each other.

Kept cheap on purpose (the time rule: ≤ 1.3 x the plain colours): no image textures, no displacement, at most two
noise lookups per look plus one for the weathering, one bump. The relief of profiled sheet is a bump with the real
profile and depth in metres (UV = metres, so the Bump node's distance is 1).
"""

from __future__ import annotations

import bpy

from ..core import ral
from ..core import workshop_looks as WL

PREFIX = "FR_ws "
VERSION = 1
AGE = {"new": 0.15, "used": 0.55, "old": 1.0}     # how much weathering (dirt at the foot, streaks, faded patches)


def metallic(c) -> float:
    """Metallic paint (RAL 9006 / 9007, white and grey aluminium) shines like metal; other paint does not."""
    for code in ("RAL 9006", "RAL 9007"):
        p = ral.parse_colour(code)
        if p and all(abs(a - b) < 0.01 for a, b in zip(p[1], c)):
            return 0.6
    return 0.0


def lin(c):
    return tuple(ral.srgb_to_linear(x) for x in c[:3])


class T:
    """A small node-tree writer: ``T.n(kind, **inputs)``; an input is a value or a socket."""

    def __init__(self, mat):
        self.nt = mat.node_tree
        self.nt.nodes.clear()
        self.x = -1600
        self._uv = None
        self._obj = None

    def n(self, kind, **inputs):
        node = self.nt.nodes.new(kind)
        node.location = (self.x, 0)
        self.x += 160
        for k, v in inputs.items():
            if k.startswith("_"):
                setattr(node, k[1:], v)
            else:
                self.put(node.inputs[k] if isinstance(k, str) and not k.isdigit() else node.inputs[int(k)], v)
        return node

    def put(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.nt.links.new(v, sock)
        elif isinstance(v, tuple) and len(v) == 3 and sock.type == "RGBA":
            sock.default_value = (*v, 1.0)
        else:
            sock.default_value = v

    # -- coordinates -------------------------------------------------------------------------------------------------
    def uv(self):
        if self._uv is None:
            tc = self.n("ShaderNodeTexCoord")
            sep = self.n("ShaderNodeSeparateXYZ", Vector=tc.outputs["UV"])
            self._uv = (sep.outputs["X"], sep.outputs["Y"], tc.outputs["UV"])
            self._obj = tc.outputs["Object"]
        return self._uv

    def obj(self):
        self.uv()
        return self._obj

    def vec(self, x, y, z=0.0):
        return self.n("ShaderNodeCombineXYZ", X=x, Y=y, Z=z).outputs[0]

    # -- maths -------------------------------------------------------------------------------------------------------
    def m(self, op, a, b=None, c=None, clamp=False):
        node = self.n("ShaderNodeMath", _operation=op, _use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self.put(node.inputs[i], v)
        return node.outputs[0]

    def rng(self, v, a, b, lo=0.0, hi=1.0, smooth=False):
        node = self.n("ShaderNodeMapRange", Value=v, **{"From Min": a, "From Max": b, "To Min": lo, "To Max": hi})
        if smooth:
            node.interpolation_type = "SMOOTHSTEP"
        return node.outputs["Result"]

    def noise(self, vec, scale, detail=3.0, rough=0.55):
        return self.n("ShaderNodeTexNoise", Vector=vec, Scale=scale, Detail=detail, Roughness=rough).outputs["Fac"]

    def white(self, value):
        node = self.n("ShaderNodeTexWhiteNoise", _noise_dimensions="1D", W=value)
        return node.outputs["Value"]

    def mix(self, f, a, b):
        node = self.n("ShaderNodeMix", _data_type="RGBA")
        for i, v in ((0, f), (6, a), (7, b)):
            self.put(node.inputs[i], v)
        return node.outputs[2]

    def scale_col(self, col, f):
        """A colour times a factor (socket or number)."""
        node = self.n("ShaderNodeMix", _data_type="RGBA", _blend_type="MULTIPLY")
        node.inputs[0].default_value = 1.0
        self.put(node.inputs[6], col)
        g = self.n("ShaderNodeCombineColor", Red=f, Green=f, Blue=f).outputs[0] if isinstance(f, bpy.types.NodeSocket) \
            else (f, f, f)
        self.put(node.inputs[7], g)
        return node.outputs[2]

    def bump(self, height, strength=1.0, distance=1.0, normal=None):
        b = self.n("ShaderNodeBump", Strength=strength, Distance=distance, Height=height)
        if normal is not None:
            self.put(b.inputs["Normal"], normal)
        return b.outputs["Normal"]

    def bsdf(self, col, rough, metal=0.0, normal=None, **extra):
        p = self.n("ShaderNodeBsdfPrincipled")
        self.put(p.inputs["Base Color"], col)
        self.put(p.inputs["Roughness"], rough)
        p.inputs["Metallic"].default_value = metal
        if normal is not None:
            self.put(p.inputs["Normal"], normal)
        for k, v in extra.items():
            self.put(p.inputs[k.replace("_", " ")], v)
        return p.outputs["BSDF"]

    def out(self, shader):
        o = self.n("ShaderNodeOutputMaterial")
        self.put(o.inputs["Surface"], shader)


# ----------------------------------------------------------------------------------------------------------------------
# shared pieces
# ----------------------------------------------------------------------------------------------------------------------

def profile(t: T, coord, pitch, crest, valley):
    """0 … 1 trapezoid profile across the ribs (1 on the crest) – the real shape, in metres along ``coord``."""
    d = t.m("PINGPONG", t.m("ADD", coord, pitch / 2), pitch / 2)          # 0 at a valley's middle … pitch/2 at a crest's
    slope = (pitch - crest - valley) / 2
    return t.rng(d, valley / 2, valley / 2 + slope, 0.0, 1.0, smooth=True)


def weather(t: T, col, age: float, top_streaks=True, foot=0.8, strength=1.0, inside=False):
    """Dirt and tone that make a wall used: a darker, browner foot (splash), rain streaks from above, big faded
    patches. Returns (colour, a 0 … 1 dirt amount for the roughness)."""
    if age <= 0:
        return col, None
    u, v, _ = t.uv()
    o = t.obj()
    a = age * strength
    # big, slow tone changes over the building (object space: walls do not repeat each other)
    big = t.noise(o, 0.08, 1.0, 0.5)
    col = t.scale_col(col, t.rng(big, 0.3, 0.7, 1.0 - 0.07 * a, 1.0 + 0.03 * a))
    # splash and dust at the foot, uneven along the wall
    foot_n = t.noise(t.vec(t.m("MULTIPLY", u, 1.5), t.m("MULTIPLY", v, 6.0)), 1.0, 2.0, 0.6)
    footf = t.m("MULTIPLY", t.rng(v, foot, 0.0, 0.0, 1.0, smooth=True), t.rng(foot_n, 0.25, 0.7, 0.35, 1.0))
    dirt = t.m("MULTIPLY", footf, 0.55 * a)
    if top_streaks and not inside:
        # rain streaks: noise stretched up the wall
        st = t.noise(t.vec(t.m("MULTIPLY", u, 5.0), t.m("MULTIPLY", v, 0.12)), 1.0, 1.0, 0.5)
        dirt = t.m("ADD", dirt, t.m("MULTIPLY", t.rng(st, 0.55, 0.75), 0.25 * a))
    dirt = t.m("MINIMUM", dirt, 1.0)
    col = t.mix(dirt, col, lin((0.30, 0.27, 0.23)))
    return col, dirt


def far_fade(t: T, size: float, px: float = 0.0009):
    """0 near … 1 where a pattern of ``size`` metres is under ~2–4 pixels (``px`` = radians a pixel: 1280 px at 66°)."""
    dist = t.n("ShaderNodeCameraData").outputs["View Distance"]
    geo = t.n("ShaderNodeNewGeometry")
    cos = t.m("MAXIMUM", t.m("ABSOLUTE", t.n("ShaderNodeVectorMath", _operation="DOT_PRODUCT", Vector=geo.outputs["Normal"],
                                               **{"1": geo.outputs["Incoming"]}).outputs["Value"]), 0.12)
    foot = t.m("DIVIDE", t.m("MULTIPLY", dist, px), cos)          # metres a pixel covers along the surface
    return t.rng(foot, size / 4, size / 2)


def oil_canning(t: T, scale=0.6, amount=0.0015):
    """The slow waviness of thin sheet that makes reflections wobble – the cue that sells metal cladding."""
    o = t.obj()
    return t.m("MULTIPLY", t.noise(o, scale, 1.0, 0.5), amount)


# ----------------------------------------------------------------------------------------------------------------------
# the recipes: (t, look, colour, numbers, age) -> shader socket
# ----------------------------------------------------------------------------------------------------------------------

def r_sandwich(t, lk, c, p, age):
    u, v, _ = t.uv()
    mod, rib, depth, joint = p["module"], p["rib"], p["rib_depth"], p["joint"]
    panel = t.m("FLOOR", t.m("DIVIDE", v, mod))
    tone = t.rng(t.white(panel), 0.0, 1.0, 0.97, 1.03)                       # each panel a shade of its own
    col = t.scale_col(lin(c), tone)
    # the joint: a groove 'joint' wide at every module, the ribs a fine sine between
    d = t.m("PINGPONG", v, mod / 2)                                          # 0 at a joint
    groove = t.rng(d, joint / 2, joint / 2 + 0.004, 0.0, 1.0, smooth=True)
    ribs = t.m("MULTIPLY", t.m("COSINE", t.m("MULTIPLY", v, 6.2832 / rib)), depth / 2)
    h = t.m("ADD", t.m("MULTIPLY", groove, 0.008), t.m("MULTIPLY", ribs, groove))
    h = t.m("ADD", h, oil_canning(t, 0.5, 0.002))
    col = t.mix(t.m("SUBTRACT", 1.0, groove), col, t.scale_col(lin(c), 0.45))
    col, dirt = weather(t, col, age, inside=p.get("_inside", False))
    rough = 0.38 if dirt is None else t.m("MULTIPLY_ADD", dirt, 0.4, 0.38)
    return t.bsdf(col, rough, 0.0, t.bump(h))


def r_trapezoid(t, lk, c, p, age, inside=False):
    u, v, _ = t.uv()
    pitch, depth = p["pitch"], p["depth"]
    prof = profile(t, u, pitch, p["crest"], p["valley"])
    h = t.m("ADD", t.m("MULTIPLY", prof, depth), oil_canning(t, 0.4, 0.002))
    # sheets 'sheet' wide: each a shade of its own, the lap a little darker
    sheet = t.m("FLOOR", t.m("DIVIDE", u, p["sheet"]))
    col = t.scale_col(lin(c), t.rng(t.white(sheet), 0.0, 1.0, 0.965, 1.035))
    metal = 1.0 if tuple(c) == WL.NAMED["galvanised"] else metallic(c)
    if inside:
        return t.bsdf(col, 0.45, metal, t.bump(h))
    # dirt gathers in the valleys and runs down them
    col, dirt = weather(t, col, age, inside=p.get("_inside", False))
    if dirt is not None:
        valley_dirt = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, prof), t.m("MULTIPLY", dirt, 0.6))
        col = t.mix(valley_dirt, col, lin((0.25, 0.23, 0.2)))
    rough = 0.35 if dirt is None else t.m("MULTIPLY_ADD", dirt, 0.4, 0.35)
    return t.bsdf(col, rough, metal, t.bump(h))


def r_corrugated(t, lk, c, p, age):
    u, v, _ = t.uv()
    h = t.m("MULTIPLY", t.m("SINE", t.m("MULTIPLY", u, 6.2832 / p["pitch"])), p["depth"] / 2)
    galv = tuple(c) == WL.NAMED["galvanised"]
    o = t.obj()
    col = lin(c)
    if galv:   # spangle and white rust in patches
        sp = t.noise(o, 9.0, 1.0, 0.5)
        col = t.scale_col(col, t.rng(sp, 0.3, 0.7, 0.85, 1.08))
        wr = t.rng(t.noise(o, 0.9, 4.0, 0.6), 0.55, 0.75)
        col = t.mix(t.m("MULTIPLY", wr, 0.6 * AGE["used"]), col, lin((0.72, 0.72, 0.70)))
    col, dirt = weather(t, col, age, inside=p.get("_inside", False))
    rough = t.rng(t.noise(o, 3.0, 2.0, 0.5), 0.2, 0.8, 0.28, 0.5) if galv else 0.4
    return t.bsdf(col, rough, 1.0 if galv else 0.0, t.bump(h))


def r_brick(t, lk, c, p, age):
    _u, v, uvv = t.uv()
    o = t.obj()
    w, h, j = p["brick"] + p["joint"], p["course"], p["joint"]
    base = lin(c)
    b = t.n("ShaderNodeTexBrick", Vector=uvv, Scale=1.0, **{"Mortar Size": j, "Mortar Smooth": 0.15,
                                                             "Brick Width": w, "Row Height": h, "Bias": 0.0},
            Color1=tuple(x * 0.78 for x in base), Color2=tuple(min(1.0, x * 1.18) for x in base),
            Mortar=lin((0.50, 0.49, 0.46)), _offset=0.5, _offset_frequency=2)
    col = b.outputs["Color"]
    mortar = b.outputs["Fac"]
    # far fade: where a course is only a few pixels high the pattern turns into moiré (seen in the prep's corner shot)
    # – fade to the wall's mean colour by the distance along the surface (view distance / cos of the angle). The real
    # task reads the app's pixel angle (cameras.update_pixel_angle, as finishes' far fade does) instead of a fixed 1280 px.
    far = far_fade(t, 0.065)
    mean = t.mix(0.22, tuple(x * 0.98 for x in base), lin((0.50, 0.49, 0.46)))
    col = t.mix(far, col, mean)
    mortar = t.m("MULTIPLY", mortar, t.m("SUBTRACT", 1.0, far))
    # the face of a brick: speckles and a burnt edge now and then
    spk = t.noise(o, 60.0, 1.0, 0.6)
    col = t.scale_col(col, t.rng(spk, 0.3, 0.7, 0.88, 1.06))
    col, dirt = weather(t, col, age, foot=1.2, inside=p.get("_inside", False))
    # efflorescence (white salt) low on the wall
    if age > 0:
        ef = t.m("MULTIPLY", t.rng(t.noise(o, 0.7, 4.0, 0.65), 0.6, 0.8), t.rng(v, 1.4, 0.2))
        col = t.mix(t.m("MULTIPLY", ef, 0.35 * age), col, lin((0.75, 0.73, 0.68)))
    rough = t.rng(spk, 0.0, 1.0, 0.75, 0.95)
    hgt = t.m("SUBTRACT", 1.0, mortar)
    hgt = t.m("MULTIPLY", hgt, 0.006)
    return t.bsdf(col, rough, 0.0, t.bump(hgt))


def r_block(t, lk, c, p, age):
    _u, v, uvv = t.uv()
    o = t.obj()
    b = t.n("ShaderNodeTexBrick", Vector=uvv, Scale=1.0, **{"Mortar Size": p["joint"], "Mortar Smooth": 0.3,
                                                             "Brick Width": p["block"] + p["joint"],
                                                             "Row Height": p["course"], "Bias": 0.0},
            Color1=lin(c), Color2=tuple(x * 0.97 for x in lin(c)), Mortar=tuple(x * 0.9 for x in lin(c)),
            _offset=0.5, _offset_frequency=2)
    pores = t.noise(o, 140.0, 1.0, 0.5)
    col = t.scale_col(b.outputs["Color"], t.rng(pores, 0.3, 0.7, 0.96, 1.02))
    col, dirt = weather(t, col, age * 0.7, top_streaks=False, foot=0.5, inside=p.get("_inside", False))
    hgt = t.m("MULTIPLY", t.m("SUBTRACT", 1.0, b.outputs["Fac"]), 0.004)     # pores in colour only: a bump works
                                                                              # its height out 3 times (DESIGN §5)
    return t.bsdf(col, 0.7, 0.0, t.bump(hgt))


def r_concrete_panel(t, lk, c, p, age, plinth=False):
    u, v, _ = t.uv()
    o = t.obj()
    base = lin(c) if c else lin((0.60, 0.59, 0.56))
    panel_w = p.get("panel", 3.0)
    pid = t.m("FLOOR", t.m("DIVIDE", u, panel_w))
    col = t.scale_col(base, t.rng(t.white(pid), 0.0, 1.0, 0.92, 1.05))
    mott = t.noise(o, 0.9, 3.0, 0.62)
    col = t.scale_col(col, t.rng(mott, 0.3, 0.7, 0.86, 1.06))
    bug = t.rng(t.noise(o, 45.0, 1.0, 0.5), 0.72, 0.78)                         # small air holes
    col = t.mix(t.m("MULTIPLY", bug, 0.6), col, t.scale_col(base, 0.45))
    hgt = t.m("MULTIPLY", bug, -0.002)
    if not plinth:
        d = t.m("PINGPONG", u, panel_w / 2)
        joint = t.rng(d, p["joint"] / 2, p["joint"] / 2 + 0.004, 1.0, 0.0)
        col = t.mix(joint, col, lin((0.10, 0.10, 0.10)))
        # the formwork's tie holes: a grid every 'tie'
        tie = p["tie"]
        du = t.m("PINGPONG", t.m("ADD", u, tie / 2), tie / 2)
        dv = t.m("PINGPONG", t.m("ADD", v, tie / 2), tie / 2)
        dist = t.m("SQRT", t.m("ADD", t.m("MULTIPLY", du, du), t.m("MULTIPLY", dv, dv)))
        hole = t.rng(dist, 0.014, 0.011)
        col = t.mix(hole, col, t.scale_col(base, 0.55))
        hgt = t.m("SUBTRACT", hgt, t.m("ADD", t.m("MULTIPLY", joint, 0.02), t.m("MULTIPLY", hole, 0.004)))
    col, dirt = weather(t, col, age, foot=0.9 if not plinth else 0.6, strength=1.2, inside=p.get("_inside", False))
    rough = t.rng(mott, 0.0, 1.0, 0.8, 0.95)
    return t.bsdf(col, rough, 0.0, t.bump(hgt))


def r_concrete_plinth(t, lk, c, p, age):
    return r_concrete_panel(t, lk, c, {"panel": 6.0}, age, plinth=True)


def r_timber(t, lk, c, p, age):
    u, v, _ = t.uv()
    board = t.m("FLOOR", t.m("DIVIDE", u, p["board"]))
    col = t.scale_col(lin(c), t.rng(t.white(board), 0.0, 1.0, 0.8, 1.15))
    grain = t.n("ShaderNodeTexWave", Vector=t.vec(t.m("ADD", u, t.m("MULTIPLY", board, 3.7)), t.m("MULTIPLY", v, 0.05)),
                _wave_type="BANDS", _bands_direction="X", Scale=40.0, Distortion=4.0, Detail=3.0).outputs["Fac"]
    col = t.scale_col(col, t.rng(grain, 0.0, 1.0, 0.85, 1.05))
    d = t.m("PINGPONG", u, p["board"] / 2)
    gap = t.rng(d, p["gap"] / 2, p["gap"] / 2 + 0.003, 1.0, 0.0)
    col = t.mix(gap, col, lin((0.03, 0.025, 0.02)))
    col, dirt = weather(t, col, age, foot=0.4, inside=p.get("_inside", False))
    return t.bsdf(col, 0.8, 0.0, t.bump(t.m("ADD", t.m("MULTIPLY", gap, -0.006), t.m("MULTIPLY", grain, 0.0008))))


def r_bitumen(t, lk, c, p, age):
    u, v, _ = t.uv()
    o = t.obj()
    roll = t.m("FLOOR", t.m("DIVIDE", v, p["roll"]))
    col = t.scale_col(lin(c), t.rng(t.white(roll), 0.0, 1.0, 0.85, 1.12))
    gran = t.noise(o, 300.0, 1.0, 0.5)
    col = t.scale_col(col, t.rng(gran, 0.3, 0.7, 0.8, 1.2))
    d = t.m("PINGPONG", v, p["roll"] / 2)
    lap = t.rng(d, 0.0, 0.01, 1.0, 0.0)
    col = t.mix(lap, col, t.scale_col(lin(c), 0.6))
    pond = t.rng(t.noise(o, 0.12, 3.0, 0.6), 0.58, 0.7)                     # dried puddles: lighter, smoother
    col = t.mix(t.m("MULTIPLY", pond, 0.7 * max(age, 0.2)), col, lin((0.36, 0.35, 0.33)))
    hgt = t.m("ADD", t.m("MULTIPLY", lap, 0.004), t.m("MULTIPLY", gran, 0.0006))
    return t.bsdf(col, t.rng(pond, 0.0, 1.0, 0.85, 0.6), 0.0, t.bump(hgt))


def r_fibre_cement(t, lk, c, p, age):
    u, v, _ = t.uv()
    o = t.obj()
    h = t.m("MULTIPLY", t.m("SINE", t.m("MULTIPLY", u, 6.2832 / p["pitch"])), p["depth"] / 2)
    col = lin(c)
    col = t.scale_col(col, t.rng(t.noise(o, 1.2, 5.0, 0.65), 0.3, 0.7, 0.8, 1.08))
    # lichen and moss: spots, more at the eaves (v small) and in the troughs
    li = t.rng(t.noise(o, 3.0, 4.0, 0.7), 0.62, 0.68)
    col = t.mix(t.m("MULTIPLY", li, 0.8 * age), col, lin((0.62, 0.62, 0.45)))
    moss = t.m("MULTIPLY", t.rng(t.noise(o, 0.8, 4.0, 0.6), 0.5, 0.7), t.rng(v, 3.0, 0.0))
    col = t.mix(t.m("MULTIPLY", moss, 0.9 * age), col, lin((0.20, 0.24, 0.10)))
    return t.bsdf(col, 0.9, 0.0, t.bump(h))


WEAR = None      # prototype: (image name, x0, y0, width m, height m) of the workshop's wear map (core/floor_wear.py)


def wear_lookup(t: T):
    """(traffic, dust, spill) sockets from the wear map at this point of the floor, its soft edges broken by noise."""
    u, v, _ = t.uv()
    o = t.obj()
    name, x0, y0, wm, hm = WEAR
    jit = t.m("MULTIPLY", t.m("SUBTRACT", t.noise(o, 0.9, 3.0, 0.6), 0.5), 0.9)        # ±0.45 m wobble
    x = t.m("DIVIDE", t.m("SUBTRACT", t.m("ADD", u, jit), x0), wm)
    y = t.m("DIVIDE", t.m("SUBTRACT", t.m("SUBTRACT", v, jit), y0), hm)
    img = t.n("ShaderNodeTexImage", Vector=t.vec(x, y), _interpolation="Cubic", _extension="EXTEND")
    img.image = bpy.data.images[name]
    sep = t.n("ShaderNodeSeparateColor", Color=img.outputs["Color"])
    return sep.outputs[0], sep.outputs[1], sep.outputs[2]


def r_floor(t, lk, c, p, age):
    """Stand-in for 0637's used-floor function (one look, not two): base colour, coating yes / no, wear (age), joints,
    and the workshop's wear map (lanes from its doors, dust by the walls, spills) when there is one."""
    u, v, uvv = t.uv()
    o = t.obj()
    base = lin(c)
    concrete = lin((0.56, 0.55, 0.52))
    mott = t.noise(o, 0.5, 5.0, 0.6)
    conc = t.scale_col(concrete, t.rng(mott, 0.3, 0.7, 0.82, 1.08))
    fine = t.noise(o, 6.0, 3.0, 0.6)                                  # the breakup of every edge
    if WEAR is not None:
        traffic, dust, spill = wear_lookup(t)
    else:
        traffic = t.rng(t.noise(t.vec(t.m("MULTIPLY", u, 0.25), v), 0.35, 5.0, 0.68), 0.55, 0.75)
        dust = spill = 0.0
    # worn where the traffic is: a ragged edge (fine noise), more with age
    wear = t.rng(t.m("SUBTRACT", t.m("MULTIPLY", traffic, 0.6 + 0.8 * age), t.m("MULTIPLY", fine, 0.5)), 0.0, 0.25,
                 0.0, 1.0, smooth=True)
    if p.get("coating"):
        coat = t.scale_col(base, t.rng(mott, 0.3, 0.7, 0.95, 1.02))
        col = t.mix(wear, coat, conc)
    else:
        col = t.mix(t.m("MULTIPLY", wear, 0.5), conc, t.scale_col(concrete, 0.78))      # trafficked concrete darkens
    # tyre marks: thin dark streaks along the lanes (x along the hall), only where trucks drive
    tyre = t.noise(t.vec(t.m("MULTIPLY", u, 0.06), t.m("MULTIPLY", v, 5.0)), 1.0, 2.0, 0.5)
    tm = t.m("MULTIPLY", t.rng(tyre, 0.62, 0.72), t.m("MULTIPLY", traffic, 0.7 * age))
    col = t.mix(tm, col, lin((0.10, 0.10, 0.10)))
    # dust along the walls: lighter, dull
    if WEAR is not None:
        dmask = t.m("MULTIPLY", t.rng(t.m("SUBTRACT", dust, t.m("MULTIPLY", fine, 0.4)), 0.05, 0.5), age)
        col = t.mix(dmask, col, lin((0.62, 0.60, 0.55)))
        # spills: dark, glossy patches with a soft rim
        smask = t.rng(t.m("SUBTRACT", spill, t.m("MULTIPLY", fine, 0.35)), 0.15, 0.35, 0.0, 1.0, smooth=True)
        col = t.mix(t.m("MULTIPLY", smask, 0.85 * age), col, lin((0.07, 0.065, 0.055)))
    else:
        dmask = smask = 0.0
    # saw-cut joints every 'joints' metres (a dark 4 mm cut)
    jp = p.get("joints", 6.0)
    du = t.m("PINGPONG", u, jp / 2)
    dv = t.m("PINGPONG", v, jp / 2)
    joint = t.rng(t.m("MINIMUM", du, dv), 0.002, 0.004, 1.0, 0.0)
    col = t.mix(joint, col, lin((0.06, 0.06, 0.06)))
    r0 = 0.22 if p.get("coating") else 0.5
    rough = t.rng(wear, 0.0, 1.0, r0, 0.68)
    rough = t.m("ADD", rough, t.m("MULTIPLY", t.rng(t.noise(o, 2.5, 2.0, 0.5), 0.3, 0.7), 0.12))
    if WEAR is not None:
        rough = t.m("ADD", rough, t.m("MULTIPLY", dmask, 0.25))
        rough = t.m("SUBTRACT", rough, t.m("MULTIPLY", smask, 0.35))
    # no clear coat: a second gloss lobe on the biggest surface cost 1.1 x inside (DESIGN §5) – the low roughness of
    # the coat where it is not worn does the job
    return t.bsdf(col, rough, 0.0, t.bump(t.m("MULTIPLY", joint, -0.003)))


def r_flashing(t, lk, c, p, age):
    col, dirt = weather(t, lin(c), age * 0.6, foot=0.2, inside=p.get("_inside", False))
    return t.bsdf(col, 0.35, 0.0, t.bump(oil_canning(t, 2.0, 0.0006)))


def r_roof_liner(t, lk, c, p, age):
    return r_trapezoid(t, lk, c, {"pitch": p["pitch"], "depth": 0.035, "crest": 0.04, "valley": p["pitch"] * 0.45,
                                  "sheet": 1.0}, 0.0, inside=True)


def r_rooflight(t, lk, c, p, age):
    """Opal polycarbonate: light and milky from inside, lets daylight in (shadow rays pass, tinted) – cheap."""
    u, v, _ = t.uv()
    ribs = t.m("MULTIPLY", t.m("SINE", t.m("MULTIPLY", u, 6.2832 / p["pitch"])), 0.01)
    milky = t.n("ShaderNodeBsdfTranslucent", Color=lin((0.85, 0.86, 0.82))).outputs[0]
    surf = t.bsdf(lin((0.78, 0.79, 0.76)), 0.3, 0.0, t.bump(ribs))
    mixed = t.n("ShaderNodeMixShader", Fac=0.5)
    t.put(mixed.inputs[1], surf)
    t.put(mixed.inputs[2], milky)
    clear = t.n("ShaderNodeBsdfTransparent", Color=lin((0.62, 0.63, 0.60))).outputs[0]
    ls = t.n("ShaderNodeLightPath")
    shadow = t.m("MAXIMUM", ls.outputs["Is Shadow Ray"], ls.outputs["Is Diffuse Ray"])
    out = t.n("ShaderNodeMixShader", Fac=shadow)
    t.put(out.inputs[1], mixed.outputs[0])
    t.put(out.inputs[2], clear)
    return out.outputs[0]


def r_glass(t, lk, c, p, age, opal=False):
    """Glazing: reflects, shows what is behind it; shadow rays pass (daylight comes in) with a faint green."""
    g = t.bsdf(lin((0.9, 0.95, 0.92)), 0.35 if opal else 0.0, 0.0, None, Transmission_Weight=1.0, IOR=1.52)
    clear = t.n("ShaderNodeBsdfTransparent", Color=lin((0.82, 0.88, 0.85))).outputs[0]
    ls = t.n("ShaderNodeLightPath")
    out = t.n("ShaderNodeMixShader", Fac=ls.outputs["Is Shadow Ray"])
    t.put(out.inputs[1], g)
    t.put(out.inputs[2], clear)
    return out.outputs[0]


def r_glass_opal(t, lk, c, p, age):
    return r_glass(t, lk, c, p, age, opal=True)


def r_door_steel(t, lk, c, p, age):
    col, dirt = weather(t, lin(c), age * 0.5, top_streaks=False, foot=0.4, inside=p.get("_inside", False))
    o = t.obj()
    peel = t.m("MULTIPLY", t.noise(o, 80.0, 1.0, 0.5), 0.0003)              # powder coat's orange peel
    return t.bsdf(col, 0.4, 0.0, t.bump(peel))


def r_roller(t, lk, c, p, age):
    u, v, _ = t.uv()
    d = t.m("PINGPONG", v, p["slat"] / 2)
    slat = t.m("MULTIPLY", t.rng(d, 0.0, 0.012, 0.0, 1.0, smooth=True), 0.006)
    col = t.scale_col(lin(c), t.rng(t.m("FLOOR", t.m("DIVIDE", v, p["slat"])), 0.0, 60.0, 0.98, 1.02))
    col, dirt = weather(t, col, age * 0.7, foot=0.5, inside=p.get("_inside", False))
    return t.bsdf(col, 0.35, metallic(c), t.bump(slat))


def r_sectional(t, lk, c, p, age):
    u, v, _ = t.uv()
    o = t.obj()
    d = t.m("PINGPONG", v, p["panel"] / 2)
    joint = t.rng(d, 0.003, 0.008, 0.0, 1.0, smooth=True)
    ribs = t.m("MULTIPLY", t.rng(t.m("PINGPONG", t.m("ADD", v, p["rib"] / 2), p["rib"] / 2), 0.0, 0.01, 1.0, 0.0), 0.002)
    stucco = t.m("MULTIPLY", t.noise(o, 120.0, 2.0, 0.6), 0.0004)
    h = t.m("ADD", t.m("ADD", t.m("MULTIPLY", joint, 0.01), ribs), stucco)
    col, dirt = weather(t, lin(c), age * 0.6, foot=0.5, inside=p.get("_inside", False))
    return t.bsdf(col, 0.45, 0.0, t.bump(h))


def r_powder(t, lk, c, p, age):
    o = t.obj()
    return t.bsdf(lin(c), 0.38, 0.0, t.bump(t.m("MULTIPLY", t.noise(o, 80.0, 1.0, 0.5), 0.0003)))


def r_galvanised(t, lk, c, p, age):
    o = t.obj()
    sp = t.noise(o, 12.0, 1.0, 0.5)
    col = t.scale_col(lin((0.62, 0.64, 0.65)), t.rng(sp, 0.3, 0.7, 0.85, 1.05))
    return t.bsdf(col, t.rng(sp, 0.0, 1.0, 0.3, 0.55), 1.0)


def r_glow(t, lk, c, p, age):
    e = t.n("ShaderNodeEmission", Color=lin((1.0, 0.96, 0.9)), Strength=12.0)
    return e.outputs[0]


def r_marking(t, lk, c, p, age):
    """A painted line, worn: where the paint is gone the floor under it shows (transparent)."""
    o = t.obj()
    worn = t.rng(t.noise(o, 3.0, 5.0, 0.7), 0.62, 0.66)
    paint = t.bsdf(t.scale_col(lin(c), t.rng(t.noise(o, 20.0, 2.0, 0.5), 0.3, 0.7, 0.85, 1.0)), 0.5)
    tr = t.n("ShaderNodeBsdfTransparent").outputs[0]
    out = t.n("ShaderNodeMixShader", Fac=t.m("MULTIPLY", worn, max(age, 0.2)))
    t.put(out.inputs[1], paint)
    t.put(out.inputs[2], tr)
    return out.outputs[0]


RECIPES = {
    "sandwich": r_sandwich, "trapezoid": r_trapezoid, "corrugated": r_corrugated, "brick": r_brick,
    "block": r_block, "concrete_panel": r_concrete_panel, "concrete_plinth": r_concrete_plinth, "timber": r_timber,
    "bitumen": r_bitumen, "fibre_cement": r_fibre_cement, "floor": r_floor, "flashing": r_flashing,
    "roof_liner": r_roof_liner, "rooflight": r_rooflight, "glass": r_glass, "glass_opal": r_glass_opal,
    "door_steel": r_door_steel, "roller": r_roller, "sectional": r_sectional, "powder": r_powder,
    "galvanised": r_galvanised, "glow": r_glow, "marking": r_marking,
}
NO_SAMPLING = ("glow",)
GATE = True                    # the camera-ray gate (measured: tasks/0621_prep/DESIGN.md §5)
UNGATED = ("glass", "glass_opal", "rooflight", "glow", "marking")
STAND_IN = {"brick": None, "concrete_panel": (0.58, 0.57, 0.54), "concrete_plinth": (0.58, 0.57, 0.54),
            "floor": None, "bitumen": (0.2, 0.2, 0.2), "fibre_cement": (0.52, 0.52, 0.49)}
INSIDE = ("wall_in", "dado", "roof_in")             # no rain on these: only the foot gets dirty
LIGHT_KINDS = ("glass", "roof_light", "lamp_glow")     # kept real in the plain baseline (they let light in)


# ----------------------------------------------------------------------------------------------------------------------
# materials and slots
# ----------------------------------------------------------------------------------------------------------------------

def material(res: "WL.Resolved", age: str = "used", plain: bool = False):
    """The material of a resolved look (made once per key and age). ``plain`` = the kind's plain colour only (the
    baseline the cost is measured against)."""
    name = f"{PREFIX}{'plain ' + res.kind if plain else res.key + ' ' + age}"
    mat = bpy.data.materials.get(name)
    if mat is not None and mat.get("fr_ws_version") == VERSION:
        return mat
    if mat is None:
        mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    t = T(mat)
    import os
    if res.kind in os.environ.get("P0621_PLAIN_KINDS", "").split(","):      # prototype: cost of one kind
        plain = True
    if plain and res.kind in LIGHT_KINDS:        # light passes as with the looks: the baseline differs only in nodes
        plain = False
    if plain:
        from ..core import workshop as W
        t.out(t.bsdf(lin(W.KIND_COLOUR[res.kind]), 0.5))
    else:
        lk = res.look
        nums = dict(lk.numbers)
        nums["_inside"] = res.kind in INSIDE
        shader = RECIPES[lk.recipe](t, lk, res.colour, nums, AGE[age])
        if GATE and lk.recipe not in UNGATED:
            # full detail for what the camera sees; a ray that bounces sees the look's plain colour (Cycles skips the
            # branch whose weight is 0, so the noises and bumps are not worked out for it)
            plain_bsdf = t.bsdf(lin(STAND_IN.get(lk.recipe) or res.colour or (0.6, 0.6, 0.58)), 0.6)
            cam = t.n("ShaderNodeLightPath").outputs["Is Camera Ray"]
            mixn = t.n("ShaderNodeMixShader", Fac=cam)
            t.put(mixn.inputs[1], plain_bsdf)
            t.put(mixn.inputs[2], shader)
            shader = mixn.outputs[0]
        t.out(shader)
        if lk.recipe in NO_SAMPLING:
            for owner in (mat, getattr(mat, "cycles", None)):     # looks bright, lights nothing (0620's lamps do)
                if owner is not None and hasattr(owner, "emission_sampling"):
                    owner.emission_sampling = "NONE"
                    break
    mat["fr_ws_version"] = VERSION
    return mat


def apply(ob, part_name: str, slots: list, resolved: dict, age: str = "used", plain: bool = False) -> None:
    """Fill an object's material slots from its part's ``slots`` (``Part.arrays()['slots']``)."""
    me = ob.data
    me.materials.clear()
    for k, m in slots:
        me.materials.append(material(resolved[(part_name, k, m)], age, plain))
