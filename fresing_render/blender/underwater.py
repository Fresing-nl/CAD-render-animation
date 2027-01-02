"""The camera under water (task 0841, study 0597 piece U): the sea as a camera in it sees it, by itself.

Nothing to switch on: ``sync`` asks at every scene update, frame and render whether the scene's camera is in the water
(``core.underwater.is_under``, on the waves as drawn). While it is, the sea's own sheet gets a second look:

* **the water** = a volume that starts at the sheet (no closed body: Cycles finds the camera inside by itself). It takes
  light away (the project's clarity) and glows in the ocean type's colour, darker with the camera's depth;
* **the surface from below** = glass with the waves' normals turned round: the bright window overhead, a mirror round it;
* **the daylight** passes the sheet (shadow rays) and carries the net of dancing light onto the floor and the hull;
* **half in, half out**: a camera ray that meets the sheet nearer than ``LENS`` passes through – a ball of air round the
  lens, exact for every wave, nothing made per frame.

Out of the water nothing of this is drawn: the material's own output is the active one again, so a picture from above
costs and shows what it always did. The added nodes never change a link of the water's own ones (``detach`` takes them out
before ``surroundings`` sets the sea's numbers in place).

EEVEE: the same colour, fading and lens; the window without the bend of light, no mirrored hull, no dancing light."""

from __future__ import annotations

import functools
import json
import math

import bpy
from bpy.app.handlers import persistent

from ..core import sea as sea_core
from ..core import underwater as U
from ..core import weather as weather_core
from . import live_made

VERSION = 6
SEA = "FR Sea"
GROUP = "FR under water"
NODE, OUT, OUT_E = "fr_uw", "fr_uw_out", "fr_uw_out_eevee"
BENT = "FR water out Cycles"                    # a picked water's own output for Cycles (task 1035i, ``water_look``)
KEY = "fr_uw"                                  # on the sea object: 1 while its look from inside is on
ROLE = "fr_uw_role"                            # on the objects made here: wall / specks / beams / fog
WAS = "fr_uw_vol"                              # on the scene while the look is on: Cycles' way through volumes before
STEPS = 128                                    # see-through steps a ray may take (as a hall's, ``surroundings``)
LIGHT, DAY = "fr_bed_light", "fr_bed_light_day"      # task 0805's light on the floor; what it was before the dive
STATS = {"on": 0, "off": 0}


# ---- where the camera is ---------------------------------------------------------------------------------------


def _is_sea(ob) -> bool:
    return ob is not None and ob.get("fr_env") == "sea" and ob.type == "MESH" and bool(ob.data.materials)


def sea_object():
    ob = bpy.data.objects.get(SEA)
    if _is_sea(ob):
        return ob
    col = bpy.data.collections.get("FR Surroundings")
    for ob in (col.objects if col is not None else ()):
        if _is_sea(ob):
            return ob
    return None


def _place(ob, depsgraph):
    try:
        return ob.evaluated_get(depsgraph).matrix_world.copy() if depsgraph is not None else ob.matrix_world.copy()
    except (ReferenceError, RuntimeError):
        return ob.matrix_world.copy()


def _in_cut_box(ob, p) -> bool:
    """The lens stands in the cut-away's box: that is dry (the box attributes of ``surroundings``)."""
    if "fr_seacut_o" not in ob:
        return False
    o, u, size = ob["fr_seacut_o"], ob["fr_seacut_u"], ob["fr_seacut_s"]
    dx, dy = p[0] - o[0], p[1] - o[1]
    along, side = dx * u[0] + dy * u[1], abs(dx * u[1] - dy * u[0])
    return 0.0 < along < size[0] and side < size[1]


def under(scene, depsgraph=None) -> bool:
    """The scene's camera is in the water (as drawn, at the frame shown)."""
    return _under(scene, depsgraph, sea_object())


def _under(scene, depsgraph, ob):
    cam = scene.camera
    if ob is None or cam is None or cam.type != "CAMERA" or not hasattr(scene, "fresing"):
        return False
    p, m = _place(cam, depsgraph).translation, _place(ob, depsgraph).translation
    mat = ob.data.materials[0]
    if mat is None:
        return False
    waves = mat.get("fr_waves", "[]") if ob.modifiers.get("Waves") is not None else "[]"
    r = scene.render
    t = scene.frame_current_final * r.fps_base / max(r.fps, 1) if mat.get("fr_moving") else 0.0
    return _in_waves(p.x - m.x, p.y - m.y, p.z - m.z, t, waves, float(mat.get("fr_chop", 0.0))) \
        and not _in_cut_box(ob, p)


@functools.lru_cache(maxsize=1)
def _in_waves(x, y, z, t, waves, chop):
    """Several updates per picture. Keep only the last exact wave query, never Blender references."""
    return U.is_under(x, y, z, t, _wave_rows(waves), chop)


@functools.lru_cache(maxsize=2)
def _wave_rows(waves):
    """Time and the camera move every frame. Only a new sea changes the wave table."""
    try:
        return json.loads(waves)
    except ValueError:
        return []


# ---- the look from inside --------------------------------------------------------------------------------------


def _made(kind: str, idb):
    return live_made.made(kind, idb)


def _nb(nt):
    from . import surroundings
    return surroundings._NB(nt)


