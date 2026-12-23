"""The condition of a machine (task 0807b): New, Slightly worn, Worn out – what ``core/condition.py`` says, drawn.

Each part carries ``fr_used``; the materials of those parts get one shared node group, "FR condition", behind their look
(``wire``, called by ``materials.build_nodes`` too: a colour changed later keeps it). It reads the part's own numbers with an
Attribute node of type Object – no driver, no picture, no script – so the same yellow is new on one crane and worn on the
next. A part without the numbers reads 0 and looks exactly as before; a material no worn part uses has no extra nodes.

What it draws, from below to the top: faded, duller paint; streaks of dirt down upright faces; grime in corners; dust and
mud on what is near the ground; edges chipped to steel; rust there, in corners and seams, and in short streaks below. The
hoist rope: old grease, rust between the wires. EEVEE has no edge chips (Cycles' bevel), the rest is there.

A machine's top object keeps the choice (``fr_condition``): parts that come later – the reeved rope, a model update, another
crane of the same item – get theirs through ``follow``."""

from __future__ import annotations

import bpy

from ..core import condition as CO
from ..core import ral

GROUP = "FR condition"
NODE = "FR condition"
VERSION = 1                                    # raise when the nodes change: the group is made again
WIRED = "fr_condition_on"                      # on a material: it has the node (build_nodes puts it back)
ROPES = ("FR Hoist rope", "Hoist rope")

DUST = (0.44, 0.38, 0.30)                      # sRGB: dried mud
GRIME = (0.13, 0.11, 0.09)
GREASE = (0.10, 0.085, 0.07)
STEEL = (0.50, 0.50, 0.50)


def _lin(c):
    return (*(ral.srgb_to_linear(x) for x in c), 1.0)


def node_group():
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.bl_idname == "ShaderNodeTree" and int(ng.get("fr_version", 0)) >= VERSION:
        return ng
    if ng is None or ng.bl_idname != "ShaderNodeTree":
        ng = bpy.data.node_groups.new(GROUP, "ShaderNodeTree")
    _build(ng)
    return ng


