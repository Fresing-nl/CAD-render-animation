"""How used a crane of 8 Lifting looks (task 0807d): New, Slightly worn, Worn out – ``core/crane_wear.py`` says which part
wears how; here the materials.

A worn part keeps its group's look (material, colour, finish, Adjust) in a material of its own, "<the group's material> ·
worn|<role>", that the crane's parts of that role share: the same look made again with the node group
"FR crane wear" (worn edges, rust streaks, road dirt from below, dust on top, faded paint, rust in patches, slide marks along the boom, scratches,
grease). The groups themselves are not touched: other parts of the project in the same group stay as they are.

The part remembers its key (``PROP``); ``materials.assign`` – the one place that gives a part its group's look – asks
``worn`` for it, so Sort parts, a new colour, a copy and a model update keep the condition. What the shader reads from the
part (``PROP_UP``, ``PROP_ALONG``, ``PROP_Z``: the crane's up, the part's long way, its height over the ground, all as the
crane was drawn) lies in object properties: dirt stays on a part however the crane moves, and nothing runs per frame.
"""

from __future__ import annotations

import bpy
import numpy as np

from ..core import crane_wear as W

PROP = "fr_crane_wear"          # on a part (and on its worn material): core.crane_wear.key
PROP_SRC = "fr_crane_wear_of"   # on a worn material: the name of the group's material
PROP_ON = "fr_cw_on"            # 1 on a crane's parts (0 on a flat web tile: the shader takes an average there)
PROP_UP = "fr_cw_up"
PROP_ALONG = "fr_cw_along"
PROP_LOW = "fr_cw_low"          # m, the height of the part's lowest spot: rust starts at a panel's lower edge
PROP_Z = "fr_cw_z"              # m, the height of the part's own origin over the crane's ground
GROUP = "FR crane wear"
VERSION = 1
PROP_VERSION = "fr_crane_wear_version"
LOOK_KEYS = ("fr_material", "fr_color", "fr_wear", "fr_rust", "fr_finish_set", "fr_adjust", "fr_look_version",
             "fr_look_src")
WRAPS = ("fr_weather_wrap", "fr_section_wrap", "fr_fade_wrap")
#: the node group's amounts: key -> socket name
SOCKETS = {"edge": "Worn edges", "streak": "Rust streaks", "fade": "Faded paint", "road": "Road dirt", "dust": "Dust", "patch": "Rust patches", "slide": "Slide marks",
           "scrape": "Scratches", "grease": "Grease"}
MUD = (0.145, 0.115, 0.085, 1.0)
DUST = (0.30, 0.27, 0.23, 1.0)
GREASE = (0.022, 0.018, 0.014, 1.0)
BARE = (0.40, 0.40, 0.41, 1.0)
CHALK = (0.62, 0.61, 0.58, 1.0)


# ---------------------------------------------------------------------------------------------------------------------
# the node group

def node_group():
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.bl_idname == "ShaderNodeTree" and int(ng.get(PROP_VERSION, 0)) >= VERSION:
        return ng
    if ng is None or ng.bl_idname != "ShaderNodeTree":
        ng = bpy.data.node_groups.new(GROUP, "ShaderNodeTree")
    _build(ng)
    return ng