def _group():
    """The shader group between the water's own shader and the second output."""
    ng = bpy.data.node_groups.get(GROUP)
    if ng is not None and ng.get("fr_v") == VERSION and ng.library is None:
        return ng
    if ng is not None:
        ng.name = GROUP + " old"
    ng = _made("node_groups", bpy.data.node_groups.new(GROUP, "ShaderNodeTree"))
    ng["fr_v"] = VERSION
    for name, kind, value in (("Above", "Shader", None), ("Normal", "Vector", None), ("Foam", "Float", 0.0),
                              ("Time", "Float", 0.0), ("Drift", "Vector", (0.0, 0.0, 0.0)), ("Absorb", "Float", 0.25),
                              ("Colour", "Color", (*sea_core.UNDERWATER, 1.0)), ("Light", "Float", 1.0),
                              ("Dance", "Float", 1.0), ("Keep", "Vector", U.RED), ("Down", "Float", U.LOOK[0]),
                              ("Up", "Float", U.LOOK[2]), ("Tint", "Vector", (0.0, 0.0, 0.0)),
                              ("Sun", "Vector", (0.0, 0.0, 1.0)), ("Glow", "Float", 0.0)):
        s = ng.interface.new_socket(name, in_out="INPUT", socket_type="NodeSocket" + kind)
        if value is not None:
            s.default_value = value
    for name in ("Surface", "Volume", "Surface EEVEE"):
        ng.interface.new_socket(name, in_out="OUTPUT", socket_type="NodeSocketShader")
    b = _nb(ng)
    gin, gout = b.new("NodeGroupInput").outputs, b.new("NodeGroupOutput").inputs
    lp = b.new("ShaderNodeLightPath").outputs
    geo = b.new("ShaderNodeNewGeometry").outputs

    def mix(fac, a, c):
        n = b.new("ShaderNodeMixShader")
        b.put(n.inputs[0], fac)
        b.put(n.inputs[1], a)
        b.put(n.inputs[2], c)
        return n.outputs[0]

    # from below: glass with the waves' normal turned round (Cycles turns only its own normal on a back face)
    turned = b.vec("SCALE", gin["Normal"], scale=-1.0)
    glass = b.new("ShaderNodeBsdfGlass")
    glass.inputs["IOR"].default_value, glass.inputs["Roughness"].default_value = U.IOR, 0.02
    b.put(glass.inputs["Normal"], turned)
    # foam from below: a bright veil, the light comes through it
    veil = b.new("ShaderNodeBsdfTranslucent")
    veil.inputs["Color"].default_value = (*sea_core.FOAM, 1.0)
    below = mix(b.math("MULTIPLY", gin["Foam"], FOAM_VEIL), glass.outputs[0], veil.outputs[0])
    # far off: the water's own colour, as the wall under it (``core.underwater.WALL``)
    end = b.new("ShaderNodeEmission")
    b.put(end.inputs["Color"], gin["Colour"])
    b.put(end.inputs["Strength"], b.math("MULTIPLY", gin["Light"], U.LOOK[1]))
    dist = b.new("ShaderNodeCameraData").outputs["View Distance"]
    below = mix(b.math("GREATER_THAN", dist, 0.75 * U.WALL), below, end.outputs[0])
    face = mix(geo["Backfacing"], gin["Above"], below)
    # daylight passes, with the net of dancing light
    net = b.new("ShaderNodeBsdfTransparent")
    b.put(net.inputs["Color"], _net(b, gin, lp))
    face = mix(lp["Is Shadow Ray"], face, net.outputs[0])
    # the ball of air round the lens
    near = b.math("LESS_THAN", dist, U.LENS)
    clear = b.new("ShaderNodeBsdfTransparent").outputs[0]
    lens = b.math("MULTIPLY", near, lp["Is Camera Ray"])
    b.put(gout["Surface"], mix(lens, face, clear))

    # the water: a straight look loses all of it, the daylight on its way less (and red first). The glow goes with
    # what is taken away, or a mirrored ray would shine LIGHT_SHARE times too bright (the study's pale far sea)
    # what the lens sees in a mirror (the surface from below) or through a wave fades as what it sees straight on
    light = b.math("MAXIMUM", lp["Is Shadow Ray"], lp["Is Diffuse Ray"])
    mirrored = b.math("MULTIPLY", b.math("MAXIMUM", lp["Is Glossy Ray"], lp["Is Transmission Ray"]), b.math("SUBTRACT", 1.0, light))
    seen = b.math("MAXIMUM", lp["Is Camera Ray"], mirrored)
    density = b.math("MULTIPLY", gin["Absorb"], b.ramp(seen, 0.0, 1.0, U.LIGHT_SHARE, 1.0))
    absorb = b.new("ShaderNodeVolumeAbsorption")
    kept = b.vec("ADD", b.vec("SCALE", gin["Keep"], scale=b.math("SUBTRACT", 1.0, seen)), b.vec("SCALE", gin["Tint"], scale=seen))
    b.put(absorb.inputs["Color"], kept)
    b.put(absorb.inputs["Density"], density)
    # a colour that travels further gathers its glow over a longer way: weaker per metre, or the far water changed colour
    glow = b.new("ShaderNodeEmission")
    less = b.vec("SUBTRACT", (1.0, 1.0, 1.0), b.vec("SCALE", gin["Tint"], scale=seen))
    b.put(glow.inputs["Color"], b.vec("MULTIPLY", gin["Colour"], less))
    up = b.math("MULTIPLY", b.sep(geo["Incoming"])["Z"], -1.0)          # 1 looking straight up, -1 straight down
    look = b.math("MULTIPLY_ADD", b.ramp(up, -1.0, 0.0, 1.0, 0.0), b.math("SUBTRACT", gin["Down"], U.LOOK[1]), U.LOOK[1])
    look = b.math("MULTIPLY_ADD", b.ramp(up, 0.0, 1.0), b.math("SUBTRACT", gin["Up"], U.LOOK[1]), look)
    look = b.math("MULTIPLY_ADD", _lobe(b, geo["Incoming"], gin["Sun"]), gin["Glow"], look)
    b.put(glow.inputs["Strength"], b.math("MULTIPLY", b.math("MULTIPLY", density, gin["Light"]), look))
    add = b.new("ShaderNodeAddShader")
    b.put(add.inputs[0], absorb.outputs[0])
    b.put(add.inputs[1], glow.outputs[0])
    b.put(gout["Volume"], add.outputs[0])

    # EEVEE: the window drawn (sky seen straight through it), the mirror round it in the water's colour
    slant = b.math("ABSOLUTE", b.vec("DOT_PRODUCT", geo["Incoming"], gin["Normal"]))
    window = b.ramp(slant, 0.60, 0.72, 0.0, 0.92, smooth=True)
    mirror = b.new("ShaderNodeEmission")
    b.put(mirror.inputs["Color"], gin["Colour"])
    b.put(mirror.inputs["Strength"], b.math("MULTIPLY", gin["Light"], 1.3))
    drawn = mix(b.math("MULTIPLY", gin["Foam"], FOAM_VEIL), mix(window, mirror.outputs[0], clear), veil.outputs[0])
    b.put(gout["Surface EEVEE"], mix(near, mix(geo["Backfacing"], gin["Above"], drawn), clear))
    return ng


def _lobe(b, incoming, sun):
    """0 … 1.4: how much a look towards the sun gathers more of its light (small things in water throw it forwards)."""
    to = b.math("MAXIMUM", b.math("MULTIPLY", b.vec("DOT_PRODUCT", incoming, sun), -1.0), 0.0)
    return b.math("MULTIPLY_ADD", b.math("POWER", to, 14.0), 1.0, b.math("MULTIPLY", b.math("POWER", to, 3.0), 0.4))


FOAM_VEIL = 0.55                               # how much a white cap hides from below


