"""Used workshop floors (task 0637): ONE look as shader nodes, for the one-click halls and (0621) the maker's workshops.

``used_floor(t, base, coating=…, wear=…, traffic=…, seed=…, layout=…)`` writes the nodes of a floor that has been
worked on and returns its shader:

- a **coating** (epoxy, floor paint) worn through to the concrete where the traffic goes – ragged edges, islands of
  paint left, a pale rim where it lifts –, dull where it is only scuffed, glossy where nobody walks;
  or **bare concrete** (``coating=False``): darker and burnished in the lanes, the aggregate showing;
- tyre marks: a forklift's track along each long lane, with a wide turn off it now and then;
- oil stains, most where machines and benches stand and round the machine, some of them still wet;
- repaired patches (fresher paint / newer concrete), the slab's saw-cut joints with chipped edges, hairline cracks;
- dust along the walls; grit and fine scuffing for a close shot.

Where the traffic goes is ``core/floor_wear.traffic`` – the nodes here are the same formula (``traffic_nodes``; a test
renders them and compares). ``layout`` = the hall (numbers or sockets: ``hx hy kx ky door_y door_w``) or None: then
there is a lane every ``pitch`` metres at ``traffic`` radians from x.

Everything is procedural (noise, cells): nothing repeats, no picture file, no driver. The whole look is worked out for
camera, glossy and transmission rays only (``fast=True``): a ray that only carries light between surfaces gets one plain
colour (Cycles skips the unused side of a Mix Shader). What is left is the patterns' own cost at every ray that shows
the floor: the halls render 1.15–1.25 x as long as with their clean floor (4 cores, 1280 px, Preview; the first
version, with three times the noise octaves and a Bump on the whole look, 1.4–1.5 x). Add a pattern only with a
timing.

``t`` is a node-tree writer with ``node(kind, **inputs)`` (``_name`` = a property of the node) and ``link(a, b)`` –
``blender/surroundings._NT``.
"""

from __future__ import annotations

import math

import bpy

from ..core import floor_wear as W
from ..core import ral

# on the floor object: (hx, hy, door width), (kx, ky, the door's middle y), where its noise starts (the seed)
ATTR_A, ATTR_B, ATTR_C = "fr_fl_a", "fr_fl_b", "fr_fl_c"
CONCRETE_UNDER = ((0.13, 0.125, 0.115), (0.25, 0.24, 0.22))      # the slab under a coating (linear, dark … light)
WORN = 0.70                                 # a coating is worn through where ``fields`` gives more than this
RUBBER = (0.022, 0.022, 0.024)
OIL = (0.030, 0.024, 0.018)
DUST = (0.50, 0.47, 0.42)


def srgb(r, g, b):
    return tuple(ral.srgb_to_linear(c) for c in (r, g, b))


# the three used hall floors (ids: core/floor_wear.USED) – what the clean ones are made of today, used
HALL_LOOKS = {
    "floor_worn": {"base": srgb(0.70, 0.71, 0.70), "coating": True},
    "floor_worn_green": {"base": srgb(0.42, 0.52, 0.47), "coating": True},
    "floor_worn_concrete": {"base": srgb(0.62, 0.61, 0.58), "coating": False},
}
#: hairline cracks: metres between two lines, how far they are turned from the slab's joints (rad), metres along a
#: line from one branch to the next
CRACK_APART, CRACK_TURN, CRACK_BRANCH = 6.3, 0.3, 11.0
#: tyre marks: a turn towards the racks at most every so many metres along a lane, and its radius (m)
TURN_EVERY, TURN_RADIUS = 12.0, 2.6
HALL_SEEDS = {"FACTORY": 1.0, "CNC": 2.0, "ASSEMBLY": 3.0, "WAREHOUSE": 4.0}     # each hall its own stains and marks
LINE_LOOKS = {"line_yellow_worn": "RAL 1023"}
KEYS = tuple(HALL_LOOKS) + tuple(LINE_LOOKS)


# ---------------------------------------------------------------------------
# a small writer: numbers or sockets
# ---------------------------------------------------------------------------

_FOLD = {
    "ADD": lambda a, b: a + b, "SUBTRACT": lambda a, b: a - b, "MULTIPLY": lambda a, b: a * b,
    "DIVIDE": lambda a, b: a / b if b else 0.0, "MINIMUM": min, "MAXIMUM": max, "ABSOLUTE": abs,
    "MULTIPLY_ADD": lambda a, b, c: a * b + c, "GREATER_THAN": lambda a, b: float(a > b),
    "LESS_THAN": lambda a, b: float(a < b),
}


def _is_sock(v) -> bool:
    return isinstance(v, bpy.types.NodeSocket)