def _build(ng) -> None:
    from . import marine_looks as ML
    from . import rust as rs
    from .materials import _bump, _Nodes
    ng.nodes.clear()
    ng.interface.clear()
    for name, kind, d in (("Colour", "NodeSocketColor", (0.8, 0.8, 0.8, 1.0)), ("Metallic", "NodeSocketFloat", 0.0),
                          ("Roughness", "NodeSocketFloat", 0.4), ("Normal", "NodeSocketVector", (0.0, 0.0, 1.0)),
                          ("Coat", "NodeSocketFloat", 0.0), ("Rusts", "NodeSocketFloat", 1.0), ("Paint", "NodeSocketFloat", 1.0),
                          ("Clear", "NodeSocketFloat", 0.0), ("Rope", "NodeSocketFloat", 0.0)):
        ng.interface.new_socket(name, in_out="INPUT", socket_type=kind).default_value = d
    for name, kind in (("Colour", "NodeSocketColor"), ("Metallic", "NodeSocketFloat"), ("Roughness", "NodeSocketFloat"),
                       ("Normal", "NodeSocketVector"), ("Coat", "NodeSocketFloat")):
        ng.interface.new_socket(name, in_out="OUTPUT", socket_type=kind)
    b = _Nodes(ng)
    i = b.node("NodeGroupInput", -2300, 300).outputs
    go = b.node("NodeGroupOutput", 1600, 0)
    m = b.math

    def times(*v):
        out = v[0]
        for x in v[1:]:
            out = m("MULTIPLY", out, x)
        return out

    def most(*v):
        out = v[0]
        for x in v[1:]:
            out = m("MAXIMUM", out, x)
        return out

    def less(x):
        return m("SUBTRACT", 1.0, x)

    # the part's own numbers; every part its own pattern (else four equal outriggers wear alike)
    num = b.node("ShaderNodeSeparateXYZ", -2300, -100)
    b.put(num.inputs[0], b.attr(CO.PROP))
    b.attr(CO.ROPE)
    num_rope = b._attrs[CO.ROPE].outputs["Fac"]
    clear = i["Clear"]
    L = times(num.outputs[0], less(times(clear, 0.65)))
    R = times(num.outputs[1], i["Rusts"])
    info = b.node("ShaderNodeObjectInfo", -2300, -300)
    P = b.vmath("ADD", b.coord(), b.vmath("SCALE", (17.0, 31.0, 23.0), scale=info.outputs["Random"]))
    big, mid, fine = b.noise(P, 1.7, 3.0), b.noise(P, 9.0, 4.0), b.noise(P, 70.0, 4.0)
    geo = b.node("ShaderNodeNewGeometry", -2300, -600)
    pos = b.node("ShaderNodeSeparateXYZ", -2100, -600)
    b.put(pos.inputs[0], geo.outputs["Position"])
    nrm = b.node("ShaderNodeSeparateXYZ", -2100, -800)
    b.put(nrm.inputs[0], geo.outputs["Normal"])
    high = m("SUBTRACT", pos.outputs[2], num.outputs[2])           # above the machine's ground, m
    ao = b.node("ShaderNodeAmbientOcclusion", -2100, -1000, Distance=0.07)
    ao.samples, ao.only_local = 1, True      # (each picture sample asks again: one is enough, and a third of the time)
    corner = b.map(ao.outputs["AO"], 0.30, 0.92, 1.0, 0.0)
    bev = b.node("ShaderNodeBevel", -2100, -1200, Radius=0.007)
    bev.samples = 2
    edge = b.map(less(b.vmath("DOT_PRODUCT", bev.outputs["Normal"], geo.outputs["Normal"])), 0.004, 0.07, 0.0, 1.0)
    up = ML._up(b, -2300, -1400)
    upright = ML._upright(b, -2300, -1600)
    run = ML._lines(b, up, 26.0, 0.55, 0.50, 0.74, -2300, -1800)    # wide, pale streaks
    drip = ML._lines(b, up, 55.0, 1.6, 0.60, 0.72, -2300, -2100)    # thin ones, rust
    paint, rope = i["Paint"], m("MAXIMUM", i["Rope"], num_rope)

    # 1 the paint: chalky and dull, more in some places than in others
    fade = times(L, paint, b.map(big, 0.30, 0.70, 0.12, 0.42))
    hsv = b.node("ShaderNodeHueSaturation", -900, 500, Saturation=0.62, Value=1.0)
    b.put(hsv.inputs["Color"], i["Colour"])
    col = b.mix("RGBA", fade, i["Colour"], b.mix("RGBA", 0.13, hsv.outputs[0], (0.62, 0.61, 0.58, 1.0)))
    rough = b.mix("FLOAT", times(L, b.map(fine, 0.3, 0.7, 0.35, 0.75), less(clear)), i["Roughness"], 0.68)
    metal = i["Metallic"]
    # 2 dirt: down the walls, in corners, a film everywhere
    dirt = most(times(run, upright, b.map(big, 0.35, 0.62, 0.0, 1.0), 0.42), times(corner, b.map(mid, 0.3, 0.6, 0.45, 1.0), 0.85),
                b.map(mid, 0.40, 0.80, 0.02, 0.22))
    dirt = times(L, dirt)
    col = b.mix("RGBA", dirt, col, _lin(GRIME))
    rough = b.mix("FLOAT", dirt, rough, 0.88)
    metal = b.mix("FLOAT", dirt, metal, 0.0)
    # 3 dust and mud: thick at the wheels, gone 1.7 m up; and what settles on top of things
    wave = m("ADD", high, b.map(big, 0.3, 0.7, -0.35, 0.35))
    low = times(b.map(wave, 0.10, 1.70, 1.0, 0.0), b.map(mid, 0.32, 0.62, 0.35, 1.0), 0.80)
    top = times(b.map(nrm.outputs[2], 0.75, 0.98, 0.0, 1.0), b.map(mid, 0.38, 0.66, 0.05, 0.42))
    dust = times(L, most(low, top), b.map(rope, 0.0, 1.0, 1.0, 0.0))
    col = b.mix("RGBA", dust, col, _lin(DUST))
    rough = b.mix("FLOAT", dust, rough, 0.92)
    metal = b.mix("FLOAT", dust, metal, 0.0)
    # 4 edges: chipped to the steel, first here and there, then along the whole edge
    chips = b.map(m("ADD", fine, times(mid, 0.5)), m("SUBTRACT", 1.02, times(L, 0.34)), m("SUBTRACT", 1.07, times(L, 0.34)), 0.0, 1.0)
    spots = b.map(b.noise(P, 38.0, 5.0), m("SUBTRACT", 0.84, times(L, 0.115)), m("SUBTRACT", 0.85, times(L, 0.115)), 0.0, 1.0)
    bare = times(m("MAXIMUM", times(edge, chips), times(spots, paint)), i["Rusts"], b.map(L, 0.0, 0.25, 0.0, 1.0))
    col = b.mix("RGBA", bare, col, _lin(STEEL))
    rough = b.mix("FLOAT", bare, rough, 0.38)
    metal = b.mix("FLOAT", bare, metal, 1.0)
    # 5 rust: on the bare places, in corners and seams, low down; streaks below; between a rope's wires
    where = m("ADD", m("ADD", m("ADD", times(mid, 0.8), times(big, 0.45)), times(fine, 0.25)),
              m("ADD", times(corner, 0.42), m("ADD", times(edge, 0.26), times(b.map(high, 0.0, 1.2, 1.0, 0.0), 0.08))))
    lo = m("SUBTRACT", 1.20, times(R, 0.33))
    patch = b.node("ShaderNodeMapRange", 200, -900, To_Min=0.0, To_Max=1.0)
    b.put(patch.inputs["Value"], where)
    b.put(patch.inputs["From Min"], lo)
    b.put(patch.inputs["From Max"], m("ADD", lo, 0.07))
    on = b.map(R, 0.0, 0.12, 0.0, 1.0)
    chipped = times(bare, b.map(mid, 0.62, 0.40, 1.0, 0.25), b.map(R, 0.0, 0.5, 0.0, 1.0))
    streak = times(drip, upright, b.map(mid, 0.45, 0.62, 0.0, 1.0), m("MINIMUM", R, 1.0), 0.75)
    wires = times(rope, b.map(fine, 0.42, 0.66, 0.0, 1.0), m("MINIMUM", R, 1.0), 0.85)
    rust = most(times(patch.outputs["Result"], on), chipped, streak, wires)
    rust.node.use_clamp = True
    rust = rs.named(rust, "FR rust")
    grease = times(rope, L, b.map(mid, 0.3, 0.6, 0.55, 0.9))
    col = b.mix("RGBA", grease, col, _lin(GREASE))
    rough = b.mix("FLOAT", grease, rough, 0.50)
    metal = b.mix("FLOAT", grease, metal, 0.15)
    brown = b.mix("RGBA", b.map(mid, 0.35, 0.65, 0.15, 0.60), rs.color(b, 160.0, x=200, y=-1300), _lin(rs.STOPS[1][1]))
    col = b.mix("RGBA", rust, col, brown)
    rough = b.mix("FLOAT", rust, rough, 0.90)
    metal = b.mix("FLOAT", rust, metal, 0.0)
    flake = _bump(b, times(rust, m("ADD", 0.35, fine)), 1.0, 0.0005, i["Normal"], 900, -900)
    # (a part without the numbers keeps its look's own normal: a bump of nothing still costs a little rounding)
    worn = b.map(num.outputs[0], 0.0, 0.001, 0.0, 1.0)
    mixn = b.node("ShaderNodeMix", 1200, -700)
    mixn.data_type = "VECTOR"
    b.put(mixn.inputs[0], worn)
    b.put(mixn.inputs[4], i["Normal"])
    b.put(mixn.inputs[5], flake)
    coat = times(i["Coat"], less(times(L, 0.85)))
    for name, s in (("Colour", col), ("Metallic", metal), ("Roughness", rough), ("Normal", mixn.outputs[1]), ("Coat", coat)):
        ng.links.new(s, go.inputs[name])
    ng["fr_version"] = VERSION