def _net(b, gin, lp):
    """The colour the daylight takes on at the surface: a net of bright lines that slides with the waves and changes with
    the sea's clock; none just under the surface, full at 2 – 12 m, washed out by 40 m."""
    c = U.NET
    co = b.new("ShaderNodeTexCoord").outputs["Object"]
    pos = b.vec("ADD", co, b.vec("SCALE", gin["Drift"], scale=gin["Time"]))
    # the surface is as good as flat: x, y and the clock as the third way (four ways cost a fifth of the picture)
    flat = b.sep(pos)
    pos = b.comb(flat["X"], flat["Y"], 0.0)
    warp = b.new("ShaderNodeTexNoise", noise_dimensions="3D")
    warp.inputs["Scale"].default_value = 0.35
    b.put(warp.inputs["Vector"], b.vec("ADD", pos, b.comb(0.0, 0.0, b.math("MULTIPLY", gin["Time"], 0.29))))
    w = c["warp"]
    pos = b.vec("ADD", pos, b.vec("MULTIPLY_ADD", warp.outputs["Color"], (w, w, 0.0), (-w / 2, -w / 2, 0.0)))
    lines = None
    for cell, off in ((c["cell"], 0.0), (c["cell2"], 7.3)):
        v = b.new("ShaderNodeTexVoronoi", voronoi_dimensions="3D", feature="DISTANCE_TO_EDGE")
        v.inputs["Scale"].default_value = 1.0 / cell
        b.put(v.inputs["Vector"], b.vec("ADD", pos, b.comb(0.0, 0.0, b.math("MULTIPLY_ADD", gin["Time"], c["evolve"] * cell, off))))
        line = b.math("POWER", b.ramp(v.outputs["Distance"], 0.0, c["line"] / cell, 1.0, 0.0), c["soft"])
        lines = line if lines is None else b.math("MAXIMUM", lines, b.math("MULTIPLY", line, 0.7))
    far = lp["Ray Length"]
    amount = b.math("MULTIPLY", b.math("MULTIPLY", b.ramp(far, 0.3, 2.0), b.ramp(far, 12.0, 40.0, 1.0, 0.1)), gin["Dance"])
    k = b.math("MULTIPLY_ADD", lines, c["gain"], c["base"] - 1.0)
    k = b.math("MULTIPLY_ADD", k, amount, 1.0)
    return b.comb(k, k, k)


