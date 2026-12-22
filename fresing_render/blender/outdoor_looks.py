"""The materials of the outdoor backgrounds (task 0638): the open ground, far trees, the ship's paint, the quay.

``surroundings._make`` asks here for the keys in ``KEYS``. The ground's colours are ``core/ground_looks``' own, so the
horizon's grass is the terrain's grass. What makes the ground end nowhere is the **haze**: far off it turns into the
sky seen just above the horizon in the same direction (a mirror whose normal is worked out per ray), so it fits any
sky, weather or photo without knowing its colour; rays going up through the far hills see the sky itself.
"""

from __future__ import annotations

import bpy

from ..core import ground_looks as G
from . import floor_looks as F

KEYS = ("open_ground", "far_trees", "riprap", "hull_sea", "hull_red_sea", "hull_boot", "ship_white", "deck_sea", "line_worn",
        "quay_used", "quay_wall", "rope", "raft", "lifeboat", "roof_out", "gate", "plinth")
POROUS = {"open_ground": 0.5, "riprap": 0.45, "deck_sea": 0.45, "quay_used": 0.55, "quay_wall": 0.5, "far_trees": 0.3,
          "rope": 0.5, "plinth": 0.5}
HAZE = "FR_env haze"
HAZE_VERSION = 1
HAZE_FROM, HAZE_FULL = 250.0, 2500.0       # m from the camera
HOLE = "fr_hole"                            # the terrain's place (half sizes; "_at" its middle; "_tint" its border's colour)
PAD = "fr_pad"                              # on the ground object: half sizes of the gravel pad and its middle


def _haze_group(eevee: bool = False) -> bpy.types.ShaderNodeTree:
    """The haze. Cycles sends the ray on (Ray Portal); ``eevee``: that engine has none, there a mirror shows the sky."""
    name = HAZE + (" EEVEE" if eevee else "")
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get("fr_v") == HAZE_VERSION:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
        ng.interface.new_socket("Shader", in_out="INPUT", socket_type="NodeSocketShader")
        ng.interface.new_socket("Shader", in_out="OUTPUT", socket_type="NodeSocketShader")
    from .surroundings import _NT
    t = _NT(None, ng)
    b = F._B(t)
    gi, go = t.node("NodeGroupInput"), t.node("NodeGroupOutput")
    d = t.node("ShaderNodeCameraData").outputs["View Distance"]
    f = b.m("POWER", b.step(d, HAZE_FROM, HAZE_FULL, smooth=False), 0.85)
    lp = t.node("ShaderNodeLightPath")
    f = b.mul(f, b.mx(lp.outputs["Is Camera Ray"], lp.outputs["Is Transmission Ray"], lp.outputs["Is Shadow Ray"]))
    inc = t.node("ShaderNodeNewGeometry").outputs["Incoming"]
    ix, iy, iz = b.xyz(inc)
    up = b.m("LESS_THAN", iz, 0.0)                               # the ray goes up: what is behind is the sky
    f = b.mx(f, b.mul(lp.outputs["Is Glossy Ray"], up))          # (the haze's own mirror never meets hills or trees)
    flat = b.vec("NORMALIZE", b.combine(b.mul(ix, -1.0), b.mul(iy, -1.0), 0.02))
    if eevee:
        mirror = t.node("ShaderNodeBsdfAnisotropic")
        b.put(mirror.inputs["Roughness"], 0.0)
        b.put(mirror.inputs["Color"], (1.0, 1.0, 1.0, 1.0))
        t.link(b.vec("NORMALIZE", b.vec("ADD", flat, inc)), mirror.inputs["Normal"])
    else:
        mirror = t.node("ShaderNodeBsdfRayPortal")               # on from far above the ground, just over the horizon
        b.put(mirror.inputs["Color"], (1.0, 1.0, 1.0, 1.0))
        t.link(b.vec("ADD", t.node("ShaderNodeNewGeometry").outputs["Position"], b.combine(0.0, 0.0, 4000.0)),
               mirror.inputs["Position"])
        t.link(flat, mirror.inputs["Direction"])
    clear = t.node("ShaderNodeBsdfTransparent")
    far = t.node("ShaderNodeMixShader")
    t.link(up, far.inputs[0])
    t.link(mirror.outputs[0], far.inputs[1])
    t.link(clear.outputs[0], far.inputs[2])
    mix = t.node("ShaderNodeMixShader")
    t.link(f, mix.inputs[0])
    t.link(gi.outputs[0], mix.inputs[1])
    t.link(far.outputs[0], mix.inputs[2])
    t.link(mix.outputs[0], go.inputs[0])
    ng["fr_v"] = HAZE_VERSION
    return ng