def wire(mat, spec: dict, rusts: bool) -> bool:
    """Put the node between a material's look and its BSDF (once)."""
    nt = mat.node_tree if mat is not None else None
    if nt is None or nt.nodes.get(NODE) is not None or spec.get("emission"):
        return False
    bsdf = next((x for x in nt.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if bsdf is None:
        return False
    n = nt.nodes.new("ShaderNodeGroup")
    n.node_tree = node_group()
    n.name = n.label = NODE
    n.location = (80, -420)
    ins = {"Colour": "Base Color", "Metallic": "Metallic", "Roughness": "Roughness", "Normal": "Normal", "Coat": "Coat Weight"}
    geo = None
    for mine, theirs in ins.items():
        s = bsdf.inputs[theirs]
        if s.is_linked:
            nt.links.new(s.links[0].from_socket, n.inputs[mine])
        elif mine == "Normal":
            geo = nt.nodes.new("ShaderNodeNewGeometry")
            geo.location = (-120, -620)
            nt.links.new(geo.outputs["Normal"], n.inputs[mine])
        else:
            n.inputs[mine].default_value = s.default_value
        nt.links.new(n.outputs[mine], s)
    clear = bool(spec.get("transmission"))
    n.inputs["Rusts"].default_value = 1.0 if rusts and not clear else 0.0
    n.inputs["Paint"].default_value = 1.0 if float(spec.get("metallic", 0.0)) < 0.5 and not clear else 0.0
    n.inputs["Clear"].default_value = 1.0 if clear else 0.0
    n.inputs["Rope"].default_value = 1.0 if mat.name in ROPES or spec.get("cable", {}).get("kind") == "ROPE" else 0.0
    mat[WIRED] = True
    return True


def unwire(mat) -> None:
    """The node out again: the look exactly as it was."""
    if WIRED in mat:
        del mat[WIRED]
    nt = mat.node_tree
    n = nt.nodes.get(NODE) if nt is not None else None
    if n is None:
        return
    for out in n.outputs:
        for link in list(out.links):
            to, src = link.to_socket, n.inputs[out.name]
            if src.is_linked and not (out.name == "Normal" and src.links[0].from_node.type == "NEW_GEOMETRY"):
                nt.links.new(src.links[0].from_socket, to)
            else:
                nt.links.remove(link)
                if out.name != "Normal":
                    to.default_value = src.default_value
    src = n.inputs["Normal"]
    if src.is_linked and src.links[0].from_node.type == "NEW_GEOMETRY" and len(src.links[0].from_socket.links) == 1:
        nt.nodes.remove(src.links[0].from_node)
    nt.nodes.remove(n)


def ensure(mat) -> None:
    """A worn part uses this material: it gets the node. The app's own looks only – a Blender material or a file's keeps
    its nodes."""
    if mat is None or mat.get(WIRED):
        return
    from . import materials
    from ..core import materials_lib
    mid = mat.get("fr_material")
    if not mid or mid in ("blender_material", "from_file"):
        return
    wire(mat, materials_lib.get(mid), bool(materials.rust_kind_of(mid)))


def is_worn(ob) -> bool:
    v = ob.get(CO.PROP)
    return v is not None and v[0] > 0.0


def materials_on(ob) -> set:
    return {sl.material for sl in ob.material_slots if sl.material is not None}


# ---------------------------------------------------------------------------------------------------------------------
# a machine's choice

def level_of(root) -> str:
    return CO.clean(root.get(CO.CHOICE)) if root is not None else "NEW"


def ground_of(obs) -> float:
    """The lowest point of these parts (world z, m): what the machine stands on."""
    import numpy as np
    from . import logic
    low = [min((logic.world(ob) @ _vec(c)).z for c in ob.bound_box) for ob in obs if ob.type == "MESH" and len(ob.data.vertices)]
    return float(np.min(low)) if low else 0.0


def _vec(c):
    from mathutils import Vector
    return Vector(c)


def write(obs, level: str, ground: float) -> int:
    """The numbers on these parts, their materials ready for it. Returns how many parts changed."""
    from . import build
    n = 0
    mats: set = set()
    for ob in obs:
        if ob.type != "MESH":
            continue
        want = CO.values(level, ob.get(build.PROP_NAME) or ob.name, ground)
        have = ob.get(CO.PROP)
        if level == "NEW":
            if have is None:
                continue
            del ob[CO.PROP]
            if CO.ROPE in ob:
                del ob[CO.ROPE]
        else:
            mats |= materials_on(ob)
            if have is not None and all(abs(a - b) < 1e-5 for a, b in zip(have, want)):
                continue
            ob[CO.PROP] = want
            if CO.is_rope(ob.get(build.PROP_NAME) or ob.name):
                ob[CO.ROPE] = 1.0
        ob.update_tag(refresh={"OBJECT"})
        n += 1
    for mat in mats:
        ensure(mat)
    return n


def tidy() -> None:
    """The node out of every material that no worn part uses any more (it costs time to draw)."""
    wired = {m for m in bpy.data.materials if m.get(WIRED)}
    if not wired:
        return
    for ob in bpy.data.objects:
        if is_worn(ob):
            wired -= materials_on(ob)
            if not wired:
                return
    for m in wired:
        unwire(m)


def parts_of(scene, root) -> list:
    """The parts of a machine; a crane's hoist rope, sheaves and drum the app draws belong to it."""
    from . import lifting, logic
    obs = [ob for ob in logic.descendants(root) if ob.type == "MESH"]
    crane = lifting.crane_of_root(scene, root)
    if crane is not None:
        have = {ob.name for ob in obs}
        obs += [r.obj for r in crane.rope_objects if r.obj is not None and r.obj.name not in have]
    return obs


def set_machine(scene, root, level: str) -> int:
    """New, Slightly worn or Worn out for a whole machine (its top object)."""
    level = CO.clean(level)
    if level == "NEW":
        for k in (CO.CHOICE, CO.GROUND):
            if k in root:
                del root[k]
    else:
        root[CO.CHOICE] = level
    return follow(scene, root, tidy_up=True)


def moved(scene, root) -> None:
    """The machine was put somewhere else: only another height matters."""
    if level_of(root) == "NEW":
        return
    z = float(root.matrix_world.translation.z)
    if abs(z - float(root.get(CO.GROUND, z + 1.0))) > 0.01:
        follow(scene, root)


def follow(scene, root, tidy_up: bool = False) -> int:
    """Every part of the machine as its choice says: after new parts came (a reeved rope, a model update) or it was put
    on other ground."""
    level = level_of(root)
    obs = parts_of(scene, root)
    if level == "NEW" and not any(CO.PROP in ob for ob in obs):
        return 0
    n = write(obs, level, ground_of(obs) if level != "NEW" else 0.0)
    if level != "NEW":
        root[CO.GROUND] = float(root.matrix_world.translation.z)
    if tidy_up:
        tidy()
    return n
