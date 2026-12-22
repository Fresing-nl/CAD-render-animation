"""A crane's condition in the picture (task 0807c): New · Slightly worn · Worn out, per crane (``FRLiftCrane.condition``).

A placed crane shares its material groups with the whole project, so its wear cannot sit on the group: the user's own
machine would age with it. Instead a worn crane's parts wear a **twin** of their group's material ("FR <group> (worn)"):
a copy of it with the node group ``GROUP`` between the look and its shader. The twin holds no amounts – each part carries
its own two properties (``PROP_A`` = rust, mud, grease; ``PROP_B`` = chips, polish, fade; ``core/crane_wear.py`` says how
much of each a part gets by its name), so all conditions and all cranes share one twin per material.

``materials.assign`` gives a tagged part the twin whenever anything gives it its group's material (sorting, a changed
colour, a paint scheme); ``follow`` makes a twin again when its base material changed. Shader nodes only: Cycles and
EEVEE, scripts off (the bright edges need Cycles, as the Wear slider's do).

The drawn hoist rope has no long axis of its own that moves with it: its tube carries ``ROPE_ATTR`` = the metres from the
rope's fixed end (``lifting_rope._tube_tree``), so its rust travels with the rope as the hook goes up and down."""

from __future__ import annotations

import bpy

from ..core import crane_wear as CW

GROUP = "FR crane wear"
VERSION = 1                          # raise when the nodes change: group and twins are made again
PROP_VERSION = "fr_wear_version"
PROP_A, PROP_B = "fr_wear_a", "fr_wear_b"
SUFFIX = " (worn)"
OF, STAMP = "fr_worn_of", "fr_worn_stamp"
ROPE_ATTR = "fr_rope"                # POINT attribute (vector): (1 + metres from the fixed end, 0, 0)

INS = (("Colour", "NodeSocketColor"), ("Metallic", "NodeSocketFloat"), ("Roughness", "NodeSocketFloat"),
       ("Steel", "NodeSocketFloat"), ("Painted", "NodeSocketFloat"))
OUTS = (("Colour", "NodeSocketColor"), ("Metallic", "NodeSocketFloat"), ("Roughness", "NodeSocketFloat"),
        ("Height", "NodeSocketFloat"))


def node_group():
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.get(PROP_VERSION) == VERSION:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(GROUP, "ShaderNodeTree")
        for name, kind in INS:
            ng.interface.new_socket(name, in_out="INPUT", socket_type=kind)
        for name, kind in OUTS:
            ng.interface.new_socket(name, in_out="OUTPUT", socket_type=kind)
    ng.nodes.clear()
    _build(ng)
    ng[PROP_VERSION] = VERSION
    return ng