def _hazed(t, shader):
    """``shader`` with the haze over it; its twin for EEVEE waits on ``t`` for :func:`second_output`."""
    out = []
    for eevee in (False, True):
        n = t.node("ShaderNodeGroup")
        n.node_tree = _haze_group(eevee)
        t.link(shader, n.inputs[0])
        out.append(n.outputs[0])
    t.eevee_shader = out[1]
    return out[0]


def second_output(t) -> None:
    """The EEVEE output of a hazed look, beside the one ``surroundings._output`` made (now Cycles' own)."""
    eevee = getattr(t, "eevee_shader", None)
    if eevee is None:
        return
    for n in t.nt.nodes:
        if n.bl_idname == "ShaderNodeOutputMaterial":
            n.target = "CYCLES"
    out = t.node("ShaderNodeOutputMaterial")
    out.target = "EEVEE"
    t.link(eevee, out.inputs["Surface"])


def _diffuse(t, b, color):
    d = t.node("ShaderNodeBsdfDiffuse")
    b.put(d.inputs["Color"], (*color, 1.0) if isinstance(color, tuple) and len(color) == 3 else color)
    return d.outputs[0]


def _bumped(t, b, height, strength=1.0):
    n = t.node("ShaderNodeBump", Distance=1.0)
    b.put(n.inputs["Strength"], strength)
    b.put(n.inputs["Height"], height)
    return n.outputs["Normal"]


def _cells(t, b, vec, scale):
    """Voronoi cells: (distance to the middle, a random number per cell)."""
    n = t.node("ShaderNodeTexVoronoi")
    n.voronoi_dimensions = "2D"
    b.put(n.inputs["Vector"], vec)
    b.put(n.inputs["Scale"], scale)
    sep = t.node("ShaderNodeSeparateColor")
    t.link(n.outputs["Color"], sep.inputs[0])
    return n.outputs["Distance"], sep.outputs[0]