def _own_output(nt):
    return next((n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial" and n.name not in (OUT, OUT_E, BENT)), None)


def _foam_socket(princ):
    """The water's own foam (white caps, wake) as its roughness reads it, or None."""
    links = princ.inputs["Roughness"].links
    n = links[0].from_node if links else None
    if n is not None and n.bl_idname == "ShaderNodeMapRange" and n.inputs["To Min"].is_linked and n.inputs["Value"].is_linked:
        return n.inputs["Value"].links[0].from_socket
    return None


def attach(mat):
    """The second look's nodes beside the water's own (no link of those changes). Returns the group node or None."""
    nt = mat.node_tree
    node = nt.nodes.get(NODE)
    if node is not None and node.node_tree is not None and node.node_tree.get("fr_v") == VERSION:
        return node
    detach(mat)
    own = _own_output(nt)
    princ = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"), None)
    if own is None or princ is None or not own.inputs["Surface"].is_linked:
        return None
    own.is_active_output = True
    node = nt.nodes.new("ShaderNodeGroup")
    node.name, node.location = NODE, (own.location.x, -400)
    node.node_tree = _group()
    nt.links.new(own.inputs["Surface"].links[0].from_socket, node.inputs["Above"])
    if princ.inputs["Normal"].is_linked:
        nt.links.new(princ.inputs["Normal"].links[0].from_socket, node.inputs["Normal"])
    foam, clock = _foam_socket(princ), nt.nodes.get("fr_time")
    if foam is not None:
        nt.links.new(foam, node.inputs["Foam"])
    if clock is not None:
        nt.links.new(clock.outputs[0], node.inputs["Time"])
    for name, surface, volume in ((OUT, "Surface", "Volume"), (OUT_E, "Surface EEVEE", None)):
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.name, out.location = name, (own.location.x + 220, -400)
        out.is_active_output = False
        nt.links.new(node.outputs[surface], out.inputs["Surface"])
        if volume:
            nt.links.new(node.outputs[volume], out.inputs["Volume"])
    own.is_active_output = True
    return node


def detach(mat) -> None:
    """Takes the second look's nodes out (before the water's own nodes are given new numbers in place)."""
    nt = getattr(mat, "node_tree", None)
    if nt is None:
        return
    for name in (NODE, OUT, OUT_E):
        n = nt.nodes.get(name)
        if n is None:
            continue
        if name == NODE:
            for k in ("Light", "Dance", "Glow"):
                _undrive(n.inputs[k])
        nt.nodes.remove(n)


def _switch(mat, on: bool) -> None:
    """Which output draws: an output made for one engine always wins, one for all engines only when it is active."""
    nt = mat.node_tree
    own = _own_output(nt)
    for name, engine in ((OUT, "CYCLES"), (OUT_E, "EEVEE")):
        n = nt.nodes.get(name)
        if n is not None and n.target != (engine if on else "ALL"):
            n.target = engine if on else "ALL"
            n.is_active_output = False
    bent = nt.nodes.get(BENT)
    if bent is not None and bent.target != ("ALL" if on else "CYCLES"):
        bent.target = "ALL" if on else "CYCLES"
        bent.is_active_output = False
    if own is not None and not own.is_active_output:
        own.is_active_output = True


# ---- numbers ---------------------------------------------------------------------------------------------------


def _put(sock, v) -> None:
    from . import surroundings
    if not surroundings._same_value(sock.default_value, v):
        sock.default_value = v


def _undrive(sock) -> None:
    ad = sock.id_data.animation_data
    path = sock.path_from_id("default_value")
    if ad is not None and ad.drivers.find(path) is not None:
        sock.driver_remove("default_value")


def _drive(sock, expr: str, scene) -> None:
    """``sock`` follows ``expr`` (a simple expression: scripts off) of the weather's channels and the camera's height."""
    from . import weather_sky
    path = sock.path_from_id("default_value")
    ad = sock.id_data.animation_data
    fc = ad.drivers.find(path) if ad is not None else None
    if fc is not None and fc.driver.expression == expr and all(
            v.targets[0].id == scene for v in fc.driver.variables):
        return
    weather_sky.drive(sock, "default_value", expr, scene, extra={"cz": "camera.matrix_world[3][2]"} if "cz" in expr else None)


def values(s) -> dict:
    """The look's sliders as they stand now (%)."""
    return {k.key: float(getattr(s, k.prop)) for k in U.SLIDERS}


def clarity(s) -> float:
    """How clear (m) the water is for a camera in it: Water clarity as the look takes it."""
    return U.clarity_of(s.sea_under_look, s.sea_clarity, s.sea_uw_sight)


_FILLING = [False]


def look_picked(s) -> None:
    """A look puts the sliders where it wants them."""
    _FILLING[0] = True
    try:
        own = U.look(s.sea_under_look).values
        for k in U.SLIDERS:
            if abs(getattr(s, k.prop) - own[k.key]) > 1e-4:
                setattr(s, k.prop, own[k.key])
    finally:
        _FILLING[0] = False
    moved(s)


def moved(s) -> None:
    """A slider moved: only the look's numbers change, nothing is built (a live 3D view follows the mouse)."""
    if not _FILLING[0] and s.live_update:
        _live(s.id_data, None, True)


def _light_words(scene, level: float) -> tuple:
    """(the light in the water at the camera's depth, the share of direct sun): expressions for the drivers."""
    from . import surroundings, weather
    s = scene.fresing
    k = U.LIGHT_SHARE * sea_core.absorption(clarity(s)) * s.sea_uw_deep / 100.0
    depth = f"exp({k:.5f} * min(cz - {level:.3f}, 0))"
    if weather.sky_on(scene):
        c = 1.0 - sea_core.OVERCAST_LIGHT
        day = "min(max(day, 0), 1)"
        return (f"({day} * (1 - {c:g} * min(max(clouds, 0), 1)) + {sea_core.NIGHT_LIGHT:g}) * {depth}",
                f"{day} * (1 - min(max(clouds, 0), 1))")
    return f"{surroundings._light_now(s):.4f} * {depth}", f"{0.0 if s.sky_weather == 'OVERCAST' else 1.0:g}"


def _numbers(scene, ob, node) -> None:
    """The project's settings into the look (no new nodes)."""
    s, mat = scene.fresing, ob.data.materials[0]
    light, sun = _light_words(scene, float(ob.matrix_world.translation.z))
    look, v = U.look(s.sea_under_look), values(s)
    water = U.tuned(look.colour or U.colour(mat.get("fr_scatter")), v["hue"], v["strong"])
    colour = (*(c * v["bright"] / 100.0 for c in water), 1.0)
    down, up = U.slope(v["contrast"])
    _put(node.inputs["Absorb"], sea_core.absorption(clarity(s)))
    _put(node.inputs["Keep"], look.keep)
    _put(node.inputs["Tint"], U.tint(water))
    _put(node.inputs["Down"], down)
    _put(node.inputs["Up"], up)
    _put(node.inputs["Colour"], colour)
    way = _sun_way(scene)
    _put(node.inputs["Sun"], way)
    _drive(node.inputs["Light"], light, scene)
    for name, k in (("Dance", v["dance"] / 100.0), ("Glow", U.GLOW * v["glow"] / 100.0)):
        if k > 0.0:
            _drive(node.inputs[name], f"{sun} * {k:g}", scene)
        else:
            _undrive(node.inputs[name])
            _put(node.inputs[name], 0.0)
    rows = json.loads(mat.get("fr_waves", "[]"))
    d = (-rows[0][1] * U.NET["drift"], -rows[0][2] * U.NET["drift"], 0.0) if rows else (0.0, 0.0, 0.0)
    _put(node.inputs["Drift"], d)
    bits = bpy.data.node_groups.get("FR under water specks")
    many = bits.nodes.get("fr_many") if bits is not None else None
    if many is not None and many.integer != round(U.SPECKS * v["bits"] / 100.0):
        many.integer = round(U.SPECKS * v["bits"] / 100.0)
    for role in ("wall", "beams", "fog"):
        o = _helper(role)
        m = o.data.materials[0] if o is not None and len(o.data.materials) else None
        g = m.node_tree.nodes.get("fr_glow") if m is not None else None
        if g is None:
            continue
        if role != "beams":
            _put(g.inputs["Color"], colour)
        k = m.node_tree.nodes["fr_light"].outputs[0]
        _drive(k, light, scene)
        a = m.node_tree.nodes.get("fr_absorb")
        if a is not None:
            _put(a.outputs[0], sea_core.absorption(clarity(s)))
        if role == "beams":
            _put(g.inputs["Color"], (*U.beam_colour(water), 1.0))
            nodes = m.node_tree.nodes
            _drive(nodes["fr_much"].outputs[0], f"{sun} * {U.BEAM_GLOW * v['beams'] / 100.0:g}", scene)
            _put(nodes["fr_trough"].outputs[0], float(ob.matrix_world.translation.z) - U.trough(rows))
            for i, w in enumerate(way):
                for tree in (nodes, o.modifiers[0].node_group.nodes):
                    _put(tree["fr_sun"].inputs[i], w)


# ---- the few objects: the far wall, the specks, the sunbeams, EEVEE's fog ------------------------------------------


def _collection():
    from . import surroundings
    return bpy.data.collections.get(surroundings.COLLECTION)


def _helper(role: str):
    ob = bpy.data.objects.get(f"FR Sea: under water {role}")
    return ob if ob is not None and ob.get(ROLE) == role else None


def helpers() -> list:
    return [o for o in map(_helper, ("wall", "specks", "beams", "fog")) if o is not None]


def _kept(kind: str, name: str, *args):
    """The datablock of this name (a live update writes into what is there, ``live_made``), else a new one."""
    ids = getattr(bpy.data, kind)
    idb = ids.get(name)
    return idb if idb is not None and idb.library is None else _made(kind, ids.new(name, *args))


def _new(role: str, me, col, level: float, x: float = 0.0, y: float = 0.0):
    ob = _made("objects", bpy.data.objects.new(f"FR Sea: under water {role}", me))
    ob[ROLE] = role
    ob["fr_helper"] = True
    ob.hide_select = True
    ob.location = (x, y, level)
    col.objects.link(ob)
    for k in ("visible_diffuse", "visible_glossy", "visible_transmission", "visible_shadow", "visible_volume_scatter"):
        if hasattr(ob, k):
            setattr(ob, k, False)
    return ob


def _material(role: str):
    """An empty material with the driven light and the water's colour ready: (material, node writer, colour node, light)."""
    mat = _kept("materials", f"FR_env under water {role}")
    mat["fr_env"] = "under"
    mat.use_nodes = True
    mat.node_tree.nodes.clear()
    b = _nb(mat.node_tree)
    glow = b.new("ShaderNodeEmission")
    glow.name = "fr_glow"
    light = b.new("ShaderNodeValue")
    light.name = "fr_light"
    light.outputs[0].default_value = 1.0
    if hasattr(mat, "cycles"):
        mat.cycles.emission_sampling = "NONE"
    return mat, b, glow, light.outputs[0]


def _mesh(role: str, points, faces, mat):
    me = _kept("meshes", f"FR Sea: under water {role}")
    me.clear_geometry()
    me.materials.clear()
    me.from_pydata(points, [], faces)
    if mat is not None:
        me.materials.append(mat)
    return me


def _ring(radius: float, bottom: float, top: float, n: int = 64):
    pts = [(radius * math.cos(2 * math.pi * i / n), radius * math.sin(2 * math.pi * i / n), z)
           for z in (bottom, top) for i in range(n)]
    return pts, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]


def _make_wall(col, level, x, y):
    """Ends a level look in the water's colour, a ring with a flat rim that goes with the camera (``core.underwater.WALL``)."""
    mat, b, glow, light = _material("wall")
    b.put(glow.inputs["Strength"], b.math("MULTIPLY", light, U.LOOK[1]))
    out = b.new("ShaderNodeOutputMaterial")
    b.put(out.inputs["Surface"], glow.outputs[0])
    pts, faces = _ring(U.WALL, -400.0, 0.0)
    n = len(pts) // 2
    pts += [(px * U.LID / U.WALL, py * U.LID / U.WALL, 0.0) for px, py, _z in pts[n:]]
    faces += [(n + i, n + (i + 1) % n, 2 * n + (i + 1) % n, 2 * n + i) for i in range(n)]
    ob = _new("wall", _mesh("wall", pts, faces, mat), col, level, x, y)
    ob.visible_glossy = ob.visible_transmission = True         # what the surface mirrors ends there too

    def build(b):
        c = b.sep(_camera_place(b))
        move = b.new("GeometryNodeTransform")
        b.put(move.inputs["Geometry"], b.new("NodeGroupInput").outputs[0])
        b.put(move.inputs["Translation"], b.comb(c["X"], c["Y"], 0.0))
        return move.outputs[0]
    _geometry("wall", ob, build, takes=True)


def _make_fog(col, level, x, y):
    """EEVEE knows no volume behind an open sheet: a closed drum of the same water, seen by EEVEE only."""
    mat, b, glow, light = _material("fog")
    sigma = b.new("ShaderNodeValue")
    sigma.name = "fr_absorb"
    ab = b.new("ShaderNodeVolumeAbsorption")
    ab.inputs["Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    b.put(ab.inputs["Density"], sigma.outputs[0])
    b.put(glow.inputs["Strength"], b.math("MULTIPLY", b.math("MULTIPLY", sigma.outputs[0], light), U.LOOK[1]))
    add = b.new("ShaderNodeAddShader")
    b.put(add.inputs[0], ab.outputs[0])
    b.put(add.inputs[1], glow.outputs[0])
    out = b.new("ShaderNodeOutputMaterial")
    b.put(out.inputs["Volume"], add.outputs[0])
    n = 64
    pts, faces = _ring(400.0, -400.0, 0.0, n)
    faces += [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    _new("fog", _mesh("fog", pts, faces, mat), col, level, x, y)


def _camera_place(b):
    cam = b.new("GeometryNodeInputActiveCamera")
    info = b.new("GeometryNodeObjectInfo", transform_space="RELATIVE")
    b.put(info.inputs["Object"], cam.outputs[0])
    return info.outputs["Location"]


def _geometry(role: str, ob, build, takes: bool = False):
    ng = _kept("node_groups", f"FR under water {role}", "GeometryNodeTree")
    ng["fr_v"] = VERSION
    ng.nodes.clear()
    ng.interface.clear()
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    if takes:
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    b = _nb(ng)
    out = build(b)
    b.put(b.new("NodeGroupOutput").inputs[0], out)
    ob.modifiers.new("FR under water", "NODES").node_group = ng


def _make_specks(col, level, x, y):
    """Bits floating in the water: a box of them that stays round the camera while they drift through it."""
    mat, b, _glow, _light = _material("specks")
    mat.node_tree.nodes.clear()
    p = b.new("ShaderNodeBsdfPrincipled")
    b.put(b.new("ShaderNodeOutputMaterial").inputs["Surface"], p.outputs[0])
    p.inputs["Base Color"].default_value, p.inputs["Roughness"].default_value = (0.24, 0.25, 0.21, 1.0), 0.9
    ob = _new("specks", _mesh("specks", [], [], mat), col, level, x, y)
    h = U.SPECK_REACH

    def build(b):
        def rnd(lo, hi, seed, kind="FLOAT_VECTOR"):
            n = b.new("FunctionNodeRandomValue", data_type=kind)
            socks = [s for s in n.inputs if s.enabled]
            for s in socks:
                if s.name in ("Min", "Max"):
                    s.default_value = lo if s.name == "Min" else hi
                elif s.name == "Seed":
                    s.default_value = seed
            return next(s for s in n.outputs if s.enabled)
        cam = _camera_place(b)
        t = b.new("GeometryNodeInputSceneTime").outputs["Seconds"]
        pts = b.new("GeometryNodePoints")
        many = b.new("FunctionNodeInputInt")
        many.name, many.integer = "fr_many", U.SPECKS
        b.put(pts.inputs["Count"], many.outputs[0])
        sway = b.vec("SINE", b.vec("MULTIPLY_ADD", b.comb(t, t, t), (0.7, 0.9, 1.1), rnd((0.0,) * 3, (6.28,) * 3, 4)))
        at = b.vec("ADD", rnd((0.0,) * 3, (2 * h,) * 3, 3), b.vec("SCALE", U.SPECK_DRIFT, scale=t))
        at = b.vec("MULTIPLY_ADD", sway, (0.05, 0.05, 0.08), at)
        rel = b.vec("SUBTRACT", b.vec("WRAP", b.vec("SUBTRACT", at, cam), (2 * h,) * 3, (0.0,) * 3), (h, h, h))
        put = b.new("GeometryNodeSetPosition")
        b.put(put.inputs["Geometry"], pts.outputs[0])
        b.put(put.inputs["Position"], b.vec("ADD", rel, cam))
        z = b.sep(b.new("GeometryNodeInputPosition").outputs[0])["Z"]
        off = b.math("MAXIMUM", b.math("GREATER_THAN", z, -0.4),
                     b.math("LESS_THAN", b.vec("DISTANCE", b.new("GeometryNodeInputPosition").outputs[0], cam), U.SPECK_NEAR))
        drop = b.new("GeometryNodeDeleteGeometry")
        b.put(drop.inputs["Geometry"], put.outputs[0])
        b.put(drop.inputs["Selection"], off)
        bit = b.new("GeometryNodeMeshIcoSphere")
        bit.inputs["Radius"].default_value, bit.inputs["Subdivisions"].default_value = 1.0, 1
        inst = b.new("GeometryNodeInstanceOnPoints")
        b.put(inst.inputs["Points"], drop.outputs[0])
        b.put(inst.inputs["Instance"], bit.outputs["Mesh"])
        b.put(inst.inputs["Rotation"], rnd((0.0,) * 3, (6.28,) * 3, 7))
        size = b.vec("SCALE", rnd((0.35, 0.6, 0.8), (0.8, 1.0, 1.6), 6), scale=rnd(*U.SPECK_SIZE, 5, "FLOAT"))
        b.put(inst.inputs["Scale"], size)
        paint = b.new("GeometryNodeSetMaterial")
        paint.inputs["Material"].default_value = mat
        b.put(paint.inputs["Geometry"], inst.outputs[0])
        return paint.outputs[0]
    _geometry("specks", ob, build)


def _sun_way(scene) -> tuple:
    """The way to the sun as light runs under water."""
    from . import weather
    if weather.sky_on(scene):
        el = float(scene.get(weather_core.prop("sun_el"), 45.0))
        az = float(scene.get(weather_core.prop("sun_az"), 0.0))
        rot = math.radians(az)                             # the channels' azimuth: anticlockwise from +x
        x, y = math.cos(rot), math.sin(rot)
        e = math.radians(max(el, 3.0))
    else:
        rot, e = math.radians(scene.fresing.light_rotation), math.radians(max(scene.fresing.sun_elevation, 3.0))
        x, y = math.sin(rot), math.cos(rot)                # the sky's own turn
    w = U.sun_height(e)
    return x * math.cos(w), y * math.cos(w), math.sin(w)


def _make_beams(scene, col, level, x, y):
    """Sunbeams: strips of glow round the camera, along the sunlight, their flat side to the camera. Thin sheets, not a
    volume: a picture hardly takes longer. A ray towards the sun (in the shader) ends a beam where a hull is in its way."""
    mat, b, glow, light = _material("beams")
    sun = b.new("ShaderNodeCombineXYZ")
    sun.name = "fr_sun"
    much, trough = b.new("ShaderNodeValue"), b.new("ShaderNodeValue")
    much.name, trough.name = "fr_much", "fr_trough"
    clock = b.new("ShaderNodeValue")
    clock.name = "fr_time"
    geo = b.new("ShaderNodeNewGeometry").outputs
    own = b.sep(b.new("ShaderNodeAttribute", attribute_name="fr_beam").outputs["Vector"])      # across, along, its own number
    across, along, own_no = own["X"], own["Y"], own["Z"]
    # soft at both sides, with finer streaks in it that wander with the waves
    side = b.math("SUBTRACT", 1.0, b.math("POWER", b.math("ABSOLUTE", b.math("MULTIPLY_ADD", across, 2.0, -1.0)), 1.5))
    n = b.new("ShaderNodeTexNoise", noise_dimensions="2D")
    n.inputs["Scale"].default_value, n.inputs["Detail"].default_value = 1.0, 2.0
    b.put(n.inputs["Vector"], b.comb(b.math("MULTIPLY_ADD", across, 3.0, b.math("MULTIPLY", own_no, 40.0)),
                                     b.math("MULTIPLY", clock.outputs[0], 0.35), 0.0))
    streak = b.math("MULTIPLY", b.math("MULTIPLY", side, side), b.ramp(n.outputs["Fac"], 0.35, 0.7))
    fade = b.math("MULTIPLY", b.ramp(along, 0.0, 0.06), b.math("POWER", b.math("SUBTRACT", 1.0, along), 1.4))
    dist = b.new("ShaderNodeCameraData").outputs["View Distance"]
    fade = b.math("MULTIPLY", fade, b.ramp(dist, 1.5, 6.0, smooth=True))
    ray = b.new("ShaderNodeRaycast")
    b.put(ray.inputs["Position"], geo["Position"])
    b.put(ray.inputs["Direction"], sun.outputs[0])
    under = b.math("SUBTRACT", trough.outputs[0], b.sep(geo["Position"])["Z"])         # up to the deepest trough, not the sheet
    b.put(ray.inputs["Length"], b.math("MAXIMUM", b.math("DIVIDE", under, b.sep(sun.outputs[0])["Z"]), 0.001))
    free = b.math("SUBTRACT", 1.0, ray.outputs["Is Hit"])
    lobe = b.math("MULTIPLY_ADD", _lobe(b, geo["Incoming"], sun.outputs[0]), 1.3, 0.45)
    k = b.math("MULTIPLY", b.math("MULTIPLY", streak, fade), b.math("MULTIPLY", free, lobe))
    b.put(glow.inputs["Strength"], b.math("MULTIPLY", k, b.math("MULTIPLY", light, much.outputs[0])))
    add = b.new("ShaderNodeAddShader")
    b.put(add.inputs[0], glow.outputs[0])
    b.put(add.inputs[1], b.new("ShaderNodeBsdfTransparent").outputs[0])
    b.put(b.new("ShaderNodeOutputMaterial").inputs["Surface"], add.outputs[0])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    from . import surroundings
    surroundings._time_driver(clock.outputs[0], "default_value", scene, 1.0)
    ob = _new("beams", _mesh("beams", [], [], mat), col, level, x, y)
    h = U.BEAM_REACH

    def build(b):
        def rnd(lo, hi, seed, kind="FLOAT"):
            n = b.new("FunctionNodeRandomValue", data_type=kind)
            for s in (s for s in n.inputs if s.enabled):
                if s.name in ("Min", "Max", "Seed"):
                    s.default_value = {"Min": lo, "Max": hi, "Seed": seed}[s.name]
            return next(s for s in n.outputs if s.enabled)
        sun = b.new("ShaderNodeCombineXYZ")
        sun.name = "fr_sun"
        cam = _camera_place(b)
        flat = b.vec("MULTIPLY", cam, (1.0, 1.0, 0.0))
        pts = b.new("GeometryNodePoints")
        pts.inputs["Count"].default_value = U.BEAMS
        # they stay where they are in the sea; the box of them goes with the camera
        rel = b.vec("SUBTRACT", b.vec("WRAP", b.vec("SUBTRACT", rnd((0.0,) * 3, (2 * h, 2 * h, 0.0), 3, "FLOAT_VECTOR"), flat),
                                      (2 * h, 2 * h, 1.0), (0.0,) * 3), (h, h, 0.0))
        put = b.new("GeometryNodeSetPosition")
        b.put(put.inputs["Geometry"], pts.outputs[0])
        b.put(put.inputs["Position"], b.vec("ADD", rel, flat))
        strip = b.new("GeometryNodeMeshGrid")
        for i, v in enumerate((1.0, 1.0, 2, 2)):
            strip.inputs[i].default_value = v
        P = b.sep(b.new("GeometryNodeInputPosition").outputs[0])
        mark = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT")
        mark.inputs["Name"].default_value = "fr_beam"
        b.put(mark.inputs["Geometry"], strip.outputs["Mesh"])
        b.put(mark.inputs["Value"], b.comb(b.math("ADD", P["X"], 0.5), b.math("SUBTRACT", 0.5, P["Y"]), 0.0))
        hang = b.new("GeometryNodeTransform")                  # its top at the point
        hang.inputs["Translation"].default_value = (0.0, -0.5, 0.0)
        b.put(hang.inputs["Geometry"], mark.outputs[0])
        turn = b.new("FunctionNodeAxesToRotation", primary_axis="Y", secondary_axis="X")
        mid = b.vec("SUBTRACT", b.new("GeometryNodeInputPosition").outputs[0], cam)
        b.put(turn.inputs[0], sun.outputs[0])
        b.put(turn.inputs[1], b.vec("CROSS_PRODUCT", sun.outputs[0], mid))
        inst = b.new("GeometryNodeInstanceOnPoints")
        b.put(inst.inputs["Points"], put.outputs[0])
        b.put(inst.inputs["Instance"], hang.outputs[0])
        b.put(inst.inputs["Rotation"], turn.outputs[0])
        long = rnd(*U.BEAM_LENGTH, 6)
        b.put(inst.inputs["Scale"], b.comb(rnd(*U.BEAM_WIDTH, 5), long, 1.0))
        no = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT", domain="INSTANCE")
        no.inputs["Name"].default_value = "fr_no"
        b.put(no.inputs["Geometry"], inst.outputs[0])
        b.put(no.inputs["Value"], rnd(0.0, 1.0, 8))
        real = b.new("GeometryNodeRealizeInstances")
        b.put(real.inputs[0], no.outputs[0])
        both = b.new("GeometryNodeStoreNamedAttribute", data_type="FLOAT_VECTOR", domain="POINT")
        both.inputs["Name"].default_value = "fr_beam"
        read = b.new("GeometryNodeInputNamedAttribute", data_type="FLOAT_VECTOR")
        read.inputs[0].default_value = "fr_beam"
        num = b.new("GeometryNodeInputNamedAttribute", data_type="FLOAT")
        num.inputs[0].default_value = "fr_no"
        b.put(both.inputs["Geometry"], real.outputs[0])
        b.put(both.inputs["Value"], b.vec("ADD", read.outputs[0], b.comb(0.0, 0.0, num.outputs[0])))
        paint = b.new("GeometryNodeSetMaterial")
        paint.inputs["Material"].default_value = mat
        b.put(paint.inputs["Geometry"], both.outputs[0])
        return paint.outputs[0]
    _geometry("beams", ob, build)


def _remove(ob) -> None:
    """A helper with everything only it uses."""
    groups = [m.node_group for m in ob.modifiers if m.type == "NODES" and m.node_group is not None]
    me = ob.data
    mats = [m for m in me.materials if m is not None]
    bpy.data.objects.remove(ob)
    for kind, ids in (("meshes", [me]), ("node_groups", groups), ("materials", mats)):
        for i in ids:
            if i.users == 0:
                getattr(bpy.data, kind).remove(i)


def _set(ob, attr: str, v) -> None:
    if getattr(ob, attr) != v:
        setattr(ob, attr, v)


def _ensure_helpers(scene, ob) -> None:
    col = _collection()
    if col is None:
        return
    at = ob.matrix_world.translation
    for role, make in (("wall", _make_wall), ("fog", _make_fog), ("specks", _make_specks)):
        if _helper(role) is None:
            make(col, at.z, at.x, at.y)
    if scene.fresing.sea_uw_beams > 0.0 and _helper("beams") is None:
        _make_beams(scene, col, at.z, at.x, at.y)
    under_waves = U.trough(json.loads(ob.data.materials[0].get("fr_waves", "[]")))
    for o in helpers():
        to = (at.x, at.y, at.z - (under_waves if o.get(ROLE) == "wall" else 0.0))
        if max(abs(o.location[i] - to[i]) for i in range(3)) > 1e-4:
            o.location = to


def _even_water(scene, on: bool) -> None:
    """Cycles walks through the water in one step while the look is on: it is the same everywhere. Its own way (from
    Blender 5) feels its way along it and took 1.4 x as long for the same picture. Put back as it was afterwards."""
    c = getattr(scene, "cycles", None)
    if c is None or not hasattr(c, "volume_biased"):
        return
    if on and WAS not in scene:
        scene[WAS] = int(c.volume_biased)
        _set(c, "volume_biased", True)
    elif not on and WAS in scene:
        _set(c, "volume_biased", bool(scene[WAS]))
        del scene[WAS]


def _show(scene, on: bool) -> None:
    _even_water(scene, on)
    shown = bool(scene.fresing.env_show_in_view)
    eevee = scene.render.engine != "CYCLES"
    want = {"wall": on, "specks": on, "fog": on and eevee, "beams": on and scene.fresing.sea_uw_beams > 0.0}
    for role, w in want.items():
        o = _helper(role)
        if o is not None:
            _set(o, "hide_render", not w)
            _set(o, "hide_viewport", not (w and shown))
    c = getattr(scene, "cycles", None)
    if want["beams"] and c is not None and c.transparent_max_bounces < STEPS:
        c.transparent_max_bounces = STEPS                      # a look passes many beams (Cycles shows black when it runs out)
    col = _collection()
    for o in (col.objects if col is not None else ()):
        role = o.get("fr_env")
        if role == "sea":
            # Cycles: the daylight goes through the sheet, not past it. EEVEE drew 40 km of sheet into its shadows (minutes)
            _set(o, "visible_shadow", on and not eevee)
        elif role == "sea_cut":
            _set(o, "hide_render", on)                         # the water is everywhere now
        elif role == "hull_foam":
            _set(o, "visible_transmission", on)                # seen through the surface from below, as the light sees it
            if len(o.data.materials) and o.data.materials[0] is not None:
                _foam_from_below(o.data.materials[0], on)
        elif role in ("seabed", "stones") and LIGHT in o:
            _bed_light(o, on)


def _foam_from_below(mat, on: bool) -> None:
    """The foam round the hull lets light through from below (it was a solid white sheet)."""
    nt = mat.node_tree
    own, out = _own_output(nt), nt.nodes.get(OUT)
    if own is None or not own.inputs["Surface"].is_linked:
        return
    if out is None:
        if not on:
            return
        b = _nb(nt)
        mix = b.new("ShaderNodeMixShader")
        b.put(mix.inputs[0], b.math("MULTIPLY", b.new("ShaderNodeNewGeometry").outputs["Backfacing"], FOAM_CLEAR))
        b.put(mix.inputs[1], own.inputs["Surface"].links[0].from_socket)
        b.put(mix.inputs[2], b.new("ShaderNodeBsdfTransparent").outputs[0])
        out = b.new("ShaderNodeOutputMaterial")
        out.name = OUT
        b.put(out.inputs["Surface"], mix.outputs[0])
        own.is_active_output = True
    want = out if on else own
    if not want.is_active_output:
        want.is_active_output = True


FOAM_CLEAR = 0.8                               # how much of the light the foam round the hull lets through from below


def _bed_light(o, on: bool) -> None:
    """Task 0805 darkens the floor by its depth, for a look from outside the water; from inside the daylight itself
    comes down through the water and does that: the floor's own share is 1 then."""
    now = tuple(round(float(v), 6) for v in o[LIGHT])
    if on:
        if now != (1.0, 1.0, 1.0):
            o[DAY] = tuple(float(v) for v in o[LIGHT])
            o[LIGHT] = (1.0, 1.0, 1.0)
            o.update_tag()
    elif DAY in o:
        if now == (1.0, 1.0, 1.0):
            o[LIGHT] = tuple(float(v) for v in o[DAY])
        del o[DAY]
        o.update_tag()


# ---- by itself ---------------------------------------------------------------------------------------------------


def sync(scene, depsgraph=None, settings: bool = False) -> bool:
    """The sea looks as the scene's camera sees it now. Cheap when nothing changed; ``settings``: the numbers too."""
    if live_made.undoing() or not hasattr(scene, "fresing"):
        return False
    # The app links the sea directly in the surroundings collection. Object.users_scene
    # walks every part in every scene. Only a renamed or moved sea needs that fallback.
    col = scene.collection.children.get("FR Surroundings")
    ob = col.objects.get(SEA) if col is not None else None
    if not _is_sea(ob):
        ob = sea_object()
        if ob is not None and scene not in ob.users_scene:
            return False
    if ob is None:
        for o in helpers():
            _remove(o)
        _even_water(scene, False)
        return False
    on, mat = _under(scene, depsgraph, ob), ob.data.materials[0]
    was = bool(ob.get(KEY)) and mat.node_tree.nodes.get(NODE) is not None
    fog = _helper("fog") if on else None                       # the other renderer was picked while under water
    settings = settings or (fog is not None and fog.hide_render != (scene.render.engine == "CYCLES"))
    if on == was and not (on and settings):
        if not on and ob.get(KEY):
            _off(scene, ob, mat)
        return on
    if not on:
        _off(scene, ob, mat)
        return False
    node = attach(mat)
    if node is None:
        return False
    _ensure_helpers(scene, ob)
    _numbers(scene, ob, node)
    _switch(mat, True)
    _show(scene, True)
    if not was:
        ob[KEY] = 1
        STATS["on"] += 1
    return True


def _off(scene, ob, mat) -> None:
    _switch(mat, False)
    _show(scene, False)
    if KEY in ob:
        del ob[KEY]
    STATS["off"] += 1


_BUSY = [False]


def _live(scene, depsgraph=None, settings: bool = False) -> None:
    if _BUSY[0]:
        return
    _BUSY[0] = True
    try:
        with live_made.updating():
            sync(scene, depsgraph, settings)
    except Exception as exc:                                    # never break a render or the view over the water
        print("Fresing Render: the look under water was not set:", exc)
    finally:
        _BUSY[0] = False


def _may_have_water(scene):
    # These are the three layouts with a water level. A world change and load still
    # run sync unconditionally to remove helpers and restore the old volume settings.
    return hasattr(scene, "fresing") and scene.fresing.background in {"SEA", "QUAY", "DECK"}


@persistent
def _on_update(scene, depsgraph=None):
    # During a rebuild the old sea is briefly gone. Leave the helpers for settings_changed.
    if scene.camera is not None and _may_have_water(scene) and SEA in bpy.data.objects:
        _live(scene, depsgraph)


@persistent
def _on_render(scene, *_args):
    if _may_have_water(scene) or WAS in scene:
        _live(scene, None, True)


@persistent
def _on_load(*_args):
    for scene in bpy.data.scenes:
        _live(scene, None, True)


def settings_changed(scene) -> None:
    """From ``world.apply``: the sea may be new and its settings may have changed."""
    if not _BUSY[0]:
        sync(scene, None, True)


def _again(scene) -> None:
    _live(scene, None, True)


def set_up_test(scene) -> dict:
    """The test vessel's stern on a Tropical sea with two cameras: under the hull, and with the lens in the water's
    surface (test tour, PC check, tests). Returns {"under", "half"}: the cameras."""
    from mathutils import Vector

    from . import cameras, sea_settings, world
    s = scene.fresing
    s.env_detail, s.background = "DETAILED", "SEA"
    s.sea_moving = s.sea_foam = True
    sea_settings.apply_type(scene, "TROPICAL")
    s.water_level, s.sea_depth, s.sea_cutaway = 5.15, 12.0, False      # it floats at its draught
    world.apply(scene, s)
    bpy.context.view_layer.update()
    ob = sea_object()
    m, mat = ob.matrix_world.translation, ob.data.materials[0]
    t = scene.frame_current_final * scene.render.fps_base / max(scene.render.fps, 1)
    x, y = -3.0, -10.0
    top = m.z + U.water_height(x - m.x, y - m.y, t, json.loads(mat["fr_waves"]), float(mat["fr_chop"]))
    out = {}
    for key, name, eye, at in (("under", "Under water", (-3.0, -7.5, m.z - 4.4), (4.5, -1.5, m.z - 1.4)),
                               ("half", "Half in the water", (x, y, top - 0.02), (5.0, -1.0, top + 0.1))):
        cam = cameras.add_camera(scene, "ISO", 15.0, name)
        turn = (Vector(at) - Vector(eye)).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        turn.translation = eye
        cam.matrix_world = turn
        cam.data.dof.use_dof = False
        cam.data.clip_start = 0.05
        out[key] = cam
    scene.camera = out["under"]
    bpy.context.view_layer.update()
    return out


def check_text(scene) -> str:
    """The numbers of ``set_up_test``'s picture (test tour, PC check): raises when the water is not seen from inside."""
    ob = sea_object()
    if ob is None:
        raise RuntimeError("there is no sea")
    if not under(scene) or not ob.get(KEY):
        raise RuntimeError(f"the camera '{scene.camera.name}' does not see the water from inside")
    nt = ob.data.materials[0].node_tree
    if nt.get_output_node("CYCLES").name != OUT or nt.get_output_node("EEVEE").name != OUT_E:
        raise RuntimeError("the sea still draws its look from above")
    have = {o[ROLE] for o in helpers()}
    if not {"wall", "specks"} <= have:
        raise RuntimeError("the water's far wall or its specks are missing")
    beams = _helper("beams")
    if (beams is not None and not beams.hide_render) != (scene.fresing.sea_uw_beams > 0.0):
        raise RuntimeError("the sunbeams do not follow their slider")
    depth = ob.matrix_world.translation.z - scene.camera.matrix_world.translation.z
    return f"the camera is {depth:.1f} m under the still water; a hull is seen to about {U.seen_to(clarity(scene.fresing)):.0f} m"


class FRESING_OT_under_look_reset(bpy.types.Operator):
    """Puts every slider back where the picked look under water has it"""
    bl_idname = "fresing.under_look_reset"
    bl_label = "Back to the look as made"
    bl_options = {"REGISTER", "UNDO", "INTERNAL"}

    def execute(self, context):
        look_picked(context.scene.fresing)
        return {"FINISHED"}


CLASSES = (FRESING_OT_under_look_reset,)


def _handlers():
    h = bpy.app.handlers
    return ((h.depsgraph_update_post, _on_update), (h.frame_change_post, _on_update), (h.render_init, _on_render),
            (h.load_post, _on_load))


def register() -> None:
    for lst, fn in _handlers():
        if fn not in lst:
            lst.append(fn)
    live_made.draw_again_after_undo(_again)


def unregister() -> None:
    for lst, fn in _handlers():
        while fn in lst:
            lst.remove(fn)