def _build(ng) -> None:
    from . import marine_looks, rust as rs
    from .materials import AX_HI, AX_LO, _below_top, _Nodes
    b = _Nodes(ng)
    gin, gout = b.node("NodeGroupInput", -3400, 0), b.node("NodeGroupOutput", 1800, 0)
    col, metal, rough = gin.outputs["Colour"], gin.outputs["Metallic"], gin.outputs["Roughness"]
    steel, painted = gin.outputs["Steel"], gin.outputs["Painted"]
    bare_in = b.math("SUBTRACT", steel, painted, x=-3200, y=300, clamp=True)

    def split(v, x, y):
        n = b.node("ShaderNodeSeparateXYZ", x, y)
        b.put(n.inputs[0], v)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    a_rust, a_mud, a_grease = split(b.attr(PROP_A), -3200, -200)
    a_chips, a_polish, a_fade = split(b.attr(PROP_B), -3200, -400)
    a_rust, a_chips, a_polish = (b.math("MULTIPLY", v, steel, x=-3000, y=-200 - 100 * i)
                                 for i, v in enumerate((a_rust, a_chips, a_polish)))

    # where a point is: the part's own coordinates, shifted per part (300 track shoes are one mesh); a rope: along it
    info = b.node("ShaderNodeObjectInfo", -3200, 800)
    rnd = info.outputs["Random"]
    rope = b.node("ShaderNodeAttribute", -3200, 1100)
    rope.attribute_name = ROPE_ATTR
    is_rope = b.math("GREATER_THAN", b.vmath("LENGTH", rope.outputs["Vector"], x=-3000, y=1100), 0.5, x=-2850, y=1100)
    shift = b.node("ShaderNodeCombineXYZ", -3000, 800)
    for i, k in enumerate((37.0, 53.0, 71.0)):
        b.put(shift.inputs[i], b.math("MULTIPLY", rnd, k, x=-3100, y=900 - 60 * i))
    here = b.vmath("ADD", b.coord(), shift.outputs[0], x=-2850, y=800)
    p = b.node("ShaderNodeMix", -2650, 900)
    p.data_type = "VECTOR"
    b.put(p.inputs[0], is_rope)
    b.put(p.inputs[4], here)
    b.put(p.inputs[5], rope.outputs["Vector"])
    P = p.outputs[1]
    big = b.noise(P, 0.9, 3.0, x=-2400, y=1000)              # metres: sun, stains
    mid = b.noise(P, 6.0, 6.0, x=-2400, y=800)               # decimetres: chips and rust come in clusters
    fine = b.noise(P, 48.0, 5.0, x=-2400, y=600)             # centimetres: their ragged edges
    mid2 = b.noise(b.vmath("ADD", P, (11.3, 5.1, 7.7), x=-2550, y=400), 3.2, 7.0, x=-2400, y=400)

    geo = b.node("ShaderNodeNewGeometry", -2400, -900)
    nz = split(geo.outputs["Normal"], -2200, -900)[2]
    on_top = b.map(nz, 0.6, 0.95, 0.0, 1.0, x=-2050, y=-900)
    bev = b.node("ShaderNodeBevel", -2400, -1150, Radius=0.012)
    bev.samples = 4
    edge = b.math("SUBTRACT", 1.0, b.vmath("DOT_PRODUCT", bev.outputs["Normal"], geo.outputs["Normal"],
                                         x=-2200, y=-1150), x=-2050, y=-1150)
    edge = b.map(edge, 0.004, 0.08, 0.0, 1.0, x=-1900, y=-1150)

    def mask(v, amount, lo0, lo1, width, x, y):
        """1 where ``v`` is above a limit that goes from ``lo0`` (amount 0) to ``lo1`` (amount 1); 0 at amount 0."""
        lim = b.map(amount, 0.0, 1.0, lo0, lo1, x=x, y=y - 100)
        m = b.math("DIVIDE", b.math("SUBTRACT", v, lim, x=x + 150, y=y), width, x=x + 300, y=y, clamp=True)
        return b.math("MULTIPLY", m, b.math("GREATER_THAN", amount, 0.001, x=x + 300, y=y - 100), x=x + 450, y=y)

    def put(m, c, me, ro, state, x, y):
        c0, m0, r0 = state
        return (b.mix("RGBA", m, c0, c, x=x, y=y), b.mix("FLOAT", m, m0, me, x=x, y=y - 200),
                b.mix("FLOAT", m, r0, ro, x=x, y=y - 350))

    st = (col, metal, rough)
    # 1 the sun: paler, chalky, in big soft patches; parts of one crane differ a little (sections are swapped)
    f = b.math("MULTIPLY", a_fade, b.map(big, 0.3, 0.7, 0.35, 1.0, x=-1900, y=1000), x=-1700, y=1000, clamp=True)
    hsv = b.node("ShaderNodeHueSaturation", -1700, 1200, Saturation=0.62, Value=1.0)
    b.put(hsv.inputs["Color"], st[0])
    pale = b.mix("RGBA", 0.16, hsv.outputs[0], (0.62, 0.60, 0.56, 1.0), x=-1500, y=1200)
    st = (b.mix("RGBA", f, st[0], pale, x=-1300, y=1100), st[1],
          b.math("ADD", st[2], b.math("MULTIPLY", f, 0.28, x=-1500, y=900), x=-1300, y=900, clamp=True))
    tone = b.node("ShaderNodeHueSaturation", -1150, 1100)
    b.put(tone.inputs["Value"], b.math("ADD", 1.0, b.math("MULTIPLY", b.math("SUBTRACT", rnd, 0.6, x=-1450, y=700),
                                                       b.math("MULTIPLY", a_fade, 0.22, x=-1450, y=600), x=-1300,
                                                       y=700), x=-1150, y=800))
    b.put(tone.inputs["Color"], st[0])
    st = (tone.outputs[0], st[1], st[2])

    # 2 chips: at edges first, in clusters; dark steel, soon rusty
    rust_col = b.mix("RGBA", b.map(mid2, 0.35, 0.65, 0.05, 0.45, x=-1500, y=-1350), rs.color(b, 260.0, x=-1500, y=-1500),
                     (0.36, 0.125, 0.035, 1.0), x=-1350, y=-1500)              # fresh rust is more orange than old
    cl = b.math("ADD", b.math("MULTIPLY", mid, 0.55, x=-2050, y=700), b.math("MULTIPLY", fine, 0.45, x=-2050, y=600),
                x=-1900, y=650)
    ragged = b.math("ADD", cl, b.math("MULTIPLY", edge, 0.17, x=-1750, y=500), x=-1750, y=600)
    chip = b.math("MULTIPLY", mask(ragged, a_chips, 0.74, 0.575, 0.012, -1600, 500), painted, x=-1000, y=500)
    chip_col = b.mix("RGBA", b.map(a_rust, 0.0, 0.5, 0.15, 0.85, x=-1150, y=300), (0.17, 0.165, 0.16, 1.0), rust_col,
                     x=-1000, y=300)
    st = put(chip, chip_col, 0.25, 0.62, st, -850, 500)

    # 3 rust: a soft stain, the patch in it, and streaks that run down upright faces
    rv = b.math("ADD", b.math("ADD", b.math("MULTIPLY", mid2, 0.72, x=-2050, y=300),
                              b.math("MULTIPLY", fine, 0.28, x=-2050, y=200), x=-1900, y=250),
                b.math("MULTIPLY", edge, 0.08, x=-1900, y=150), x=-1750, y=250)
    rv = b.math("ADD", rv, b.math("MULTIPLY", bare_in, 0.05, x=-1750, y=100), x=-1600, y=250)   # bare steel first
    stain = b.math("MULTIPLY", mask(rv, a_rust, 0.70, 0.40, 0.10, -1600, 0), 0.55, x=-1000, y=0)
    patch = mask(rv, a_rust, 0.76, 0.46, 0.03, -1600, -250)
    st = (b.mix("RGBA", stain, st[0], rust_col, x=-600, y=300), b.mix("FLOAT", stain, st[1], 0.1, x=-600, y=100),
          b.mix("FLOAT", stain, st[2], 0.75, x=-600, y=-50))
    st = put(patch, rust_col, 0.0, 0.88, st, -450, 300)
    up = marine_looks._up(b, -2800, -1700)
    lines = marine_looks._lines(b, up, 22.0, 0.55, 0.50, 0.68, -2600, -1700)
    upright = marine_looks._upright(b, -2600, -2200)
    where = b.map(mid2, 0.42, 0.60, 0.0, 1.0, x=-1700, y=-1800)
    run = b.math("MULTIPLY", b.math("MULTIPLY", lines, upright, x=-1600, y=-1700), where, x=-1450, y=-1700)
    run = b.math("MULTIPLY", run, b.math("SUBTRACT", 1.0, is_rope, x=-1450, y=-1900), x=-1300, y=-1700)
    run_r = b.math("MULTIPLY", run, b.math("MULTIPLY", a_rust, 0.95, x=-1300, y=-1900), x=-1150, y=-1700, clamp=True)
    st = put(run_r, rust_col, 0.0, 0.8, st, -300, 300)
    dirt_run = b.math("MULTIPLY", b.math("MULTIPLY", lines, upright, x=-1300, y=-2050),
                      b.math("MULTIPLY", a_fade, 0.35, x=-1300, y=-2200), x=-1150, y=-2050, clamp=True)
    st = put(dirt_run, (0.07, 0.062, 0.052, 1.0), 0.0, 0.8, st, -150, 300)

    # 4 grease: dark, still a little shiny, with dust in it
    gv = b.math("ADD", b.math("MULTIPLY", big, 0.45, x=-2050, y=-300), b.math("MULTIPLY", mid, 0.55, x=-2050, y=-400),
                x=-1900, y=-350)
    grease = b.math("MULTIPLY", mask(gv, a_grease, 0.72, 0.36, 0.14, -1600, -500), 0.88, x=-1000, y=-500)
    st = put(grease, (0.022, 0.019, 0.016, 1.0), 0.1, b.map(fine, 0.3, 0.7, 0.3, 0.65, x=-300, y=-300), st, 0, 300)

    # 5 mud and dust: from the part's foot up, and lying on top faces
    below = _below_top(b, up, -2600, -2600)
    lo, hi = b.attr(AX_LO), b.attr(AX_HI)
    tall = b.math("ABSOLUTE", b.vmath("DOT_PRODUCT", b.vmath("SUBTRACT", hi, lo, x=-2600, y=-2900), up, x=-2450, y=-2900),
                  x=-2300, y=-2900)
    foot = b.math("SUBTRACT", tall, below, x=-2100, y=-2700)               # metres above the part's foot
    low = b.map(foot, 0.0, 1.1, 0.16, 0.0, x=-1950, y=-2700)
    mv = b.math("ADD", b.math("MULTIPLY", mid2, 0.6, x=-1950, y=-2500), b.math("MULTIPLY", fine, 0.4, x=-1950, y=-2600),
                x=-1800, y=-2500)
    mv = b.math("ADD", b.math("ADD", mv, low, x=-1650, y=-2500), b.math("MULTIPLY", on_top, 0.06, x=-1650, y=-2650),
                x=-1500, y=-2500)
    mud = mask(mv, a_mud, 0.80, 0.42, 0.10, -1350, -2500)
    dust = b.math("MULTIPLY", b.math("MULTIPLY", on_top, a_mud, x=-1350, y=-2800), 0.45, x=-1200, y=-2800)
    mud = b.math("MAXIMUM", b.math("MULTIPLY", mud, 0.92, x=-850, y=-2500), dust, x=-700, y=-2500)
    mud_col = b.mix("RGBA", b.map(big, 0.3, 0.7, 0.0, 1.0, x=-850, y=-2700), (0.15, 0.108, 0.068, 1.0),
                    (0.30, 0.235, 0.16, 1.0), x=-700, y=-2700)
    st = put(mud, mud_col, 0.0, 0.93, st, 200, 300)

    # 6 rubbed bright: edges that run on something, through mud and rust
    pol = b.math("MULTIPLY", b.math("MULTIPLY", edge, b.map(fine, 0.36, 0.5, 0.0, 1.0, x=-600, y=-900), x=-450, y=-900),
                 a_polish, x=-300, y=-900, clamp=True)
    st = put(pol, (0.50, 0.49, 0.47, 1.0), 1.0, 0.26, st, 450, 300)

    height = b.math("SUBTRACT", b.math("ADD", b.math("MULTIPLY", mud, fine, x=700, y=-500),
                                       b.math("MULTIPLY", patch, 0.35, x=700, y=-650), x=850, y=-500),
                    b.math("MULTIPLY", chip, 0.3, x=850, y=-650), x=1000, y=-500)
    for name, v in zip(("Colour", "Metallic", "Roughness"), st):
        b.put(gout.inputs[name], v)
    b.put(gout.inputs["Height"], height)