def _ground(t):
    """Grass and fields to the horizon, a gravel pad with a ragged edge round the machine, a track that leaves it.
    Patterns from centimetres to hundreds of metres: no size repeats, so nothing tiles from any height."""
    b = F._B(t)
    p = t.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, _z = b.xyz(p)
    d = t.node("ShaderNodeCameraData").outputs["View Distance"]
    close = b.step(d, 12.0, 70.0, 1.0, 0.0)
    grass, gravel, mud = (G.look("ground:" + k) for k in ("grass", "gravel", "mud"))
    n_huge = b.noise(p, 1 / 170.0, 2.0)
    n_big = b.noise(p, 1 / 23.0, 2.0)
    n_mid = b.noise(p, 1 / 2.3, 3.0)
    n_fine = b.noise(p, 17.0, 1.0)
    # grass: two greens, dry patches, fields of other crops further off
    base = b.mix(b.step(b.m("MULTIPLY_ADD", n_big, 0.55, b.mul(n_mid, 0.45)), 0.33, 0.67), F._scaled(grass["a"], 0.62), F._scaled(grass["b"], 0.72))
    dry = b.mul(b.step(b.m("MULTIPLY_ADD", n_huge, 0.6, b.mul(n_mid, 0.4)), 0.52, 0.72), 0.5)
    base = b.mix(dry, base, (0.165, 0.145, 0.058))
    warp = b.vec("ADD", p, b.combine(b.mul(n_huge, 90.0), b.mul(n_big, 9.0)))
    _dist, crop = _cells(t, b, warp, 1 / 210.0)
    r = b.vec("LENGTH", p)
    field = b.mul(b.step(r, 90.0, 260.0), 0.8)
    crops = b.mix(b.step(crop, 0.28, 0.34), (0.036, 0.070, 0.018), b.mix(b.step(crop, 0.62, 0.68), (0.095, 0.125, 0.038),
                                                                         (0.21, 0.175, 0.08)))
    base = b.mix(field, base, crops)
    tuft = b.noise(p, 0.9, 3.0, 0.8)                             # clumps, still seen from a crane
    base = b.mix(b.mul(b.step(tuft, 0.32, 0.70), b.step(d, 60.0, 420.0, 0.45, 0.10)), base, F._scaled(grass["a"], 0.42))
    blades = b.mul(b.step(n_fine, 0.35, 0.68), close)
    base = b.mix(b.mul(blades, 0.6), base, F._scaled(grass["a"], 0.35))
    base = b.mix(0.34, base, (0.085, 0.085, 0.052))              # (grass seen in the open is greyer than its blades)

    def value(name):
        at = t.node("ShaderNodeAttribute")
        at.attribute_type, at.attribute_name = "OBJECT", name
        return at.outputs["Vector"]

    def outside(name):
        """Metres to a rectangle kept on the object, and its half length (0: there is none)."""
        hx, hy, _ = b.xyz(value(name))
        mx, my, _ = b.xyz(value(name + "_at"))
        qx, qy = b.sub(b.m("ABSOLUTE", b.sub(x, mx)), hx), b.sub(b.m("ABSOLUTE", b.sub(y, my)), hy)
        return b.vec("LENGTH", b.combine(b.mx(qx, 0.0), b.mx(qy, 0.0))), hx

    # beside a terrain: its border's colour, going over into the ground's own within some 60 m
    away, there = outside(HOLE)
    near = b.mul(b.step(b.m("MULTIPLY_ADD", n_big, 50.0, away), 25.0, 95.0, 1.0, 0.0), b.m("GREATER_THAN", there, 0.0))
    base = b.mix(near, base, value(HOLE + "_tint"))
    # the pad: distance to its rounded rectangle, ragged by two noises
    out, hx = outside(PAD)
    edge = b.add(out, b.m("MULTIPLY_ADD", n_mid, 3.2, b.m("MULTIPLY_ADD", n_big, 6.0, -4.6)))
    pad = b.mul(b.step(edge, 0.2, 1.7, 1.0, 0.0), b.m("GREATER_THAN", hx, 0.0))
    # the track: along -x, wandering, two worn ruts
    yc = b.mul(b.m("SINE", b.mul(x, 1 / 74.0)), 13.0)
    off = b.m("ABSOLUTE", b.sub(y, yc))
    track = b.mul(b.step(b.add(off, b.mul(n_mid, 1.6)), 2.4, 3.6, 1.0, 0.0), b.m("LESS_THAN", x, 0.0))
    track = b.mul(track, b.m("GREATER_THAN", hx, 0.0))
    rut = b.step(b.m("ABSOLUTE", b.sub(off, 0.95)), 0.22, 0.5, 1.0, 0.0)
    stony = b.mx(pad, b.mul(track, b.m("MULTIPLY_ADD", rut, 0.45, 0.5)))
    # gravel: every stone its own grey; far off its mean, worn darker where it is driven on
    _sd, sr = _cells(t, b, p, 1 / 0.045)
    stone = b.mix(b.mul(b.sub(1.0, sr), close), gravel["b"], F._scaled(gravel["a"], 0.62))
    stone = b.mix(b.step(b.m("MULTIPLY_ADD", n_big, 0.6, b.mul(n_mid, 0.4)), 0.40, 0.62), stone, b.mix(0.5, stone, gravel["a"]))
    dirt = b.mul(b.step(b.m("MULTIPLY_ADD", n_big, 0.5, b.mul(n_mid, 0.5)), 0.48, 0.90), 0.45)
    stone = b.mix(dirt, stone, F._scaled(mud["b"], 1.15))
    stone = F_scaled(b, stone, 0.52)
    rim = b.mul(b.mul(stony, b.sub(1.0, stony)), 3.0)
    col = b.mix(stony, base, stone)
    col = b.mix(b.m("MINIMUM", rim, 0.6), col, F._scaled(mud["a"], 1.1))
    # (no Bump node – it works its height out three times – and no gloss: grass and gravel have none, and a plain
    # diffuse keeps a picture that is mostly ground within 1.3 x the grey plane's time; the wet look is Weather's own)
    full = _diffuse(t, b, col)
    plain = _diffuse(t, b, b.mix(pad, F._scaled(grass["b"], 0.55), F._scaled(gravel["a"], 0.62)))
    return _hazed(t, F._only_seen(t, b, full, plain))