def _build(ng) -> None:
    from . import rust as rs
    from .materials import _Nodes, _bump
    ng.nodes.clear()
    ng.interface.clear()
    for name, kind, d in (("Colour", "NodeSocketColor", (0.8, 0.8, 0.8, 1.0)), ("Metallic", "NodeSocketFloat", 0.0),
                          ("Roughness", "NodeSocketFloat", 0.4), ("Normal", "NodeSocketVector", (0.0, 0.0, 1.0)),
                          ("Painted", "NodeSocketFloat", 1.0), ("Along the rope", "NodeSocketFloat", 0.0),
                          ("Edge", "NodeSocketFloat", 0.0)):
        ng.interface.new_socket(name, in_out="INPUT", socket_type=kind).default_value = d
    for name in SOCKETS.values():
        s = ng.interface.new_socket(name, in_out="INPUT", socket_type="NodeSocketFloat")
        s.min_value, s.max_value, s.default_value = 0.0, 1.0, 0.0
    for name, kind in (("Colour", "NodeSocketColor"), ("Metallic", "NodeSocketFloat"), ("Roughness", "NodeSocketFloat"),
                       ("Normal", "NodeSocketVector")):
        ng.interface.new_socket(name, in_out="OUTPUT", socket_type=kind)
    b = _Nodes(ng)
    gi, go = b.node("NodeGroupInput", -2600, 0), b.node("NodeGroupOutput", 1800, 0)
    i = gi.outputs
    amt = {k: i[n] for k, n in SOCKETS.items()}
    col, met, rough, nrm = i["Colour"], i["Metallic"], i["Roughness"], i["Normal"]

    def attr(name, out="Vector"):
        b.attr(name)
        return b._attrs[name].outputs[out]

    def soft(v, lo, hi, x, y):
        return b.map(v, lo, hi, 0.0, 1.0, x=x, y=y)

    def times(*vs, x=0.0, y=0.0):
        out = vs[0]
        for k, v in enumerate(vs[1:]):
            out = b.math("MULTIPLY", out, v, x=x + 150 * k, y=y)
        return out

    def lay(mask, colour, metal, r, x, y):
        nonlocal col, met, rough
        col = b.mix("RGBA", mask, col, colour, x=x, y=y)
        met = b.mix("FLOAT", mask, met, metal, x=x, y=y - 200)
        rough = b.mix("FLOAT", mask, rough, r, x=x, y=y - 350)

    p = b.coord()
    on = attr(PROP_ON, "Fac")
    up, along = attr(PROP_UP), attr(PROP_ALONG)
    height = b.math("ADD", b.vmath("DOT_PRODUCT", p, up, x=-2300, y=400), attr(PROP_Z, "Fac"), x=-2150, y=400)
    big = b.noise(None, 2.2, 3.0, x=-2300, y=900)          # 0.5 m: where a crane is used more than elsewhere
    mid = b.noise(None, 14.0, 5.0, x=-2300, y=700)         # 7 cm: edges of patches
    fine = b.noise(None, 90.0, 4.0, x=-2300, y=500)
    # the face's direction against the crane's up, in the part's own coordinates (the crane may stand turned or luffed)
    face = b.vmath("DOT_PRODUCT", b.coord("Normal"), up, x=-2300, y=200)

    # faded paint: chalky, lighter, dull – more on what looks up
    sun = b.math("ADD", 0.55, b.math("MULTIPLY", soft(face, -0.2, 0.9, -2000, 200), 0.45, x=-1850, y=200), x=-1700, y=200)
    f = times(amt["fade"], i["Painted"], sun, b.map(big, 0.3, 0.7, 0.6, 1.0, x=-2000, y=900), x=-1700, y=1000)
    col = b.mix("RGBA", b.math("MULTIPLY", f, 0.42, x=-1300, y=1000), col, CHALK, x=-1150, y=1000)
    rough = b.mix("FLOAT", f, rough, 0.78, x=-1150, y=800)

    # slide marks along a boom section: bands of bare metal, thin ones and a few broad ones
    def streaks(axis, across, length, seed, x, y):
        """A noise drawn out along ``axis``: ``across`` / ``length`` features per metre."""
        v = b.vmath("DOT_PRODUCT", p, axis, x=x, y=y)
        q = b.vmath("ADD", b.vmath("SCALE", p, scale=across, x=x + 150, y=y + 120),
                    b.vmath("SCALE", axis, scale=b.math("MULTIPLY", v, length - across, x=x + 150, y=y - 60), x=x + 300,
                            y=y), x=x + 450, y=y)
        return b.noise(b.vmath("ADD", q, (seed, 1.7 * seed, 2.3 * seed), x=x + 600, y=y), 1.0, 3.0, x=x + 750, y=y)
    lines = b.math("MAXIMUM", soft(streaks(along, 130.0, 0.8, 3.0, -2300, -200), 0.56, 0.66, -1400, -200),
                   soft(streaks(along, 16.0, 0.35, 11.0, -2300, -500), 0.565, 0.62, -1400, -500), x=-1250, y=-300)
    s1 = b.math("MULTIPLY", times(lines, amt["slide"], x=-1100, y=-300),
                b.map(big, 0.35, 0.65, 0.55, 1.0, x=-1100, y=-500), x=-900, y=-300)
    # scratches every way: two crossing directions the part's length does not explain
    a2 = (0.62, 0.71, 0.33)
    a3 = (-0.80, 0.55, 0.24)
    scr = b.math("MAXIMUM", soft(streaks(a2, 160.0, 6.0, 5.0, -2300, -900), 0.66, 0.72, -1400, -900),
                 soft(streaks(a3, 110.0, 5.0, 8.0, -2300, -1200), 0.66, 0.72, -1400, -1200), x=-1250, y=-1000)
    chips = soft(b.math("ADD", mid, b.math("MULTIPLY", big, 0.5, x=-1700, y=-1500), x=-1550, y=-1500), 0.96, 0.99,
                 -1400, -1500)
    s2 = times(b.math("MAXIMUM", scr, chips, x=-1100, y=-1000), amt["scrape"], x=-950, y=-1000)
    # paint gone at the edges, in places (Edge: how far the rounded normal leans away from the face's)
    s3 = times(i["Edge"], soft(mid, 0.66, 0.40, -1100, -1650), b.math("MULTIPLY", amt["edge"], 1.3, x=-1100, y=-1750),
               x=-950, y=-1650)
    s2 = b.math("MAXIMUM", s2, s3, x=-800, y=-1100, clamp=True)
    bare = b.math("MAXIMUM", s1, s2, x=-700, y=-600, clamp=True)
    lay(bare, BARE, 0.9, 0.38, -500, 600)

    # rust in patches: grows out of the scratches and low places; nothing under Rust patches 0
    low = b.map(height, 0.2, 1.5, 0.16, 0.0, x=-1700, y=400)
    rim = b.map(b.math("SUBTRACT", height, attr(PROP_LOW, "Fac"), x=-1850, y=600), 0.0, 0.30, 0.17, 0.0, x=-1700, y=600)
    low = b.math("MULTIPLY", b.math("MAXIMUM", low, rim, x=-1550, y=500), on, x=-1400, y=600)
    t = b.math("ADD", b.math("ADD", b.math("MULTIPLY", big, 0.55, x=-1400, y=500), b.math("MULTIPLY", mid, 0.45, x=-1400, y=350),
                             x=-1250, y=450), low, x=-1100, y=450)
    t = b.math("ADD", t, b.math("MULTIPLY", s2, 0.10, x=-1100, y=300), x=-950, y=400)
    edge = b.math("SUBTRACT", 0.80, b.math("MULTIPLY", amt["patch"], 0.32, x=-1100, y=150), x=-950, y=150)
    d = b.math("SUBTRACT", t, edge, x=-800, y=300)
    rust = b.math("MULTIPLY", soft(d, 0.0, 0.035, -650, 300), soft(amt["patch"], 0.0, 0.02, -650, 100), x=-500, y=250)
    # rust that runs down upright faces: thin lines along the crane's up, in some places only
    upright = b.map(b.math("ABSOLUTE", face, x=-2000, y=1700), 0.5, 0.85, 1.0, 0.0, x=-1850, y=1700)
    run = times(soft(streaks(up, 55.0, 1.3, 23.0, -2300, 1900), 0.56, 0.68, -1400, 1900), upright,
                soft(b.math("ADD", big, low, x=-1400, y=1700), 0.46, 0.66, -1250, 1700),
                b.math("MULTIPLY", amt["streak"], 0.75, x=-1250, y=1600), on, x=-1000, y=1800)
    halo = b.math("MULTIPLY", soft(d, -0.09, 0.02, -650, 450), b.math("MULTIPLY", amt["patch"], 0.45, x=-650, y=550),
                  x=-500, y=450)                             # the stain round a patch
    halo = b.math("MAXIMUM", halo, run, x=-400, y=700)
    lay(halo, rs._lin((0.42, 0.24, 0.13)), 0.0, 0.8, -300, 600)
    # a rope rusts in stretches of its own length, not in patches
    stretch = b.node("ShaderNodeTexNoise", -1100, 1500)
    stretch.noise_dimensions = "1D"
    b.put(stretch.inputs["W"], i["Along the rope"])
    b.put(stretch.inputs["Scale"], 0.55)
    rope_on = soft(i["Along the rope"], 0.0, 0.001, -1100, 1300)
    end = b.map(i["Along the rope"], 0.3, 1.8, 0.85, 0.0, x=-1100, y=1650)        # and by its end fitting
    rope = times(b.math("MAXIMUM", soft(stretch.outputs["Fac"], 0.44, 0.62, -900, 1500), end, x=-800, y=1600), b.map(fine, 0.35, 0.6, 0.35, 1.0, x=-900, y=1350),
                 amt["patch"], rope_on, x=-700, y=1450)
    rust = b.math("MAXIMUM", b.math("MULTIPLY", rust, b.math("SUBTRACT", 1.0, rope_on, x=-500, y=100), x=-350, y=200),
                  rope, x=-200, y=250, clamp=True)
    rs.named(rust, "FR crane rust")
    fresh = b.mix("RGBA", soft(b.math("ADD", b.math("MULTIPLY", fine, 0.7, x=-600, y=-1100),
                                             b.math("MULTIPLY", mid, 0.3, x=-600, y=-1250), x=-450, y=-1150), 0.40, 0.62, -300, -1150),
                  rs.color(b, 420.0, x=-300, y=-900), rs._lin((0.60, 0.33, 0.15)), x=-200, y=-1000)      # orange where it is fresh
    lay(rust, fresh, 0.0, 0.88, -100, 600)

    # grease: a dark film, thick in places, wet
    smear = b.mix("FLOAT", rope_on, streaks(along, 9.0, 1.2, 17.0, -2300, -1800), fine, x=-1250, y=-1800)
    gr = times(amt["grease"], b.map(b.math("ADD", b.math("MULTIPLY", big, 0.45, x=-1100, y=-1800),
                                           b.math("MULTIPLY", smear, 0.55, x=-1100, y=-1950), x=-950, y=-1850),
                                    0.42, 0.62, 0.06, 1.0, x=-800, y=-1850), 0.85, x=-600, y=-1850)
    lay(gr, GREASE, 0.0, 0.42, 100, 600)

    # dirt from the road: low down, thrown up in splashes, with a ragged edge; an average where the height is not known
    h2 = b.math("ADD", height, b.math("MULTIPLY", b.math("SUBTRACT", mid, 0.5, x=-1400, y=-2200), 1.3, x=-1250, y=-2200),
                x=-1100, y=-2200)
    g = b.node("ShaderNodeMapRange", -950, -2200, From_Min=1.9, From_Max=0.35, To_Min=0.0, To_Max=1.0)
    g.interpolation_type = "SMOOTHSTEP"
    b.put(g.inputs["Value"], h2)
    rd = b.mix("FLOAT", on, 0.35, g.outputs["Result"], x=-750, y=-2200)
    rd = times(rd, amt["road"], b.map(fine, 0.3, 0.65, 0.55, 1.0, x=-750, y=-2400), x=-550, y=-2200)
    spots = b.math("MULTIPLY", soft(b.noise(None, 45.0, 1.0, x=-950, y=-2600), 0.66, 0.70, -750, -2600),
                   b.math("MULTIPLY", rd, 1.2, x=-300, y=-2500), x=-150, y=-2550)
    rd = b.math("MAXIMUM", b.math("MULTIPLY", rd, 0.85, x=-300, y=-2200), spots, x=0, y=-2250, clamp=True)
    lay(rd, b.mix("RGBA", soft(mid, 0.35, 0.65, -300, -2750), MUD, DUST, x=-100, y=-2750), 0.0, 0.92, 300, 600)

    # dust on what looks up
    du = times(soft(face, 0.45, 0.95, -950, -3000), amt["dust"], b.map(mid, 0.3, 0.7, 0.35, 0.9, x=-950, y=-3150),
               x=-700, y=-3000)
    lay(b.math("MULTIPLY", du, 0.8, x=-300, y=-3000), DUST, 0.0, 0.9, 500, 600)

    h = b.math("SUBTRACT", b.math("MULTIPLY", rust, b.math("ADD", 0.5, fine, x=900, y=-300), x=1050, y=-250),
               b.math("MULTIPLY", bare, 0.3, x=900, y=-450), x=1200, y=-300)
    out_n = _bump(b, h, 0.6, 0.0005, nrm, 1400, -300)
    for name, sock in (("Colour", col), ("Metallic", met), ("Roughness", rough), ("Normal", out_n)):
        ng.links.new(sock, go.inputs[name])
    ng[PROP_VERSION] = VERSION


