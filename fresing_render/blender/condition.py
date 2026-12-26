"""The condition of a machine (tasks 0807b – d, 0848): New, Slightly worn, Worn out – what ``core/condition.py`` says, drawn.

Each part carries its own numbers (``CO.PROPS``); the materials of those parts get one shared node group, "FR condition",
behind their look (``wire``, called by ``materials.build_nodes`` too: a colour changed later keeps it). It reads the part's
numbers with Attribute nodes of type Object – no driver, no picture, no script – so the same yellow is new on one crane
and worn on the next. A part without the numbers reads 0 and looks exactly as before; a material no worn part uses has no
extra nodes.

What it draws, from below to the top: chalky paint; bare steel in slide marks, scratches and at chipped edges; rust in
patches, at a panel's lower edge and in streaks below; grease; dirt from the ground up and dust on top; edges that run on
something, bright through it all. Only the chipped edges trace rays (Cycles' bevel: two of them, and none on a part
without chipped edges); EEVEE has no such edges, the rest is there. The drawn hoist rope rusts along its own length
(``CO.ROPE_ATTR``), so the rust travels with it.

Where a part sits (its up, its height, its long way) is written once, **as the machine was drawn**: dirt stays on a part
however the machine moves, and nothing runs per frame. A machine's top object keeps the choice (``fr_condition``): parts
that come later – the reeved rope, a model update, another crane of the same item – get theirs through ``follow``.

The 3D page has no such shader: ``before`` hands it the look under the wear, ``web_tone`` an even tone on top."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import condition as CO
from ..core import ral

GROUP = "FR condition"
NODE = "FR condition"
VERSION = 2                                    # raise when the nodes change: the group is made again
WIRED = "fr_condition_on"                      # on a material: it has the node (build_nodes puts it back)

MUD = (0.47, 0.40, 0.32)                       # sRGB
DUST = (0.61, 0.57, 0.50)
GREASE = (0.16, 0.14, 0.12)
BARE = (0.665, 0.665, 0.67)
CHALK = (0.81, 0.80, 0.78)
BRIGHT = (0.735, 0.725, 0.715)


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
    from . import rust as rs
    from .materials import _bump, _Nodes
    ng.nodes.clear()
    ng.interface.clear()
    for name, kind, d in (("Colour", "NodeSocketColor", (0.8, 0.8, 0.8, 1.0)), ("Metallic", "NodeSocketFloat", 0.0),
                          ("Roughness", "NodeSocketFloat", 0.4), ("Normal", "NodeSocketVector", (0.0, 0.0, 1.0)),
                          ("Coat", "NodeSocketFloat", 0.0), ("Rusts", "NodeSocketFloat", 1.0), ("Paint", "NodeSocketFloat", 1.0),
                          ("Clear", "NodeSocketFloat", 0.0)):
        ng.interface.new_socket(name, in_out="INPUT", socket_type=kind).default_value = d
    for name, kind in (("Colour", "NodeSocketColor"), ("Metallic", "NodeSocketFloat"), ("Roughness", "NodeSocketFloat"),
                       ("Normal", "NodeSocketVector"), ("Coat", "NodeSocketFloat")):
        ng.interface.new_socket(name, in_out="OUTPUT", socket_type=kind)
    b = _Nodes(ng)
    i = b.node("NodeGroupInput", -2600, 0).outputs
    go = b.node("NodeGroupOutput", 1800, 0)
    m = b.math

    def soft(v, lo, hi):
        return b.map(v, lo, hi, 0.0, 1.0)

    def times(*vs):
        out = vs[0]
        for v in vs[1:]:
            out = m("MULTIPLY", out, v)
        return out

    def less(v):
        return m("SUBTRACT", 1.0, v)

    def three(name):
        n = b.node("ShaderNodeSeparateXYZ", -2450, 0)
        b.put(n.inputs[0], b.attr(name))
        return n.outputs[0], n.outputs[1], n.outputs[2]

    fade, dirt, dust = three(CO.USED)                   # the part's own numbers: 0 on a part that is not worn
    edge, scrape, polish = three(CO.EDGE)
    patch, streak, grease = three(CO.RUST)
    floor, lowest, size = three(CO.AT)
    up, along = b.attr(CO.UP), b.attr(CO.ALONG)
    slide = b.vmath("LENGTH", along)
    paint, rusts, clear = i["Paint"], i["Rusts"], i["Clear"]
    patch, streak = times(patch, rusts), times(streak, rusts)
    col, met, rough = i["Colour"], i["Metallic"], i["Roughness"]

    def lay(mask, colour, metal, r):
        nonlocal col, met, rough
        col, met, rough = b.mix("RGBA", mask, col, colour), b.mix("FLOAT", mask, met, metal), b.mix("FLOAT", mask, rough, r)

    # where a point is: the part's own coordinates, every part its own pattern (300 track shoes are one mesh); on the drawn
    # hoist rope the metres along it
    here = b.coord()
    info = b.node("ShaderNodeObjectInfo", -2600, -300)
    rope_at = b.node("ShaderNodeAttribute", -2600, -500)
    rope_at.attribute_name = CO.ROPE_ATTR
    metres = b.node("ShaderNodeSeparateXYZ", -2450, -500)
    b.put(metres.inputs[0], rope_at.outputs["Vector"])
    metres = metres.outputs[0]
    roped = m("GREATER_THAN", metres, 0.5)
    p = b.vmath("ADD", b.vmath("SCALE", here, scale=m("POWER", m("MAXIMUM", size, 1.0), 0.5)),
                b.vmath("SCALE", (17.0, 31.0, 23.0), scale=info.outputs["Random"]))
    p = b.vmath("ADD", b.vmath("SCALE", p, scale=less(roped)), b.vmath("SCALE", rope_at.outputs["Vector"], scale=roped))
    big, mid, fine = b.noise(p, 2.2, 3.0), b.noise(p, 14.0, 5.0), b.noise(p, 90.0, 4.0)
    face = b.vmath("DOT_PRODUCT", b.coord("Normal"), up)              # the face against the machine's up, as drawn
    height = m("ADD", b.vmath("DOT_PRODUCT", here, up), floor)
    ground = times(height, size)

    def lines(axis, across, length, seed):
        """A noise drawn out along ``axis``: ``across`` / ``length`` features per metre."""
        q = b.vmath("ADD", b.vmath("SCALE", p, scale=across),
                    b.vmath("SCALE", axis, scale=m("MULTIPLY", b.vmath("DOT_PRODUCT", p, axis), length - across)))
        return b.noise(b.vmath("ADD", q, (seed, 1.7 * seed, 2.3 * seed)), 1.0, 3.0)

    # 1 chalky paint: lighter and dull, more on what looks up
    f = times(fade, paint, m("ADD", 0.55, m("MULTIPLY", soft(face, -0.2, 0.9), 0.45)), b.map(big, 0.3, 0.7, 0.6, 1.0))
    col = b.mix("RGBA", m("MULTIPLY", f, 0.42), col, _lin(CHALK))
    rough = b.mix("FLOAT", f, rough, 0.78)

    # 2 bare steel: slide marks along a boom section (thin ones, a few broad ones), scratches every way, chipped edges
    way = b.vmath("NORMALIZE", along)
    marks = m("MAXIMUM", soft(lines(way, 130.0, 0.8, 3.0), 0.56, 0.66), soft(lines(way, 16.0, 0.35, 11.0), 0.565, 0.62))
    marks = times(marks, slide, b.map(big, 0.35, 0.65, 0.55, 1.0))
    scratches = m("MAXIMUM", soft(lines((0.62, 0.71, 0.33), 160.0, 6.0, 5.0), 0.66, 0.72),
                  soft(lines((-0.80, 0.55, 0.24), 110.0, 5.0, 8.0), 0.66, 0.72))
    scratches = times(m("MAXIMUM", scratches, soft(m("ADD", mid, m("MULTIPLY", big, 0.5)), 0.96, 0.99)), scrape)
    rounded = b.node("ShaderNodeBevel", -2400, -1650)
    rounded.samples = 2                                 # (radius 0 = no rays: a part without chipped or bright edges)
    sharp = m("MAXIMUM", edge, polish)
    b.put(rounded.inputs["Radius"], m("DIVIDE", times(m("GREATER_THAN", sharp, 0.0), m("ADD", 0.003, m("MULTIPLY", sharp, 0.006))),
                                      m("MAXIMUM", size, 1.0)))
    geo = b.node("ShaderNodeNewGeometry", -2400, -1850)
    rim = b.map(less(b.vmath("DOT_PRODUCT", rounded.outputs["Normal"], geo.outputs["Normal"])), 0.004, 0.06, 0.0, 1.0)
    knocked = times(rim, soft(mid, 0.66, 0.40), m("MULTIPLY", edge, 1.3))
    knocked = m("MAXIMUM", scratches, knocked)
    bare = m("MAXIMUM", marks, m("MINIMUM", knocked, 1.0))
    lay(bare, _lin(BARE), 0.9, 0.38)

    # 3 rust: patches that grow out of the scratches, low places and a panel's lower edge; the stain round them; streaks down
    # upright faces. The drawn rope: stretches of its length, and by its end fitting
    low = m("MAXIMUM", b.map(ground, 0.2, 1.5, 0.16, 0.0), b.map(times(m("SUBTRACT", height, lowest), size), 0.0, 0.30, 0.17, 0.0))
    t = m("ADD", m("ADD", m("ADD", m("MULTIPLY", big, 0.55), m("MULTIPLY", mid, 0.45)), low), m("MULTIPLY", knocked, 0.10))
    d = m("SUBTRACT", t, m("SUBTRACT", 0.80, m("MULTIPLY", patch, 0.32)))
    on = times(soft(patch, 0.0, 0.02), less(roped))
    rust = times(soft(d, 0.0, 0.035), on)
    upright = b.map(m("ABSOLUTE", face), 0.5, 0.85, 1.0, 0.0)
    run = times(soft(lines(up, 55.0, 1.3, 23.0), 0.56, 0.68), upright, soft(m("ADD", big, low), 0.46, 0.66),
                m("MULTIPLY", streak, 0.75), less(roped))
    halo = m("MAXIMUM", times(soft(d, -0.09, 0.02), m("MULTIPLY", patch, 0.45), on), run)
    lay(halo, rs._lin((0.42, 0.24, 0.13)), 0.0, 0.8)
    far = b.node("ShaderNodeTexNoise", -1100, 1500)
    far.noise_dimensions = "1D"
    b.put(far.inputs["W"], metres)
    b.put(far.inputs["Scale"], 0.55)
    stretch = m("MAXIMUM", soft(far.outputs["Fac"], 0.44, 0.62), b.map(metres, 1.3, 2.8, 0.85, 0.0))
    rope = times(stretch, b.map(fine, 0.35, 0.6, 0.35, 1.0), patch, roped)
    rust = m("MAXIMUM", rust, rope)
    rust.node.use_clamp = True
    rs.named(rust, "FR rust")
    fresh = b.mix("RGBA", soft(m("ADD", m("MULTIPLY", fine, 0.7), m("MULTIPLY", mid, 0.3)), 0.40, 0.62),
                  rs.color(b, 420.0, x=-300, y=-900), rs._lin((0.60, 0.33, 0.15)))         # orange where it is fresh
    lay(rust, fresh, 0.0, 0.88)

    # 4 grease: a dark film, thick in places, wet
    smear = b.mix("FLOAT", roped, lines(b.vmath("NORMALIZE", b.vmath("ADD", along, (0.0, 0.0, 1e-6))), 9.0, 1.2, 17.0), fine)
    film = times(grease, b.map(m("ADD", m("MULTIPLY", big, 0.45), m("MULTIPLY", smear, 0.55)), 0.42, 0.62, 0.06, 1.0), 0.85)
    lay(film, _lin(GREASE), 0.0, 0.42)

    # 5 dirt from the ground up, thrown in splashes, with a ragged edge; dust on what looks up
    near = b.node("ShaderNodeMapRange", -950, -2200, From_Min=CO.DIRT_TOP, From_Max=CO.DIRT_FULL, To_Min=0.0, To_Max=1.0)
    near.interpolation_type = "SMOOTHSTEP"
    b.put(near.inputs["Value"], m("ADD", ground, m("MULTIPLY", m("SUBTRACT", mid, 0.5), 1.3)))
    thrown = times(near.outputs["Result"], dirt, b.map(fine, 0.3, 0.65, 0.55, 1.0))
    spots = times(soft(b.noise(p, 45.0, 1.0), 0.66, 0.70), thrown, 1.2)
    thrown = m("MAXIMUM", m("MULTIPLY", thrown, 0.92), spots)
    thrown.node.use_clamp = True
    lay(thrown, b.mix("RGBA", soft(mid, 0.35, 0.65), _lin(MUD), _lin(DUST)), 0.0, 0.92)
    lay(times(soft(face, 0.45, 0.95), dust, b.map(mid, 0.3, 0.7, 0.35, 0.9), 0.8), _lin(DUST), 0.0, 0.9)

    # 6 edges that run on something: bright through mud and rust
    shine = times(rim, polish, soft(fine, 0.36, 0.50), rusts)
    lay(shine, _lin(BRIGHT), 1.0, 0.28)

    # (a bump works its height out three times: from the three noises only, not from the scratches and the bevel's rays)
    grown = m("ADD", m("ADD", m("MULTIPLY", big, 0.55), m("MULTIPLY", mid, 0.45)), low)
    grown = times(soft(m("SUBTRACT", grown, m("SUBTRACT", 0.80, m("MULTIPLY", patch, 0.32))), 0.0, 0.035), on)
    flake = _bump(b, times(grown, m("ADD", 0.5, fine)), 0.6, 0.0005, i["Normal"], 1400, -300)
    # (a part without the numbers keeps its look's own normal: a bump of nothing still costs a little rounding)
    pick = b.node("ShaderNodeMix", 1600, -500)
    pick.data_type = "VECTOR"
    b.put(pick.inputs[0], m("GREATER_THAN", size, 0.0))
    b.put(pick.inputs[4], i["Normal"])
    b.put(pick.inputs[5], flake)
    dull = m("MAXIMUM", m("MAXIMUM", f, thrown), m("MAXIMUM", rust, film))
    dull.node.use_clamp = True
    for name, s in (("Colour", col), ("Metallic", met), ("Roughness", rough), ("Normal", pick.outputs[1]),
                    ("Coat", times(i["Coat"], less(times(dull, 0.9))))):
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
    from ..core import finishes as fin_core
    fs = fin_core.parse(mid, str(mat.get("fr_finish_set", ""))) if fin_core.get(mid) else {}      # its Metal / Kind
    wire(mat, materials_lib.get(mid), bool(materials.rust_kind_of(mid, fs)))


def looked(ob, mat) -> None:
    """A worn part got this look (``materials.assign``, ``faces``): the look is worn too, and the part wears as what it is
    made of now (picked as glass or chrome: no rust)."""
    from . import build
    ensure(mat)
    if ob.get(build.PROP_KIND) != "part":
        return
    level = level_of(build.model_root_of(ob))
    if level == "NEW":
        return
    changed = False
    for k, want in CO.vectors(CO.amounts(_role(ob, {}), level)).items():
        have = ob.get(k)
        if have is None or any(abs(x - y) > 1e-5 for x, y in zip(have, want)):
            ob[k] = want
            changed = True
    if changed:
        ob.update_tag(refresh={"OBJECT"})


def is_worn(ob) -> bool:
    return ob.get(CO.USED) is not None


def materials_on(ob) -> set:
    return {sl.material for sl in ob.material_slots if sl.material is not None}


# ---------------------------------------------------------------------------------------------------------------------
# where a part sits

def _drawn_place(ob, root, memo: dict) -> np.ndarray:
    """The part's place in the machine as it was drawn (its top's coordinates), whatever pose it stands in."""
    from . import build
    if ob is None or ob == root:
        return np.eye(4)
    got = memo.get(ob.name)
    if got is None:
        got = memo[ob.name] = _drawn_place(build.logical_parent(ob), root, memo) @ np.array(build.cad_basis(ob))
    return got


def long_way(me) -> np.ndarray:
    """The direction a part is long in (its own coordinates): the one its faces look away from – the axis of a tube or a
    beam, whatever is bolted to it."""
    n = len(me.polygons)
    if not n:
        return np.array([1.0, 0.0, 0.0])
    N, A = np.empty(3 * n, np.float32), np.empty(n, np.float32)
    me.polygons.foreach_get("normal", N)
    me.polygons.foreach_get("area", A)
    N = N.reshape(-1, 3).astype(float)
    _w, v = np.linalg.eigh((N * A[:, None]).T @ N)
    return v[:, 0]


def _role(ob, drawn: dict) -> str:
    """What kind of part it is: by its name, else its look; the rope, drum and sheaves the app draws by what they are."""
    from . import build
    from ..core import materials_lib
    if ob.name in drawn:
        return drawn[ob.name]
    mat = ob.material_slots[0].material if ob.material_slots else None
    mid = str(mat.get("fr_material", "")) if mat is not None else ""
    metal = float((materials_lib.get(mid) or {}).get("metallic", 0.0)) if mid else 0.0
    return CO.role_of(ob.get(build.PROP_NAME) or ob.name, mid, metal)


# ---------------------------------------------------------------------------------------------------------------------
# a machine's choice

def level_of(root) -> str:
    return CO.clean(root.get(CO.CHOICE)) if root is not None else "NEW"


def _parts(scene, root) -> tuple:
    """(the machine's parts, {name: role} of the rope, drum and sheaves the app draws for a crane)."""
    from . import lifting, lifting_rig, lifting_rope, logic
    obs = [ob for ob in logic.descendants(root) if ob.type == "MESH" and lifting_rig.TAG not in ob]      # (the slings are the load's)
    drawn: dict = {}
    crane = lifting.crane_of_root(scene, root)
    if crane is not None:
        have = {ob.name for ob in obs}
        for r in crane.rope_objects:
            ob = r.obj
            if ob is None or ob.type != "MESH":
                continue
            drawn[ob.name] = "ROPE" if ob.name.startswith((lifting_rope.ROPE, lifting_rope.COIL)) else \
                "RING" if ob.name.startswith(lifting_rope.DRUM) else "SHEAVE"
            if ob.name not in have:
                obs.append(ob)
    return obs, drawn


def parts_of(scene, root) -> list:
    """The parts of a machine; a crane's hoist rope, sheaves and drum the app draws belong to it."""
    return _parts(scene, root)[0]


def _clean(ob) -> bool:
    if CO.USED not in ob:
        return False
    for k in CO.PROPS:
        if k in ob:
            del ob[k]
    ob.update_tag(refresh={"OBJECT"})
    return True


def _numbers(scene, root, obs, drawn, level) -> list:
    """(part, {property: three numbers}) for every part."""
    from . import build, logic
    memo: dict = {}
    ways: dict = {}
    up = np.array([0.0, 1.0, 0.0] if logic.up_axis_of(root) == "Y" else [0.0, 0.0, 1.0])
    back = None
    seats = []
    for ob in obs:
        if ob.name in drawn or ob.get(build.PROP_KIND) != "part":
            if back is None:
                back = np.linalg.inv(np.array(logic.world(root)))
            M = back @ np.array(logic.world(ob))
        else:
            M = _drawn_place(ob, root, memo)
        way = up @ M[:3, :3]                                  # a height is ``way`` · point + ``z``
        z = float(up @ M[:3, 3])
        box = np.array([c[:] for c in ob.bound_box]) @ way + z
        seats.append((way, z, float(box.min()), float(box.max())))
    low = min((s[2] for s, ob in zip(seats, obs) if ob.name not in drawn), default=0.0)
    high = max((s[3] for s, ob in zip(seats, obs) if ob.name not in drawn), default=0.0)
    size = CO.dirt_scale(high - low)
    out = []
    for ob, (way, z, lo, _hi) in zip(obs, seats):
        a = CO.amounts(_role(ob, drawn), level)
        v = CO.vectors(a)
        v[CO.UP] = tuple(float(x) for x in way)
        v[CO.AT] = (z - low, lo - low, size)
        if a["slide"] > 0.0:
            if ob.data.name not in ways:
                ways[ob.data.name] = long_way(ob.data)
            v[CO.ALONG] = tuple(float(x) * a["slide"] for x in ways[ob.data.name])
        else:
            v[CO.ALONG] = (0.0, 0.0, 0.0)
        out.append((ob, v))
    return out


def write(scene, root, obs, drawn, level: str) -> int:
    """The numbers on these parts, their materials ready for it. Returns how many parts changed."""
    if level == "NEW":
        return sum(_clean(ob) for ob in obs)
    n = 0
    mats: set = set()
    for ob, v in _numbers(scene, root, obs, drawn, level):
        mats |= materials_on(ob)
        changed = False
        for k, want in v.items():
            have = ob.get(k)
            if have is None or any(abs(x - y) > 1e-5 for x, y in zip(have, want)):
                ob[k] = want
                changed = True
        if changed:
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


def set_machine(scene, root, level: str) -> int:
    """New, Slightly worn or Worn out for a whole machine (its top object)."""
    level = CO.clean(level)
    if level == "NEW":
        if CO.CHOICE in root:
            del root[CO.CHOICE]
    else:
        root[CO.CHOICE] = level
    n = follow(scene, root)
    tidy()
    return n


def follow(scene, root) -> int:
    """Every part of the machine as its choice says: after new parts came (a reeved rope, a model update)."""
    level = level_of(root)
    obs, drawn = _parts(scene, root)
    if level == "NEW" and not any(CO.USED in ob for ob in obs):
        return 0
    return write(scene, root, obs, drawn, level)


# ---------------------------------------------------------------------------------------------------------------------
# the 3D page (``web3d.py``): no shader there – the look under the wear, and an even tone

def before(sock):
    """What feeds a shader's input under the wear: (the output linked there or None, the input that holds the value)."""
    if not sock.is_linked:
        return None, sock
    link = sock.links[0]
    n = link.from_node
    if n.name != NODE or n.bl_idname != "ShaderNodeGroup":
        return link.from_socket, sock
    src = n.inputs[link.from_socket.name]
    if not src.is_linked or (src.name == "Normal" and src.links[0].from_node.type == "NEW_GEOMETRY"):
        return None, src
    return src.links[0].from_socket, src


def web_tone(ob) -> tuple | None:
    """A worn part's even tone (``CO.average``), None for any other."""
    if not is_worn(ob):
        return None
    v = [*ob.get(CO.USED), *ob.get(CO.EDGE, (0.0,) * 3), *ob.get(CO.RUST, (0.0,) * 3)]
    a = dict(zip(("fade", "dirt", "dust", "edge", "scrape", "polish", "rust", "streak", "grease"), v))
    at = ob.get(CO.AT, (0.0, 0.0, 1.0))
    a["dirt"] *= max(0.0, min(1.0, (CO.DIRT_TOP + 0.4 - at[1] * at[2]) / CO.DIRT_TOP))      # none high up
    return CO.average(a)


def web_material(mat: dict, tone: tuple) -> dict:
    """The page's material in that tone (a copy)."""
    import copy
    brown, pale, metal, dull = tone
    out = copy.deepcopy(mat)
    pbr = out["pbrMetallicRoughness"]
    c = list(pbr.get("baseColorFactor", (1.0, 1.0, 1.0, 1.0)))
    earth, chalk = _lin((0.40, 0.32, 0.25)), _lin(CHALK)
    # a factor on a picture can only darken: there the chalk is left out
    c[:3] = [min(1.0, (x * (1 - pale) + chalk[k] * pale) * (1 - brown) + earth[k] * brown) if "baseColorTexture" not in pbr
             else x * (1 - brown + earth[k] * brown) for k, x in enumerate(c[:3])]
    pbr["baseColorFactor"] = c
    pbr["metallicFactor"] = float(pbr.get("metallicFactor", 1.0)) * metal
    if "metallicRoughnessTexture" not in pbr:
        r = float(pbr.get("roughnessFactor", 1.0))
        pbr["roughnessFactor"] = r + (0.85 - r) * dull if r < 0.85 else r
    coat = out.get("extensions", {}).get("KHR_materials_clearcoat")
    if coat is not None:
        coat["clearcoatFactor"] = float(coat["clearcoatFactor"]) * (1.0 - 0.9 * dull)
    return out