def F_scaled(b, color, k):
    """A colour socket times a number."""
    v = b.vec("SCALE", color, scale=k)
    return v


def _worn_paint(t, colour, rust: float, rough: float, salt: bool = False, seams: tuple = (6.0, 2.2)):
    """Ship's paint after some seasons: faded, rust running down from the edges, plate seams, salt near the water."""
    from .surroundings import _lines
    b = F._B(t)
    p = t.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, z = b.xyz(p)
    along = b.m("MULTIPLY_ADD", y, 0.9, x)                       # (the patterns are flat: along the side and up it)
    p = b.combine(along, z)
    n_big = b.noise(p, 0.16, 3.0)
    streak = b.noise(b.combine(b.mul(along, 1.9), b.mul(z, 0.13)), 1.0, 4.0, 0.62)
    grit = b.noise(p, 7.0, 3.0)
    col = b.mix(b.step(n_big, 0.3, 0.72), F._scaled(colour, 0.82), tuple(c * 0.9 + 0.028 for c in colour))
    r = b.mul(b.step(b.m("MULTIPLY_ADD", streak, 0.78, b.mul(n_big, 0.22)), 0.60, 0.74), rust)
    col = b.mix(b.mul(r, b.m("MULTIPLY_ADD", grit, 0.8, 0.35)), col, (0.17, 0.062, 0.022))
    if salt:
        low = b.mul(b.step(b.m("MULTIPLY_ADD", streak, 1.5, z), -2.3, -0.4, 1.0, 0.0), 0.28)
        col = b.mix(low, col, (0.36, 0.38, 0.37))
    seam = _lines(t, seams[0], 0.0, 0.03, axis_z=seams[1])
    normal = _bumped(t, b, b.m("MULTIPLY_ADD", seam, 0.006, b.mul(b.noise(p, 0.55, 1.0), 0.03)))
    return F._principled(t, b, col, b.lerp(r, b.m("MULTIPLY_ADD", n_big, 0.2, rough - 0.1), 0.85), normal=normal)


def _deck(t):
    """Painted steel deck: seams between the plates, paint worn to rust in patches, damp darker spots."""
    from .surroundings import _lines
    b = F._B(t)
    p = t.node("ShaderNodeTexCoord").outputs["Object"]
    n_big, n_mid, grit = b.noise(p, 0.11, 3.0), b.noise(p, 1.1, 4.0, 0.62), b.noise(p, 55.0, 1.0)
    base = F.srgb(0.33, 0.38, 0.36)
    col = b.mix(b.step(b.m("MULTIPLY_ADD", n_big, 0.6, b.mul(n_mid, 0.4)), 0.32, 0.7), F._scaled(base, 0.62), F._scaled(base, 1.18))
    worn = b.step(b.m("MULTIPLY_ADD", n_mid, 0.62, b.mul(n_big, 0.38)), 0.575, 0.66)
    col = b.mix(b.mul(worn, 0.7), col, b.mix(grit, (0.115, 0.05, 0.024), (0.20, 0.105, 0.055)))
    seams = _lines(t, 6.0, 2.4, 0.03)
    col = b.mix(b.mul(seams, 0.5), col, F._scaled(base, 0.3))
    wet = b.step(b.m("MULTIPLY_ADD", n_big, 0.75, b.mul(n_mid, 0.25)), 0.60, 0.70)
    rough = b.lerp(b.mul(wet, 0.7), 0.78, 0.25)
    col = b.mix(b.mul(wet, 0.35), col, F._scaled(base, 0.35))
    normal = _bumped(t, b, b.m("MULTIPLY_ADD", seams, 0.004, b.mul(grit, 0.0012)))
    return F._principled(t, b, col, rough, normal=normal)