def insert(b, mat, bsdf, spec: dict, key: str, color, metallic, rough, normal):
    """The node group between a look and its BSDF (``materials.build_nodes``, only for a material with ``PROP``)."""
    condition, role = W.parse(key)
    if condition == W.NEW:
        return color, metallic, rough, normal
    a = W.amounts(role, condition)
    n = b.node("ShaderNodeGroup", 0, -1100)
    n.node_tree = node_group()
    n.name = n.label = GROUP
    geo = b.node("ShaderNodeNewGeometry", -250, -1250)
    b.put(n.inputs["Colour"], color)
    b.put(n.inputs["Metallic"], metallic)
    b.put(n.inputs["Roughness"], rough)
    b.put(n.inputs["Normal"], normal if normal is not None else geo.outputs["Normal"])
    n.inputs["Painted"].default_value = 1.0 if float(spec.get("metallic", 0.0)) < 0.5 else 0.0
    for k, name in SOCKETS.items():
        n.inputs[name].default_value = float(a[k])
    if a["edge"] > 0.0 and not spec.get("transmission"):      # (the one ray-traced part, two rays: Cycles only)
        bev = b.node("ShaderNodeBevel", -700, -1700, Radius=0.003 + 0.006 * a["edge"])
        bev.samples = 2
        lean = b.math("SUBTRACT", 1.0, b.vmath("DOT_PRODUCT", bev.outputs["Normal"], geo.outputs["Normal"], x=-550, y=-1700),
                      x=-400, y=-1700)
        b.put(n.inputs["Edge"], b.map(lean, 0.004, 0.06, 0.0, 1.0, x=-250, y=-1700))
    if role == "ROPE":
        from .lifting_rope import ROPE_LENGTH
        at = b.node("ShaderNodeAttribute", -250, -1500)
        at.attribute_type = "GEOMETRY"
        at.attribute_name = ROPE_LENGTH
        b.put(n.inputs["Along the rope"], at.outputs["Fac"])
    if spec.get("transmission"):                     # a dirty window lets less light through
        t = b.node("ShaderNodeMath", 0, -1500)
        t.operation = "MULTIPLY"
        t.inputs[0].default_value = float(spec["transmission"])
        t.inputs[1].default_value = 1.0 - 0.12 * a["road"]
        b.put(bsdf.inputs["Transmission Weight"], t.outputs[0])
        return n.outputs["Colour"], n.outputs["Metallic"], n.outputs["Roughness"], normal
    return n.outputs["Colour"], n.outputs["Metallic"], n.outputs["Roughness"], n.outputs["Normal"]