# ---------------------------------------------------------------------------------------------------------------------
# the twins

def is_twin(mat) -> bool:
    return mat is not None and mat.get(OF) is not None


def _stamp(mat) -> str:
    return "|".join(str(mat.get(k, "")) for k in ("fr_material", "fr_color", "fr_wear", "fr_rust", "fr_finish_set",
                                                   "fr_adjust", "fr_look_version", "fr_look_src", "fr_own")) + f"|{VERSION}"


def _takes_wear(mat) -> bool:
    """Glass and lights stay clean, a material the user made himself is his."""
    from ..core import materials_lib
    from . import materials
    if mat is None or mat.node_tree is None or materials.is_own_material(mat):
        return False
    spec = materials_lib.get(str(mat.get("fr_material", ""))) or {}
    return not spec.get("transmission") and not spec.get("emission")


def twin(mat):
    """The worn twin of a material (made, or made again when the material changed); the material itself when it takes no
    wear."""
    if is_twin(mat) or not _takes_wear(mat):
        return mat
    tw = bpy.data.materials.get(mat.name + SUFFIX)
    if tw is not None and tw.get(OF) == mat.name and tw.get(STAMP) == _stamp(mat):
        return tw
    return _make(mat, tw if tw is not None and is_twin(tw) else None)


def _make(mat, old=None):
    from . import materials
    new = mat.copy()
    new.use_fake_user = False
    nt = new.node_tree
    kind = materials.rust_kind_of(str(mat.get("fr_material", "")))
    ng = node_group()
    for bsdf in [n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"]:
        n = nt.nodes.new("ShaderNodeGroup")
        n.node_tree = ng
        n.name = n.label = GROUP
        n.location = (bsdf.location.x - 220, bsdf.location.y - 500)
        n.inputs["Steel"].default_value = 1.0 if kind else 0.0
        n.inputs["Painted"].default_value = 1.0 if kind == "PAINTED" else 0.0
        for name, sock in (("Colour", "Base Color"), ("Metallic", "Metallic"), ("Roughness", "Roughness")):
            s = bsdf.inputs[sock]
            if s.is_linked:
                nt.links.new(s.links[0].from_socket, n.inputs[name])
            else:
                n.inputs[name].default_value = s.default_value
            nt.links.new(n.outputs[name], s)
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (bsdf.location.x - 220, bsdf.location.y - 800)
        bump.inputs["Strength"].default_value = 0.6
        bump.inputs["Distance"].default_value = 0.004
        nt.links.new(n.outputs["Height"], bump.inputs["Height"])
        if bsdf.inputs["Normal"].is_linked:
            nt.links.new(bsdf.inputs["Normal"].links[0].from_socket, bump.inputs["Normal"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        coat = bsdf.inputs.get("Coat Weight")        # a gloss coat over rust and mud would shine like glass
        if coat is not None and not coat.is_linked:
            coat.default_value = 0.0
    new[OF], new[STAMP] = mat.name, _stamp(mat)
    name = mat.name + SUFFIX
    if old is not None:
        _keep_wraps(old, new)
        old.user_remap(new)
        old.name = name + " (old)"
        bpy.data.materials.remove(old)
    new.name = name
    return new


def _keep_wraps(old, new) -> None:
    """Wet / snow, a cutaway and a fade sit on the materials in use: a twin made again keeps them."""
    if old.get("fr_weather_wrap") and not new.get("fr_weather_wrap"):
        from . import weather_look
        weather_look.wrap(new)
    if old.get("fr_section_wrap") and not new.get("fr_section_wrap"):
        from . import section
        section.wrap(new)
    if old.get("fr_fade_wrap") and not new.get("fr_fade_wrap"):
        from . import fade
        fade.wrap(new)


def follow(mat) -> None:
    """A group's material changed (its colour, a slider): its twin is made again, when it has one."""
    if mat is None or is_twin(mat):
        return
    tw = bpy.data.materials.get(mat.name + SUFFIX)
    if is_twin(tw):
        twin(mat)


def renamed(old: str, new: str) -> None:
    """A group was renamed and its material with it: the twin too."""
    tw = bpy.data.materials.get(old + SUFFIX)
    if is_twin(tw):
        tw.name = new + SUFFIX
        tw[OF] = new


def for_part(ob, mat):
    """What ``materials.assign`` gives a part instead of ``mat``: the twin on a worn crane's part."""
    return twin(mat) if PROP_A in ob else mat


# ---------------------------------------------------------------------------------------------------------------------
# a crane

def _parts(crane) -> list:
    """(object, name) of the crane's parts and of its drawn rope, sheaves and drum."""
    from . import build, lifting, lifting_rope
    out = []
    for ob in lifting.own_objects(crane.root) if crane.root is not None else []:
        if ob.type == "MESH" and ob.get(build.PROP_KIND) == "part":
            out.append((ob, str(ob.get(build.PROP_NAME, ob.name))))
    for r in crane.rope_objects:
        ob = r.obj
        if ob is None or ob.type != "MESH":
            continue
        n = ob.name
        out.append((ob, "HOIST ROPE" if n.startswith((lifting_rope.ROPE, lifting_rope.COIL)) else
                    "HOIST WINCH DRUM" if n.startswith(lifting_rope.DRUM) else "HEAD SHEAVE"))
    return out


def _base_of(ob, mat):
    """The clean material of a twin (made again from the part's group when nothing used it any more)."""
    from . import build, materials
    base = bpy.data.materials.get(str(mat.get(OF, "")))
    if base is not None:
        return base
    g = ob.users_scene[0].fresing.groups.get(str(ob.get(build.PROP_GROUP, ""))) if ob.users_scene else None
    if g is not None:
        return materials.group_material(g)
    return ob.data.materials[0] if len(ob.data.materials) else None


def apply(crane) -> int:
    """Give a crane's parts their condition's look; the parts changed. Runs again safely (after reeving the rope)."""
    cond = crane.condition
    n = 0
    seen: dict = {}
    for ob, name in _parts(crane):
        if cond == CW.NEW:
            if PROP_A not in ob:
                continue
            del ob[PROP_A]
            if PROP_B in ob:
                del ob[PROP_B]
        else:
            if name not in seen:
                seen[name] = CW.vectors(CW.amounts(name, cond))
            a, b = seen[name]
            if tuple(round(v, 4) for v in ob.get(PROP_A, ())) == a and tuple(round(v, 4) for v in ob.get(PROP_B, ())) == b:
                pass
            else:
                ob[PROP_A], ob[PROP_B] = a, b
        for slot in ob.material_slots:
            mat = slot.material
            if mat is None:
                continue
            want = _base_of(ob, mat) if cond == CW.NEW and is_twin(mat) else twin(mat) if cond != CW.NEW else mat
            if want is not None and want is not mat:
                if slot.link != "OBJECT":            # (the rope's own objects: their mesh keeps the clean look)
                    slot.link = "OBJECT"
                slot.material = want
        ob.update_tag(refresh={"OBJECT"})
        n += 1
    return n
