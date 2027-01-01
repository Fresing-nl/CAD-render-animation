"""The materials of the outdoor backgrounds (task 0638): the open ground, far trees, the ship's paint, the quay.

``surroundings._make`` asks here for the keys in ``KEYS``. The ground's two colours per kind are ``COLOURS``; beside a terrain
it takes the terrain's own colour at its border (``fr_hole_tint``). What makes the ground end nowhere is the **haze**: far off it turns into the
sky seen just above the horizon in the same direction (a mirror whose normal is worked out per ray), so it fits any
sky, weather or photo without knowing its colour; rays going up through the far hills see the sky itself.
"""

from __future__ import annotations

import bpy

from . import floor_looks as F

KEYS = ("open_ground", "far_trees", "riprap", "hull_sea", "hull_red_sea", "hull_boot", "ship_white", "deck_sea", "line_worn",
        "quay_used", "quay_wall", "rope", "raft", "lifeboat", "roof_out", "gate", "plinth", "quay_land", "funnel",
        "ship_glass", "fence_wire", "weeds", "ship_gear", "ship_mark", "ship_band", "ship_crane", "ship_heli", "ship_logo")
# two linear colours a kind's pattern mixes between (the terrain's grounds read tile pictures since task 0800)
COLOURS = {"grass": {"a": (0.080, 0.160, 0.035), "b": (0.160, 0.220, 0.060)},
           "gravel": {"a": (0.300, 0.280, 0.250), "b": (0.450, 0.430, 0.400)},
           "mud": {"a": (0.100, 0.070, 0.045), "b": (0.170, 0.120, 0.080)}}
VERSION = 3                 # of these looks (2: the ship and the quay, round 2 – task 0815; 3: the ship's paint read from
#                             her objects, task 0837b): an older one is made again
POROUS = {"open_ground": 0.5, "riprap": 0.45, "deck_sea": 0.45, "quay_used": 0.55, "quay_wall": 0.5, "far_trees": 0.3,
          "rope": 0.5, "plinth": 0.5, "quay_land": 0.5, "weeds": 0.3}
HAZE = "FR_env haze"
WORN = "FR_env worn paint"           # task 0815
HAZE_VERSION = 1
HAZE_FROM, HAZE_FULL = 250.0, 2500.0       # m from the camera
HOLE = "fr_hole"                            # the terrain's place (half sizes; "_at" its middle; "_tint" its border's colour)
SHIP = "fr_ship"                            # on the ship's object: its working deck's z, x of the forecastle, the bow's way
PAINT = "fr_ship_"                          # task 0837b: + "hull", "house" … = the ship's paint, three linear numbers each
QUAY = "fr_quay"                            # on the quay's: half length, edge, land; "_b": the road's x, the ditch's y, the drain's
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


FAR_HAZE = "FR_env far haze"          # task 0863d
FAR_HAZE_VERSION = 2
FAR_PLACE, FAR_COVER = "FR far place", "FR far cover"      # what it tells the weather's fog: where each pixel is, how much of it