# ---------------------------------------------------------------------------------------------------------------------
# the worn material of a part

def _stamp(src, key: str) -> str:
    return "|".join([key, str(VERSION), *(str(src.get(k, "")) for k in LOOK_KEYS)])


def worn(src, key: str):
    """The material of a part with this key in the look ``src`` (its group's material): made once, made again when the
    group's look changed. ``src`` itself for new, for the user's own materials and for a file's own."""
    from . import materials
    condition, role = W.parse(key)
    if condition == W.NEW or src is None or src.get(PROP) or not src.get("fr_material") or src.get("fr_own_key") is not None \
            or src.get("fr_material") in ("from_file", "blender_material"):
        return src
    name = f"{src.name} · {condition.lower()} {role.lower()}"
    mat = bpy.data.materials.get(name)
    stamp = _stamp(src, key)
    if mat is not None and mat.get("fr_crane_wear_stamp") == stamp and mat.get(PROP_SRC) == src.name:
        return mat
    if mat is None:
        mat = bpy.data.materials.new(name)
    if mat.node_tree is None:
        mat.use_nodes = True
    for k in WRAPS:                                  # wet, cut or X-ray: as the look it is made from
        if src.get(k):
            mat[k] = src[k]
        elif k in mat:
            del mat[k]
    mat[PROP] = key
    materials.build_nodes(mat, src["fr_material"], src.get("fr_color", ""),
                          float(src.get("fr_wear", 0.0)), finish=src.get("fr_finish_set", ""),
                          rust=float(src.get("fr_rust", 0.0)), adjust=src.get("fr_adjust", ""))
    mat[PROP_SRC] = src.name
    mat["fr_crane_wear_stamp"] = stamp
    return mat