class _B:
    """Writes nodes through ``t``; every value may be a number or a socket (numbers alone are worked out here)."""

    def __init__(self, t):
        self.t = t

    def put(self, sock, v):
        if _is_sock(v):
            self.t.link(v, sock)
        elif isinstance(v, tuple) and len(v) == 3 and len(sock.default_value) == 4:
            sock.default_value = (*v, 1.0)
        else:
            sock.default_value = v

    def m(self, op, a, b=None, c=None, clamp=False):
        args = [v for v in (a, b, c) if v is not None]
        if not any(_is_sock(v) for v in args) and op in _FOLD:
            v = float(_FOLD[op](*args))
            return min(1.0, max(0.0, v)) if clamp else v
        n = self.t.node("ShaderNodeMath", _operation=op, _use_clamp=clamp)
        for i, v in enumerate(args):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def add(self, a, b):
        return self.m("ADD", a, b)

    def sub(self, a, b):
        return self.m("SUBTRACT", a, b)

    def mul(self, a, b):
        return self.m("MULTIPLY", a, b)

    def mx(self, *vs):
        out = vs[0]
        for v in vs[1:]:
            out = self.m("MAXIMUM", out, v)
        return out

    def step(self, v, e0, e1, lo=0.0, hi=1.0, smooth=True):
        """``lo`` at v <= e0, ``hi`` at v >= e1 (e0 < e1), a smooth (or straight) step between."""
        if not any(_is_sock(q) for q in (v, e0, e1, lo, hi)):
            k = W.smooth(v, e0, e1) if smooth else min(1.0, max(0.0, (v - e0) / (e1 - e0)))
            return lo + (hi - lo) * k
        n = self.t.node("ShaderNodeMapRange", _interpolation_type="SMOOTHSTEP" if smooth else "LINEAR")
        for name, q in (("Value", v), ("From Min", e0), ("From Max", e1), ("To Min", lo), ("To Max", hi)):
            self.put(n.inputs[name], q)
        return n.outputs["Result"]

    def lerp(self, fac, a, b):
        n = self.t.node("ShaderNodeMix", _data_type="FLOAT")
        for i, v in ((0, fac), (2, a), (3, b)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def mix(self, fac, a, b):
        """Colour a at fac 0, b at fac 1."""
        n = self.t.node("ShaderNodeMix", _data_type="RGBA")
        for i, v in ((0, fac), (6, a), (7, b)):
            self.put(n.inputs[i], v)
        return n.outputs[2]

    def vec(self, op, a, b=None, scale=None):
        n = self.t.node("ShaderNodeVectorMath", _operation=op)
        self.put(n.inputs[0], a)
        if b is not None:
            self.put(n.inputs[1], b)
        if scale is not None:
            self.put(n.inputs["Scale"], scale)
        return n.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT") else n.outputs["Vector"]

    def xyz(self, v):
        n = self.t.node("ShaderNodeSeparateXYZ")
        self.t.link(v, n.inputs[0])
        return n.outputs["X"], n.outputs["Y"], n.outputs["Z"]

    def combine(self, x, y, z=0.0):
        n = self.t.node("ShaderNodeCombineXYZ")
        for i, v in enumerate((x, y, z)):
            self.put(n.inputs[i], v)
        return n.outputs[0]

    def noise(self, vec, scale, detail=2.0, rough=0.55, color=False):
        n = self.t.node("ShaderNodeTexNoise", _noise_dimensions="2D", Scale=scale, Detail=detail, Roughness=rough)
        self.t.link(vec, n.inputs["Vector"])
        return (n.outputs["Fac"], n.outputs["Color"]) if color else n.outputs["Fac"]

    def cells(self, vec, scale, feature="F1"):
        """A 2D Voronoi: (distance in metres, three random numbers of the cell)."""
        n = self.t.node("ShaderNodeTexVoronoi", _voronoi_dimensions="2D", _feature=feature, Scale=scale,
                        Randomness=1.0)
        self.t.link(vec, n.inputs["Vector"])
        d = self.m("DIVIDE", n.outputs["Distance"], scale)
        if feature != "F1":
            return d, None
        return d, self.xyz(n.outputs["Color"])


# ---------------------------------------------------------------------------
# where the traffic goes (core/floor_wear.traffic as nodes)
# ---------------------------------------------------------------------------

def hall_layout(t) -> dict:
    """The hall as sockets, read from the floor object's own numbers (``set_hall``): one material serves every hall
    size."""
    b = _B(t)
    a = t.node("ShaderNodeAttribute", _attribute_type="OBJECT", _attribute_name=ATTR_A).outputs["Vector"]
    c = t.node("ShaderNodeAttribute", _attribute_type="OBJECT", _attribute_name=ATTR_B).outputs["Vector"]
    hx, hy, door_w = b.xyz(a)
    kx, ky, door_y = b.xyz(c)
    start = t.node("ShaderNodeAttribute", _attribute_type="OBJECT", _attribute_name=ATTR_C).outputs["Vector"]
    return {"hx": hx, "hy": hy, "kx": kx, "ky": ky, "door_y": door_y, "door_w": door_w, "start": start}


def seed_start(seed: float) -> tuple:
    """Where the noise of ``seed`` starts (metres): another seed = other stains, marks and patches."""
    return (37.13 * float(seed) + 11.7, 17.77 * float(seed) - 5.3, 0.0)


def set_hall(ob, hall, seed: float = 0.0) -> None:
    """Give a floor object its hall's numbers (``core/floor_wear.Hall``) and its seed – what ``hall_layout`` reads."""
    ob[ATTR_A] = (float(hall.hx), float(hall.hy), float(hall.door_w))
    ob[ATTR_B] = (float(hall.kx), float(hall.ky), float(hall.door_y))
    ob[ATTR_C] = seed_start(seed)


def _layout(layout):
    if layout is None or isinstance(layout, dict):
        return layout
    return {k: float(getattr(layout, k)) for k in ("hx", "hy", "kx", "ky", "door_y", "door_w")}


def traffic_nodes(b: _B, x, y, layout=None, pitch: float = W.PITCH) -> dict:
    """``core/floor_wear.parts`` / ``traffic`` as nodes: {"T": everything, "lanes": the long lanes, "D": how likely a
    stain is, "wall": metres to the nearest wall (None without a hall), "across": metres from the middle of the
    nearest long lane (towards the wall = plus), "side": a number per long lane}."""
    e0, e1 = W.EDGE[0] * W.LANE, W.EDGE[1] * W.LANE
    A = W.AMOUNTS

    def lane(d, amount=1.0):
        return b.step(b.m("ABSOLUTE", d), e0, e1, amount, 0.0)

    L = _layout(layout)
    if L is None:
        f = b.m("FRACT", b.m("DIVIDE", y, pitch))
        d = b.mul(b.sub(f, 0.5), pitch)
        T = lane(d, A["lanes"])
        return {"T": T, "lanes": T, "D": 0.3, "wall": None, "across": d, "side": b.m("FLOOR", b.m("DIVIDE", y, pitch))}
    absx, absy = b.m("ABSOLUTE", x), b.m("ABSOLUTE", y)
    ax = b.sub(absx, b.add(L["kx"], W.LANE))
    ay = b.sub(absy, b.add(L["ky"], W.LANE))
    out = b.vec("LENGTH", b.combine(b.m("MAXIMUM", ax, 0.0), b.m("MAXIMUM", ay, 0.0)))
    d_ring = b.add(out, b.m("MINIMUM", b.m("MAXIMUM", ax, ay), 0.0))
    ring = lane(d_ring, A["ring"])
    lanes = lane(ay, A["lanes"])
    dy = b.m("ABSOLUTE", b.sub(y, L["door_y"]))
    door = b.mul(b.step(dy, b.mul(L["door_w"], 0.25), b.mul(L["door_w"], 0.6), A["door"], 0.0),
                 b.step(b.mul(x, -1.0), L["kx"], b.add(L["kx"], W.LANE)))
    to_door = b.vec("LENGTH", b.combine(b.add(x, L["hx"]), b.sub(y, L["door_y"])))
    mouth = b.step(to_door, b.mul(L["door_w"], 0.3), b.mul(L["door_w"], 1.2), A["mouth"], 0.0)
    box = b.m("MAXIMUM", b.sub(absx, L["kx"]), b.sub(absy, L["ky"]))
    work = b.step(box, -1.2, 0.2, A["work"], 0.0)
    wall = b.m("MINIMUM", b.sub(L["hx"], absx), b.sub(L["hy"], absy))
    D = b.mx(0.12, b.step(b.sub(L["hy"], absy), 2.0, 5.0, 0.85, 0.0), b.step(box, -0.5, 1.0, 0.6, 0.0))
    return {"T": b.mx(ring, lanes, door, mouth, work), "lanes": b.mx(lanes, ring, door), "D": D, "wall": wall,
            "across": ay, "side": b.m("SIGN", y)}


def fields(t, wear: float = 1.0, traffic: float = 0.0, seed: float = 0.0, layout=None, pitch: float = W.PITCH,
           vec=None, wear_map=None) -> dict:
    """The numbers every part of the look reads (sockets): the floor's coordinates, three sizes of noise, the traffic
    and ``wf`` – how worn the floor is at this point (``WORN``: the coating is gone above about 0.7)."""
    b = _B(t)
    if vec is None:
        vec = t.node("ShaderNodeTexCoord").outputs["Object"]
    if traffic:
        rot = t.node("ShaderNodeVectorRotate", _rotation_type="Z_AXIS", Angle=-float(traffic))
        t.link(vec, rot.inputs["Vector"])
        vec = rot.outputs["Vector"]
    L = _layout(layout)
    pn = b.vec("ADD", vec, L["start"] if L is not None and "start" in L else seed_start(seed))
    x, y, _ = b.xyz(vec)
    # Every noise here is paid for at each ray that shows the floor: 12 octaves in all (the first version had 45 and
    # three more cell patterns, and rendered 1.4–1.5 x as long as a clean floor; task 0637's report has the numbers)
    n_big = b.noise(pn, 0.22, 1.0, 0.5)                        # 4–5 m: where a lane is used more
    n_mid = b.noise(pn, 1.3, 2.0, 0.6)                         # under a metre: mottling, uneven edges
    n_side = b.noise(b.vec("ADD", pn, (37.0, 11.0, 0.0)), 1.7, 0.0)    # with n_mid: bends the stains
    n_fine = b.noise(pn, 9.0, 2.0, 0.7)                        # centimetres: ragged edges, chips
    n_fade = b.noise(b.vec("ADD", pn, (91.0, 47.0, 0.0)), 0.3, 0.0)    # 3 m: where cracks start and stop
    n_long = b.noise(b.vec("ADD", pn, (23.0, 61.0, 0.0)), 0.1, 0.0)    # 10 m: where a tyre track is there
    warp = b.combine(n_mid, n_side)
    warp_fine = b.combine(n_fine, b.sub(1.0, n_fine))
    if wear_map is None:
        tr = traffic_nodes(b, x, y, layout, pitch)
    else:                                                       # task 0621e: a workshop's own doors and rooms
        tr = map_traffic(b, map_nodes(t, vec) if isinstance(wear_map, str) else wear_map, x, y)
    T = tr["T"]
    Tn = b.add(b.mul(T, b.m("MULTIPLY_ADD", n_big, 1.1, 0.45)), b.step(n_big, 0.62, 0.8, 0.0, 0.5))
    # wf: 0.26 on a floor nobody walks on, about 0.6 in a lane, 0.75 in the door; the noises move it +- 0.1
    wf = b.add(b.mul(Tn, 0.5 * wear), b.m("MULTIPLY_ADD", n_mid, 0.30, b.mul(n_fine, 0.22)))
    return {"b": b, "vec": vec, "pn": pn, "x": x, "y": y, "n_big": n_big, "n_mid": n_mid, "n_fine": n_fine,
            "n_fade": n_fade, "n_long": n_long, "n_side": n_side, "warp": warp, "warp_fine": warp_fine, "T": T, "Tn": Tn, "wf": wf,
            "lanes": tr["lanes"], "D": tr["D"], "wall": tr["wall"], "across": tr["across"], "side": tr["side"],
            **{k: tr[k] for k in ("dust", "along") if k in tr}}


# ---------------------------------------------------------------------------
# the look
# ---------------------------------------------------------------------------

def _scaled(c, k):
    return tuple(min(1.0, v * k) for v in c)


def _principled(t, b: _B, color, rough, normal=None, coat=None, coat_rough=0.08):
    p = t.node("ShaderNodeBsdfPrincipled")
    b.put(p.inputs["Base Color"], color)
    b.put(p.inputs["Roughness"], rough)
    if normal is not None:
        t.link(normal, p.inputs["Normal"])
    if coat is not None:
        b.put(p.inputs["Coat Weight"], coat)
        b.put(p.inputs["Coat Roughness"], coat_rough)
    return p.outputs["BSDF"]


def _seen(t, b: _B):
    """1 for the rays that show the floor (camera, a mirror image, through glass), 0 for the rays that only carry
    light on."""
    lp = t.node("ShaderNodeLightPath")
    return b.mx(lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"], lp.outputs["Is Transmission Ray"])


def _only_seen(t, b: _B, full, plain):
    mix = t.node("ShaderNodeMixShader")
    t.link(_seen(t, b), mix.inputs["Fac"])
    t.link(plain, mix.inputs[1])
    t.link(full, mix.inputs[2])
    return mix.outputs[0]


def _marks(f) -> object:
    """Tyre marks, 0 … about 0.9, the way forklifts leave them (the owner's round 3, 11 Dec 2026): one track – two
    tyre lines a track width apart – along each long lane, drifting a little from side to side, and now and then a
    wide turn off it towards the racks; faint, and fading in and out along the way. Plain maths on noises the floor
    has anyway. (Before: a stretched noise gave rows of short dashes that looked stamped, and rings round the points
    of a cell pattern crossed like loops.)"""
    b = f["b"]
    half = W.TRACK / 2

    def tyre(d):                                                   # d: metres from the middle of the track
        return b.step(b.m("ABSOLUTE", b.sub(d, half)), 0.06, 0.13, 1.0, 0.0)

    # the track's middle drifts by a few decimetres over tens of metres – a function of the way along only, so the
    # two tyre lines stay parallel
    drift = b.m("MULTIPLY_ADD", b.m("SINE", b.m("MULTIPLY_ADD", f["x"], 0.21, b.mul(f["side"], 1.7))), 0.28,
                b.mul(b.m("SINE", b.m("MULTIPLY_ADD", f["x"], 0.53, 1.3)), 0.12))
    u = b.sub(f["across"], drift)
    straight = tyre(b.m("ABSOLUTE", u))
    # turns: one place every TURN_EVERY metres along the lane, each with its own spot, direction and yes / no
    q = b.m("MULTIPLY_ADD", f["x"], 1.0 / TURN_EVERY, b.mul(f["side"], 0.37))
    cell = b.m("MULTIPLY_ADD", f["side"], 7.31, b.m("FLOOR", q))
    h = b.m("FRACT", b.mul(b.m("SINE", b.mul(cell, 12.9898)), 43758.5453))
    spot = b.m("MULTIPLY_ADD", b.m("FRACT", b.mul(h, 8.0)), 0.4 * TURN_EVERY, -0.2 * TURN_EVERY)
    m = b.mul(b.sub(b.m("MULTIPLY_ADD", b.m("FRACT", q), TURN_EVERY, -0.5 * TURN_EVERY), spot),
              b.m("SIGN", b.sub(h, 0.5)))
    r = b.vec("LENGTH", b.combine(m, b.sub(u, TURN_RADIUS)))
    there = b.mul(b.mul(b.m("LESS_THAN", m, 0.0), b.step(u, TURN_RADIUS - 1.8, TURN_RADIUS, 1.0, 0.0)),
                  b.m("GREATER_THAN", b.m("FRACT", b.mul(h, 64.0)), 0.3))
    turn = b.mul(tyre(b.m("ABSOLUTE", b.sub(r, TURN_RADIUS))), there)
    # a track is there for tens of metres, then not (n_long), and darker and lighter along the way (n_big)
    lines = b.m("MAXIMUM", b.mul(straight, b.step(f["n_long"], 0.42, 0.56)), turn)
    dark = b.step(f["n_big"], 0.3, 0.7, 0.3, 0.9)
    return b.mul(b.mul(lines, dark), b.m("MULTIPLY_ADD", f["n_fine"], 0.5, 0.5))


def _stains(f, more: float = 1.0) -> tuple:
    """(how much a stain covers, 1 where it is still wet). ``more`` (task 0820b): so many times as many stains."""
    b = f["b"]
    pn = f["pn"]
    warped = b.vec("ADD", pn, b.vec("SCALE", b.vec("SUBTRACT", f["warp"], (0.5, 0.5, 0.5)), scale=0.6))
    warped = b.vec("ADD", warped, b.vec("SCALE", b.vec("SUBTRACT", f["warp_fine"], (0.5, 0.5, 0.5)), scale=0.07))
    d, (r, g, bl) = b.cells(warped, 0.55)
    has = b.m("LESS_THAN", r, b.mul(f["D"], 0.5) if more == 1.0 else b.m("MINIMUM", b.mul(f["D"], 0.5 * more), 0.75))
    rad = b.m("MULTIPLY_ADD", b.mul(g, g), 0.32 if more == 1.0 else 0.62, 0.06 if more == 1.0 else 0.12)
    q = b.m("DIVIDE", d, rad)
    blob = b.mul(b.step(q, 0.2, 1.0, 1.0, 0.0), has)             # darkest in its middle, soft to its edge
    cover = b.mul(blob, b.m("MULTIPLY_ADD", bl, 0.5, 0.25 if more == 1.0 else 0.42))
    wet = b.mul(b.step(q, 0.2, 0.7, 1.0, 0.0), b.mul(has, b.m("GREATER_THAN", bl, 0.7)))
    return cover, wet


def _patches(f, more: float = 1.0) -> tuple:
    """Repaired rectangles: (1 inside one, 1 on its edge, a random number of the patch). ``more`` (task 0820b): so many
    times as many."""
    b = f["b"]
    g = b.vec("MULTIPLY", f["pn"], (1.0 / 4.5, 1.0 / 3.2, 1.0))
    cell = b.vec("FLOOR", g)
    wn = f["b"].t.node("ShaderNodeTexWhiteNoise", _noise_dimensions="2D")
    b.t.link(cell, wn.inputs["Vector"])
    r, ga, bb = b.xyz(wn.outputs["Color"])
    fx, fy, _ = b.xyz(b.vec("ABSOLUTE", b.vec("SUBTRACT", b.vec("FRACTION", g), (0.5, 0.5, 0.0))))
    hx_, hy_ = b.m("MULTIPLY_ADD", ga, 0.26, 0.16), b.m("MULTIPLY_ADD", bb, 0.26, 0.16)
    is_patch = b.m("GREATER_THAN", r, 0.9 if more == 1.0 else 1.0 - 0.1 * more)
    inside = b.mul(b.mul(b.m("LESS_THAN", fx, hx_), b.m("LESS_THAN", fy, hy_)), is_patch)
    inner = b.mul(b.m("LESS_THAN", fx, b.sub(hx_, 0.012 / 4.5)), b.m("LESS_THAN", fy, b.sub(hy_, 0.012 / 3.2)))
    edge = b.mul(inside, b.sub(1.0, inner))
    return inside, edge, bb


def _joints(f, chipped: float = 1.0, width: float = 0.004) -> tuple:
    """(the slab's saw-cut joints every 6 m – ``chipped``: 1 = edges broken out, 0 = a clean filled joint –,
    hairline cracks) as 0 / 1, and the distance to the nearest joint in metres."""
    b = f["b"]
    half = W.JOINT / 2
    jd = b.m("MINIMUM", b.m("PINGPONG", b.add(f["x"], 1.7), half), b.m("PINGPONG", b.add(f["y"], 3.0), half))
    joint = b.m("LESS_THAN", jd, b.step(f["n_fine"], 0.55, 0.8, width, width + 0.013 * chipped))
    # cracks: lines a few metres apart that run mostly straight (turned a little from the joints), change direction
    # by a few degrees every metre or so (two triangle waves of different lengths: four slopes), and send off a
    # branch at a shallow angle now and then; shown where n_fade lets them. Plain maths, no pattern node: a level line
    # of a noise closed into wavy rings (the owner's "scribbled", 11 Dec 2026), and the edges of long cells looked
    # right but cost 4 % of a render.
    ca, sa = math.cos(CRACK_TURN), math.sin(CRACK_TURN)
    along = b.m("MULTIPLY_ADD", f["x"], ca, b.mul(f["y"], sa))
    strip = b.m("MULTIPLY_ADD", f["x"], -sa / CRACK_APART, b.mul(f["y"], ca / CRACK_APART))
    along = b.m("MULTIPLY_ADD", b.m("FLOOR", strip), 3.7, along)           # every line its own kinks
    bend = b.m("MULTIPLY_ADD", b.m("PINGPONG", along, 2.6), 0.07, b.mul(b.m("PINGPONG", along, 0.83), 0.05))
    side = b.sub(b.m("MULTIPLY_ADD", b.m("FRACT", strip), CRACK_APART, -0.5 * CRACK_APART + 0.11), bend)
    width = b.step(f["n_fine"], 0.45, 0.8, 0.002, 0.008)        # half the width: 4 mm, broken out to 16
    main = b.m("LESS_THAN", b.m("ABSOLUTE", side), width)
    away = b.m("MULTIPLY_ADD", b.m("FRACT", b.mul(along, 1.0 / CRACK_BRANCH)), -0.42 * CRACK_BRANCH, side)
    branch = b.mul(b.m("LESS_THAN", b.m("ABSOLUTE", away), width), b.m("LESS_THAN", side, 1.3))
    crack = b.mul(b.m("MAXIMUM", main, branch), b.step(f["n_fade"], 0.54, 0.60))
    return joint, crack, jd


def used_floor(t, base, coating: bool = True, wear: float = 1.0, traffic: float = 0.0, seed: float = 0.0,
               layout=None, pitch: float = W.PITCH, vec=None, fast: bool = True, wear_map=None, dirt: float = 1.0,
               stains: float = 1.0, patches: float = 1.0, clouds: float = 1.0):
    """The nodes of a used workshop floor; returns its shader socket.

    ``base``: the coating's colour, or the concrete's (linear r, g, b). ``coating``: True = epoxy / floor paint over
    concrete, False = bare concrete. ``wear``: 0 = like new … 1 = a busy workshop … 1.5 = worn out.
    ``traffic``: the direction the lanes run, radians from the object's x (with a ``layout`` the hall's long side is
    x). ``seed``: another number = other stains, marks and patches. ``layout``: the hall – a ``core/floor_wear.Hall``
    or a dict of numbers / sockets (``hall_layout(t)`` reads them from the object, its seed too) – or None. ``pitch``: without a
    hall, a lane every so many metres. ``vec``: the floor's coordinates in metres (default: the object's own).
    ``fast``: the whole look only for the rays that show the floor (see the top of this file).
    Task 0621e: ``wear_map`` = where a maker workshop's traffic, dust and stains are instead of ``layout`` – the name of
    its picture (``map_nodes``) or a dict of sockets / numbers (``traffic dust spill across``, as ``map_nodes``);
    ``dirt`` scales the tyre marks, stains and cracks (a new floor has few: 0.2 … 1). Without them: the halls' nodes.
    Task 0820b: ``stains`` / ``patches`` = so many times as many of them, and
    plainer to see; ``clouds`` = how much darker a bare floor's cloudy patches are (1 = as before, the same nodes)."""
    f = fields(t, wear, traffic, seed, layout, pitch, vec, wear_map)
    b = f["b"]
    n_mid, n_fine, Tn = f["n_mid"], f["n_fine"], f["Tn"]
    patch, patch_edge, patch_rnd = _patches(f, patches)
    joint, crack, _ = _joints(f, 0.25 if coating else 1.0, **({"width": MAP_JOINT} if "along" in f else {}))
    marks = _marks(f) if "along" not in f else _map_marks(f)
    stain, wet = _stains(f, stains)
    if dirt != 1.0:                                             # task 0621e: a new floor
        marks, stain, wet, crack = (b.mul(v, dirt) for v in (marks, stain, wet, crack))
    grit = b.noise(f["pn"], 240.0, 0.0)
    scratch = b.step(b.m("MULTIPLY_ADD", grit, 0.5, b.mul(n_fine, 0.5)), 0.6, 0.7)      # fine scuffing
    dust = 0.0
    if f["wall"] is not None:
        dust = b.mul(b.step(b.m("MULTIPLY_ADD", n_mid, 0.5, f["wall"]), 0.3, 1.2, 1.0, 0.0), b.sub(1.0, f["T"]))
    elif f.get("dust") is not None:                              # task 0621e: the wear map's dust, broken up
        dust = b.step(b.m("MULTIPLY_ADD", n_mid, 0.5, f["dust"]), 0.45, 1.0)
    if coating:
        wfp = b.m("MULTIPLY_ADD", patch, -0.4, f["wf"])             # a repainted patch is fresh
        gone = b.step(wfp, WORN, WORN + 0.04)                       # worn through to the concrete
        scuff = b.step(wfp, 0.40, 0.62)                             # dull, scratched, dirt walked in
        rim = b.mul(b.step(wfp, WORN - 0.04, WORN), b.sub(1.0, gone))   # the coating's pale edge where it lifts
        col = b.mix(b.step(n_mid, 0.3, 0.7), _scaled(base, 0.96), _scaled(base, 1.02))
        col = b.mix(b.mul(patch, 0.8), col, b.mix(patch_rnd, _scaled(base, 0.93), _scaled(base, 1.07)))
        dull = tuple(0.70 * c + 0.01 for c in base)
        col = b.mix(b.mul(scuff, 0.6), col, dull)
        col = b.mix(b.mul(rim, 0.5), col, tuple(0.7 * c + 0.3 * 0.6 for c in base))
        # dirt in the coating's own texture: hardly there on a floor nobody walks on, clear in the lanes
        col = b.mix(b.mul(b.step(grit, 0.5, 0.8), b.m("MULTIPLY_ADD", scuff, 0.22, 0.06)), col, _scaled(base, 0.5))
        under = b.mix(b.m("SUBTRACT", b.m("MULTIPLY_ADD", grit, 0.4, b.mul(n_mid, 0.6)),
                          b.step(Tn, 0.6, 1.1, 0.0, 0.3), clamp=True),
                      *(tuple(0.78 * u + 0.22 * c for u, c in zip(under_c, base)) for under_c in CONCRETE_UNDER))
        # (a fifth of the coating's colour stays in the concrete's pores: plain grey reads pink beside green paint)
        col = b.mix(gone, col, under)
        rough = b.lerp(b.mul(scuff, 0.9), b.step(n_mid, 0.3, 0.7, 0.12, 0.30, smooth=False), 0.55)
        rough = b.lerp(gone, rough, b.m("MULTIPLY_ADD", n_fine, 0.15, 0.70))
        rough = b.add(rough, b.mul(b.mul(scratch, 0.10), b.mul(scuff, b.sub(1.0, gone))))
        coat = b.mul(b.mul(b.sub(1.0, scuff), b.sub(1.0, gone)), 0.3)
        height = b.mul(grit, 0.0004)
        joint_dark, mark_k = 0.45, 0.45
        plain = tuple(0.8 * c + 0.2 * 0.4 for c in base)
    else:
        cloud = b.m("MULTIPLY_ADD", f["n_big"], 0.55, b.mul(n_mid, 0.45))
        col = b.mix(b.step(cloud, 0.35, 0.65, smooth=False), _scaled(base, 0.80 if clouds == 1.0 else max(1.0 - 0.2 * clouds, 0.3)),
                    _scaled(base, 1.03))
        polish = b.step(b.m("MULTIPLY_ADD", patch, -0.3, b.add(b.mul(Tn, wear), b.m("MULTIPLY_ADD", n_mid, 0.25, -0.125))),
                        0.30, 0.85)                                 # the lanes: darker, burnished by the tyres
        col = b.mix(b.mul(polish, 0.6), col, tuple(0.72 * c for c in base))
        speck = b.step(grit, 0.62, 0.72)                            # the aggregate shows where the skin is worn
        col = b.mix(b.mul(speck, b.m("MULTIPLY_ADD", polish, 0.4, 0.12)), col, _scaled(base, 0.45))
        fresh = (1.02, 1.16) if patches == 1.0 else (0.62, 1.38)     # task 0820b: other cement, other years
        col = b.mix(b.mul(patch, 0.75), col, b.mix(patch_rnd, _scaled(base, fresh[0]), _scaled(base, fresh[1])))
        col = b.mix(patch_edge, col, (0.10, 0.10, 0.10))
        rough = b.lerp(b.mul(polish, 0.85), b.m("MULTIPLY_ADD", n_fine, -0.12, 0.86), 0.36)
        rough = b.add(rough, b.mul(scratch, 0.08))
        coat = None
        height = b.mul(grit, 0.0008)
        joint_dark, mark_k = 0.9, 0.6
        plain = tuple(0.82 * c for c in base)
    col = b.mix(b.mul(joint, joint_dark), col, (0.06, 0.06, 0.06))
    col = b.mix(b.mul(crack, 0.75), col, (0.07, 0.07, 0.07))
    col = b.mix(b.mul(marks, mark_k), col, RUBBER)
    col = b.mix(stain, col, OIL)
    if "along" in f:                                            # task 0621e: dirt walked in at a workshop's doors
        # grime in the lanes and big cloudy patches: at eye height a used workshop floor is never one colour
        cloud = b.step(b.m("MULTIPLY_ADD", f["n_big"], 0.7, b.mul(n_mid, 0.3)), 0.25, 0.75, 0.0, 0.6)
        col = b.mix(b.mul(cloud, dirt), col, GRIME)
        lanes = b.mul(b.step(b.m("MULTIPLY_ADD", n_mid, 0.4, b.mul(f["T"], 0.8)), 0.25, 0.75, 0.0, 0.65), dirt)
        col = b.mix(lanes, col, GRIME)
        door = b.mul(b.step(f["T"], 0.78, 1.0), b.step(b.m("MULTIPLY_ADD", n_mid, 0.6, b.mul(f["n_fine"], 0.4)),
                                                       0.25, 0.7, 0.35, 0.85))
        col = b.mix(b.mul(door, dirt), col, PATINA)
    rough = b.lerp(b.mul(marks, 0.6), rough, 0.6)
    rough = b.lerp(b.mul(wet, 0.9), rough, 0.05)
    if _is_sock(dust):
        col = b.mix(b.mul(dust, 0.5), col, DUST)
        rough = b.lerp(b.mul(dust, 0.8), rough, 0.9)
        if coat is not None:
            coat = b.mul(coat, b.sub(1.0, dust))
    if "along" in f:                                            # task 0621e: no clear-coat lobe on a workshop's
        coat = None                                             # floor – 1.4–1.6 x plain with it, the epoxy's gloss
                                                                # is its own low roughness
    # (a Bump node works its height out three times: it gets the grit only – never the whole look, and since the
    # straight cracks (11 Dec 2026) not the joints' groove either: that pays for the cracks; the joint stays drawn)
    bump = t.node("ShaderNodeBump", Strength=1.0, Distance=1.0, Height=height)
    full = _principled(t, b, col, rough, bump.outputs["Normal"], coat)
    if not fast:
        return full
    return _only_seen(t, b, full, _principled(t, b, plain, 0.5))


def worn_line(t, colour, wear: float = 1.0, traffic: float = 0.0, seed: float = 0.0, layout=None,
              pitch: float = W.PITCH, vec=None, fast: bool = True, wear_map=None):
    """A painted floor line on a used floor: scuffed and dirty where the traffic crosses it, worn away (the floor under
    it shows) where the floor's own coating is nearly gone, small chips everywhere. Same arguments as ``used_floor``
    – give it the floor's, so both wear at the same spots (``wear_map`` too, task 0621e)."""
    f = fields(t, wear, traffic, seed, layout, pitch, vec, wear_map)
    b = f["b"]
    gone = b.m("MAXIMUM", b.step(b.add(f["wf"], 0.06), WORN - 0.02, WORN + 0.04),
               b.step(f["n_fine"], 0.68, 0.76, 0.0, 0.8))
    dirt = b.m("ADD", b.step(f["Tn"], 0.2, 0.8, 0.0, 0.6), b.mul(f["n_mid"], 0.25), clamp=True)
    col = b.mix(dirt, colour, tuple(0.5 * c + 0.02 for c in colour))
    full = _principled(t, b, col, b.step(f["Tn"], 0.2, 0.8, 0.45, 0.7))
    clear = t.node("ShaderNodeBsdfTransparent").outputs[0]
    mix = t.node("ShaderNodeMixShader")
    b.put(mix.inputs["Fac"], gone)
    t.link(full, mix.inputs[1])
    t.link(clear, mix.inputs[2])
    if not fast:
        return mix.outputs[0]
    return _only_seen(t, b, mix.outputs[0], _principled(t, b, colour, 0.5))


def make(t, key: str):
    """The shader of one of the hall ids (``KEYS``): the floor reads its hall from the object (``set_hall``)."""
    layout = hall_layout(t)
    if key in LINE_LOOKS:
        parsed = ral.parse_colour(LINE_LOOKS[key])
        colour = tuple(ral.srgb_to_linear(c) for c in parsed[1])
        return worn_line(t, colour, layout=layout)
    look = HALL_LOOKS[key]
    return used_floor(t, look["base"], coating=look["coating"], layout=layout)


# ---------------------------------------------------------------------------
# task 0621e: the wear map of a maker workshop (``core/floor_wear.wear_map``) as a picture the floor reads
# ---------------------------------------------------------------------------

WEAR_IMAGE = "FR_ws floor wear"
MAP_JOINT = 0.0055                  # half a workshop floor's saw-cut joint (m): a little wider than the halls' 4 mm
PATINA = (0.085, 0.078, 0.068)      # the dirt trucks and boots bring in at a door (linear)
GRIME = (0.12, 0.112, 0.10)          # a workshop floor's grime in the lanes and in cloudy patches (linear)
#: on a workshop floor object: (x0, y0, 0) of the map's corner and (its width, its height, 0) in metres
ATTR_MAP_A, ATTR_MAP_B = "fr_wm_a", "fr_wm_b"


MAP_PX = 1024                       # task 0725: the map's ONE picture, always this many pixels a side (256 m at 0.25 m)
WRITES = [0]                        # task 0725: how often a map was written into the picture (tests)
MADE = [0]                          # … how often a picture was made or given another size (each a relations rebuild)


def map_image(name: str = WEAR_IMAGE, size: tuple | None = None):
    """The wear map's picture: numbers, not colours. Task 0725 (0669 G6): ONE picture of ``MAP_PX`` x ``MAP_PX``
    pixels, made once and then written in place – a new picture (or a ``user_remap``) made Blender rebuild its
    relations at every corner move (6.4 s at 100,000 parts). A project saved before 0725 keeps its smaller picture
    until the first change of the workshop; ``size`` then gives it the fixed size in place (``Image.scale``: the same
    datablock, the materials keep reading it)."""
    img = bpy.data.images.get(name)
    if img is not None and img.library is None:
        if size is not None and tuple(img.size) != tuple(size):
            img.scale(int(size[0]), int(size[1]))
            MADE[0] += 1
        return img
    w, h = size or (MAP_PX, MAP_PX)
    new = bpy.data.images.new(name, int(w), int(h), alpha=True)
    new.colorspace_settings.name = "Non-Color"
    new.alpha_mode = "CHANNEL_PACKED"
    MADE[0] += 1
    if name == WEAR_IMAGE:
        from . import maker_cleanup
        maker_cleanup.made(new, "workshop")
    return new


def map_cell(x0: float, y0: float, x1: float, y1: float, cell: float) -> float:
    """The cell a map of this extent needs to fit the fixed picture: ``cell`` (0.25 m: a workshop up to 256 m) or
    coarser for a bigger one."""
    import math
    need = max(x1 - x0, y1 - y0) / MAP_PX
    return cell if need <= cell else math.ceil(need * 1000.0) / 1000.0


def set_map(wm, obs=(), name: str = WEAR_IMAGE):
    """Write a wear map (``core/floor_wear.WearMap``) into its picture – the corner at pixel (0, 0), the rest of the
    fixed picture its edge repeated (what the old picture's EXTEND showed there) – and give each floor object of
    ``obs`` where the picture lies (``map_nodes`` reads that: its corner and the metres the WHOLE picture covers).
    The picture is packed when the project is saved (``pack_maps``), not here. Returns the picture."""
    import numpy as np
    h, w = wm.px.shape[:2]
    if w > MAP_PX or h > MAP_PX:                      # (``map_cell`` keeps a map inside; a caller that did not ask)
        raise ValueError(f"a wear map of {w} x {h} cells does not fit the {MAP_PX} px picture")
    img = map_image(name, (MAP_PX, MAP_PX))
    px = np.pad(np.asarray(wm.px, np.float32), ((0, MAP_PX - h), (0, MAP_PX - w), (0, 0)), mode="edge")
    img.pixels.foreach_set(px.ravel())
    img.update()
    if name == WEAR_IMAGE:
        from . import maker_cleanup
        maker_cleanup.rewritten(img, "workshop")
    WRITES[0] += 1
    a, b = (float(wm.x0), float(wm.y0), 0.0), (MAP_PX * float(wm.cell), MAP_PX * float(wm.cell), 0.0)
    for ob in obs:
        if tuple(ob.get(ATTR_MAP_A, ())) != a or tuple(ob.get(ATTR_MAP_B, ())) != b:
            ob[ATTR_MAP_A], ob[ATTR_MAP_B] = a, b
    return img


def pack_maps(name: str = WEAR_IMAGE) -> bool:
    """Pack the wear map's picture into the project (a save handler calls this: the project and a copy for a client
    render on any PC). True when it was packed now."""
    img = bpy.data.images.get(name)
    if img is None or img.library is not None or not img.has_data:
        return False
    if img.packed_file is not None and not img.is_dirty:
        return False
    img.pack()
    return True


def map_nodes(t, vec, name: str = WEAR_IMAGE) -> dict:
    """The wear map at the floor's point ``vec`` (metres): {"traffic", "dust", "spill", "across"} as sockets (across:
    0.5 = in the middle of a truck lane; ``core/floor_wear.ACROSS``)."""
    b = _B(t)
    a = t.node("ShaderNodeAttribute", _attribute_type="OBJECT", _attribute_name=ATTR_MAP_A).outputs["Vector"]
    s = t.node("ShaderNodeAttribute", _attribute_type="OBJECT", _attribute_name=ATTR_MAP_B).outputs["Vector"]
    x, y, _ = b.xyz(b.vec("DIVIDE", b.vec("SUBTRACT", vec, a), s))
    tex = t.node("ShaderNodeTexImage", _interpolation="Linear", _extension="EXTEND")
    tex.image = map_image(name)
    t.link(b.combine(x, y, 0.0), tex.inputs["Vector"])
    r, g, bl = b.xyz(tex.outputs["Color"])
    return {"traffic": r, "dust": g, "spill": bl, "across": tex.outputs["Alpha"]}


def map_traffic(b: _B, m: dict, x, y) -> dict:
    """``traffic_nodes``' answer from a wear map (``map_nodes``): the lanes are the workshop's own."""
    T = m["traffic"]
    across = b.mul(b.sub(m["across"], 0.5), 2.0 * W.ACROSS)
    along = b.add(x, y)                       # the lanes run along x or y: either way this grows along them
    return {"T": T, "lanes": T, "D": b.mx(0.12, b.mul(m["spill"], 0.9)), "wall": None, "dust": m["dust"],
            "across": across, "side": 0.0, "along": along}


def _map_marks(f) -> object:
    """Tyre marks along a workshop's truck lanes (the wear map's ``across``): the halls' track – two tyre lines a
    track width apart, drifting a little, there for tens of metres and then not – without the turns."""
    b = f["b"]
    half = W.TRACK / 2

    def tyre(d):
        return b.step(b.m("ABSOLUTE", b.sub(d, half)), 0.06, 0.13, 1.0, 0.0)

    drift = b.m("MULTIPLY_ADD", b.m("SINE", b.m("MULTIPLY_ADD", f["along"], 0.21, b.mul(f["side"], 1.7))), 0.22,
                b.mul(b.m("SINE", b.m("MULTIPLY_ADD", f["along"], 0.53, 1.3)), 0.10))
    u = b.m("ABSOLUTE", b.sub(f["across"], drift))
    lines = b.mul(tyre(u), b.step(f["n_long"], 0.38, 0.52))
    lines = b.mul(lines, b.step(f["T"], 0.25, 0.55))
    dark = b.step(f["n_big"], 0.3, 0.7, 0.35, 0.95)
    return b.mul(b.mul(lines, dark), b.m("MULTIPLY_ADD", f["n_fine"], 0.5, 0.5))