def _far_haze_group(eevee: bool = False) -> bpy.types.ShaderNodeTree:
    """The far land's haze (task 0863d): the same sky as :func:`_haze_group`'s, by the clear air's own sight of 40 km – less sight
    is the weather's fog, laid over the picture beyond that (``weather_sky``), so nothing is hazed twice. At the terrain's
    edge there is none (the terrain has none), at the land's end it is whole. ``Near`` = how much rain and snow may cover."""
    from ..core import place_far, weather
    name = FAR_HAZE + (" EEVEE" if eevee else "")
    ng = bpy.data.node_groups.get(name)
    if ng is not None and ng.get("fr_v") == FAR_HAZE_VERSION:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(name, "ShaderNodeTree")
        for way, label, kind in (("INPUT", "Shader", "Shader"), ("INPUT", "Land", "Float"), ("INPUT", "Cover", "Float"), ("OUTPUT", "Shader", "Shader"),
                                 ("OUTPUT", "Near", "Float")):
            ng.interface.new_socket(label, in_out=way, socket_type="NodeSocket" + kind)
    from .surroundings import _NT
    t = _NT(None, ng)
    b = F._B(t)
    gi, go = t.node("NodeGroupInput"), t.node("NodeGroupOutput")
    view = t.node("ShaderNodeCameraData").outputs["View Distance"]
    away = t.node("ShaderNodeAttribute", _attribute_name=FAR_AWAY).outputs["Fac"]
    d = b.m("MINIMUM", view, b.mul(away, 3.0))
    geo = t.node("ShaderNodeNewGeometry")
    x, y, z = b.xyz(geo.outputs["Position"])
    r = b.vec("LENGTH", b.combine(x, y))
    inc = geo.outputs["Incoming"]
    # Integrate exponential air density along the actual sloping ray. Start at
    # its lower end, so the exponential never grows, even looking down a cliff.
    dz = b.mul(b.xyz(inc)[2], view)
    bottom = b.mx(-100., b.add(z, b.m("MINIMUM", dz, 0.)))
    span = b.mx(.001, b.mul(b.m("ABSOLUTE", dz), 1./1200))
    mean = b.m("DIVIDE", b.sub(1., b.m("EXPONENT", b.mul(span, -1.))), span)
    air = b.mul(mean, b.m("EXPONENT", b.mul(bottom, -1./1200)))

    def channel(key):
        return t.node("ShaderNodeAttribute", _attribute_type="VIEW_LAYER", _attribute_name=weather.prop(key)).outputs["Fac"]

    # Forward scattering uses the animated sky's own sun, including cloud
    # attenuation. With no weather the portal still samples the actual sky.
    az, el = (b.m("RADIANS", channel(key)) for key in ("sun_az", "sun_el"))
    horiz = b.m("COSINE", el)
    sun = b.combine(b.mul(horiz, b.m("COSINE", az)), b.mul(horiz, b.m("SINE", az)), b.m("SINE", el))
    toward = b.mul(-1., b.vec("DOT_PRODUCT", inc, sun))
    glint = b.mul(b.step(toward, .70, 1.), b.mul(channel("sun"), b.step(el, 0., .12)))
    # Only the existing clear term changes. weather_sky adds the excess
    # optical depth and sea mist exactly once using FAR_PLACE and FAR_COVER.
    optical = b.mul(b.mul(d, air), b.m("MULTIPLY_ADD", glint, .45, 1.))
    clear = b.mul(b.m("EXPONENT", b.mul(optical, -weather.CLEAR_FOG / 1000.0)),
                  b.step(r, 0.70 * place_far.REACH, 0.97 * place_far.REACH, 1.0, 0.0))
    lp = t.node("ShaderNodeLightPath")
    # (seen in a mirror too, except by the haze's own in EEVEE; no transparent haze: the hill behind would show through this one)
    f = b.mul(b.sub(1.0, clear), b.mx(lp.outputs["Is Camera Ray"], lp.outputs["Is Transmission Ray"], lp.outputs["Is Shadow Ray"],
                                      lp.outputs["Is Glossy Ray"]))
    ix, iy, iz = b.xyz(inc)
    way = b.vec("NORMALIZE", b.combine(b.mul(ix, -1.0), b.mul(iy, -1.0), b.mx(b.mul(iz, -1.0), 0.02)))      # just over the horizon, or higher
    if eevee:
        sky = t.node("ShaderNodeBsdfAnisotropic")
        b.put(sky.inputs["Roughness"], 0.0)
        b.put(sky.inputs["Color"], (1.0, 1.0, 1.0, 1.0))
        wx, wy, wz = b.xyz(way)                                  # (a little beside it: a mirror cannot show what lies straight behind)
        beside = b.combine(b.sub(wx, b.mul(wy, 0.1)), b.m("MULTIPLY_ADD", wx, 0.1, wy), wz)
        t.link(b.vec("NORMALIZE", b.vec("ADD", b.vec("NORMALIZE", beside), inc)), sky.inputs["Normal"])
    else:
        sky = t.node("ShaderNodeBsdfRayPortal")                  # on from above the highest mountain
        b.put(sky.inputs["Color"], (1.0, 1.0, 1.0, 1.0))
        t.link(b.vec("ADD", t.node("ShaderNodeNewGeometry").outputs["Position"], b.combine(0.0, 0.0, 14000.0)), sky.inputs["Position"])
        t.link(way, sky.inputs["Direction"])
    mix = t.node("ShaderNodeMixShader")
    t.link(f, mix.inputs[0])
    t.link(gi.outputs[0], mix.inputs[1])
    t.link(sky.outputs[0], mix.inputs[2])
    holes = t.node("ShaderNodeMixShader")                        # (what is cut out is not hazed either)
    t.link(gi.outputs[2], holes.inputs[0])
    t.link(t.node("ShaderNodeBsdfTransparent").outputs[0], holes.inputs[1])
    t.link(mix.outputs[0], holes.inputs[2])
    t.link(holes.outputs[0], go.inputs[0])
    t.link(b.mul(b.mul(b.sub(1.0, f), gi.outputs[1]), gi.outputs[2]), go.inputs[1])
    for aov, socket, v in ((FAR_PLACE, "Color", b.vec("SCALE", t.node("ShaderNodeNewGeometry").outputs["Position"], None, gi.outputs[2])),
                           (FAR_COVER, "Value", gi.outputs[2])):
        n = t.node("ShaderNodeOutputAOV", _aov_name=aov)
        t.link(v, n.inputs[socket])
    ng["fr_v"] = FAR_HAZE_VERSION
    return ng


FAR_SAND, FAR_WET_SAND = (0.36, 0.27, 0.16), (0.17, 0.13, 0.085)
FAR_AWAY = "fr_far_d"                  # on the far land's points: metres from the terrain's edge
FAR_SEA = "FR far sea"                 # the node with the sea's level
FAR_EDGE = "fr_far_edge"               # … the edge's colour and how much of it
FAR_SHADE = "fr_far_shade"             # the woods' points, the houses' faces


def _far_hazed(t, b, shader, land=1.0, cover=1.0):
    out = []
    for eevee in (False, True):
        n = t.node("ShaderNodeGroup")
        n.node_tree = _far_haze_group(eevee)
        t.link(shader, n.inputs[0])
        b.put(n.inputs[1], land)
        b.put(n.inputs[2], cover)
        out.append(n.outputs[0])
    t.eevee_shader = out[1]
    return out[0]


def far_ground(t, image, sea=None):
    """The far land (task 0863d): its picture, near the edge the terrain's own colour, a grain where the camera is close; water. Beside
    the scene's own ``sea`` (its z) ground that stands dry is sand, whatever the land cover calls it."""
    b = F._B(t)
    p = t.node("ShaderNodeNewGeometry").outputs["Position"]
    d = t.node("ShaderNodeCameraData").outputs["View Distance"]
    tex = t.node("ShaderNodeTexImage", _interpolation="Linear", _extension="REPEAT")
    tex.image = image
    t.link(t.node("ShaderNodeUVMap").outputs[0], tex.inputs[0])
    edge = t.node("ShaderNodeAttribute", _attribute_name=FAR_EDGE)
    n_mid, n_fine = b.noise(p, 1 / 7.0, 3.0), b.noise(p, 1 / 0.6, 2.0)
    # Low, non-zero alpha carries the routes in the packed colour sheet.
    # Preserve their direction instead of smearing the edge average over them.
    plain = b.step(tex.outputs["Alpha"], .015, .14, 1., 0.)
    fade = b.m("MULTIPLY", edge.outputs["Alpha"], b.step(n_mid, 0.25, 0.6, 0.75, 1.25), clamp=True)
    col = b.mix(b.mul(fade, plain), tex.outputs["Color"], edge.outputs["Color"])
    grain = b.m("MULTIPLY_ADD", b.sub(b.m("MULTIPLY_ADD", n_mid, 0.6, b.mul(n_fine, 0.4)), 0.5), b.step(d, 150.0, 2500.0, 1.5, 0.0), 1.0)
    land = _diffuse(t, b, F_scaled(b, col, grain))
    wet = b.step(tex.outputs["Alpha"], 0.35, 0.65)
    if sea is not None:
        shore = t.node("ShaderNodeAttribute", _attribute_name="fr_far_high").outputs["Fac"]
        level = t.node("ShaderNodeValue", _name=FAR_SEA)          # (place_far moves it with the sea)
        level.outputs[0].default_value = sea
        z = b.sub(b.xyz(p)[2], level.outputs[0])
        dry = b.mul(b.m("LESS_THAN", shore, 9.99e5), b.step(z, -0.05, 0.05))
        sand = _diffuse(t, b, F_scaled(b, b.mix(b.step(z, 0.0, 0.6), FAR_WET_SAND, FAR_SAND), grain))
        n = t.node("ShaderNodeMixShader")
        t.link(b.mul(dry, wet), n.inputs[0])
        t.link(land, n.inputs[1])
        t.link(sand, n.inputs[2])
        land, wet = n.outputs[0], b.mul(wet, b.sub(1.0, dry))
    gloss = t.node("ShaderNodeBsdfGlossy")
    b.put(gloss.inputs["Roughness"], 0.16)
    t.link(_bumped(t, b, b.noise(p, 1 / 3.5, 3.0), 0.12), gloss.inputs["Normal"])
    fres = t.node("ShaderNodeFresnel")
    b.put(fres.inputs["IOR"], 1.33)
    water = t.node("ShaderNodeMixShader")
    t.link(fres.outputs[0], water.inputs[0])
    t.link(_diffuse(t, b, tex.outputs["Color"]), water.inputs[1])
    t.link(gloss.outputs[0], water.inputs[2])
    mix = t.node("ShaderNodeMixShader")
    t.link(wet, mix.inputs[0])
    t.link(land, mix.inputs[1])
    t.link(water.outputs[0], mix.inputs[2])
    return _far_hazed(t, b, mix.outputs[0], b.sub(1.0, wet))