def source(mat):
    """The group's material a worn one was made from (itself for any other)."""
    if mat is None or not mat.get(PROP):
        return mat
    return bpy.data.materials.get(str(mat.get(PROP_SRC, ""))) or mat


def of(ob, mat):
    """``materials.assign``: the look a part shows when its group's is ``mat``."""
    k = ob.get(PROP)
    return worn(mat, k) if k else mat


# ---------------------------------------------------------------------------------------------------------------------
# a crane

def _drawn_place(ob, root, memo: dict) -> np.ndarray:
    """The part's place in the crane as it was drawn (root's coordinates), whatever pose it stands in."""
    from . import build
    if ob is None or ob == root:
        return np.eye(4)
    got = memo.get(ob.name)
    if got is None:
        got = memo[ob.name] = _drawn_place(build.logical_parent(ob), root, memo) @ np.array(build.cad_basis(ob))
    return got


def long_way(me) -> np.ndarray:
    """The direction a part is long in (its own coordinates): the one its faces look away from – the axis of a tube or
    a beam, whatever is bolted to it."""
    n = len(me.polygons)
    if not n:
        return np.array([1.0, 0.0, 0.0])
    N, A = np.empty(3 * n, np.float32), np.empty(n, np.float32)
    me.polygons.foreach_get("normal", N)
    me.polygons.foreach_get("area", A)
    N = N.reshape(-1, 3).astype(float)
    _w, v = np.linalg.eigh((N * A[:, None]).T @ N)
    return v[:, 0]