def _quay(t):
    """The quay's concrete: slabs with joints, tyre-dark lanes along the edge, repaired patches, oil and rain stains.
    (A few big patterns of its own: ``floor_looks.used_floor`` made a quay picture 1.5 x slower for detail that a
    hall's floor needs at two metres and a quay does not.)"""
    from .surroundings import _lines
    b = F._B(t)
    p = t.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, _z = b.xyz(p)
    base = F.srgb(0.47, 0.475, 0.46)
    n_big, n_mid, grit = b.noise(p, 0.10, 2.0), b.noise(p, 1.15, 2.0, 0.62), b.noise(p, 60.0, 0.0)
    cloud = b.m("MULTIPLY_ADD", n_big, 0.6, b.mul(n_mid, 0.4))
    col = b.mix(b.step(cloud, 0.34, 0.66), F._scaled(base, 0.72), F._scaled(base, 1.08))
    _d, slab = _cells(t, b, b.combine(b.mul(x, 1 / 7.0), b.mul(y, 1 / 5.0)), 1.0)        # patches cast again
    col = b.mix(b.mul(b.m("GREATER_THAN", slab, 0.86), b.step(n_mid, 0.30, 0.36)), col, F._scaled(base, 1.22))
    lanes = b.noise(b.combine(b.mul(x, 0.012), b.mul(y, 0.55)), 1.0, 1.0)                 # where the trucks drive
    lane = b.mul(b.step(lanes, 0.52, 0.68), b.step(n_mid, 0.25, 0.6, 0.4, 1.0))
    col = b.mix(b.mul(lane, 0.55), col, F._scaled(base, 0.42))
    oil = b.step(b.m("MULTIPLY_ADD", n_mid, 0.72, b.mul(b.sub(1.0, n_big), 0.28)), 0.645, 0.70)
    col = b.mix(b.mul(oil, 0.75), col, (0.030, 0.028, 0.026))
    joint = _lines(t, 7.5, 6.0, 0.022)
    col = b.mix(b.mul(joint, 0.85), col, (0.035, 0.034, 0.032))
    col = b.mix(b.mul(b.step(grit, 0.60, 0.75), 0.25), col, F._scaled(base, 0.45))
    # dry concrete has no gloss: a plain diffuse, for the picture's time
    return F._only_seen(t, b, _diffuse(t, b, col), _diffuse(t, b, F._scaled(base, 0.85)))


def _quay_wall(t):
    """The quay's face: weathered concrete, dark and green where the tide reaches, water stains running down."""
    b = F._B(t)
    p = t.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, z = b.xyz(p)
    along = b.add(x, y)
    n = b.noise(b.combine(along, z), 0.5, 4.0, 0.62)
    run = b.noise(b.combine(b.mul(along, 1.3), b.mul(z, 0.12)), 1.0, 3.0)
    base = F.srgb(0.55, 0.54, 0.51)
    col = b.mix(b.step(n, 0.3, 0.7), F._scaled(base, 0.62), base)
    col = b.mix(b.mul(b.step(run, 0.52, 0.72), 0.6), col, (0.06, 0.058, 0.05))
    level = b.m("MULTIPLY_ADD", b.sub(n, 0.5), 0.9, z)
    col = b.mix(b.step(level, -1.9, -1.2, 0.85, 0.0), col, (0.028, 0.034, 0.022))
    rough = b.step(level, -2.6, -1.4, 0.3, 0.85)
    return F._principled(t, b, col, rough, normal=_bumped(t, b, b.mul(n, 0.03)))