def _leaves(t, scale: float):
    """A noise in space (a flat one is drawn out into streaks on the cards that stand along its blind way)."""
    n = t.node("ShaderNodeTexNoise", _noise_dimensions="3D", Scale=scale, Detail=2.0, Roughness=0.55)
    t.link(t.node("ShaderNodeNewGeometry").outputs["Position"], n.inputs["Vector"])
    return n.outputs["Fac"]


def far_woods(t, image=None):
    """The far woods: their tops dark between the crowns, their borders (``place_far.WALL``) crowns cut out of a curtain, dark below."""
    from ..core import place_far as L
    b = F._B(t)
    geo = t.node("ShaderNodeNewGeometry")
    p = geo.outputs["Position"]
    d = t.node("ShaderNodeCameraData").outputs["View Distance"]
    shade = t.node("ShaderNodeAttribute", _attribute_name=FAR_SHADE).outputs["Fac"]
    x, y, z = b.xyz(p)
    dist, who = _cells(t, b, b.combine(x, y, 0.0), 1 / 7.5)
    n_leaf, n_twig = _leaves(t, 1 / 1.7), _leaves(t, 1 / 0.45)
    leaves = b.m("MULTIPLY_ADD", n_leaf, 0.65, b.mul(n_twig, 0.35))
    near = b.step(d, 400.0, 2500.0, 1.0, 0.0)
    # ---- the border
    wall = b.m("GREATER_THAN", shade, 0.5 * L.WALL)
    up = b.sub(shade, L.WALL)
    high = b.mul(b.m("MULTIPLY_ADD", who, 0.5 * L.TREE, 0.78 * L.TREE), b.sub(1.0, b.mul(b.mul(dist, dist), 0.45)))
    over = b.sub(b.mx(b.m("MULTIPLY_ADD", b.sub(leaves, 0.5), 7.0, high), 0.5 * L.TREE), up)
    cover = b.m("MAXIMUM", b.sub(1.0, wall), b.step(over, 0.0, 0.25))
    under = b.mul(b.step(up, 0.5, 6.0, 0.45, 1.0), b.step(over, 0.0, 6.0, 1.25, 0.75))
    crown = b.lerp(near, 0.62, b.step(dist, 0.15, 0.75, 1.0, 0.28))
    tone = b.lerp(wall, b.mul(b.mul(crown, shade), 1.35), b.mul(b.mul(under, b.step(dist, 0.2, 0.8, 1.15, 0.65)), 1.2))
    tone = b.mul(tone, b.lerp(near, 1.0, b.step(leaves, 0.36, 0.64, 0.45, 1.5)))
    col = b.mix(b.lerp(near, 0.5, who), (0.022, 0.044, 0.012), (0.052, 0.078, 0.022))
    dif = t.node("ShaderNodeBsdfDiffuse")
    t.link(F_scaled(b, col, tone), dif.inputs["Color"])
    # (leaves face every way: a border is lit from above too)
    side = b.vec("NORMALIZE", b.vec("ADD", b.vec("ADD", geo.outputs["Normal"], (0.0, 0.0, 0.9)),
                                    b.vec("SCALE", b.vec("SUBTRACT", b.combine(n_leaf, n_twig, leaves), (0.5, 0.5, 0.5)), scale=2.5)))
    t.link(side, dif.inputs["Normal"])
    return _far_hazed(t, b, dif.outputs[0], cover=cover)


def far_trees(t, image=None):
    """Single trees at the far woods' borders: leaves cut out along each crown's outline, a stem."""
    b = F._B(t)
    geo = t.node("ShaderNodeNewGeometry")
    n_leaf, n_twig = _leaves(t, 1 / 1.5), _leaves(t, 1 / 0.4)
    leaves = b.m("MULTIPLY_ADD", n_leaf, 0.55, b.mul(n_twig, 0.45))
    look = t.node("ShaderNodeAttribute", _attribute_name=FAR_SHADE)
    stem, v, who = b.xyz(look.outputs["Vector"])
    facing = b.m("ABSOLUTE", b.vec("DOT_PRODUCT", geo.outputs["Normal"], geo.outputs["Incoming"]))
    cover = b.mx(stem, b.step(b.m("MULTIPLY_ADD", b.sub(leaves, 0.5), 3.2, facing), 0.42, 0.50))
    tone = b.mul(b.step(v, 0.12, 0.85, 0.6, 1.15), b.step(leaves, 0.36, 0.64, 0.35, 1.55))
    col = b.mix(stem, b.mix(who, (0.036, 0.066, 0.019), (0.082, 0.122, 0.033)), (0.05, 0.038, 0.028))
    dif = t.node("ShaderNodeBsdfDiffuse")
    t.link(F_scaled(b, col, tone), dif.inputs["Color"])
    t.link(b.vec("NORMALIZE", b.vec("ADD", b.vec("ADD", geo.outputs["Normal"], (0.0, 0.0, 0.35)),
                                    b.vec("SCALE", b.vec("SUBTRACT", b.combine(n_leaf, n_twig, leaves), (0.5, 0.5, 0.5)), scale=2.0))),
           dif.inputs["Normal"])
    return _far_hazed(t, b, dif.outputs[0], cover=cover)