def parts_of(crane) -> list:
    """The crane's drawn parts and what Reeve the rope made."""
    from . import logic
    root = crane.root
    out = [o for o in logic.descendants(root) if o.type == "MESH"] if root is not None else []
    return out + [r.obj for r in crane.rope_objects if r.obj is not None and r.obj.type == "MESH"]


def apply(scene, crane) -> int:
    """Give every part of the crane the look of its condition; the number of parts that changed. No object is made and
    nothing moves: the crane keeps its pose, its animation and its group looks."""
    from . import build, logic, materials
    if crane.root is None:
        return 0
    memo: dict = {}
    ways: dict = {}
    old = set()
    n = 0
    up = np.array([0.0, 1.0, 0.0] if logic.up_axis_of(crane.root) == "Y" else [0.0, 0.0, 1.0])
    rope = {r.obj.name for r in crane.rope_objects if r.obj is not None}
    for ob in parts_of(crane):
        if not ob.material_slots or materials.own_material_of(ob) is not None:
            continue
        slot = ob.material_slots[0]
        now = slot.material
        src = source(now)
        if src is not None and src.get(PROP):                # its group was renamed: the group knows its material
            g = scene.fresing.groups.get(str(ob.get(build.PROP_GROUP) or ""))
            src = materials.group_material(g) if g is not None else src
        name = str(ob.get(build.PROP_NAME) or "")
        if ob.name in rope:
            role = "ROPE" if src is not None and src.get("fr_material") == "galvanized" else \
                   "BARE" if src is not None and src.get("fr_material") == "steel_machined" else "STEEL"
        else:
            mid = str(src.get("fr_material", "")) if src is not None else ""
            from ..core import materials_lib
            role = W.role_of(name, mid, float((materials_lib.get(mid) or {}).get("metallic", 0.0)) if mid else 0.0)
        key = W.key(role, crane.condition)
        if key:
            M = _drawn_place(ob, crane.root, memo) if ob.name not in rope else \
                np.linalg.inv(np.array(crane.root.matrix_world)) @ np.array(ob.matrix_world)
            R = M[:3, :3]
            if ob.data.name not in ways:
                ways[ob.data.name] = long_way(ob.data)
            ob[PROP_ON] = 1.0
            ob[PROP_UP] = [float(x) for x in R.T @ up]
            ob[PROP_ALONG] = [float(x) for x in ways[ob.data.name]]
            ob[PROP_Z] = float(M[:3, 3] @ up)
            ob[PROP_LOW] = min(float((R @ np.array(q) + M[:3, 3]) @ up) for q in ob.bound_box)
            ob[PROP] = key
        else:
            for k in (PROP, PROP_ON, PROP_UP, PROP_ALONG, PROP_Z, PROP_LOW):
                if k in ob:
                    del ob[k]
        mat = worn(src, key)
        if ob.name in rope and slot.link != "OBJECT":        # (a rope reeved before 0807d: white, see lifting_rope.reeve)
            slot.link = "OBJECT"
            slot.material = None
        if slot.material != mat:
            if now is not None and now.get(PROP):
                old.add(now)
            slot.material = mat
            n += 1
    drop(old)
    return n


def follow(mat) -> None:
    """A group's look changed without its parts being asked (an Adjust slider): the worn materials made from it too."""
    for m in [m for m in bpy.data.materials if m.get(PROP) and m.get(PROP_SRC) == mat.name]:
        worn(mat, m[PROP])


def drop(mats) -> int:
    """Take out worn materials no part shows any more."""
    dead = [m for m in mats if m.get(PROP) and m.users == 0]
    if dead:
        bpy.data.batch_remove(dead)
    return len(dead)