def _riprap(t):
    """Blocks of stone on the slope, dark and wet towards the water."""
    b = F._B(t)
    p = t.node("ShaderNodeTexCoord").outputs["Object"]
    _x, _y, z = b.xyz(p)
    n = t.node("ShaderNodeTexVoronoi")
    b.put(n.inputs["Vector"], p)
    b.put(n.inputs["Scale"], 0.95)
    sep = t.node("ShaderNodeSeparateColor")
    t.link(n.outputs["Color"], sep.inputs[0])
    dist = n.outputs["Distance"]
    rough = b.noise(p, 2.5, 3.0)
    col = b.mix(sep.outputs[0], (0.10, 0.095, 0.088), (0.27, 0.255, 0.235))
    col = b.mix(b.step(dist, 0.45, 0.8), col, (0.018, 0.018, 0.017))
    col = b.mix(b.mul(b.step(rough, 0.45, 0.7), 0.35), col, (0.09, 0.10, 0.05))
    col = b.mix(b.step(z, -2.4, -1.6, 0.8, 0.0), col, (0.02, 0.024, 0.018))
    normal = _bumped(t, b, b.m("MULTIPLY_ADD", dist, -0.8, b.mul(rough, 0.12)))
    return _hazed(t, F._principled(t, b, col, 0.85, normal=normal))


def _trees(t):
    """Trees far off: leaves as light and dark clumps, no single tree drawn."""
    b = F._B(t)
    x, y, z = b.xyz(t.node("ShaderNodeTexCoord").outputs["Object"])
    p = b.combine(b.m("MULTIPLY_ADD", z, 0.8, x), b.m("MULTIPLY_ADD", z, 1.1, y))
    n, m = b.noise(p, 0.45, 3.0, 0.65), b.noise(p, 0.05, 1.0)
    col = b.mix(b.step(n, 0.36, 0.66), (0.022, 0.036, 0.012), b.mix(m, (0.060, 0.092, 0.026), (0.105, 0.115, 0.038)))
    return _hazed(t, _diffuse(t, b, col))


def make(t, key: str):
    """The shader socket of one of ``KEYS``."""
    from .surroundings import _bump, _lines, _paint, _principled, _ral
    if key == "open_ground":
        return _ground(t)
    if key == "far_trees":
        return _trees(t)
    if key == "riprap":
        return _riprap(t)
    if key == "deck_sea":
        return _deck(t)
    if key == "quay_wall":
        return _quay_wall(t)
    if key == "quay_used":
        return _quay(t)
    if key == "hull_sea":
        return _worn_paint(t, _ral("RAL 5011"), 0.75, 0.42, salt=True)
    if key == "hull_red_sea":
        return _worn_paint(t, _ral("RAL 3011"), 0.35, 0.6)
    if key == "hull_boot":
        return _worn_paint(t, (0.55, 0.55, 0.53), 0.8, 0.5)
    if key == "ship_white":                                      # the house: no clear coat (1 s of a 8 s quay picture)
        b = F._B(t)
        _x, _y, z = b.xyz(t.node("ShaderNodeTexCoord").outputs["Object"])
        return _diffuse(t, b, b.mix(b.step(z, 0.0, 9.0), F.srgb(0.84, 0.84, 0.81), F.srgb(0.90, 0.90, 0.885)))
    if key == "line_worn":
        return F.worn_line(t, _ral("RAL 1023"), wear=1.3, seed=638.0)
    if key == "roof_out":
        ribs = _lines(t, 0.0, 0.33, 0.06)
        return _principled(t, F.srgb(0.44, 0.46, 0.47), 0.5, metal=0.3, normal=_bump(t, ribs, 0.5, 0.02))
    if key == "gate":
        slats = _lines(t, 0.0, 0.0, 0.015, axis_z=0.25)
        return _principled(t, _ral("RAL 5010"), 0.45, normal=_bump(t, slats, 0.5, 0.01))
    colour, rough = {"rope": ((0.42, 0.34, 0.20), 0.9), "raft": (_ral("RAL 9016"), 0.35),
                     "lifeboat": (_ral("RAL 2004"), 0.4), "plinth": (F.srgb(0.42, 0.42, 0.41), 0.8)}[key]
    return _paint(t, colour, rough)