def far_town(t, image=None):
    """The far houses: one colour a wall and a roof, rows of dark windows where they are near enough to be missed."""
    b = F._B(t)
    geo = t.node("ShaderNodeNewGeometry")
    d = t.node("ShaderNodeCameraData").outputs["View Distance"]
    col = t.node("ShaderNodeAttribute", _attribute_name=FAR_SHADE).outputs["Color"]
    x, y, z = b.xyz(geo.outputs["Position"])
    nx, ny, nz = b.xyz(geo.outputs["Normal"])
    along = b.m("MULTIPLY_ADD", x, b.mul(ny, -1.0), b.mul(y, nx))
    pane = b.mul(b.step(b.m("PINGPONG", b.m("DIVIDE", along, 3.2), 0.5), 0.27, 0.30),
                 b.step(b.m("PINGPONG", b.m("DIVIDE", z, 2.9), 0.5), 0.24, 0.27))
    pane = b.mul(b.mul(pane, b.m("LESS_THAN", b.m("ABSOLUTE", nz), 0.3)), b.step(d, 500.0, 3000.0, 0.85, 0.0))
    # The same batch contains tanks, cargo and trees. Only the four house
    # plaster colours take windows. Face attributes are constant per face.
    from ..core.place_far import WALLS
    plaster = b.mx(*(b.m("LESS_THAN", b.vec("LENGTH", b.vec("SUBTRACT", col, tuple(wall))), .001) for wall in WALLS))
    pane = b.mul(pane, plaster)
    return _far_hazed(t, b, _diffuse(t, b, b.mix(pane, col, (0.030, 0.034, 0.038))))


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


def _ground(t, quay: bool = False):
    """Grass and fields to the horizon, a gravel pad with a ragged edge round the machine, a track that leaves it.
    Patterns from centimetres to hundreds of metres: no size repeats, so nothing tiles from any height.
    ``quay`` (task 0815, the land behind the quay): an asphalt road through the gate in place of the track, a ditch,
    fields with tractor lines from the ditch on, puddles on the gravel."""
    b = F._B(t)
    p = t.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, _z = b.xyz(p)
    d = t.node("ShaderNodeCameraData").outputs["View Distance"]
    close = b.step(d, 12.0, 70.0, 1.0, 0.0)
    grass, gravel, mud = (COLOURS[k] for k in ("grass", "gravel", "mud"))
    n_huge = b.noise(p, 1 / 170.0, 2.0)
    n_big = b.noise(p, 1 / 23.0, 2.0)
    n_mid = b.noise(p, 1 / 2.3, 3.0)
    n_fine = b.noise(p, 17.0, 1.0)
    # grass: two greens, dry patches, fields of other crops further off
    base = b.mix(b.step(b.m("MULTIPLY_ADD", n_big, 0.55, b.mul(n_mid, 0.45)), 0.33, 0.67), F._scaled(grass["a"], 0.62), F._scaled(grass["b"], 0.72))
    dry = b.mul(b.step(b.m("MULTIPLY_ADD", n_huge, 0.6, b.mul(n_mid, 0.4)), 0.52, 0.72), 0.5)
    base = b.mix(dry, base, (0.165, 0.145, 0.058))
    warp = b.vec("ADD", p, b.combine(b.mul(n_huge, 90.0), b.mul(n_big, 9.0)))
    _dist, crop = _cells(t, b, warp, 1 / (130.0 if quay else 210.0))
    r = b.vec("LENGTH", p)
    if quay:
        _qx, _edge, land = _value(t, b, QUAY)
        road_x, ditch, _drain = _value(t, b, QUAY + "_b")
        beyond = b.sub(ditch, y)                                 # metres past the ditch
        field = b.mul(b.mx(b.step(beyond, 3.4, 4.6), b.step(r, 160.0, 300.0)), 0.85)
    else:
        field = b.mul(b.step(r, 90.0, 260.0), 0.8)
    crops = b.mix(b.step(crop, 0.28, 0.34), (0.036, 0.070, 0.018), b.mix(b.step(crop, 0.62, 0.68), (0.095, 0.125, 0.038),
                                                                         (0.21, 0.175, 0.08)))
    if quay:                                                     # tractor lines, along or across, and ploughed earth
        crops = b.mix(b.m("LESS_THAN", crop, 0.17), crops, (0.095, 0.066, 0.042))
        rows = b.lerp(b.m("GREATER_THAN", b.m("FRACT", b.mul(crop, 7.0)), 0.5), b.m("MULTIPLY_ADD", y, 0.18, x), b.m("MULTIPLY_ADD", x, -0.18, y))
        tram = b.step(b.m("ABSOLUTE", b.sub(b.mul(b.m("PINGPONG", b.m("DIVIDE", rows, 15.0), 0.5), 15.0), 0.9)), 0.22, 0.5, 1.0, 0.0)
        crops = b.mix(b.mul(tram, 0.55), crops, (0.082, 0.064, 0.040))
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
    if quay:                                                     # the road's gravel shoulders
        side = _road(b, x, y, land, road_x)
        off = b.m("ABSOLUTE", side)
        out_gate = b.step(b.add(y, land), -1.0, 1.0, 1.0, 0.0)
        track = b.mul(b.step(b.add(off, b.mul(n_mid, 2.4)), 4.6, 5.8, 1.0, 0.0), out_gate)
        rut = _ruts(b, side)
    else:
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
    if quay:
        from ..core.quay_place import ROAD_WIDE
        half = b.m("MULTIPLY_ADD", n_mid, 0.5, ROAD_WIDE / 2 - 0.25)             # a worn, wavy edge
        tar = b.mul(b.step(b.sub(off, half), 0.0, 0.12, 1.0, 0.0), out_gate)
        asphalt = b.mix(b.step(b.m("MULTIPLY_ADD", n_big, 0.5, b.mul(n_mid, 0.5)), 0.38, 0.62), (0.070, 0.069, 0.067), (0.125, 0.122, 0.115))
        asphalt = b.mix(b.mul(rut, 0.35), asphalt, (0.050, 0.049, 0.048))
        dash = b.mul(b.m("LESS_THAN", off, 0.065), b.m("LESS_THAN", b.m("FRACT", b.m("DIVIDE", y, 9.0)), 0.36))
        asphalt = b.mix(b.mul(b.mul(dash, b.step(n_mid, 0.32, 0.5)), 0.8), asphalt, (0.55, 0.55, 0.52))
        col = b.mix(tar, col, asphalt)
        puddle = b.mul(b.mul(b.step(b.m("MULTIPLY_ADD", n_mid, 0.65, b.mul(n_big, 0.35)), 0.605, 0.625), pad), b.sub(1.0, tar))
        col = b.mix(b.mul(puddle, 0.75), col, (0.040, 0.037, 0.032))
        # the ditch: long grass and reed on its banks, dark water in it
        far = b.step(b.m("ABSOLUTE", x), 380.0, 560.0, 1.0, 0.0)
        bank = b.mul(b.mul(_band(b, y, ditch, 2.4, 1.6), far), b.sub(1.0, b.mx(tar, track)))
        col = b.mix(b.mul(bank, 0.8), col, b.mix(b.step(tuft, 0.35, 0.65), (0.026, 0.042, 0.011), (0.125, 0.115, 0.045)))
        col = b.mix(b.step(b.m("MULTIPLY_ADD", n_mid, 0.4, _z), -1.05, -0.9, 1.0, 0.0), col, (0.014, 0.020, 0.018))
    # (no Bump node – it works its height out three times – and no gloss: grass and gravel have none, and a plain
    # diffuse keeps a picture that is mostly ground within 1.3 x the grey plane's time; the wet look is Weather's own)
    full = _diffuse(t, b, col)
    plain = _diffuse(t, b, b.mix(pad, F._scaled(grass["b"], 0.55), F._scaled(gravel["a"], 0.62)))
    return _hazed(t, F._only_seen(t, b, full, plain))


def F_scaled(b, color, k):
    """A colour socket times a number."""
    v = b.vec("SCALE", color, scale=k)
    return v


def _white(t, b, vec, dims="2D"):
    """Three random numbers of a cell (whole numbers in ``vec``)."""
    n = t.node("ShaderNodeTexWhiteNoise", _noise_dimensions=dims)
    t.link(vec, n.inputs["Vector"])
    return b.xyz(n.outputs["Color"])


def _value(t, b, name):
    """Three numbers kept on the object (0 where it has none)."""
    at = t.node("ShaderNodeAttribute")
    at.attribute_type, at.attribute_name = "OBJECT", name
    return b.xyz(at.outputs["Vector"])


def _coat(t, name):
    """The ship's paint ``name`` as a colour socket, read from her object: a new colour builds nothing again."""
    at = t.node("ShaderNodeAttribute")
    at.attribute_type, at.attribute_name = "OBJECT", PAINT + name
    return at.outputs["Vector"]


def set_paint(ob, paint: dict) -> bool:
    """The colours on one of the ship's objects; True when one changed."""
    new = False
    for k, v in paint.items():
        key, v = PAINT + k, [float(c) for c in v]
        if key not in ob or any(abs(a - c) > 1e-6 for a, c in zip(ob[key], v)):
            ob[key] = v
            new = True
    if new:
        ob.update_tag(refresh={"OBJECT"})
    return new


def _band(b, v, at, half, soft):
    """1 within ``half`` of ``at``, 0 beyond ``soft`` more."""
    return b.step(b.m("ABSOLUTE", b.sub(v, at)), half, half + soft, 1.0, 0.0)


def _worn_group() -> bpy.types.ShaderNodeTree:
    """Ship's paint after some seasons at sea (task 0815), one node group for the hull's three colours: every plate its own tone, welds between them, the plating a
    little hollow between the frames (that is what a low sun shows), rust running down from the scuppers and the
    seams, bare and scuffed where fenders rub, salt and weed towards the water."""
    from ..core import ship_hull as H
    ng = bpy.data.node_groups.get(WORN)
    if ng is not None and ng.get("fr_v") == VERSION:
        return ng
    if ng is None:
        ng = bpy.data.node_groups.new(WORN, "ShaderNodeTree")
        for name, kind in (("Colour", "Color"), ("Faded", "Color"), ("Weld", "Color"), ("Rust", "Float"), ("Roughness", "Float"),
                           ("Salt", "Float")):
            ng.interface.new_socket(name, in_out="INPUT", socket_type="NodeSocket" + kind)
        for name, kind in (("Colour", "Color"), ("Roughness", "Float"), ("Normal", "Vector")):
            ng.interface.new_socket(name, in_out="OUTPUT", socket_type="NodeSocket" + kind)
    from .surroundings import _NT
    t = _NT(None, ng)
    b = F._B(t)
    gi, go = t.node("NodeGroupInput"), t.node("NodeGroupOutput")
    colour, faded, dark, rust, rough, salt = gi.outputs[:6]
    x, y, z = b.xyz(t.node("ShaderNodeTexCoord").outputs["Object"])
    deck_z, fore_x, bow = _value(t, b, SHIP)
    z = b.sub(z, deck_z)                                         # above the working deck
    along = b.m("MULTIPLY_ADD", y, 0.9, x)                       # (the patterns are flat: along the side and up it)
    p = b.combine(along, z)
    n_big, n_mid = b.noise(p, 0.16, 3.0), b.noise(p, 1.4, 3.0, 0.6)
    streak = b.noise(b.combine(b.mul(along, 2.3), b.mul(z, 0.16)), 1.0, 4.0, 0.62)
    # plates of 6 x 1.9 m, laid like bricks
    row = b.m("DIVIDE", b.add(z, 20.0), 1.9)
    iv = b.m("FLOOR", row)
    col_u = b.add(b.m("DIVIDE", along, 6.0), b.mul(iv, 0.5))
    r1, r2, _r3 = _white(t, b, b.combine(b.m("FLOOR", col_u), iv))
    tone = b.m("MULTIPLY_ADD", r1, 0.34, b.m("MULTIPLY_ADD", n_big, 0.5, 0.58))
    col = b.vec("SCALE", b.mix(b.step(b.m("MULTIPLY_ADD", r2, 0.3, n_big), 0.45, 0.85), colour, faded), scale=tone)
    du = b.mul(b.m("PINGPONG", col_u, 0.5), 6.0)                  # metres to the nearest weld, along and up
    dv = b.mul(b.m("PINGPONG", row, 0.5), 1.9)
    weld = b.step(b.m("MINIMUM", du, dv), 0.012, 0.05, 1.0, 0.0)
    # rust: under every scupper, from the welds, and patches of its own
    above = b.m("GREATER_THAN", b.mul(bow, b.sub(x, fore_x)), 0.0)
    drop = b.sub(b.mul(above, 2.6), b.add(z, 0.16))               # metres below the scupper
    ds = b.mul(b.m("PINGPONG", b.m("DIVIDE", b.sub(x, H.SCUPPER_AT), H.SCUPPER), 0.5), H.SCUPPER)
    wide = b.m("MULTIPLY_ADD", streak, 0.75, b.m("MULTIPLY_ADD", drop, 0.03, -0.16))
    run = b.mul(b.mul(b.step(b.sub(ds, wide), -0.10, 0.10, 1.0, 0.0), b.step(drop, 0.0, 0.06)), b.step(drop, 0.6, 3.6, 1.0, 0.12))
    own = b.step(b.m("MULTIPLY_ADD", streak, 0.72, b.mul(n_mid, 0.28)), 0.585, 0.70)
    seam_rust = b.mul(b.step(dv, 0.0, 0.16, 1.0, 0.0), b.step(n_mid, 0.52, 0.66))
    r = b.m("MINIMUM", b.mul(b.mx(run, b.mul(own, 0.75), seam_rust), rust), 1.0)
    # where fenders rub: along the strake, long scuffs down to the primer and black rubber
    scuff = b.noise(b.combine(b.mul(along, 0.35), b.mul(z, 3.2)), 1.0, 3.0, 0.7)
    rub = b.mul(b.mul(_band(b, z, -0.6, 0.45, 0.75), b.step(scuff, 0.50, 0.60)), rust)
    col = b.mix(b.mul(rub, 0.55), col, b.mix(b.step(n_mid, 0.45, 0.55), (0.030, 0.029, 0.028), (0.16, 0.135, 0.12)))
    col = b.mix(b.mul(r, 0.85), col, b.mix(b.step(n_mid, 0.35, 0.65), (0.105, 0.036, 0.013), (0.225, 0.095, 0.035)))
    low = b.mul(b.step(b.m("MULTIPLY_ADD", streak, 1.7, z), -2.5, -0.3, 1.0, 0.0), 0.42)
    slime = b.mul(b.step(b.m("MULTIPLY_ADD", streak, 0.5, z), -3.15, -2.6, 1.0, 0.0), 0.65)
    col = b.mix(b.lerp(salt, slime, low), col, b.mix(salt, (0.045, 0.055, 0.026), (0.30, 0.32, 0.31)))
    col = b.mix(b.mul(weld, 0.35), col, dark)
    # frames every 0.75 m: the plate between them is hollow by a few millimetres, more here and less there
    ribs = b.mul(b.m("SINE", b.mul(along, 2 * 3.14159 / 0.75)), b.m("MULTIPLY_ADD", n_big, 0.0075, -0.0012))
    height = b.add(ribs, b.m("MULTIPLY_ADD", weld, 0.007, b.mul(b.noise(p, 0.8, 1.0), 0.045)))
    grade = b.lerp(b.mx(r, b.mul(rub, 0.7)), b.m("MULTIPLY_ADD", n_big, 0.22, b.sub(rough, 0.12)), 0.86)
    for sock, v in zip(go.inputs, (col, grade, _bumped(t, b, height))):
        t.link(v, sock)
    ng["fr_v"] = VERSION
    return ng


def _worn_paint(t, colour, rust: float, rough: float, salt: bool = False):
    """One of the hull's paints: the shared group with this colour."""
    b = F._B(t)
    n = t.node("ShaderNodeGroup")
    n.node_tree = _worn_group()
    faded = b.vec("MULTIPLY_ADD", colour, (0.78, 0.78, 0.78))
    faded.node.inputs[2].default_value = (0.045, 0.045, 0.045)
    for sock, v in zip(n.inputs, (colour, faded, F_scaled(b, colour, 0.4), rust, rough, float(salt))):
        b.put(sock, v)
    return F._principled(t, b, n.outputs[0], n.outputs[1], normal=n.outputs[2])


def _ship_white(t, colour):
    """The house's paint (white, cream …): plates, dirt under the edges, a little rust that ran from the fittings. No gloss: a
    clear coat costs 1 s of an 8 s quay picture."""
    b = F._B(t)
    x, y, z = b.xyz(t.node("ShaderNodeTexCoord").outputs["Object"])
    along = b.add(x, y)
    p = b.combine(along, z)
    n_big = b.noise(p, 0.35, 2.0)
    streak = b.noise(b.combine(b.mul(along, 3.1), b.mul(z, 0.22)), 1.0, 4.0, 0.65)
    col = b.mix(b.step(b.m("MULTIPLY_ADD", n_big, 0.55, b.mul(streak, 0.45)), 0.34, 0.68), b.vec("MULTIPLY", colour, (0.74792, 0.74792, 0.71278)), colour)
    col = b.mix(b.mul(b.step(streak, 0.60, 0.74), 0.55), col, (0.36, 0.26, 0.17))
    du = b.mul(b.m("PINGPONG", b.m("DIVIDE", along, 2.4), 0.5), 2.4)
    col = b.mix(b.mul(b.step(du, 0.008, 0.03, 1.0, 0.0), 0.35), col, (0.36, 0.36, 0.34))
    return _diffuse(t, b, col)


def _ship_glass(t):
    """Windows: dark rooms behind glass that mirrors the sky, some with a blind half down."""
    b = F._B(t)
    x, y, z = b.xyz(t.node("ShaderNodeTexCoord").outputs["Object"])
    r1, r2, _ = _white(t, b, b.combine(b.m("FLOOR", b.m("DIVIDE", b.add(x, y), 1.1)), b.m("FLOOR", b.m("DIVIDE", z, 2.85))))
    col = b.mix(b.mul(b.m("GREATER_THAN", r1, 0.80), 0.6), b.mix(r2, (0.008, 0.012, 0.016), (0.022, 0.030, 0.036)), (0.20, 0.19, 0.165))
    g = t.node("ShaderNodeBsdfPrincipled")
    b.put(g.inputs["Base Color"], col)
    g.inputs["Roughness"].default_value = 0.03
    g.inputs["IOR"].default_value = 2.1                          # (two panes, both faces: about 12 % straight on)
    return g.outputs["BSDF"]


def _fence_wire(t):
    """Welded wire mesh, 5 x 20 cm: thin wires close by, a light veil from further off."""
    b = F._B(t)
    x, y, z = b.xyz(t.node("ShaderNodeTexCoord").outputs["Object"])
    d = t.node("ShaderNodeCameraData").outputs["View Distance"]

    def wires(v, pitch, thick):
        near = b.m("LESS_THAN", b.mul(b.m("PINGPONG", b.m("DIVIDE", v, pitch), 0.5), pitch), thick / 2)
        return b.lerp(b.step(d, 8.0, 22.0), near, thick / pitch)
    cover = b.mx(wires(b.add(x, y), 0.05, 0.005), wires(z, 0.2, 0.006))
    lp = t.node("ShaderNodeLightPath")                           # (only the camera needs to see the wires)
    cover = b.mul(cover, lp.outputs["Is Camera Ray"])
    mix = t.node("ShaderNodeMixShader")
    t.link(cover, mix.inputs[0])
    t.link(t.node("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    t.link(_diffuse(t, b, (0.10, 0.17, 0.12)), mix.inputs[2])
    return mix.outputs[0]


def _deck(t):
    """Painted steel deck: seams between the plates, paint worn to rust in patches, damp darker spots."""
    from .surroundings import _lines
    b = F._B(t)
    p = t.node("ShaderNodeTexCoord").outputs["Object"]
    n_big, n_mid, grit = b.noise(p, 0.11, 3.0), b.noise(p, 1.1, 4.0, 0.62), b.noise(p, 55.0, 1.0)
    base = _coat(t, "deck")
    col = b.mix(b.step(b.m("MULTIPLY_ADD", n_big, 0.6, b.mul(n_mid, 0.4)), 0.32, 0.7), F_scaled(b, base, 0.62), F_scaled(b, base, 1.18))
    worn = b.step(b.m("MULTIPLY_ADD", n_mid, 0.62, b.mul(n_big, 0.38)), 0.575, 0.66)
    col = b.mix(b.mul(worn, 0.7), col, b.mix(grit, (0.115, 0.05, 0.024), (0.20, 0.105, 0.055)))
    seams = _lines(t, 6.0, 2.4, 0.03)
    col = b.mix(b.mul(seams, 0.5), col, F_scaled(b, base, 0.3))
    wet = b.step(b.m("MULTIPLY_ADD", n_big, 0.75, b.mul(n_mid, 0.25)), 0.60, 0.70)
    rough = b.lerp(b.mul(wet, 0.7), 0.78, 0.25)
    col = b.mix(b.mul(wet, 0.35), col, F_scaled(b, base, 0.35))
    normal = _bumped(t, b, b.m("MULTIPLY_ADD", seams, 0.004, b.mul(grit, 0.0012)))
    return F._principled(t, b, col, rough, normal=normal)


def _road(b, x, y, land, road_x):
    """Metres from the middle of the road through the gate (``core/quay_place.Place.road_at`` as nodes)."""
    from ..core.quay_place import WANDER
    along = b.mx(0.0, b.sub(b.sub(-19.0, land), y))
    bend = b.mul(b.mul(b.m("SINE", b.m("DIVIDE", along, WANDER[1])), WANDER[0]), b.step(along, 0.0, 80.0))
    return b.sub(b.sub(x, road_x), bend)


def _ruts(b, off):
    """Two lanes of two wheel tracks."""
    lane = b.m("ABSOLUTE", b.sub(b.m("ABSOLUTE", off), 1.6))
    return b.step(b.m("ABSOLUTE", b.sub(lane, 0.92)), 0.10, 0.34, 1.0, 0.0)


def _quay(t):
    """The quay's concrete (task 0815): slabs cast in different years, each with its own tone, joints that lost their
    filling, tyre lanes along the edge and through the gate, a drain channel, oil; earth and weeds creep in from the
    land. (Big patterns of its own: ``floor_looks.used_floor`` made a quay picture 1.5 x slower for detail that a hall's
    floor needs at two metres and a quay does not.)"""
    from ..core.quay_place import SLAB
    b = F._B(t)
    p = t.node("ShaderNodeTexCoord").outputs["Object"]
    x, y, _z = b.xyz(p)
    qx, _edge, land = _value(t, b, QUAY)
    road_x, _ditch, drain = _value(t, b, QUAY + "_b")
    base = F.srgb(0.47, 0.475, 0.46)
    n_big, n_mid, grit = b.noise(p, 0.10, 2.0), b.noise(p, 1.15, 3.0, 0.62), b.noise(p, 60.0, 0.0)
    cloud = b.m("MULTIPLY_ADD", n_big, 0.6, b.mul(n_mid, 0.4))
    u, v = b.m("DIVIDE", x, SLAB[0]), b.m("DIVIDE", y, SLAB[1])
    age, kind, _r = _white(t, b, b.combine(b.m("FLOOR", u), b.m("FLOOR", v)))
    col = b.mix(b.step(cloud, 0.34, 0.66), F._scaled(base, 0.72), F._scaled(base, 1.08))
    col = b.vec("SCALE", col, scale=b.m("MULTIPLY_ADD", age, 0.30, 0.82))
    col = b.mix(b.mul(b.m("GREATER_THAN", kind, 0.90), 0.7), col, F.srgb(0.60, 0.595, 0.565))            # cast again
    col = b.mix(b.mul(b.m("LESS_THAN", kind, 0.09), 0.6), col, F.srgb(0.33, 0.33, 0.325))                # mended with asphalt
    lanes = b.noise(b.combine(b.mul(x, 0.012), b.mul(y, 0.55)), 1.0, 1.0)                 # where the trucks drive
    lane = b.mul(b.step(lanes, 0.52, 0.68), b.step(n_mid, 0.25, 0.6, 0.4, 1.0))
    ruts = b.mul(_ruts(b, _road(b, x, y, land, road_x)), b.step(n_mid, 0.28, 0.55, 0.35, 1.0))
    ruts = b.mul(ruts, b.step(y, -14.0, 4.0, 1.0, 0.0))
    col = b.mix(b.mul(b.mx(lane, ruts), 0.55), col, F._scaled(base, 0.40))
    oil = b.step(b.m("MULTIPLY_ADD", n_mid, 0.72, b.mul(b.sub(1.0, n_big), 0.28)), 0.655, 0.71)
    col = b.mix(b.mul(oil, 0.7), col, (0.030, 0.028, 0.026))
    # earth blown and carried in from the land, thickest at the broken edge
    inside = b.m("MINIMUM", b.add(y, land), b.m("ABSOLUTE", b.sub(b.m("ABSOLUTE", x), qx)))
    inside = b.add(inside, b.m("MULTIPLY_ADD", n_mid, -7.0, b.m("MULTIPLY_ADD", n_big, -9.0, 7.0)))
    earth = b.step(inside, 0.0, 5.0, 1.0, 0.0)
    col = b.mix(b.mul(earth, 0.62), col, (0.155, 0.130, 0.092))
    # joints: dark, chipped wider here and there, green towards the land
    dj = b.m("MINIMUM", b.mul(b.m("PINGPONG", u, 0.5), SLAB[0]), b.mul(b.m("PINGPONG", v, 0.5), SLAB[1]))
    chip = b.m("MULTIPLY_ADD", b.step(n_mid, 0.50, 0.70), 0.07, 0.014)
    joint = b.step(b.sub(dj, chip), 0.0, 0.02, 1.0, 0.0)
    col = b.mix(b.mul(joint, 0.85), col, b.mix(b.mul(b.step(inside, 2.0, 16.0, 1.0, 0.0), b.step(n_mid, 0.42, 0.54)),
                                              (0.035, 0.034, 0.032), (0.045, 0.070, 0.018)))
    gully = _band(b, y, drain, 0.24, 0.02)
    col = b.mix(gully, col, F._scaled(base, 0.95))
    bars = b.m("GREATER_THAN", b.m("FRACT", b.m("DIVIDE", x, 0.09)), 0.45)
    col = b.mix(_band(b, y, drain, 0.15, 0.01), col, b.mix(bars, (0.012, 0.012, 0.012), (0.13, 0.115, 0.10)))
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


SHIP_COATS = {"funnel": ("funnel", 0.4), "ship_crane": ("crane", 0.4), "ship_gear": ("gear", 0.5), "ship_mark": ("mark", 0.5)}
LOGO_IMAGE = "FR ship logo"


def _smooth_paint(t, colour, rough: float):
    """``surroundings._paint`` with a colour that is read from the object."""
    from .surroundings import _coords, _noise, _principled, _ramp
    b = F._B(t)
    n = _noise(t, 3.0, 3.0, 0.5, _coords(t))
    k = b.lerp(_ramp(t, n, 0.0, 1.0), 0.96, 1.04)
    return _principled(t, F_scaled(b, colour, k), _ramp(t, n, rough * 0.85, rough * 1.15))


def _logo(t):
    """The company's logo as a sticker: the picture packed in the project, see-through where it is."""
    b = F._B(t)
    tex = t.node("ShaderNodeTexImage")
    tex.image, tex.extension = bpy.data.images.get(LOGO_IMAGE), "CLIP"
    t.link(t.node("ShaderNodeUVMap").outputs[0], tex.inputs[0])
    mix = t.node("ShaderNodeMixShader")
    t.link(tex.outputs["Alpha"], mix.inputs[0])
    t.link(t.node("ShaderNodeBsdfTransparent").outputs[0], mix.inputs[1])
    t.link(F._principled(t, b, tex.outputs["Color"], 0.45), mix.inputs[2])
    return mix.outputs[0]


def make(t, key: str):
    """The shader socket of one of ``KEYS``."""
    from .surroundings import _bump, _lines, _paint, _principled, _ral
    if key in ("open_ground", "quay_land"):
        return _ground(t, quay=key == "quay_land")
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
        return _worn_paint(t, _coat(t, "hull"), 1.0, 0.40, salt=True)
    if key == "hull_red_sea":
        return _worn_paint(t, _coat(t, "under"), 0.5, 0.6)
    if key == "hull_boot":
        return _worn_paint(t, _coat(t, "boot"), 0.8, 0.5)
    if key in ("ship_white", "ship_band"):
        return _ship_white(t, _coat(t, "house" if key == "ship_white" else "band"))
    if key in SHIP_COATS:
        name, rough = SHIP_COATS[key]
        return _smooth_paint(t, _coat(t, name), rough)
    if key == "ship_heli":
        return _paint(t, F.srgb(0.16, 0.33, 0.25), 0.8)
    if key == "ship_logo":
        return _logo(t)
    if key == "ship_glass":
        return _ship_glass(t)
    if key == "fence_wire":
        return _fence_wire(t)
    if key == "weeds":
        b = F._B(t)
        n = b.noise(t.node("ShaderNodeTexCoord").outputs["Object"], 0.9, 1.0)
        return _diffuse(t, b, b.mix(b.step(n, 0.35, 0.65), (0.050, 0.085, 0.018), (0.170, 0.150, 0.055)))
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
